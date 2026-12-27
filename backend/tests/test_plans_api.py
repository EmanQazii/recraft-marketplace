"""Plan APIs (tasks 4.4 and 4.8), projects for-me (4.5) and can-become links (4.6).

Phase 10 exit checks: a preview writes no rows, a save writes one, and one plan costed to two
pins gives two delivery estimates. These run against the whole test database, so they check
behaviour, not the fixed engine values (those are in test_engine_cases).
"""

import pytest
from sqlalchemy import func, select

from app.models import Listing, ListingEvent, PlanRun, SystemSetting
from app.services.listing_links import refresh_links
from tests.actors import PIN, make_actor
from tests.helpers import API
from tests.listing_helpers import active_listing

SHELF = {"template_slug": "wall-shelf", "params": {"W": 800, "D": 200}}
LAHORE = {"lat": 31.5204, "lng": 74.3587}  # about 300 km from the fixture sellers


@pytest.fixture
def fx(loaded_templates, engine_listings):
    return engine_listings


@pytest.fixture
def buyer(client, db):
    return make_actor(client, db, "buyer")


def runs(db) -> int:
    db.expire_all()
    return db.scalar(select(func.count()).select_from(PlanRun))


def row_counts(db) -> tuple[int, int]:
    db.expire_all()
    return (db.scalar(select(func.count()).select_from(PlanRun)),
            db.scalar(select(func.count()).select_from(ListingEvent)))


def set_setting(db, key, value):
    db.get(SystemSetting, key).value = value
    db.commit()


# ---------- preview (E7) ----------

def test_preview_writes_no_rows_and_works_signed_out(client, db, fx):
    before = row_counts(db)
    r = client.post(f"{API}/plans/preview", json={**SHELF, "destination": PIN})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["verdict"] in ("feasible", "possible_with_extras") and body["template_slug"] == "wall-shelf"
    assert body["destination"] == {"kind": "request", "pin": PIN, "craftsman_id": None, "craftsman_name": None}
    assert body["costs"]["total"] > 0 and body["reasons"]
    assert "savings" not in body  # DB9
    assert row_counts(db) == before


def test_preview_with_invalid_sizes_is_not_feasible(client, fx):
    r = client.post(f"{API}/plans/preview", json={**SHELF, "params": {"W": 5}})
    assert r.status_code == 200
    assert r.json()["verdict"] == "not_feasible" and r.json()["problems"]


def test_preview_rejects_bad_requests(client, fx):
    assert client.post(f"{API}/plans/preview", json={**SHELF, "quantity": 0}).status_code == 422
    assert client.post(f"{API}/plans/preview", json={**SHELF, "destination": PIN,
                                                     "destination_craftsman_id": 1}).status_code == 422
    r = client.post(f"{API}/plans/preview", json={"template_slug": "no-such-project"})
    assert r.status_code == 404


def test_preview_defaults_to_the_saved_pin_and_says_when_there_is_none(client, buyer, fx):
    r = client.post(f"{API}/plans/preview", json=SHELF, headers=buyer.headers)
    assert r.json()["destination"]["kind"] == "none"
    assert any("no destination pin" in x for x in r.json()["reasons"])
    assert client.put(f"{API}/me/preferences", json={"location": PIN}, headers=buyer.headers).status_code == 200
    r = client.post(f"{API}/plans/preview", json=SHELF, headers=buyer.headers)
    assert r.json()["destination"] == {"kind": "saved_pin", "pin": PIN, "craftsman_id": None, "craftsman_name": None}


def test_savings_appear_only_once_verified(client, db, fx):
    try:
        set_setting(db, "savings_verified", True)
        body = client.post(f"{API}/plans/preview", json={**SHELF, "destination": PIN}).json()
        assert body["savings"]["new_equivalent_cost"] > 0
    finally:
        set_setting(db, "savings_verified", False)
    assert "savings" not in client.post(f"{API}/plans/preview", json=SHELF).json()


# ---------- save and read ----------

def test_save_writes_one_row_and_reads_back(client, db, buyer, fx):
    before = runs(db)
    r = client.post(f"{API}/plans", json={**SHELF, "quantity": 2, "budget": 100, "destination": PIN},
                    headers=buyer.headers)
    assert r.status_code == 201, r.text
    saved = r.json()
    assert runs(db) == before + 1
    assert "savings" not in saved["plan"]

    db.expire_all()
    run = db.get(PlanRun, saved["id"])
    plan = saved["plan"]
    assert run.user_id == buyer.user_id and run.quantity == 2 and run.budget == 100 and run.over_budget
    assert run.verdict == plan["verdict"] and run.total_cost == plan["costs"]["total"]
    assert run.listing_ids == plan["listing_ids"] and run.destination is not None
    assert run.new_equivalent_cost is not None  # stored, never returned (DB9)

    got = client.get(f"{API}/plans/{saved['id']}", headers=buyer.headers)
    assert got.status_code == 200 and got.json() == saved


def test_saved_plan_shows_stored_savings_once_verified(client, db, buyer, fx):
    saved = client.post(f"{API}/plans", json={**SHELF, "destination": PIN}, headers=buyer.headers).json()
    try:
        set_setting(db, "savings_verified", True)
        plan = client.get(f"{API}/plans/{saved['id']}", headers=buyer.headers).json()["plan"]
        assert plan["savings"]["new_equivalent_cost"] == db.get(PlanRun, saved["id"]).new_equivalent_cost
    finally:
        set_setting(db, "savings_verified", False)


def test_save_refuses_invalid_sizes_and_writes_nothing(client, db, buyer, fx):
    before = runs(db)
    r = client.post(f"{API}/plans", json={**SHELF, "params": {"W": 5}}, headers=buyer.headers)
    assert r.status_code == 422 and r.json()["error"]["code"] == "INVALID_PARAMETERS"
    assert runs(db) == before


def test_save_and_read_access(client, db, buyer, fx):
    assert client.post(f"{API}/plans", json=SHELF).status_code == 401
    admin = make_actor(client, db, "admin")
    r = client.post(f"{API}/plans", json=SHELF, headers=admin.headers)
    assert r.status_code == 403 and r.json()["error"]["code"] == "ADMIN_NOT_ALLOWED"

    plan_id = client.post(f"{API}/plans", json=SHELF, headers=buyer.headers).json()["id"]
    other = make_actor(client, db, "buyer")
    assert client.get(f"{API}/plans/{plan_id}", headers=other.headers).status_code == 403
    assert client.post(f"{API}/plans/{plan_id}/recost", json={}, headers=other.headers).status_code == 403
    assert client.get(f"{API}/plans/{plan_id}", headers=admin.headers).status_code == 200
    assert client.get(f"{API}/plans/{plan_id}").status_code == 401
    assert client.get(f"{API}/plans/999999999", headers=buyer.headers).status_code == 404


# ---------- destination (4.8, C14) ----------

def test_one_plan_costed_to_two_pins_gives_two_delivery_estimates(client, db, buyer, fx):
    saved = client.post(f"{API}/plans", json={**SHELF, "destination": PIN}, headers=buyer.headers).json()
    before = row_counts(db)
    near = client.post(f"{API}/plans/{saved['id']}/recost", json={"destination": PIN}, headers=buyer.headers)
    far = client.post(f"{API}/plans/{saved['id']}/recost", json={"destination": LAHORE}, headers=buyer.headers)
    assert near.status_code == far.status_code == 200
    near, far = near.json(), far.json()
    assert row_counts(db) == before  # recost writes nothing

    assert near["destination"]["pin"] == PIN and far["destination"]["pin"] == LAHORE
    assert near["deliveries"] and far["deliveries"]
    near_km = [d["distance_km"] for d in near["deliveries"]]
    far_km = [d["distance_km"] for d in far["deliveries"]]
    assert max(near_km) < 50 < min(far_km)  # two different estimates
    # Out of every seller's radius at 300 km, so delivery becomes pickup at no fee.
    assert all(d["method"] == "pickup" and d["fee"] == 0 for d in far["deliveries"])


def test_plan_costed_to_a_craftsman_workshop(client, db, buyer, fx):
    craftsman = make_actor(client, db, "craftsman")
    body = {**SHELF, "destination_craftsman_id": craftsman.craftsman_id}
    r = client.post(f"{API}/plans/preview", json=body, headers=buyer.headers)
    assert r.status_code == 200, r.text
    dest = r.json()["destination"]
    assert dest["kind"] == "craftsman_workshop" and dest["craftsman_id"] == craftsman.craftsman_id
    assert dest["pin"] == PIN and dest["craftsman_name"]

    saved = client.post(f"{API}/plans", json=body, headers=buyer.headers).json()
    assert db.get(PlanRun, saved["id"]).destination_craftsman_id == craftsman.craftsman_id

    pending = make_actor(client, db, "pending_craftsman")
    r = client.post(f"{API}/plans/preview", json={**SHELF, "destination_craftsman_id": pending.craftsman_id})
    assert r.status_code == 404  # only approved workshops


# ---------- projects for-me (4.5, E11) ----------

def test_for_me_ranks_by_verdict_then_score(client, db, buyer, fx):
    client.put(f"{API}/me/preferences", json={"location": PIN, "categories": ["shelves"]}, headers=buyer.headers)
    r = client.get(f"{API}/projects/for-me", headers=buyer.headers)
    assert r.status_code == 200, r.text
    page = r.json()
    assert page["weights"] == {"savings": 0, "preference": 40, "availability": 35, "distance": 25}
    assert page["destination"]["kind"] == "saved_pin" and page["total"] >= 8
    order = ("feasible", "possible_with_extras", "not_feasible")
    keys = [(order.index(i["verdict"]), -i["rank"]["score"]) for i in page["items"]]
    assert keys == sorted(keys)
    shelf = next(i for i in page["items"] if i["slug"] == "wall-shelf")
    assert shelf["rank"]["preference"] is not None and "In a category you chose." in shelf["rank_reasons"]
    assert "savings" not in shelf["rank"]


def test_for_me_reads_the_weights_from_settings(client, db, buyer, fx):
    new = {"rank_w_savings": 40, "rank_w_preference": 25, "rank_w_availability": 20, "rank_w_distance": 15}
    old = {k: db.get(SystemSetting, k).value for k in new}
    try:
        for k, v in new.items():
            set_setting(db, k, v)
        page = client.get(f"{API}/projects/for-me", params={"limit": 3}, headers=buyer.headers).json()
        assert page["weights"] == {"savings": 40, "preference": 25, "availability": 20, "distance": 15}
        assert len(page["items"]) == 3
    finally:
        for k, v in old.items():
            set_setting(db, k, v)


def test_for_me_filters_and_access(client, db, buyer, fx):
    page = client.get(f"{API}/projects/for-me", params={"category": "shelves", "lat": PIN["lat"], "lng": PIN["lng"]},
                      headers=buyer.headers).json()
    assert page["items"] and {i["category"]["slug"] for i in page["items"]} == {"shelves"}
    assert page["destination"]["kind"] == "request"
    assert client.get(f"{API}/projects/for-me").status_code == 401
    assert client.get(f"{API}/projects/for-me", params={"lat": 30}, headers=buyer.headers).status_code == 422


# ---------- can-become links (4.6) ----------

def projects_of(client, listing_id, headers=None) -> set[str]:
    r = client.get(f"{API}/listings/{listing_id}/projects", headers=headers)
    assert r.status_code == 200, r.text
    return {c["slug"] for c in r.json()}


def test_dev_plywood_links_to_shelf_and_tray(client, db, fx):
    refresh_links(db, fx.values())
    assert {"wall-shelf", "plant-stand", "small-table", "tile-tray"} <= projects_of(client, fx["ply18_half"])
    assert "storage-box" in projects_of(client, fx["ply12_half"])
    assert "tile-tray" not in projects_of(client, fx["ply12_half"])  # the tray base is 18 mm
    assert "wall-shelf" not in projects_of(client, fx["ply12_half"])  # 12 mm is not 18 mm
    assert {"tile-coasters", "tile-tray"} <= projects_of(client, fx["tile300"])


def test_links_follow_stock_and_visibility(client, db, fx):
    listing = db.get(Listing, fx["ply18_half"])
    try:
        listing.status = "sold_out"
        db.commit()
        refresh_links(db, [listing.id])
        assert projects_of(client, listing.id) == set()  # sold out: still public, links nothing
        listing.status = "archived"
        db.commit()
        assert client.get(f"{API}/listings/{listing.id}/projects").status_code == 404
    finally:
        listing.status = "active"
        db.commit()
        refresh_links(db, [listing.id])
    assert "wall-shelf" in projects_of(client, listing.id)
    assert client.get(f"{API}/listings/999999999/projects").status_code == 404


def test_approved_listing_links_without_a_refresh(client, db, fx):
    """Going live works out the listing's projects straight away, with no refresh job."""
    seller = make_actor(client, db, "seller")
    admin = make_actor(client, db, "admin")
    listing = active_listing(client, seller.headers, admin.headers, db)
    assert listing["status"] == "active"
    assert "wall-shelf" in projects_of(client, listing["id"])


def test_admin_refresh_job_is_logged(client, db, fx):
    admin = make_actor(client, db, "admin")
    r = client.post(f"{API}/admin/listing-links/refresh", headers=admin.headers)
    assert r.status_code == 200 and r.json()["links"] > 0 and r.json()["templates"] >= 8
