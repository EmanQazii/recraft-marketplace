"""Admin transport queue (phase 16, task 5.11, C43). Exit check T32: the admin sets the
platform-arranged fee, the buyer has 12 h to accept, and declining (or not answering)
releases the stock."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.models import AdminLog, Listing, Order, TransportArrangement
from app.services.order_flow import expire_due
from tests.helpers import API
from tests.test_order_flow import act, admin, history, near, placed, sellers, set_order  # noqa: F401 (fixtures)
from tests.test_orders import ORDERS, code, stock

TRANSPORT = f"{API}/admin/transport"
DRIVER = {"transporter_name": "  Akram   Loader ", "transporter_phone": "0300-1234567"}


def put(client, admin_, oid, **body):  # noqa: F811
    return client.put(f"{TRANSPORT}/{oid}", headers=admin_.headers, json=body)


def transport_status(db, oid) -> str:
    db.expire_all()
    return db.scalar(select(TransportArrangement.status).where(TransportArrangement.order_id == oid))


def arranged_order(client, admin_, placed_, fee=650):  # noqa: F811
    """Placed, fee set and accepted, transport booked."""
    seller, buyer, listing, o = placed_(method="platform_arranged")
    assert put(client, admin_, o["id"], final_fee=fee).status_code == 200
    assert act(client, buyer, o["id"], "accept-fee").json()["status"] == "confirmed"
    r = put(client, admin_, o["id"], status="arranged", **DRIVER)
    assert r.status_code == 200, r.text
    return seller, buyer, listing, o


# ---------- T32 ----------

def test_t32_admin_sets_the_fee_and_the_buyer_has_12h(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, o = placed(method="platform_arranged")
    view = client.get(f"{ORDERS}/{o['id']}", headers=seller.headers).json()
    assert view["actions"] == ["reject"]  # no confirm until the admin sets the fee
    r = act(client, seller, o["id"], "confirm")
    assert r.status_code == 409 and code(r) == "TRANSPORT_FEE_PENDING"

    r = put(client, admin, o["id"], final_fee=650, note="Loader rickshaw, 2 helpers")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["final_fee"] == 650 and out["delivery_fee"] == 650 and out["order_status"] == "fee_revised"
    order = out["order"]
    assert order["delivery_fee"] == 650 and order["total"] == order["items_total"] + 650
    assert near(order["expires_at"], 12) and order["delivery_status"] == "pending"
    last = order["history"][-1]
    assert last["actor_type"] == "admin" and last["note"] == "Loader rickshaw, 2 helpers"
    buyer_view = client.get(f"{ORDERS}/{o['id']}", headers=buyer.headers).json()
    assert buyer_view["actions"] == ["accept_fee", "decline_fee"] and buyer_view["transport"]["final_fee"] == 650
    log = db.scalars(select(AdminLog).where(AdminLog.action == "transport.update",
                                            AdminLog.entity_id == o["id"])).one()
    assert log.data["final_fee"] == {"old": None, "new": 650, "order_moved": True}

    r = act(client, buyer, o["id"], "accept-fee")
    assert r.json()["status"] == "confirmed" and r.json()["delivery_fee"] == 650 and near(r.json()["expires_at"], 48)
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")


def test_t32_declining_the_admin_fee_releases_the_stock(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, o = placed(method="platform_arranged")
    put(client, admin, o["id"], final_fee=900)
    r = act(client, buyer, o["id"], "decline-fee")
    assert r.json()["status"] == "cancelled" and r.json()["transport"]["status"] == "cancelled"
    assert stock(db, Listing, listing["id"]) == (1, "active")
    assert transport_status(db, o["id"]) == "cancelled"
    assert [h[1:] for h in history(db, o["id"])] == [("placed", "buyer"), ("fee_revised", "admin"),
                                                    ("cancelled", "buyer")]
    r = put(client, admin, o["id"], notes="too late")
    assert r.status_code == 409 and code(r) == "TRANSPORT_NOT_EDITABLE"


def test_t32_no_answer_in_12h_expires_and_releases_the_stock(client, db, admin, placed):  # noqa: F811
    _, buyer, listing, o = placed(method="platform_arranged")
    expires = datetime.fromisoformat(put(client, admin, o["id"], final_fee=900).json()["order"]["expires_at"])
    assert o["id"] not in expire_due(db, now=expires - timedelta(minutes=1))
    assert o["id"] in expire_due(db, now=expires + timedelta(seconds=1))
    assert stock(db, Listing, listing["id"]) == (1, "active")
    assert transport_status(db, o["id"]) == "cancelled"


def test_same_fee_is_recorded_without_asking_the_buyer(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = placed(method="platform_arranged")
    r = put(client, admin, o["id"], final_fee=0)
    assert r.json()["order_status"] == "placed" and r.json()["final_fee"] == 0
    assert client.get(f"{ORDERS}/{o['id']}", headers=seller.headers).json()["actions"] == ["confirm", "reject"]
    assert act(client, seller, o["id"], "confirm").json()["status"] == "confirmed"


# ---------- booking the transport ----------

def test_full_platform_delivery(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, o = placed(method="platform_arranged")
    put(client, admin, o["id"], final_fee=650)
    act(client, buyer, o["id"], "accept-fee")
    r = act(client, seller, o["id"], "out-for-delivery")
    assert r.status_code == 409 and code(r) == "TRANSPORT_NOT_ARRANGED"
    assert "out_for_delivery" not in client.get(f"{ORDERS}/{o['id']}", headers=seller.headers).json()["actions"]

    r = put(client, admin, o["id"], status="arranged")
    assert r.status_code == 422  # name and phone first
    r = put(client, admin, o["id"], status="arranged", **DRIVER)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "arranged" and r.json()["is_arranged"] is True
    assert r.json()["transporter_name"] == "Akram Loader" and r.json()["transporter_phone"] == "03001234567"
    t = client.get(f"{ORDERS}/{o['id']}", headers=buyer.headers).json()["transport"]
    assert t == {"status": "arranged", "final_fee": 650, "transporter_name": "Akram Loader",
                 "transporter_phone": "03001234567"}

    assert act(client, seller, o["id"], "out-for-delivery").json()["status"] == "out_for_delivery"
    r = put(client, admin, o["id"], status="pending")
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"  # already on the road
    assert put(client, admin, o["id"], status="in_transit").json()["status"] == "in_transit"
    out = act(client, seller, o["id"], "complete").json()
    assert out["status"] == "completed" and out["transport"]["status"] == "delivered" and out["is_arranged"]
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")


def test_unbooking_before_dispatch(client, db, admin, placed):  # noqa: F811
    seller, _, _, o = arranged_order(client, admin, placed)
    r = put(client, admin, o["id"], status="pending")
    assert r.json()["status"] == "pending" and r.json()["is_arranged"] is False
    assert code(act(client, seller, o["id"], "out-for-delivery")) == "TRANSPORT_NOT_ARRANGED"


def test_transport_rules(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = placed(method="platform_arranged")
    r = put(client, admin, o["id"], status="arranged", **DRIVER)
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"  # the buyer has not accepted a fee yet
    r = put(client, admin, o["id"], status="delivered")
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"  # pending -> delivered skips steps
    assert put(client, admin, o["id"], status="cancelled").status_code == 422  # follows the order, not set by hand
    assert put(client, admin, o["id"]).status_code == 422  # nothing to change
    assert put(client, admin, o["id"], note="only a note").status_code == 422
    assert put(client, admin, o["id"], transporter_phone="12ab").status_code == 422
    assert put(client, admin, o["id"], final_fee=-5).status_code == 422
    assert put(client, admin, o["id"], final_fee=650).status_code == 200
    r = put(client, admin, o["id"], final_fee=700)
    assert r.status_code == 409 and code(r) == "FEE_NOT_REVISABLE"  # fee_revised: wait for the buyer (O3)
    act(client, buyer, o["id"], "accept-fee")
    r = put(client, admin, o["id"], final_fee=700)
    assert r.status_code == 409 and code(r) == "FEE_NOT_REVISABLE"  # fixed once confirmed
    db.expire_all()
    assert db.get(Order, o["id"]).delivery_fee == 650


def test_only_platform_arranged_orders_are_in_the_queue(client, db, admin, placed):  # noqa: F811
    _, _, _, pickup = placed()
    assert client.get(f"{TRANSPORT}/{pickup['id']}", headers=admin.headers).status_code == 404
    assert put(client, admin, pickup["id"], final_fee=100).status_code == 404
    assert client.get(f"{TRANSPORT}/999999", headers=admin.headers).status_code == 404


def test_overdue_order_expires_before_the_admin_prices_it(client, db, admin, placed):  # noqa: F811
    _, _, listing, o = placed(method="platform_arranged")
    set_order(db, o["id"], expires_at=datetime.now(UTC) - timedelta(minutes=1))
    r = put(client, admin, o["id"], final_fee=650)
    assert r.status_code == 409 and code(r) == "ORDER_EXPIRED"
    assert stock(db, Listing, listing["id"]) == (1, "active") and transport_status(db, o["id"]) == "cancelled"


def test_disputed_order_freezes_its_transport(client, db, admin, placed):  # noqa: F811
    seller, buyer, _, o = arranged_order(client, admin, placed)
    act(client, seller, o["id"], "out-for-delivery")
    assert client.post(f"{ORDERS}/{o['id']}/dispute", headers=buyer.headers,
                       json={"reason": "Driver asked for more cash"}).status_code == 200
    r = put(client, admin, o["id"], status="in_transit")
    assert r.status_code == 409 and code(r) == "TRANSPORT_NOT_EDITABLE"


def test_queue_shows_what_the_admin_needs(client, db, admin, placed):  # noqa: F811
    _, buyer, listing, first = placed(method="platform_arranged")
    _, _, _, second = placed(method="platform_arranged")
    page = client.get(TRANSPORT, headers=admin.headers, params={"limit": 100}).json()
    ids = [t["order_id"] for t in page["items"]]
    assert ids.index(first["id"]) < ids.index(second["id"])  # oldest first
    row = next(t for t in page["items"] if t["order_id"] == first["id"])
    assert row["status"] == "pending" and row["order_status"] == "placed" and row["is_arranged"] is False
    assert row["pickup_location"] and row["dropoff_location"] and row["distance_km"] > 0
    assert row["weight_kg"] > 0 and row["transport_class"] == "loader_rickshaw"
    assert row["suggested_fee"] == first["suggested_fee"] and row["final_fee"] is None
    assert row["buyer"]["phone"] and row["provider"]["phone"]  # the admin calls both
    detail = client.get(f"{TRANSPORT}/{first['id']}", headers=admin.headers).json()
    assert detail["estimate_now"]["fee"] == first["suggested_fee"]
    assert detail["estimate_now"]["breakdown"]["base_fee"] == 400 and detail["order"]["my_role"] == "admin"

    act(client, buyer, first["id"], "cancel")
    open_ids = [t["order_id"] for t in client.get(TRANSPORT, headers=admin.headers,
                                                  params={"limit": 100}).json()["items"]]
    assert first["id"] not in open_ids and second["id"] in open_ids
    closed = client.get(TRANSPORT, headers=admin.headers, params={"status": ["cancelled"], "limit": 100}).json()
    assert first["id"] in [t["order_id"] for t in closed["items"]]
