"""Order placement (phase 14, tasks 5.2 and 5.8, UC-09). Exit check: T12 (two buyers, last
piece, exactly one succeeds), T13 (stale plan gives 409 with the recomputed plan) and T16
(a 4th open order is refused); the concurrency tests pass repeatedly.

The listings here cost Rs 1, so the plan engine always picks them, and they are archived
after each test so no other test sees them.
"""

import math
import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update

from app.core.geo import Pin, haversine_km
from app.main import app
from app.models import (
    Listing,
    Order,
    OrderItem,
    OrderStatusHistory,
    Product,
    SellerProfile,
    TransportArrangement,
)
from tests.actors import PIN, make_actor, skill_category
from tests.helpers import API
from tests.listing_helpers import active_listing

ORDERS = f"{API}/orders"
NEAR = {"lat": 30.1665, "lng": 71.5249}  # about 1 km north of PIN
SHELF = {"template_slug": "wall-shelf", "params": {"W": 800, "D": 200}}


def code(r) -> str:
    return r.json()["error"]["code"]


@pytest.fixture
def admin(client, db):
    return make_actor(client, db, "admin")


@pytest.fixture
def sellers(client, db):
    """Makes approved sellers on demand; archives their listings afterwards."""
    made = []

    def make(delivers=True, base=50, per_km=10, radius=20):
        s = make_actor(client, db, "seller")
        db.execute(update(SellerProfile).where(SellerProfile.id == s.seller_id).values(
            offers_delivery=delivers, delivery_base_fee=base, delivery_fee_per_km=per_km,
            delivery_radius_km=radius))
        db.commit()
        made.append(s.seller_id)
        return s

    yield make
    db.execute(update(Listing).where(Listing.seller_id.in_(made)).values(status="archived"))
    db.commit()


def cheap(client, db, seller, admin, **over) -> dict:
    """A Rs 1 grade A plywood sheet big enough for the whole wall shelf."""
    body = dict(title="Cheap test ply", length=1220, width=610, thickness=18, grade="A", price=1, quantity=1,
                delivery_available=True)
    body.update(over)
    return active_listing(client, seller.headers, admin.headers, db, **body)


def save_plan(client, buyer, **over) -> dict:
    r = client.post(f"{API}/plans", headers=buyer.headers, json={**SHELF, "destination": NEAR, **over})
    assert r.status_code == 201, r.text
    return r.json()


def order(client, buyer, **body):
    return client.post(ORDERS, headers=buyer.headers, json=body)


def stock(db, model, item_id) -> tuple[int, str]:
    db.expire_all()
    row = db.get(model, item_id)
    return row.quantity, row.status


def order_count(db, buyer) -> int:
    return db.scalar(select(func.count()).select_from(Order).where(Order.buyer_id == buyer.user_id))


# ---------- placement from a plan ----------

def test_place_from_plan_reserves_stock_and_snapshots(client, db, admin, sellers, loaded_templates):
    seller = sellers()
    listing = cheap(client, db, seller, admin)
    buyer = make_actor(client, db, "buyer")
    plan = save_plan(client, buyer)
    assert [s["listing_id"] for s in plan["plan"]["sources"]] == [listing["id"]]

    r = order(client, buyer, plan_id=plan["id"], delivery_method="seller_delivery", buyer_note="Gate 2")
    assert r.status_code == 201, r.text
    placed = r.json()
    assert placed["plan_id"] == plan["id"] and len(placed["orders"]) == 1
    o = placed["orders"][0]
    km = haversine_km(Pin(**PIN), Pin(**NEAR))
    fee = 50 + math.floor(10 * km + 0.5)
    assert o["status"] == "placed" and o["delivery_status"] == "pending" and o["order_type"] == "material"
    assert o["provider"] == {"kind": "seller", "id": seller.seller_id, "name": "Leftover Ply Co", "city": "Multan"}
    assert o["buyer_id"] == o["payer_id"] == buyer.user_id and o["my_role"] == "buyer"
    assert o["delivery_fee"] == o["suggested_fee"] == fee and o["total"] == 1 + fee == placed["total"]
    assert o["ship_to_location"] == NEAR and abs(o["distance_km"] - km) < 0.01 and o["buyer_note"] == "Gate 2"
    assert o["weight_kg"] > 0
    assert [(i["listing_id"], i["quantity"], i["unit_price"], i["thickness_mm"], i["grade"]) for i in o["items"]] == [
        (listing["id"], 1, 1, 18, "A")]
    assert [(h["from_status"], h["to_status"], h["actor_type"]) for h in o["history"]] == [(None, "placed", "buyer")]
    expires = datetime.fromisoformat(o["expires_at"])
    assert abs(expires - (datetime.now(UTC) + timedelta(hours=24))) < timedelta(minutes=1)
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")  # reserved at placement

    # phones stay hidden until confirmation (D4)
    assert o["contact"]["phone"] is None and o["contact"]["phone_visible"] is False
    mine = client.get(ORDERS, headers=seller.headers, params={"role": "selling"}).json()
    assert [x["id"] for x in mine["items"]] == [o["id"]] and mine["items"][0]["my_role"] == "provider"
    assert mine["items"][0]["contact"]["phone"] is None
    db.execute(update(Order).where(Order.id == o["id"]).values(status="confirmed", confirmed_at=datetime.now(UTC)))
    db.commit()
    seen = client.get(f"{ORDERS}/{o['id']}", headers=buyer.headers).json()
    assert seen["contact"]["phone_visible"] is True and seen["contact"]["phone"]
    assert client.get(f"{ORDERS}/{o['id']}", headers=seller.headers).json()["contact"]["phone"]

    stranger = make_actor(client, db, "buyer")
    r = client.get(f"{ORDERS}/{o['id']}", headers=stranger.headers)
    assert r.status_code == 403 and code(r) == "NOT_A_PARTY"
    assert client.get(f"{ORDERS}/{o['id']}", headers=admin.headers).json()["my_role"] == "admin"
    assert client.get(f"{ORDERS}/999999", headers=buyer.headers).status_code == 404


def test_two_seller_plan_gives_two_orders_in_one_group(client, db, admin, sellers, loaded_templates):
    """O2: one order per seller under one group, each with its own delivery method."""
    a, b = sellers(delivers=False), sellers(delivers=True)
    board = cheap(client, db, a, admin, title="Board strip", length=820, width=210)
    batten = cheap(client, db, b, admin, title="Batten strip", length=780, width=70)
    buyer = make_actor(client, db, "buyer")
    plan = save_plan(client, buyer)
    assert {s["listing_id"] for s in plan["plan"]["sources"]} == {board["id"], batten["id"]}

    r = order(client, buyer, plan_id=plan["id"], delivery_method="pickup",
              delivery_by_seller={str(b.seller_id): "seller_delivery"})
    assert r.status_code == 201, r.text
    orders = r.json()["orders"]
    assert {o["provider"]["id"]: o["delivery_method"] for o in orders} == {
        a.seller_id: "pickup", b.seller_id: "seller_delivery"}
    assert len({o["group_id"] for o in orders}) == 1
    assert next(o for o in orders if o["delivery_method"] == "pickup")["delivery_fee"] == 0


def test_t13_stale_plan_returns_409_with_the_recomputed_plan(client, db, admin, sellers, loaded_templates):
    seller = sellers()
    listing = cheap(client, db, seller, admin, quantity=2)
    buyer = make_actor(client, db, "buyer")
    plan = save_plan(client, buyer)

    body = dict(material_type_id=listing["material_type"]["id"], title="Cheap test ply", length=1220, width=610,
                thickness=18, grade="A", price=2, quantity=2)
    assert client.put(f"{API}/listings/{listing['id']}", headers=seller.headers, json=body).json()["status"] == "active"
    r = order(client, buyer, plan_id=plan["id"])
    assert r.status_code == 409 and code(r) == "STALE_PLAN"
    details = r.json()["error"]["details"]
    assert details["changes"] == [{"listing_id": listing["id"], "before": {"units": 1, "unit_price": 1},
                                   "after": {"units": 1, "unit_price": 2}}]
    assert details["plan"]["sources"][0]["unit_price"] == 2 and details["plan"]["template_slug"] == "wall-shelf"
    assert order_count(db, buyer) == 0 and stock(db, Listing, listing["id"]) == (2, "active")  # nothing reserved

    # stock gone: the plan moves to other listings, still stale
    db.execute(update(Listing).where(Listing.id == listing["id"]).values(status="sold_out", quantity=0))
    db.commit()
    r = order(client, buyer, plan_id=plan["id"])
    assert r.status_code == 409 and code(r) == "STALE_PLAN"
    change = next(c for c in r.json()["error"]["details"]["changes"] if c["listing_id"] == listing["id"])
    assert change["after"] is None

    other = make_actor(client, db, "buyer")
    r = order(client, other, plan_id=plan["id"])  # someone else's plan
    assert r.status_code == 404


# ---------- single listings and products ----------

def test_listing_order_checks(client, db, admin, sellers):
    seller = sellers(delivers=False)
    listing = cheap(client, db, seller, admin, quantity=3, delivery_available=False)
    buyer = make_actor(client, db, "buyer")

    r = order(client, seller, listing_id=listing["id"])
    assert r.status_code == 403 and code(r) == "SELF_DEALING"
    assert order(client, admin, listing_id=listing["id"]).status_code == 403
    r = order(client, buyer, listing_id=listing["id"], quantity=4)
    assert r.status_code == 409 and code(r) == "ITEM_UNAVAILABLE"
    r = order(client, buyer, listing_id=listing["id"], expected_unit_price=5)
    assert r.status_code == 409 and code(r) == "PRICE_CHANGED"
    r = order(client, buyer, listing_id=listing["id"], delivery_method="seller_delivery", ship_to={"location": NEAR})
    assert r.status_code == 422 and code(r) == "DELIVERY_NOT_AVAILABLE"
    r = order(client, buyer, listing_id=listing["id"], delivery_method="platform_arranged")
    assert r.status_code == 422 and code(r) == "LOCATION_REQUIRED"
    assert order_count(db, buyer) == 0 and stock(db, Listing, listing["id"]) == (3, "active")
    assert client.post(ORDERS, headers=buyer.headers, json={"listing_id": 1, "product_id": 1}).status_code == 422

    r = order(client, buyer, listing_id=listing["id"], quantity=2, expected_unit_price=1,
              delivery_method="platform_arranged", ship_to={"location": NEAR, "address": " House 4,  Gulgasht "})
    assert r.status_code == 201, r.text
    o = r.json()["orders"][0]
    # 5.3: the formula's estimate is suggested; the fee stays 0 until the admin sets it (C43).
    # 1220 mm sheets are too long for a motorbike, so the class is the loader rickshaw.
    assert o["delivery_fee"] == 0 and o["is_arranged"] is False and o["transport_class"] == "loader_rickshaw"
    assert o["suggested_fee"] == int((400 + 35 * o["distance_km"]) / 10 + 0.5) * 10  # base + per km, to Rs 10
    assert o["transport"] == {"status": "pending", "final_fee": None, "transporter_name": None,
                              "transporter_phone": None}
    assert o["ship_to_address"] == "House 4, Gulgasht" and o["items"][0]["quantity"] == 2
    photo = o["items"][0]["photo"]  # the listing's cover, so order lists can show it
    assert photo["is_primary"] and photo["thumb_url"] and photo["url"]
    assert db.scalar(select(TransportArrangement.status).where(TransportArrangement.order_id == o["id"])) == "pending"
    assert stock(db, Listing, listing["id"]) == (1, "active")


def test_product_order_has_the_craftsman_as_provider(client, db, admin):
    craftsman = make_actor(client, db, "craftsman")
    r = client.post(f"{API}/products", headers=craftsman.headers, json={
        "category_id": skill_category(db, "shelves"), "title": "Order test shelf", "price": 3000, "quantity": 1,
        "weight_kg": 4})
    pid = r.json()["id"]
    from tests.listing_helpers import image_bytes

    client.post(f"{API}/products/{pid}/images", headers=craftsman.headers,
                files={"file": ("p.jpg", image_bytes((800, 600)), "image/jpeg")})
    client.post(f"{API}/products/{pid}/submit", headers=craftsman.headers)
    client.post(f"{API}/admin/products/{pid}/approve", headers=admin.headers)

    assert code(order(client, craftsman, product_id=pid)) == "SELF_DEALING"
    buyer = make_actor(client, db, "buyer")
    r = order(client, buyer, product_id=pid, expected_unit_price=3000)
    assert r.status_code == 201, r.text
    o = r.json()["orders"][0]
    assert o["order_type"] == "product" and o["provider"]["kind"] == "craftsman"
    assert o["provider"]["id"] == craftsman.craftsman_id and o["weight_kg"] == 4.0 and o["total"] == 3000
    assert o["items"][0]["product_id"] == pid and o["items"][0]["photo"]["width"] == 800
    assert stock(db, Product, pid) == (0, "sold_out")
    crafting = client.get(ORDERS, headers=craftsman.headers, params={"role": "crafting"}).json()
    assert [x["id"] for x in crafting["items"]] == [o["id"]]
    r = order(client, make_actor(client, db, "buyer"), product_id=pid)
    assert r.status_code == 409 and code(r) == "ITEM_UNAVAILABLE"


# ---------- limits (O1) ----------

def test_t16_fourth_open_order_is_refused(client, db, admin, sellers):
    seller = sellers()
    listings = [cheap(client, db, seller, admin, title=f"Limit {i}", quantity=5) for i in range(5)]
    buyer = make_actor(client, db, "buyer")
    ids = [order(client, buyer, listing_id=x["id"]).json()["orders"][0]["id"] for x in listings[:3]]

    r = order(client, buyer, listing_id=listings[3]["id"])
    assert r.status_code == 409 and code(r) == "ORDER_LIMIT_REACHED"
    assert r.json()["error"]["details"] == {"limit": 3, "open": 3, "new": 1}
    assert stock(db, Listing, listings[3]["id"]) == (5, "active")

    # a closed order frees its slot, but a second open order on the same listing is refused
    db.execute(update(Order).where(Order.id == ids[0]).values(status="cancelled"))
    db.commit()
    r = order(client, buyer, listing_id=listings[1]["id"])
    assert r.status_code == 409 and code(r) == "OPEN_ORDER_EXISTS"
    assert r.json()["error"]["details"] == {"listing_id": listings[1]["id"], "order_id": ids[1]}
    assert order(client, buyer, listing_id=listings[0]["id"]).status_code == 201  # its old order is closed
    assert client.get(ORDERS, headers=buyer.headers, params={"open": True}).json()["total"] == 3


def test_noshows_drop_the_limit_to_one(client, db, admin, sellers):
    seller = sellers()
    a, b = (cheap(client, db, seller, admin, title=f"Noshow {i}", quantity=9) for i in range(2))
    buyer = make_actor(client, db, "buyer")
    for _ in range(3):  # three orders that expired after confirmation
        oid = order(client, buyer, listing_id=a["id"]).json()["orders"][0]["id"]
        db.execute(update(Order).where(Order.id == oid).values(status="expired"))
        db.add(OrderStatusHistory(order_id=oid, from_status="confirmed", to_status="expired", actor_type="system"))
        db.commit()
    assert order(client, buyer, listing_id=a["id"]).status_code == 201
    r = order(client, buyer, listing_id=b["id"])
    assert r.status_code == 409 and r.json()["error"]["details"]["limit"] == 1


# ---------- concurrency (T12) ----------

def _race(requests: list[tuple[dict, dict]]) -> list:
    """Sends every request at the same moment, each from its own client and thread."""
    barrier = threading.Barrier(len(requests))
    results: list = [None] * len(requests)

    def run(i, headers, body):
        c = TestClient(app)
        barrier.wait()
        results[i] = c.post(ORDERS, headers=headers, json=body)

    threads = [threading.Thread(target=run, args=(i, h, b)) for i, (h, b) in enumerate(requests)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


@pytest.mark.parametrize("round_", range(5))
def test_t12_two_buyers_last_piece_exactly_one_succeeds(client, db, admin, sellers, round_):
    listing = cheap(client, db, sellers(), admin, title=f"Last piece {round_}")
    buyers = [make_actor(client, db, "buyer") for _ in range(2)]
    results = _race([(b.headers, {"listing_id": listing["id"]}) for b in buyers])
    assert sorted(r.status_code for r in results) == [201, 409], [r.text for r in results]
    assert code(next(r for r in results if r.status_code == 409)) == "ITEM_UNAVAILABLE"
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")
    assert db.scalar(select(func.count()).select_from(OrderItem).where(OrderItem.listing_id == listing["id"])) == 1


@pytest.mark.parametrize("round_", range(3))
def test_t12_two_plans_last_piece_exactly_one_succeeds(client, db, admin, sellers, loaded_templates, round_):
    listing = cheap(client, db, sellers(), admin, title=f"Last plan piece {round_}")
    buyers = [make_actor(client, db, "buyer") for _ in range(2)]
    plans = [save_plan(client, b) for b in buyers]
    assert all(p["plan"]["sources"][0]["listing_id"] == listing["id"] for p in plans)
    results = _race([(b.headers, {"plan_id": p["id"]}) for b, p in zip(buyers, plans, strict=True)])
    assert sorted(r.status_code for r in results) == [201, 409], [r.text for r in results]
    assert code(next(r for r in results if r.status_code == 409)) == "STALE_PLAN"
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")


def test_twenty_buyers_never_oversell(client, db, admin, sellers):
    """20 parallel orders for 5 units: exactly 5 succeed and stock ends at 0, never below."""
    listing = cheap(client, db, sellers(), admin, title="Twenty buyers", quantity=5)
    buyers = [make_actor(client, db, "buyer") for _ in range(20)]
    results = _race([(b.headers, {"listing_id": listing["id"]}) for b in buyers])
    assert sorted(r.status_code for r in results) == [201] * 5 + [409] * 15
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")
    sold = db.scalar(select(func.sum(OrderItem.quantity)).where(OrderItem.listing_id == listing["id"]))
    assert sold == 5
