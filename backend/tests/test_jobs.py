"""Quote acceptance (phase 18, task 6.3, UC-13). Exit check: T22 (a stale quote is refused
with the recomputed plan and stays quoted), T23 (parallel acceptances never oversell) and T26
(leg 1 is costed to the workshop pin, leg 2 is the quote line)."""

import math
import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update

from app.core.geo import Pin, haversine_km, to_point
from app.main import app
from app.models import CraftsmanProfile, Job, Listing, Order, OrderItem, Quote, User
from app.services.orders import check_limits
from tests.actors import PIN, make_actor
from tests.helpers import API
from tests.test_orders import NEAR, admin, cheap, code, save_plan, sellers, stock  # noqa: F401 (fixtures)
from tests.test_requests import REQUESTS, craftsmen, quote, send, set_rows, view  # noqa: F401 (fixtures)

QUOTES = f"{API}/quotes"
JOBS = f"{API}/jobs"
WORKSHOP = {"lat": 30.2025, "lng": 71.5249}  # about 5 km north of PIN, where the sellers are


def accept(client, actor, quote_id, **body):
    return client.post(f"{QUOTES}/{quote_id}/accept", headers=actor.headers, json=body or None)


def line(listing, units=1, source="marketplace", **over):
    return {"description": listing["title"], "source": source, "listing_id": listing["id"], "quantity": units,
            "amount": units * listing["price"], **over}


def quoted(client, craftsman, rid, *materials, **over) -> dict:
    r = quote(client, craftsman, rid, materials=list(materials), **over)
    assert r.status_code == 201, r.text
    return next(i for i in r.json()["invitations"])["quote"]


def mixed_request(client, customer, invite, **over) -> int:
    r = send(client, customer, invite, material_mode="mixed", **over)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def template_request(client, customer, invite, plan) -> int:
    r = client.post(REQUESTS, headers=customer.headers, json={
        "request_type": "template", "plan_id": plan["id"], "craftsman_ids": [c.craftsman_id for c in invite],
        "material_mode": "craftsman_sources", "delivery_location": NEAR})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def draft_quote(client, craftsman, rid, **over) -> dict:
    d = client.get(f"{REQUESTS}/{rid}/quote-draft", headers=craftsman.headers).json()
    body = {"labour_fee": 3000, "materials": d["materials"], "extras": d["extras"], "timeline_days": 4, **over}
    r = client.post(f"{REQUESTS}/{rid}/quotes", headers=craftsman.headers, json=body)
    assert r.status_code == 201, r.text
    return next(i for i in r.json()["invitations"])["quote"]


def phone(db, user_id) -> str | None:
    return db.get(User, user_id).phone


# ---------- the happy path ----------

def test_accept_creates_the_job_and_linked_orders_to_the_workshop(client, db, admin, sellers, craftsmen,  # noqa: F811
                                                                   loaded_templates):
    listing = cheap(client, db, sellers(), admin, quantity=2)
    customer = make_actor(client, db, "buyer")
    plan = save_plan(client, customer)
    a, b = craftsmen(2)
    rid = template_request(client, customer, [a, b], plan)
    q = draft_quote(client, a, rid)
    assert [ln["listing_id"] for ln in q["lines"] if ln["material_source"] == "marketplace"] == [listing["id"]]
    other = quoted(client, b, rid, {"description": "My own ply", "source": "craftsman", "amount": 900})

    r = accept(client, customer, q["id"])
    assert r.status_code == 200, r.text
    job, req = r.json()["job"], r.json()["request"]
    assert (job["status"], job["agreed_total"], job["my_role"]) == ("materials_pending", q["total"], "customer")
    assert [h["to_status"] for h in job["history"]] == ["accepted", "materials_pending"]
    assert job["plan"]["destination"] == {"kind": "craftsman_workshop", "pin": PIN, "craftsman_id": a.craftsman_id,
                                          "craftsman_name": job["plan"]["destination"]["craftsman_name"]}
    assert job["plan_id"] != plan["id"]  # a new plan run, recomputed at the workshop (C14)
    mine = client.get(f"{API}/plans", headers=customer.headers).json()["items"]  # My Projects: no workshop copy
    assert [p["id"] for p in mine] == [plan["id"]]
    assert mine[0]["request"] == {"id": rid, "status": req["status"], "job_id": job["id"]}
    assert job["customer"]["phone"] == phone(db, customer.user_id)  # phones from acceptance (C40)
    assert job["craftsman"]["phone"] == phone(db, a.user_id) and job["craftsman"]["location"] == PIN

    [o] = job["orders"]
    assert (o["status"], o["job_id"], o["buyer_id"], o["payer_id"]) == ("placed", job["id"], customer.user_id,
                                                                         a.user_id)  # craftsman pays (C33)
    assert o["ship_to_location"] == PIN and "Workshop of" in o["ship_to_address"]
    assert [(i["listing_id"], i["quantity"]) for i in o["items"]] == [(listing["id"], 1)]
    assert stock(db, Listing, listing["id"]) == (1, "active")  # reserved at acceptance (C11)

    assert req["status"] == "accepted" and req["job_id"] == job["id"] and "on the job" in req["contact_note"]
    by_craftsman = {i["craftsman"]["id"]: i for i in req["invitations"]}
    assert by_craftsman[a.craftsman_id]["status"] == "accepted"
    assert by_craftsman[a.craftsman_id]["quote"]["status"] == "accepted"
    assert by_craftsman[b.craftsman_id]["status"] == "closed"  # the other quotes close
    db.expire_all()
    assert db.get(Quote, other["id"]).status == "closed"
    assert all(i["actions"] == [] for i in req["invitations"]) and req["actions"] == []

    # Both sides read the job; the craftsman reads the linked order as the workshop.
    seen = client.get(f"{JOBS}/{job['id']}", headers=a.headers).json()
    assert seen["my_role"] == "craftsman" and seen["customer"]["phone"] == phone(db, customer.user_id)
    r = client.get(f"{API}/orders/{o['id']}", headers=a.headers)
    assert r.status_code == 200 and r.json()["my_role"] == "workshop" and r.json()["actions"] == []
    assert code(client.get(f"{JOBS}/{job['id']}", headers=b.headers)) == "NOT_A_PARTY"
    assert code(client.get(f"{API}/orders/{o['id']}", headers=b.headers)) == "NOT_A_PARTY"
    mine = client.get(JOBS, headers=a.headers, params={"role": "crafting"}).json()
    assert [j["id"] for j in mine["items"]] == [job["id"]]
    assert client.get(JOBS, headers=customer.headers).json()["total"] == 1

    # Linked orders do not count toward the customer's order limits (C36, T28).
    check_limits(db, customer.user_id, 3, [listing["id"]], [])


def test_payer_follows_the_material_source(client, db, admin, sellers, craftsmen):  # noqa: F811
    seller = sellers()
    ply = cheap(client, db, seller, admin, title="Ply for payer test", price=600, quantity=3)
    board = cheap(client, db, seller, admin, title="Board for payer test", price=250, quantity=2)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    rid = mixed_request(client, customer, [c])
    q = quoted(client, c, rid, line(ply, 2), line(board, 1, source="customer"))
    assert q["material_estimate"] == 1200 + 150  # the customer-paid board is not in the total

    job = accept(client, customer, q["id"]).json()["job"]
    payers = {o["payer_id"]: [(i["listing_id"], i["quantity"]) for i in o["items"]] for o in job["orders"]}
    assert payers == {c.user_id: [(ply["id"], 2)], customer.user_id: [(board["id"], 1)]}  # one order per payer
    assert {o["buyer_id"] for o in job["orders"]} == {customer.user_id}
    assert stock(db, Listing, ply["id"]) == (1, "active") and stock(db, Listing, board["id"]) == (1, "active")


def test_no_linked_orders_means_in_progress(client, db, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    rid = mixed_request(client, customer, [c])
    q = quoted(client, c, rid, {"description": "My stock", "source": "craftsman", "amount": 800},
               {"description": "Your old teak", "source": "customer", "amount": 0})
    job = accept(client, customer, q["id"]).json()["job"]
    assert job["status"] == "in_progress" and job["orders"] == [] and job["plan"] is None
    assert [h["to_status"] for h in job["history"]] == ["accepted", "in_progress"]


# ---------- T22: stale quote ----------

def test_t22_price_change_refuses_with_the_recomputed_plan(client, db, admin, sellers, craftsmen,  # noqa: F811
                                                           loaded_templates):
    listing = cheap(client, db, sellers(), admin, quantity=2)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    rid = template_request(client, customer, [c], save_plan(client, customer))
    q = draft_quote(client, c, rid)
    set_rows(db, Listing, [listing["id"]], price=5)  # the seller changed the price after the quote

    r = accept(client, customer, q["id"])
    assert r.status_code == 409 and code(r) == "STALE_PLAN", r.text
    d = r.json()["error"]["details"]
    assert d["changes"] == [{"listing_id": listing["id"], "quoted": {"units": 1, "unit_price": 1},
                             "reason": "price_changed", "unit_price": 5}]
    assert d["plan"]["destination"]["kind"] == "craftsman_workshop"  # recomputed at the workshop
    assert d["plan"]["sources"][0]["unit_price"] == 5

    seen = view(client, customer, rid)  # nothing was written: the quote stays quoted
    assert seen["status"] == "open" and seen["invitations"][0]["status"] == "quoted"
    assert seen["invitations"][0]["quote"]["status"] == "active" and seen["job_id"] is None
    assert stock(db, Listing, listing["id"]) == (2, "active")
    assert db.scalar(select(func.count()).select_from(Job).where(Job.request_id == rid)) == 0

    q2 = draft_quote(client, c, rid)  # a new version at the new price can be accepted
    assert q2["version"] == 2
    assert accept(client, customer, q["id"]).status_code == 409  # the old version is superseded
    r = accept(client, customer, q2["id"])
    assert r.status_code == 200, r.text
    assert r.json()["job"]["orders"][0]["items_total"] == 5


def test_t22_stock_gone_or_short_is_stale(client, db, admin, sellers, craftsmen):  # noqa: F811
    seller = sellers()
    ply = cheap(client, db, seller, admin, title="Short ply", price=300, quantity=3)
    board = cheap(client, db, seller, admin, title="Gone board", price=200, quantity=1)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    rid = mixed_request(client, customer, [c])
    q = quoted(client, c, rid, line(ply, 3), line(board))
    set_rows(db, Listing, [ply["id"]], quantity=2)
    set_rows(db, Listing, [board["id"]], status="archived")

    r = accept(client, customer, q["id"])
    assert r.status_code == 409 and code(r) == "STALE_PLAN"
    reasons = {ch["listing_id"]: ch["reason"] for ch in r.json()["error"]["details"]["changes"]}
    assert reasons == {ply["id"]: "not_enough_stock", board["id"]: "unavailable"}
    assert r.json()["error"]["details"]["plan"] is None  # a custom request has no plan
    assert stock(db, Listing, ply["id"]) == (2, "active")


# ---------- T23: parallel acceptances ----------

def _race(calls: list[tuple[dict, int]]) -> list:
    barrier = threading.Barrier(len(calls))
    results: list = [None] * len(calls)

    def run(i, headers, quote_id):
        c = TestClient(app)
        barrier.wait()
        results[i] = c.post(f"{QUOTES}/{quote_id}/accept", headers=headers)

    threads = [threading.Thread(target=run, args=(i, h, q)) for i, (h, q) in enumerate(calls)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


@pytest.mark.parametrize("round_", range(3))
def test_t23_ten_parallel_acceptances_never_oversell(client, db, admin, sellers, craftsmen, round_):  # noqa: F811
    listing = cheap(client, db, sellers(), admin, title=f"Last sheets {round_}", price=400, quantity=3)
    [c] = craftsmen()
    customers = [make_actor(client, db, "buyer") for _ in range(10)]
    quotes = [quoted(client, c, mixed_request(client, cu, [c]), line(listing)) for cu in customers]

    results = _race([(cu.headers, q["id"]) for cu, q in zip(customers, quotes, strict=True)])
    assert sorted(r.status_code for r in results) == [200] * 3 + [409] * 7, [r.text for r in results]
    assert {code(r) for r in results if r.status_code == 409} == {"STALE_PLAN"}
    assert stock(db, Listing, listing["id"]) == (0, "sold_out")
    sold = db.scalar(select(func.sum(OrderItem.quantity)).where(OrderItem.listing_id == listing["id"]))
    assert sold == 3
    db.expire_all()
    assert sorted(db.get(Quote, q["id"]).status for q in quotes) == ["accepted"] * 3 + ["active"] * 7


# ---------- T26: two-leg delivery ----------

def test_t26_leg1_uses_the_workshop_pin_and_leg2_is_the_quote_line(client, db, admin, sellers,  # noqa: F811
                                                                   craftsmen):  # noqa: F811
    seller = sellers(delivers=True, base=50, per_km=10, radius=20)
    listing = cheap(client, db, seller, admin, title="Two-leg ply", price=500, quantity=2)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == c.craftsman_id)
               .values(location=to_point(Pin(**WORKSHOP))))
    db.commit()
    rid = mixed_request(client, customer, [c], delivery_location=NEAR)
    q = quoted(client, c, rid, line(listing), leg2_method="craftsman_delivery", delivery_fee=400)

    job = accept(client, customer, q["id"], delivery_method="seller_delivery").json()["job"]
    [o] = job["orders"]
    km = haversine_km(Pin(**PIN), Pin(**WORKSHOP))  # seller pin to workshop pin, not to the customer
    assert o["ship_to_location"] == WORKSHOP and o["delivery_method"] == "seller_delivery"
    assert o["distance_km"] == pytest.approx(round(km, 2))
    assert o["delivery_fee"] == 50 + math.floor(10 * km + 0.5) and o["total"] == 500 + o["delivery_fee"]
    assert (job["leg2_method"], job["delivery_fee"]) == ("craftsman_delivery", 400)  # leg 2 from the quote
    assert job["agreed_total"] == q["labour_fee"] + 500 + 150 + 400


def test_leg1_method_per_seller(client, db, admin, sellers, craftsmen):  # noqa: F811
    near_seller, far_seller = sellers(), sellers(delivers=False)
    a = cheap(client, db, near_seller, admin, title="Delivered ply", price=100, quantity=1)
    b = cheap(client, db, far_seller, admin, title="Collected ply", price=100, quantity=1)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    q = quoted(client, c, mixed_request(client, customer, [c]), line(a), line(b))
    r = accept(client, customer, q["id"], delivery_method="seller_delivery")
    assert r.status_code == 422 and code(r) == "DELIVERY_NOT_AVAILABLE"  # nothing was reserved
    assert stock(db, Listing, a["id"]) == (1, "active")
    r = accept(client, customer, q["id"], delivery_method="seller_delivery",
               delivery_by_seller={str(far_seller.seller_id): "pickup"})
    assert r.status_code == 200, r.text
    methods = {o["provider"]["id"]: o["delivery_method"] for o in r.json()["job"]["orders"]}
    assert methods == {near_seller.seller_id: "seller_delivery", far_seller.seller_id: "pickup"}


# ---------- who can accept, and when ----------

def test_who_can_accept_and_when(client, db, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    a, b = craftsmen(2)
    rid = mixed_request(client, customer, [a, b])
    qa = quoted(client, a, rid)
    qb = quoted(client, b, rid)
    assert code(accept(client, make_actor(client, db, "buyer"), qa["id"])) == "NOT_OWNER"
    assert code(accept(client, a, qa["id"])) == "NOT_OWNER"
    assert code(accept(client, make_actor(client, db, "admin"), qa["id"])) == "ADMIN_NOT_ALLOWED"
    assert code(accept(client, customer, 999999)) == "NOT_FOUND"

    set_rows(db, CraftsmanProfile, [a.craftsman_id], status="suspended")
    r = accept(client, customer, qa["id"])
    assert r.status_code == 409 and code(r) == "CRAFTSMAN_UNAVAILABLE"
    set_rows(db, CraftsmanProfile, [a.craftsman_id], status="approved")

    assert accept(client, customer, qa["id"]).status_code == 200
    r = accept(client, customer, qb["id"])  # one job per request
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"
    assert code(quote(client, b, rid)) == "ILLEGAL_TRANSITION"  # closed invitations take no new quotes
    assert code(client.post(f"{REQUESTS}/{rid}/cancel", headers=customer.headers)) == "ILLEGAL_TRANSITION"


def test_t24_expired_quote_is_refused_through_the_api(client, db, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    q = quoted(client, c, mixed_request(client, customer, [c]))
    set_rows(db, Quote, [q["id"]], valid_until=datetime.now(UTC) - timedelta(minutes=1))
    r = accept(client, customer, q["id"])
    assert r.status_code == 409 and code(r) == "QUOTE_EXPIRED"


# ---------- listing lines in the quote (6.2, checked again on accept) ----------

def test_listing_lines_are_whole_units_at_the_listing_price(client, db, admin, sellers, craftsmen):  # noqa: F811
    listing = cheap(client, db, sellers(), admin, title="Priced ply", price=700, quantity=2)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    rid = mixed_request(client, customer, [c])
    r = quote(client, c, rid, materials=[line(listing, amount=900)])
    assert r.status_code == 409 and code(r) == "PRICE_CHANGED"
    assert r.json()["error"]["details"]["expected_amount"] == 700
    assert quote(client, c, rid, materials=[line(listing, 1.5, amount=1050)]).status_code == 422
    r = quote(client, c, rid, materials=[line(listing, 3)])
    assert r.status_code == 409 and code(r) == "ITEM_UNAVAILABLE"
    assert quote(client, c, rid, materials=[line(listing, 2)]).status_code == 201


def test_marketplace_line_on_the_customers_own_listing_is_refused(client, db, admin, craftsmen):  # noqa: F811
    customer = make_actor(client, db, "seller")  # a seller who commissions a job
    listing = cheap(client, db, customer, admin, title="Customer's own ply", price=100)
    [c] = craftsmen()
    rid = mixed_request(client, customer, [c])
    r = quote(client, c, rid, materials=[line(listing)])
    assert r.status_code == 403 and code(r) == "SELF_DEALING"
    r = quote(client, c, rid, materials=[line(listing, source="customer")])
    assert r.status_code == 403 and code(r) == "SELF_DEALING"
    assert quote(client, c, rid, materials=[{"description": "Your own ply", "source": "customer",
                                             "amount": 0}]).status_code == 201
    set_rows(db, Listing, [listing["id"]], status="archived")


def test_linked_orders_are_counted_nowhere_for_the_limit(client, db, admin, sellers, craftsmen):  # noqa: F811
    listing = cheap(client, db, sellers(), admin, title="Limit ply", price=10, quantity=2)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    q = quoted(client, c, mixed_request(client, customer, [c]), line(listing))
    assert accept(client, customer, q["id"]).status_code == 200
    r = client.post(f"{API}/orders", headers=customer.headers, json={"listing_id": listing["id"]})
    assert r.status_code == 201, r.text  # the open linked order on this listing does not block it (C36)
    assert db.scalar(select(func.count()).select_from(Order).where(Order.buyer_id == customer.user_id)) == 2
