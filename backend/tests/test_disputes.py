"""Order disputes (phase 16, task 5.10, C32). Exit check T27: a dispute raised from ready and
one raised within 3 days of completion are allowed, one raised after the window is rejected,
and the admin's outcomes (completed, cancelled with or without stock, settled) are applied.
"""

import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import AdminLog, Dispute, Listing, Order
from app.models.enums import ORDER_STATUS
from app.services.order_flow import DISPUTABLE, expire_due
from tests.actors import make_actor
from tests.helpers import API
from tests.test_order_flow import act, admin, history, placed, sellers, set_order  # noqa: F401 (fixtures)
from tests.test_orders import ORDERS, code, stock

DISPUTES = f"{API}/admin/disputes"


def ready(client, placed_):  # noqa: F811
    seller, buyer, listing, o = placed_()
    assert act(client, seller, o["id"], "confirm").status_code == 200
    assert act(client, seller, o["id"], "ready").status_code == 200
    return seller, buyer, listing, o


def completed(client, placed_):  # noqa: F811
    seller, buyer, listing, o = ready(client, placed_)
    assert act(client, seller, o["id"], "complete").json()["status"] == "completed"
    return seller, buyer, listing, o


def dispute(client, actor, oid, reason="The legs were cracked on arrival"):
    return client.post(f"{ORDERS}/{oid}/dispute", headers=actor.headers, json={"reason": reason})


def resolve(client, admin_, did, outcome, note="Decided from the chat and history", **extra):  # noqa: F811
    return client.post(f"{DISPUTES}/{did}/resolve", headers=admin_.headers,
                       json={"outcome": outcome, "note": note, **extra})


# ---------- T27: raising ----------

def test_t27_dispute_from_ready_is_allowed(client, db, placed):  # noqa: F811
    seller, buyer, listing, o = ready(client, placed)
    assert "dispute" in client.get(f"{ORDERS}/{o['id']}", headers=buyer.headers).json()["actions"]
    r = dispute(client, buyer, o["id"], "  Wrong   size  ")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["status"] == "disputed" and out["delivery_status"] == "on_hold"
    assert out["expires_at"] is None and out["closed_at"] is None  # on hold; nothing expires
    assert out["dispute"]["status"] == "open" and out["dispute"]["raised_by"] == "buyer"
    assert out["dispute"]["reason"] == "Wrong size" and out["actions"] == []
    assert history(db, o["id"])[-1] == ("ready", "disputed", "buyer")
    seller_view = client.get(f"{ORDERS}/{o['id']}", headers=seller.headers).json()
    assert seller_view["dispute"]["raised_by"] == "buyer" and seller_view["actions"] == []
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")  # nothing moves until the admin decides
    assert o["id"] not in expire_due(db, now=datetime.now(UTC) + timedelta(days=30))


def test_t27_dispute_within_the_window_is_allowed(client, db, placed):  # noqa: F811
    seller, buyer, _, o = completed(client, placed)
    completed_at = datetime.now(UTC) - timedelta(days=2, hours=23)
    set_order(db, o["id"], completed_at=completed_at)
    view = client.get(f"{ORDERS}/{o['id']}", headers=seller.headers).json()
    assert view["actions"] == ["dispute"]
    until = datetime.fromisoformat(view["dispute_until"])
    assert abs(until - (completed_at + timedelta(days=3))) < timedelta(seconds=1)
    r = dispute(client, seller, o["id"], "Buyer kept the item but paid half")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "disputed" and r.json()["closed_at"] is None
    assert history(db, o["id"])[-1] == ("completed", "disputed", "provider")


def test_t27_dispute_after_the_window_is_rejected(client, db, placed):  # noqa: F811
    seller, buyer, _, o = completed(client, placed)
    set_order(db, o["id"], completed_at=datetime.now(UTC) - timedelta(days=3, minutes=1))
    assert client.get(f"{ORDERS}/{o['id']}", headers=buyer.headers).json()["actions"] == []
    r = dispute(client, buyer, o["id"])
    assert r.status_code == 409 and code(r) == "DISPUTE_WINDOW_CLOSED"
    assert r.json()["error"]["details"]["closed_at"]
    db.expire_all()
    assert db.get(Order, o["id"]).status == "completed"
    assert db.scalar(select(func.count()).select_from(Dispute).where(Dispute.order_id == o["id"])) == 0


def test_dispute_from_out_for_delivery(client, db, placed):  # noqa: F811
    seller, buyer, _, o = placed(method="seller_delivery")
    act(client, seller, o["id"], "confirm")
    act(client, seller, o["id"], "out-for-delivery")
    r = dispute(client, seller, o["id"], "Buyer refused at the door")
    assert r.status_code == 200 and r.json()["dispute"]["raised_by"] == "provider"


def test_dispute_only_from_disputable_statuses(client, db, placed):  # noqa: F811
    seller, buyer, _, o = placed()
    future = datetime.now(UTC) + timedelta(hours=5)
    tried = 0
    for status in ORDER_STATUS:
        if status in DISPUTABLE:
            continue
        set_order(db, o["id"], status=status, expires_at=future)
        for actor in (buyer, seller):
            r = dispute(client, actor, o["id"])
            assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION", (status, r.text)
            tried += 1
    assert tried == 2 * (len(ORDER_STATUS) - len(DISPUTABLE))
    assert history(db, o["id"]) == [(None, "placed", "buyer")]


def test_only_the_parties_can_dispute(client, db, placed):  # noqa: F811
    seller, buyer, _, o = ready(client, placed)
    for role in ("buyer", "seller", "admin"):
        r = dispute(client, make_actor(client, db, role), o["id"])
        assert r.status_code == 403 and code(r) == "NOT_A_PARTY", role
    assert client.post(f"{ORDERS}/{o['id']}/dispute", json={"reason": "x" * 5}).status_code == 401
    assert dispute(client, buyer, o["id"], "  ").status_code == 422
    assert dispute(client, buyer, o["id"], "x" * 1001).status_code == 422
    assert dispute(client, buyer, 999999).status_code == 404


def test_overdue_ready_order_expires_instead_of_disputing(client, db, placed):  # noqa: F811
    seller, buyer, listing, o = ready(client, placed)
    set_order(db, o["id"], expires_at=datetime.now(UTC) - timedelta(minutes=1))
    r = dispute(client, buyer, o["id"])
    assert r.status_code == 409 and code(r) == "ORDER_EXPIRED"
    assert stock(db, Listing, listing["id"]) == (1, "active")


# ---------- T27: the admin's outcomes ----------

def test_t27_outcome_completed(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, o = ready(client, placed)
    did = dispute(client, buyer, o["id"]).json()["dispute"]["id"]
    r = resolve(client, admin, did, "completed", note="Photos show the item was fine")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["status"] == "resolved" and out["outcome"] == "completed" and out["resolved_at"]
    assert out["order_detail"]["status"] == "completed" and out["order_detail"]["completed_at"]
    assert out["order_detail"]["history"][-1]["actor_type"] == "admin"
    assert out["order_detail"]["history"][-1]["note"] == "Photos show the item was fine"
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")
    buyer_view = client.get(f"{ORDERS}/{o['id']}", headers=buyer.headers).json()
    assert buyer_view["dispute"]["outcome"] == "completed" and buyer_view["actions"] == []  # disputed once only
    r = dispute(client, buyer, o["id"])
    assert r.status_code == 409 and code(r) == "DISPUTE_EXISTS"
    log = db.scalars(select(AdminLog).where(AdminLog.action == "order_dispute.resolve",
                                            AdminLog.entity_id == o["id"])).one()
    assert log.admin_id == admin.user_id and log.data == {"dispute_id": did, "outcome": "completed",
                                                          "restore_stock": False}


def test_dispute_resolved_as_completed_keeps_the_first_completion_date(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = completed(client, placed)
    first = datetime.now(UTC) - timedelta(days=1)
    set_order(db, o["id"], completed_at=first)
    did = dispute(client, buyer, o["id"]).json()["dispute"]["id"]
    out = resolve(client, admin, did, "completed").json()["order_detail"]
    assert abs(datetime.fromisoformat(out["completed_at"]) - first) < timedelta(seconds=1)
    assert out["closed_at"]


@pytest.mark.parametrize(("restore", "expected"), [(True, (1, "active")), (False, (0, "sold_out"))])
def test_t27_outcome_cancelled_restores_stock_only_when_asked(client, db, admin, placed, restore,  # noqa: F811
                                                              expected):
    seller, buyer, listing, o = ready(client, placed)
    did = dispute(client, seller, o["id"], "Buyer never came").json()["dispute"]["id"]
    r = resolve(client, admin, did, "cancelled", restore_stock=restore)
    assert r.status_code == 200, r.text
    assert r.json()["order_detail"]["status"] == "cancelled" and r.json()["restore_stock"] is restore
    assert r.json()["order_detail"]["cancel_reason"] == "Decided from the chat and history"
    assert stock(db, Listing, listing["id"]) == expected


def test_t27_outcome_settled(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = completed(client, placed)
    did = dispute(client, buyer, o["id"]).json()["dispute"]["id"]
    r = resolve(client, admin, did, "settled", note="Seller returns Rs 500 in cash")
    out = r.json()
    assert out["outcome"] == "settled" and out["order_detail"]["status"] == "settled"
    assert out["order_detail"]["delivery_status"] == "delivered"
    assert out["order_detail"]["dispute"]["resolution_note"] == "Seller returns Rs 500 in cash"
    assert history(db, o["id"])[-1] == ("disputed", "settled", "admin")


def test_resolution_rules(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = ready(client, placed)
    did = dispute(client, buyer, o["id"]).json()["dispute"]["id"]
    assert resolve(client, admin, did, "completed", restore_stock=True).status_code == 422  # cancelled only
    assert resolve(client, admin, did, "settled", note=" ").status_code == 422
    assert resolve(client, admin, did, "disputed").status_code == 422
    assert resolve(client, admin, 999999, "settled").status_code == 404
    assert resolve(client, admin, did, "settled").status_code == 200
    r = resolve(client, admin, did, "cancelled", restore_stock=True)
    assert r.status_code == 409 and code(r) == "DISPUTE_NOT_OPEN"
    db.expire_all()
    assert db.get(Order, o["id"]).status == "settled"


@pytest.mark.parametrize("round_", range(2))
def test_racing_resolutions_apply_once(client, db, admin, placed, round_):  # noqa: F811
    seller, buyer, listing, o = ready(client, placed)
    did = dispute(client, buyer, o["id"]).json()["dispute"]["id"]
    barrier, results = threading.Barrier(2), []

    def run(outcome):
        c = TestClient(app)
        barrier.wait()
        results.append(c.post(f"{DISPUTES}/{did}/resolve", headers=admin.headers,
                              json={"outcome": outcome, "note": "race", "restore_stock": outcome == "cancelled"}))

    threads = [threading.Thread(target=run, args=(o_,)) for o_ in ("cancelled", "cancelled")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(r.status_code for r in results) == [200, 409], [r.text for r in results]
    assert stock(db, Listing, listing["id"]) == (1, "active")  # restored once
    assert [h[1] for h in history(db, o["id"])][-2:] == ["disputed", "cancelled"]


# ---------- the admin queue ----------

def test_dispute_queue(client, db, admin, placed):  # noqa: F811
    _, buyer_a, _, a = ready(client, placed)
    seller_b, _, _, b = ready(client, placed)
    did_a = dispute(client, buyer_a, a["id"]).json()["dispute"]["id"]
    did_b = dispute(client, seller_b, b["id"], "Never collected").json()["dispute"]["id"]
    page = client.get(DISPUTES, headers=admin.headers, params={"limit": 100}).json()
    ids = [d["id"] for d in page["items"]]
    assert ids.index(did_a) < ids.index(did_b)  # oldest first
    row = next(d for d in page["items"] if d["id"] == did_b)
    assert row["subject"] == "order" and row["order"]["id"] == b["id"] and row["order"]["status"] == "disputed"
    assert row["raised_by"]["role"] == "provider" and row["other_party"]["role"] == "buyer"
    assert row["raised_by"]["phone"]  # the admin sees both phones
    only = client.get(DISPUTES, headers=admin.headers, params={"order_id": a["id"]}).json()
    assert [d["id"] for d in only["items"]] == [did_a]
    assert client.get(DISPUTES, headers=admin.headers, params={"subject": "job"}).json()["total"] == 0
    detail = client.get(f"{DISPUTES}/{did_a}", headers=admin.headers).json()
    assert [h["to_status"] for h in detail["order_detail"]["history"]] == ["placed", "confirmed", "ready", "disputed"]
    assert detail["order_detail"]["my_role"] == "admin" and detail["order_detail"]["contact"]["phone"]
    resolve(client, admin, did_a, "settled")
    open_ids = [d["id"] for d in client.get(DISPUTES, headers=admin.headers, params={"limit": 100}).json()["items"]]
    assert did_a not in open_ids and did_b in open_ids
    done = client.get(DISPUTES, headers=admin.headers, params={"status": "resolved", "limit": 100}).json()
    assert done["items"][0]["id"] == did_a  # most recent decision first
    assert client.get(f"{DISPUTES}/999999", headers=admin.headers).status_code == 404
