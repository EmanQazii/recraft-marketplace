"""Requests and quotes (phase 17, tasks 6.1 and 6.2, section 9). Exit check: the request limit
(a 4th open request and a self-request are both rejected) and T24 (an expired quote cannot be
accepted; a new version restarts validity)."""

import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app.core.errors import AppError
from app.main import app
from app.models import CraftsmanProfile, Listing, Quote, RequestInvitation, ServiceRequest
from app.services.requests import check_acceptable
from tests.actors import make_actor
from tests.helpers import API
from tests.listing_helpers import image_bytes
from tests.test_order_flow import near
from tests.test_orders import NEAR, admin, cheap, code, save_plan, sellers  # noqa: F401 (fixtures)

REQUESTS = f"{API}/requests"
CUSTOM = {"request_type": "custom", "title": "Corner shoe rack",
          "description": "Three shelves, open front, fits a 60 cm corner.", "sizes": {"height_mm": 900}}


def quote_body(**over) -> dict:
    body = {"labour_fee": 2500, "timeline_days": 5,
            "materials": [{"description": "18 mm ply from my stock", "source": "craftsman", "amount": 1200}],
            "extras": [{"description": "Screws and glue", "amount": 150}]}
    body.update(over)
    return body


@pytest.fixture
def craftsmen(client, db):
    def make(n=1, **values):
        made = [make_actor(client, db, "craftsman") for _ in range(n)]
        if values:
            db.execute(update(CraftsmanProfile).where(
                CraftsmanProfile.id.in_([c.craftsman_id for c in made])).values(**values))
            db.commit()
        return made
    return make


def send(client, customer, invite, **over):
    body = {**CUSTOM, "craftsman_ids": [c.craftsman_id for c in invite], **over}
    return client.post(REQUESTS, headers=customer.headers, json=body)


def custom_request(client, db, craftsmen, n=1):
    customer = make_actor(client, db, "buyer")
    invited = craftsmen(n)
    r = send(client, customer, invited)
    assert r.status_code == 201, r.text
    return customer, invited, r.json()


def quote(client, craftsman, rid, **over):
    return client.post(f"{REQUESTS}/{rid}/quotes", headers=craftsman.headers, json=quote_body(**over))


def view(client, actor, rid) -> dict:
    r = client.get(f"{REQUESTS}/{rid}", headers=actor.headers)
    assert r.status_code == 200, r.text
    return r.json()


def set_rows(db, model, ids, **values) -> None:
    db.execute(update(model).where(model.id.in_(ids)).values(**values))
    db.commit()


# ---------- 6.1 requests ----------

def test_template_request_invites_up_to_three(client, db, admin, sellers, craftsmen, loaded_templates):  # noqa: F811
    cheap(client, db, sellers(), admin)
    customer = make_actor(client, db, "buyer")
    plan = save_plan(client, customer)
    invited = craftsmen(3)
    r = client.post(REQUESTS, headers=customer.headers, json={
        "request_type": "template", "plan_id": plan["id"], "craftsman_ids": [c.craftsman_id for c in invited],
        "delivery_location": NEAR, "budget": 9000})
    assert r.status_code == 201, r.text
    out = r.json()
    assert out["status"] == "open" and out["my_role"] == "customer" and out["actions"] == ["cancel"]
    assert out["template"]["slug"] == "wall-shelf" and out["title"] == out["template"]["title"]
    assert out["plan_id"] == plan["id"] and out["plan"]["template_slug"] == "wall-shelf"
    assert out["material_mode"] == "craftsman_sources" and out["delivery_location"] == NEAR
    assert [i["status"] for i in out["invitations"]] == ["requested"] * 3
    assert all(near(i["expires_at"], 48) and i["quote"] is None for i in out["invitations"])
    assert "phone" not in r.text and "accepted" in out["contact_note"]

    mine = view(client, invited[1], out["id"])  # a craftsman sees only their own invitation
    assert mine["my_role"] == "craftsman" and len(mine["invitations"]) == 1
    assert mine["invitations"][0]["craftsman"]["id"] == invited[1].craftsman_id
    assert mine["invitations"][0]["actions"] == ["quote", "decline"] and mine["actions"] == []
    outsider = make_actor(client, db, "craftsman")
    assert code(client.get(f"{REQUESTS}/{out['id']}", headers=outsider.headers)) == "NOT_A_PARTY"
    assert view(client, admin, out["id"])["my_role"] == "admin"

    listed = client.get(REQUESTS, headers=invited[0].headers, params={"role": "crafting"}).json()
    assert [x["id"] for x in listed["items"]] == [out["id"]]
    assert client.get(REQUESTS, headers=customer.headers).json()["total"] == 1


def test_request_limit_fourth_open_request_is_refused(client, db, craftsmen):
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    ids = [send(client, customer, [c]).json()["id"] for _ in range(3)]
    r = send(client, customer, [c])
    assert r.status_code == 409 and code(r) == "REQUEST_LIMIT_REACHED"
    assert r.json()["error"]["details"] == {"limit": 3, "open": 3}
    assert client.post(f"{REQUESTS}/{ids[0]}/cancel", headers=customer.headers).json()["status"] == "cancelled"
    assert send(client, customer, [c]).status_code == 201  # a cancelled request frees the slot


def test_self_request_is_refused(client, db, craftsmen):
    both = make_actor(client, db, "seller_craftsman")
    [other] = craftsmen()
    r = client.post(REQUESTS, headers=both.headers,
                    json={**CUSTOM, "craftsman_ids": [other.craftsman_id, both.craftsman_id]})
    assert r.status_code == 403 and code(r) == "SELF_DEALING"
    assert r.json()["error"]["details"]["action"] == "request_service"
    assert db.query(ServiceRequest).filter_by(customer_id=both.user_id).count() == 0


def test_request_input_checks(client, db, admin, craftsmen, loaded_templates):  # noqa: F811
    customer = make_actor(client, db, "buyer")
    four = craftsmen(4)
    one = four[:1]
    assert send(client, customer, four).status_code == 422  # at most 3
    assert send(client, customer, one * 2).status_code == 422  # each once
    assert send(client, customer, []).status_code == 422
    assert send(client, customer, one, description="short").status_code == 422
    assert send(client, customer, one, request_type="template").status_code == 422  # needs plan_id
    assert send(client, customer, one, plan_id=1).status_code == 422  # custom has no plan
    assert code(client.post(REQUESTS, headers=admin.headers, json={**CUSTOM, "craftsman_ids": [1]})) \
        == "ADMIN_NOT_ALLOWED"

    other = make_actor(client, db, "buyer")
    plan = save_plan(client, other)
    r = client.post(REQUESTS, headers=customer.headers, json={
        "request_type": "template", "plan_id": plan["id"], "craftsman_ids": [one[0].craftsman_id]})
    assert r.status_code == 403 and code(r) == "NOT_OWNER"

    pending = make_actor(client, db, "pending_craftsman")
    assert send(client, customer, [pending]).status_code == 404
    [busy] = craftsmen(is_available=False)
    r = send(client, customer, [busy])
    assert r.status_code == 409 and code(r) == "CRAFTSMAN_UNAVAILABLE"
    [no_pin] = craftsmen(location=None)
    mine = save_plan(client, customer)
    r = client.post(REQUESTS, headers=customer.headers, json={
        "request_type": "template", "plan_id": mine["id"], "craftsman_ids": [no_pin.craftsman_id]})
    assert r.status_code == 422 and code(r) == "NO_WORKSHOP_PIN"
    assert send(client, customer, [no_pin]).status_code == 201  # a custom request does not need the pin


def test_custom_request_photos(client, db, craftsmen):
    customer, invited, req = custom_request(client, db, craftsmen)
    url = f"{REQUESTS}/{req['id']}/images"
    r = client.post(url, headers=customer.headers, files={"file": ("a.jpg", image_bytes((800, 600)), "image/jpeg")})
    assert r.status_code == 201, r.text
    [img] = r.json()["images"]
    assert img["is_primary"] and view(client, invited[0], req["id"])["images"][0]["id"] == img["id"]
    other = client.post(url, headers=invited[0].headers,
                        files={"file": ("a.jpg", image_bytes((800, 600)), "image/jpeg")})
    assert code(other) == "NOT_OWNER"
    assert client.delete(f"{url}/{img['id']}", headers=customer.headers).json()["images"] == []
    client.post(f"{REQUESTS}/{req['id']}/cancel", headers=customer.headers)
    r = client.post(url, headers=customer.headers, files={"file": ("a.jpg", image_bytes((800, 600)), "image/jpeg")})
    assert code(r) == "ILLEGAL_TRANSITION"


def test_decline_and_a_request_with_nobody_left_closes(client, db, craftsmen):
    customer, (a, b), req = custom_request(client, db, craftsmen, n=2)
    r = client.post(f"{REQUESTS}/{req['id']}/decline", headers=a.headers, json={"reason": "  Fully   booked "})
    assert r.status_code == 200, r.text
    inv = r.json()["invitations"][0]
    assert inv["status"] == "declined" and inv["decline_reason"] == "Fully booked" and r.json()["status"] == "open"
    assert code(client.post(f"{REQUESTS}/{req['id']}/decline", headers=a.headers)) == "ILLEGAL_TRANSITION"
    assert code(quote(client, a, req["id"])) == "ILLEGAL_TRANSITION"
    assert client.post(f"{REQUESTS}/{req['id']}/decline", headers=b.headers).json()["status"] == "closed"
    assert code(client.post(f"{REQUESTS}/{req['id']}/cancel", headers=customer.headers)) == "ILLEGAL_TRANSITION"


def test_no_answer_in_48h_expires_the_invitation(client, db, craftsmen):
    customer, (a, b), req = custom_request(client, db, craftsmen, n=2)
    assert quote(client, b, req["id"]).status_code == 201
    set_rows(db, RequestInvitation, [i["id"] for i in req["invitations"]],
             expires_at=datetime.now(UTC) - timedelta(minutes=1))
    out = view(client, customer, req["id"])
    by = {i["craftsman"]["id"]: i for i in out["invitations"]}
    assert by[a.craftsman_id]["status"] == "expired" and by[b.craftsman_id]["status"] == "quoted"
    r = quote(client, a, req["id"])
    assert r.status_code == 409 and code(r) == "INVITATION_EXPIRED"
    assert code(client.post(f"{REQUESTS}/{req['id']}/decline", headers=a.headers)) == "INVITATION_EXPIRED"
    assert out["status"] == "open"  # b's quote is still live


def test_expired_requests_stop_counting_toward_the_limit(client, db, craftsmen):
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    ids = [send(client, customer, [c]).json()["id"] for _ in range(3)]
    set_rows(db, RequestInvitation, [i["id"] for rid in ids[:1] for i in view(client, customer, rid)["invitations"]],
             expires_at=datetime.now(UTC) - timedelta(seconds=1))
    assert view(client, customer, ids[0])["status"] == "expired"
    assert send(client, customer, [c]).status_code == 201
    db.expire_all()
    assert db.get(ServiceRequest, ids[0]).status == "expired"  # stored on the next write


def test_parallel_requests_never_pass_the_limit(client, db, craftsmen):
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    for _ in range(2):
        send(client, customer, [c])
    body = {**CUSTOM, "craftsman_ids": [c.craftsman_id]}
    barrier = threading.Barrier(3)
    results: list = [None] * 3

    def run(i):
        tc = TestClient(app)
        barrier.wait()
        results[i] = tc.post(REQUESTS, headers=customer.headers, json=body)

    threads = [threading.Thread(target=run, args=(i,)) for i in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(r.status_code for r in results) == [201, 409, 409]
    assert db.query(ServiceRequest).filter_by(customer_id=customer.user_id, status="open").count() == 3


# ---------- 6.2 quotes ----------

def test_quote_totals_and_lines(client, db, craftsmen):
    customer, (c,), req = custom_request(client, db, craftsmen)
    r = quote(client, c, req["id"], leg2_method="craftsman_delivery", delivery_fee=400, offcut_relist_consent=True,
              notes="Teak finish")
    assert r.status_code == 201, r.text
    q = r.json()["invitations"][0]["quote"]
    assert (q["version"], q["status"], q["labour_fee"], q["material_estimate"], q["delivery_fee"], q["total"]) == \
        (1, "active", 2500, 1350, 400, 4250)
    assert near(q["valid_until"], 72) and q["offcut_relist_consent"] and q["leg2_method"] == "craftsman_delivery"
    assert [ln["line_type"] for ln in q["lines"]] == ["labour", "material", "extra", "delivery"]
    assert r.json()["invitations"][0]["status"] == "quoted" and r.json()["invitations"][0]["actions"] == ["quote"]
    seen = view(client, customer, req["id"])["invitations"][0]
    assert seen["actions"] == ["accept"] and seen["quote"]["total"] == 4250
    assert quote(client, c, req["id"], delivery_fee=100).status_code == 422  # collect means no delivery fee


def test_material_source_follows_the_material_mode(client, db, admin, sellers, craftsmen):  # noqa: F811
    seller = sellers()
    listing = cheap(client, db, seller, admin, price=700, quantity=3)
    customer = make_actor(client, db, "buyer")
    [c] = craftsmen()
    rid = send(client, customer, [c], material_mode="buyer_supplies").json()["id"]
    r = quote(client, c, rid)  # craftsman's own stock in a buyer-supplies request
    assert r.status_code == 422 and code(r) == "MATERIAL_SOURCE_NOT_ALLOWED"
    r = quote(client, c, rid, materials=[{"description": "Ply you buy", "source": "customer",
                                          "listing_id": listing["id"], "amount": 700}])
    q = r.json()["invitations"][0]["quote"]
    assert q["material_estimate"] == 150 and q["total"] == 2650  # the customer pays the seller directly
    assert [ln["in_total"] for ln in q["lines"]] == [True, False, True]

    rid = send(client, customer, [c], material_mode="mixed").json()["id"]
    r = quote(client, c, rid, materials=[{"description": "Ply bought for you", "source": "marketplace",
                                          "listing_id": listing["id"], "quantity": 2, "amount": 1400}])
    assert r.json()["invitations"][0]["quote"]["material_estimate"] == 1550
    assert quote(client, c, rid, materials=[{"description": "No listing", "source": "marketplace",
                                             "amount": 1}]).status_code == 422
    r = quote(client, c, rid, materials=[{"description": "Gone", "source": "marketplace", "listing_id": 999999,
                                          "amount": 1}])
    assert r.status_code == 409 and code(r) == "ITEM_UNAVAILABLE"


def test_nobody_quotes_their_own_listing(client, db, admin, craftsmen):  # noqa: F811
    both = make_actor(client, db, "seller_craftsman")
    listing = cheap(client, db, both, admin)
    customer = make_actor(client, db, "buyer")
    rid = send(client, customer, [both], material_mode="mixed").json()["id"]
    r = quote(client, both, rid, materials=[{"description": "My own sheet", "source": "marketplace",
                                             "listing_id": listing["id"], "amount": 1}])
    assert r.status_code == 403 and code(r) == "SELF_DEALING"
    assert quote(client, both, rid, materials=[{"description": "My own sheet", "source": "craftsman",
                                                "amount": 1}]).status_code == 201
    set_rows(db, Listing, [listing["id"]], status="archived")  # keep it out of later plans


def test_who_can_quote(client, db, craftsmen):
    customer, (c,), req = custom_request(client, db, craftsmen)
    stranger = make_actor(client, db, "craftsman")
    assert code(quote(client, stranger, req["id"])) == "NOT_A_PARTY"
    assert code(quote(client, customer, req["id"])) == "CAPABILITY_REQUIRED"
    set_rows(db, CraftsmanProfile, [c.craftsman_id], status="suspended")
    assert code(quote(client, c, req["id"])) == "PROFILE_SUSPENDED"  # no new quotes (C24)
    assert view(client, c, req["id"])["invitations"][0]["actions"] == ["decline"]
    assert client.post(f"{REQUESTS}/{req['id']}/decline", headers=c.headers).status_code == 200  # can still say no
    set_rows(db, CraftsmanProfile, [c.craftsman_id], status="approved")


def test_cancel_closes_the_quotes(client, db, craftsmen):
    customer, (a, b), req = custom_request(client, db, craftsmen, n=2)
    quote(client, a, req["id"])
    out = client.post(f"{REQUESTS}/{req['id']}/cancel", headers=customer.headers).json()
    assert out["status"] == "cancelled" and out["actions"] == []
    assert {i["status"] for i in out["invitations"]} == {"closed"}
    assert out["invitations"][0]["quote"]["status"] == "closed" and out["invitations"][0]["actions"] == []
    assert code(quote(client, b, req["id"])) == "ILLEGAL_TRANSITION"
    assert code(client.post(f"{REQUESTS}/{req['id']}/cancel", headers=a.headers)) == "NOT_OWNER"


# ---------- T24 ----------

def test_t24_requote_supersedes_and_restarts_validity(client, db, craftsmen):
    customer, (c,), req = custom_request(client, db, craftsmen)
    v1 = quote(client, c, req["id"]).json()["invitations"][0]["quote"]
    set_rows(db, Quote, [v1["id"]], valid_until=datetime.now(UTC) + timedelta(hours=1))  # nearly expired
    r = quote(client, c, req["id"], labour_fee=2200)
    inv = r.json()["invitations"][0]
    v2 = inv["quote"]
    assert v2["version"] == 2 and v2["status"] == "active" and v2["labour_fee"] == 2200
    assert near(v2["valid_until"], 72)  # validity restarts
    assert [(v["version"], v["status"]) for v in inv["versions"]] == [(2, "active"), (1, "superseded")]

    db.expire_all()
    request, invitation = db.get(ServiceRequest, req["id"]), db.get(RequestInvitation, inv["id"])
    now = datetime.now(UTC)
    check_acceptable(request, invitation, db.get(Quote, v2["id"]), now)  # the current version can be accepted
    with pytest.raises(AppError) as exc:
        check_acceptable(request, invitation, db.get(Quote, v1["id"]), now)
    assert exc.value.code.code == "ILLEGAL_TRANSITION"  # an old version cannot


def test_t24_an_expired_quote_cannot_be_accepted(client, db, craftsmen):
    customer, (c,), req = custom_request(client, db, craftsmen)
    v1 = quote(client, c, req["id"]).json()["invitations"][0]["quote"]
    past = datetime.now(UTC) - timedelta(minutes=1)
    set_rows(db, Quote, [v1["id"]], valid_until=past)

    seen = view(client, customer, req["id"])
    inv = seen["invitations"][0]
    assert inv["quote"]["status"] == "expired" and inv["status"] == "expired" and inv["actions"] == []
    assert seen["status"] == "expired"  # nobody live is left
    db.expire_all()
    with pytest.raises(AppError) as exc:
        check_acceptable(db.get(ServiceRequest, req["id"]), db.get(RequestInvitation, inv["id"]),
                         db.get(Quote, v1["id"]), datetime.now(UTC))
    assert exc.value.code.code == "QUOTE_EXPIRED"

    r = quote(client, c, req["id"])  # past validity the invitation has expired (section 9)
    assert r.status_code == 409 and code(r) == "INVITATION_EXPIRED"
    db.expire_all()
    assert db.get(Quote, v1["id"]).status == "active"  # the refused write stored nothing


# ---------- the quote draft (C14, C15, C28) ----------

def test_quote_draft_prefills_from_rate_plan_and_delivery(client, db, admin, sellers, craftsmen,  # noqa: F811
                                                          loaded_templates):
    listing = cheap(client, db, sellers(), admin)
    customer = make_actor(client, db, "buyer")
    plan = save_plan(client, customer, quantity=2)
    [c] = craftsmen(offers_delivery=True, delivery_base_fee=200, delivery_fee_per_km=30, delivery_radius_km=10)
    assert client.put(f"{API}/craftsmen/me/rates", headers=c.headers, json={
        "rates": [{"template_slug": "wall-shelf", "labour_fee": 1500}]}).status_code == 200
    rid = client.post(REQUESTS, headers=customer.headers, json={
        "request_type": "template", "plan_id": plan["id"], "craftsman_ids": [c.craftsman_id],
        "delivery_location": NEAR}).json()["id"]

    r = client.get(f"{REQUESTS}/{rid}/quote-draft", headers=c.headers)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["labour_fee"] == 3000 and "x 2" in d["labour_note"]  # rate x quantity
    assert d["plan"]["destination"]["kind"] == "craftsman_workshop"
    assert d["plan"]["destination"]["craftsman_id"] == c.craftsman_id
    market = [m["listing_id"] for m in d["materials"] if m["source"] == "marketplace"]
    assert market == [s["listing_id"] for s in d["plan"]["sources"]] and listing["id"] in market
    assert d["leg2_method"] == "craftsman_delivery" and d["delivery_fee"] > 200 and d["valid_hours"] == 72

    body = {k: d[k] for k in ("labour_fee", "materials", "extras", "leg2_method", "delivery_fee")}
    r = client.post(f"{REQUESTS}/{rid}/quotes", headers=c.headers, json={**body, "timeline_days": 4})
    assert r.status_code == 201, r.text  # the draft is a valid quote as it stands
    assert code(client.get(f"{REQUESTS}/{rid}/quote-draft", headers=make_actor(client, db, "craftsman").headers)) \
        == "NOT_A_PARTY"


def test_quote_draft_without_a_rate_or_pin(client, db, craftsmen):
    customer, (c,), req = custom_request(client, db, craftsmen)
    d = client.get(f"{REQUESTS}/{req['id']}/quote-draft", headers=c.headers).json()
    assert d["labour_fee"] is None and d["plan"] is None and d["materials"] == []
    assert d["leg2_method"] == "collect" and d["delivery_fee"] == 0


# ---------- my saved plans (GET /plans, My Projects) ----------

def test_my_plans_lists_own_plans_newest_first_with_their_request(client, db, admin, sellers, craftsmen,  # noqa: F811
                                                                  loaded_templates):
    cheap(client, db, sellers(), admin)
    customer = make_actor(client, db, "buyer")
    assert client.get(f"{API}/plans").status_code == 401
    empty = client.get(f"{API}/plans", headers=customer.headers).json()
    assert empty["items"] == [] and empty["total"] == 0

    first = save_plan(client, customer)
    second = save_plan(client, customer, quantity=2)
    save_plan(client, make_actor(client, db, "buyer"))  # someone else's plan stays out
    invited = craftsmen(1)
    req = client.post(REQUESTS, headers=customer.headers, json={
        "request_type": "template", "plan_id": first["id"], "craftsman_ids": [invited[0].craftsman_id]}).json()

    page = client.get(f"{API}/plans", headers=customer.headers).json()
    assert page["total"] == 2 and [p["id"] for p in page["items"]] == [second["id"], first["id"]]
    newest, oldest = page["items"]
    assert newest["template_slug"] == "wall-shelf" and newest["quantity"] == 2 and newest["request"] is None
    assert newest["verdict"] == second["plan"]["verdict"] and newest["total_cost"] == second["plan"]["costs"]["total"]
    assert newest["matched_count"] == len(second["plan"]["listing_ids"])
    assert newest["missing_count"] == len(second["plan"]["missing"])
    assert oldest["request"] == {"id": req["id"], "status": "open", "job_id": None}
    assert "layout" not in str(page)  # cards only, no cutting layouts

    one = client.get(f"{API}/plans", params={"limit": 1, "offset": 1}, headers=customer.headers).json()
    assert one["total"] == 2 and [p["id"] for p in one["items"]] == [first["id"]]
