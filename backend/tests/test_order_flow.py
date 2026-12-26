"""Order lifecycle (phase 15, tasks 5.4 to 5.7, section 8). Exit check: T14 (seller rejects,
order expires, buyer cancels: stock restored each time), T15 (fee revised then the buyer
declines or times out: the order ends and stock is restored), and every illegal move returns
409. The sweep is tested with a shifted clock and with several workers at once.
"""

import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update

from app.core.errors import AppError
from app.main import app
from app.models import Listing, Order, OrderStatusHistory, Product, SellerProfile
from app.models.enums import ORDER_STATUS
from app.services import order_flow
from app.services.order_flow import ADMIN, BUYER, PROVIDER, SYSTEM, TRANSITIONS, expire_due
from tests.actors import make_actor, skill_category
from tests.helpers import API
from tests.listing_helpers import image_bytes
from tests.test_orders import NEAR, ORDERS, cheap, code, order, stock


@pytest.fixture
def admin(client, db):
    return make_actor(client, db, "admin")


@pytest.fixture
def sellers(client, db):
    made = []

    def make(delivers=True):
        s = make_actor(client, db, "seller")
        db.execute(update(SellerProfile).where(SellerProfile.id == s.seller_id).values(
            offers_delivery=delivers, delivery_base_fee=50, delivery_fee_per_km=10, delivery_radius_km=20))
        db.commit()
        made.append(s.seller_id)
        return s

    yield make
    db.execute(update(Listing).where(Listing.seller_id.in_(made)).values(status="archived"))
    db.commit()


@pytest.fixture
def placed(client, db, admin, sellers):
    """placed(method, qty, stock) -> (seller, buyer, listing, order json)."""

    def make(method="pickup", qty=1, quantity=1, **over):
        seller = sellers()
        listing = cheap(client, db, seller, admin, quantity=quantity, **over)
        buyer = make_actor(client, db, "buyer")
        r = order(client, buyer, listing_id=listing["id"], quantity=qty, delivery_method=method,
                  ship_to={"location": NEAR})
        assert r.status_code == 201, r.text
        return seller, buyer, listing, r.json()["orders"][0]

    return make


def act(client, actor, oid, action, **body):
    return client.post(f"{ORDERS}/{oid}/{action}", headers=actor.headers, json=body or None)


def history(db, oid) -> list[tuple]:
    rows = db.scalars(select(OrderStatusHistory).where(OrderStatusHistory.order_id == oid)
                      .order_by(OrderStatusHistory.created_at, OrderStatusHistory.id))
    return [(h.from_status, h.to_status, h.actor_type) for h in rows]


def set_order(db, oid, **values) -> None:
    db.execute(update(Order).where(Order.id == oid).values(**values))
    db.commit()


def near(ts: str, hours: float) -> bool:
    return abs(datetime.fromisoformat(ts) - (datetime.now(UTC) + timedelta(hours=hours))) < timedelta(minutes=1)


# ---------- T14: reject, expire, cancel all restore stock ----------

def test_t14_seller_rejects_and_stock_comes_back(client, db, placed):
    seller, buyer, listing, o = placed()
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")
    r = act(client, seller, o["id"], "reject")
    assert r.status_code == 422 and code(r) == "REASON_REQUIRED"
    r = act(client, seller, o["id"], "reject", reason="  Damaged   in storage ")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["status"] == "rejected" and out["delivery_status"] == "cancelled"
    assert out["cancel_reason"] == "Damaged in storage" and out["closed_at"] and out["expires_at"] is None
    assert out["actions"] == [] and out["history"][-1]["note"] == "Damaged in storage"
    assert stock(db, Listing, listing["id"]) == (1, "active")  # sold_out goes back to active
    assert history(db, o["id"]) == [(None, "placed", "buyer"), ("placed", "rejected", "provider")]
    r = act(client, seller, o["id"], "reject", reason="again")
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"
    assert stock(db, Listing, listing["id"]) == (1, "active")  # restored exactly once


def test_t14_order_expires_and_stock_comes_back_once(client, db, placed):
    _, _, listing, o = placed(qty=2, quantity=3)
    assert near(o["expires_at"], 24)
    assert o["id"] not in expire_due(db)  # not due yet
    later = datetime.fromisoformat(o["expires_at"]) + timedelta(seconds=1)
    assert o["id"] in expire_due(db, now=later)  # shortened clock
    assert o["id"] not in expire_due(db, now=later + timedelta(minutes=1))
    assert stock(db, Listing, listing["id"]) == (3, "active")
    db.expire_all()
    row = db.get(Order, o["id"])
    assert row.status == "expired" and row.expires_at is None and row.closed_at is not None
    assert history(db, o["id"])[-1] == ("placed", "expired", "system")


@pytest.mark.parametrize("status", ["placed", "confirmed", "ready"])
def test_t14_buyer_cancels_and_stock_comes_back(client, db, placed, status):
    seller, buyer, listing, o = placed()
    if status != "placed":
        assert act(client, seller, o["id"], "confirm").status_code == 200
    if status == "ready":
        assert act(client, seller, o["id"], "ready").json()["status"] == "ready"
        r = act(client, buyer, o["id"], "cancel")
        assert r.status_code == 422 and code(r) == "REASON_REQUIRED"
    r = act(client, buyer, o["id"], "cancel", reason="Found it nearer")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "cancelled" and r.json()["my_role"] == "buyer"
    assert stock(db, Listing, listing["id"]) == (1, "active")
    assert history(db, o["id"])[-1] == (status, "cancelled", "buyer")


def test_cancel_after_archive_keeps_the_listing_archived(client, db, placed):
    seller, buyer, listing, o = placed(quantity=2)
    assert client.post(f"{API}/listings/{listing['id']}/archive", headers=seller.headers).status_code == 200
    assert act(client, buyer, o["id"], "cancel").status_code == 200
    qty, status = stock(db, Listing, listing["id"])
    assert status == "archived" and qty == 2  # stock back, status untouched (section 8)


def test_product_order_reject_restores_the_product(client, db, admin):
    craftsman = make_actor(client, db, "craftsman")
    pid = client.post(f"{API}/products", headers=craftsman.headers, json={
        "category_id": skill_category(db, "shelves"), "title": "Flow shelf", "price": 900, "quantity": 1}).json()["id"]
    client.post(f"{API}/products/{pid}/images", headers=craftsman.headers,
                files={"file": ("p.jpg", image_bytes((800, 600)), "image/jpeg")})
    client.post(f"{API}/products/{pid}/submit", headers=craftsman.headers)
    client.post(f"{API}/admin/products/{pid}/approve", headers=admin.headers)
    buyer = make_actor(client, db, "buyer")
    oid = order(client, buyer, product_id=pid).json()["orders"][0]["id"]
    assert stock(db, Product, pid) == (0, "sold_out")
    assert client.get(f"{ORDERS}/{oid}", headers=craftsman.headers).json()["actions"] == [
        "confirm", "reject"]  # pickup order: no fee revision
    assert act(client, craftsman, oid, "reject", reason="Sold at the stall").json()["status"] == "rejected"
    assert stock(db, Product, pid) == (1, "active")


# ---------- T15: fee revision ----------

def test_t15_fee_revised_then_declined(client, db, placed):
    seller, buyer, listing, o = placed(method="seller_delivery")
    fee = o["delivery_fee"]
    assert client.get(f"{ORDERS}/{o['id']}", headers=seller.headers).json()["actions"] == [
        "confirm", "reject", "revise_fee"]
    r = act(client, seller, o["id"], "revise-fee", fee=fee + 200, reason="Narrow lane, two trips")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["status"] == "fee_revised" and out["delivery_status"] == "pending"
    assert out["delivery_fee"] == fee + 200 and out["total"] == 1 + fee + 200 and out["suggested_fee"] == fee
    assert near(out["expires_at"], 12)  # fee_revision_hold_hours
    assert client.get(f"{ORDERS}/{o['id']}", headers=buyer.headers).json()["actions"] == [
        "accept_fee", "decline_fee"]
    assert code(act(client, seller, o["id"], "revise-fee", fee=fee)) == "ILLEGAL_TRANSITION"  # once, while placed
    assert code(act(client, seller, o["id"], "confirm")) == "ILLEGAL_TRANSITION"  # the buyer decides now

    r = act(client, buyer, o["id"], "decline-fee")
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert r.json()["cancel_reason"] == "Buyer declined the revised delivery fee"
    assert stock(db, Listing, listing["id"]) == (1, "active")
    assert history(db, o["id"])[1:] == [("placed", "fee_revised", "provider"), ("fee_revised", "cancelled", "buyer")]


def test_t15_fee_revised_then_buyer_times_out(client, db, placed):
    seller, buyer, listing, o = placed(method="seller_delivery")
    out = act(client, seller, o["id"], "revise-fee", fee=500).json()
    deadline = datetime.fromisoformat(out["expires_at"])
    assert o["id"] not in expire_due(db, now=deadline - timedelta(minutes=1))
    assert o["id"] in expire_due(db, now=deadline + timedelta(seconds=1))
    assert stock(db, Listing, listing["id"]) == (1, "active")
    assert history(db, o["id"])[-1] == ("fee_revised", "expired", "system")
    assert code(act(client, buyer, o["id"], "accept-fee")) == "ILLEGAL_TRANSITION"


def test_fee_accepted_confirms_at_the_new_fee(client, db, placed):
    seller, buyer, listing, o = placed(method="seller_delivery")
    act(client, seller, o["id"], "revise-fee", fee=0)  # a fee can go down too
    r = act(client, buyer, o["id"], "accept-fee")
    assert r.status_code == 200
    out = r.json()
    assert out["status"] == "confirmed" and out["delivery_fee"] == 0 and out["total"] == 1
    assert out["confirmed_at"] and near(out["expires_at"], 48) and out["contact"]["phone_visible"] is True
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")  # still reserved
    assert code(act(client, seller, o["id"], "revise-fee", fee=10)) == "ILLEGAL_TRANSITION"  # fixed after confirm


def test_fee_revision_only_for_seller_delivery(client, db, placed):
    seller, _, _, pickup = placed()
    r = act(client, seller, pickup["id"], "revise-fee", fee=100)
    assert r.status_code == 409 and code(r) == "FEE_NOT_REVISABLE"
    seller2, _, _, arranged = placed(method="platform_arranged")
    assert code(act(client, seller2, arranged["id"], "revise-fee", fee=100)) == "FEE_NOT_REVISABLE"  # admin's job
    seller3, _, _, delivered = placed(method="seller_delivery")
    r = act(client, seller3, delivered["id"], "revise-fee", fee=delivered["delivery_fee"])
    assert r.status_code == 409 and code(r) == "FEE_NOT_REVISABLE"
    assert act(client, seller3, delivered["id"], "revise-fee", fee=-1).status_code == 422
    for o in (pickup, arranged, delivered):
        db.expire_all()
        assert db.get(Order, o["id"]).status == "placed"


# ---------- the happy paths ----------

def test_pickup_flow_to_completion(client, db, placed):
    seller, buyer, listing, o = placed()
    r = act(client, seller, o["id"], "confirm")
    out = r.json()
    assert out["status"] == "confirmed" and out["contact"]["phone"] and near(out["expires_at"], 48)
    assert out["actions"] == ["mark_ready", "cancel"]
    assert code(act(client, seller, o["id"], "out-for-delivery")) == "ILLEGAL_TRANSITION"  # pickup order
    out = act(client, seller, o["id"], "ready").json()
    assert out["status"] == "ready" and near(out["expires_at"], 48) and out["delivery_status"] == "confirmed"
    out = act(client, seller, o["id"], "complete").json()
    assert out["status"] == "completed" and out["delivery_status"] == "delivered"
    assert out["completed_at"] and out["closed_at"] and out["expires_at"] is None
    assert out["actions"] == ["dispute"] and out["dispute_until"]  # for dispute_window_days (C32)
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")  # sold for good
    assert [h[1] for h in history(db, o["id"])] == ["placed", "confirmed", "ready", "completed"]
    assert code(act(client, buyer, o["id"], "cancel", reason="late")) == "ILLEGAL_TRANSITION"


def test_delivery_flow_and_failed_delivery(client, db, placed):
    seller, buyer, listing, o = placed(method="seller_delivery")
    act(client, seller, o["id"], "confirm")
    assert code(act(client, seller, o["id"], "ready")) == "ILLEGAL_TRANSITION"  # delivery order
    out = act(client, seller, o["id"], "out-for-delivery").json()
    assert out["status"] == "out_for_delivery" and out["expires_at"] is None
    assert out["actions"] == ["complete", "cancel", "dispute"]
    r = act(client, buyer, o["id"], "cancel", reason="Changed my mind")
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"  # only the provider, once it is on the road
    assert code(act(client, seller, o["id"], "cancel")) == "REASON_REQUIRED"
    out = act(client, seller, o["id"], "cancel", reason="Nobody home").json()
    assert out["status"] == "cancelled" and out["cancel_reason"] == "Nobody home"
    assert stock(db, Listing, listing["id"]) == (1, "active")
    assert history(db, o["id"])[-1] == ("out_for_delivery", "cancelled", "provider")


def test_buyer_marks_received_from_ready_or_on_the_road(client, db, placed):
    """The buyer can close the order themselves once they have the items."""
    seller, buyer, listing, o = placed()
    assert code(act(client, buyer, o["id"], "received")) == "ILLEGAL_TRANSITION"  # not ready yet
    act(client, seller, o["id"], "confirm")
    assert "received" not in act(client, seller, o["id"], "ready").json()["actions"]  # buyer only
    assert code(act(client, seller, o["id"], "received")) == "NOT_A_PARTY"
    seen = client.get(f"{ORDERS}/{o['id']}", headers=buyer.headers).json()
    assert seen["actions"] == ["cancel", "received", "dispute"]
    out = act(client, buyer, o["id"], "received").json()
    assert out["status"] == "completed" and out["completed_at"] and out["actions"] == ["dispute"]
    assert history(db, o["id"])[-1] == ("ready", "completed", "buyer")
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")

    seller, buyer, _, o = placed(method="seller_delivery")
    act(client, seller, o["id"], "confirm")
    act(client, seller, o["id"], "out-for-delivery")
    assert act(client, buyer, o["id"], "received").json()["status"] == "completed"
    assert code(act(client, seller, o["id"], "complete")) == "ILLEGAL_TRANSITION"  # already done


def test_two_seller_group_orders_are_independent(client, db, admin, sellers, loaded_templates):
    """O2: rejecting one order leaves the other; the buyer may cancel it for free."""
    a, b = sellers(), sellers()
    board = cheap(client, db, a, admin, title="Board strip", length=820, width=210)
    batten = cheap(client, db, b, admin, title="Batten strip", length=780, width=70)
    buyer = make_actor(client, db, "buyer")
    plan = client.post(f"{API}/plans", headers=buyer.headers, json={
        "template_slug": "wall-shelf", "params": {"W": 800, "D": 200}, "destination": NEAR}).json()
    orders = {o["provider"]["id"]: o for o in order(client, buyer, plan_id=plan["id"]).json()["orders"]}
    assert act(client, a, orders[a.seller_id]["id"], "reject", reason="Out of stock").status_code == 200
    db.expire_all()
    assert db.get(Order, orders[b.seller_id]["id"]).status == "placed"
    assert act(client, buyer, orders[b.seller_id]["id"], "cancel").json()["status"] == "cancelled"
    assert stock(db, Listing, board["id"])[0] == stock(db, Listing, batten["id"])[0] == 1


# ---------- permissions (5.5, 5.6) ----------

def test_only_the_parties_can_act(client, db, placed):
    seller, buyer, _, o = placed()
    other_seller, other_buyer = make_actor(client, db, "seller"), make_actor(client, db, "buyer")
    admin = make_actor(client, db, "admin")
    for actor in (other_seller, other_buyer, admin, buyer):  # the buyer is not the provider
        r = act(client, actor, o["id"], "confirm")
        assert r.status_code == 403 and code(r) == "NOT_A_PARTY", actor.role
    for actor in (other_buyer, seller, admin):  # the seller cannot use buyer actions
        r = act(client, actor, o["id"], "accept-fee")
        assert r.status_code == 403 and code(r) == "NOT_A_PARTY", actor.role
    assert code(act(client, other_buyer, o["id"], "cancel")) == "NOT_A_PARTY"
    assert client.post(f"{ORDERS}/{o['id']}/confirm").status_code == 401
    assert act(client, seller, 999999, "confirm").status_code == 404
    assert client.get(f"{ORDERS}/{o['id']}", headers=admin.headers).json()["actions"] == []
    db.expire_all()
    assert db.get(Order, o["id"]).status == "placed"


def test_suspended_provider_can_finish_but_not_take_on(client, db, placed):
    seller, _, listing, o = placed()
    db.execute(update(SellerProfile).where(SellerProfile.id == seller.seller_id).values(status="suspended"))
    db.commit()
    assert client.get(f"{ORDERS}/{o['id']}", headers=seller.headers).json()["actions"] == ["reject"]
    r = act(client, seller, o["id"], "confirm")
    assert r.status_code == 403 and code(r) == "PROFILE_SUSPENDED"
    assert act(client, seller, o["id"], "reject", reason="Shop closed").status_code == 200
    assert stock(db, Listing, listing["id"])[0] == 1


# ---------- every illegal move is 409 (5.4) ----------

PROVIDER_ENDPOINTS = {"confirm": "confirm", "reject": "reject", "revise_fee": "revise-fee", "mark_ready": "ready",
                      "out_for_delivery": "out-for-delivery", "complete": "complete", "cancel": "cancel"}
BUYER_ENDPOINTS = {"accept_fee": "accept-fee", "decline_fee": "decline-fee", "cancel": "cancel"}


def test_every_illegal_action_returns_409(client, db, placed):
    """Puts one seller-delivery order in every status and tries every action that the table
    does not allow from there. Nothing changes and no stock moves."""
    seller, buyer, listing, o = placed(method="seller_delivery")
    future = datetime.now(UTC) + timedelta(hours=5)
    tried = 0
    for status in ORDER_STATUS:
        for actor, endpoints, allowed in ((seller, PROVIDER_ENDPOINTS, order_flow.PROVIDER_ACTIONS),
                                          (buyer, BUYER_ENDPOINTS, order_flow.BUYER_ACTIONS)):
            for action, path in endpoints.items():
                if status in allowed[action][0]:
                    continue
                set_order(db, o["id"], status=status, expires_at=future)
                r = act(client, actor, o["id"], path, reason="test", **({"fee": 999} if path == "revise-fee" else {}))
                assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION", (status, actor.role, action, r.text)
                tried += 1
    assert tried > 80
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")
    assert history(db, o["id"]) == [(None, "placed", "buyer")]


def test_the_machine_refuses_every_move_outside_the_table():
    """move() itself, for every (from, to, actor) the table does not list."""
    refused = 0
    for before in ORDER_STATUS:
        for to in ORDER_STATUS:
            for actor in (BUYER, PROVIDER, ADMIN, SYSTEM):
                rule = TRANSITIONS.get((before, to))
                if rule is not None and actor in rule.actors:
                    continue
                with pytest.raises(AppError) as err:
                    order_flow.move(None, Order(id=1, status=before), to, actor, None)  # type: ignore[arg-type]
                assert err.value.code.code == "ILLEGAL_TRANSITION"
                refused += 1
    assert refused == len(ORDER_STATUS) ** 2 * 4 - sum(len(r.actors) for r in TRANSITIONS.values())


def test_terminal_statuses_have_no_way_out_but_the_dispute():
    assert not [k for k in TRANSITIONS if k[0] in ("rejected", "cancelled", "expired", "settled")]
    assert [k for k in TRANSITIONS if k[0] == "completed"] == [("completed", "disputed")]


# ---------- expiry without the sweep, and racing workers (5.7) ----------

def test_overdue_order_expires_when_touched(client, db, placed):
    """Correctness does not wait for the sweep: acting on an overdue order expires it."""
    seller, _, listing, o = placed()
    set_order(db, o["id"], expires_at=datetime.now(UTC) - timedelta(minutes=1))
    r = act(client, seller, o["id"], "confirm")
    assert r.status_code == 409 and code(r) == "ORDER_EXPIRED"
    assert stock(db, Listing, listing["id"]) == (1, "active")
    assert history(db, o["id"])[-1] == ("placed", "expired", "system")
    assert o["id"] not in expire_due(db)


@pytest.mark.parametrize("status", ["confirmed", "ready"])
def test_confirmed_and_ready_expire_after_48h(client, db, placed, status):
    seller, _, listing, o = placed()
    out = act(client, seller, o["id"], "confirm").json()
    if status == "ready":
        out = act(client, seller, o["id"], "ready").json()
    deadline = datetime.fromisoformat(out["expires_at"])
    assert o["id"] not in expire_due(db, now=deadline - timedelta(minutes=1))
    assert o["id"] in expire_due(db, now=deadline + timedelta(seconds=1))
    assert stock(db, Listing, listing["id"]) == (1, "active")
    assert history(db, o["id"])[-1] == (status, "expired", "system")  # counts as a no-show (O1)


def test_two_sweep_workers_expire_each_order_once(client, db, admin, sellers):
    seller = sellers()
    listing = cheap(client, db, seller, admin, quantity=10)
    oids = []
    for _ in range(6):
        buyer = make_actor(client, db, "buyer")
        oids.append(order(client, buyer, listing_id=listing["id"]).json()["orders"][0]["id"])
    db.execute(update(Order).where(Order.id.in_(oids)).values(expires_at=datetime.now(UTC) - timedelta(seconds=5)))
    db.commit()
    assert stock(db, Listing, listing["id"]) == (4, "active")

    from app.db.session import SessionLocal

    barrier, found = threading.Barrier(3), []

    def worker():
        s = SessionLocal()
        try:
            barrier.wait()
            found.extend(expire_due(s))
        finally:
            s.close()

    threads = [threading.Thread(target=worker) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(i for i in found if i in oids) == sorted(oids)  # each claimed by exactly one worker
    assert stock(db, Listing, listing["id"]) == (10, "active")  # restored exactly once each
    expired_rows = db.scalar(select(func.count()).select_from(OrderStatusHistory).where(
        OrderStatusHistory.order_id.in_(oids), OrderStatusHistory.to_status == "expired"))
    assert expired_rows == 6


@pytest.mark.parametrize("round_", range(3))
def test_racing_cancels_restore_stock_once(client, db, placed, round_):
    seller, buyer, listing, o = placed(qty=2, quantity=2)
    barrier, results = threading.Barrier(3), []

    def run(headers, path):
        c = TestClient(app)
        barrier.wait()
        results.append(c.post(f"{ORDERS}/{o['id']}/{path}", headers=headers, json={"reason": "race"}))

    calls = [(buyer.headers, "cancel"), (buyer.headers, "cancel"), (seller.headers, "reject")]
    threads = [threading.Thread(target=run, args=c) for c in calls]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(r.status_code for r in results) == [200, 409, 409], [r.text for r in results]
    assert stock(db, Listing, listing["id"]) == (2, "active")
    assert len(history(db, o["id"])) == 2
