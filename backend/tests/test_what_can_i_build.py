"""What can I build? (task 4.9, section 7.5) and T30.

T30 runs the service on the fixed engine fixture (task 1.6) by passing its listing ids as the
pool, so other listings in the test database never change the expected templates. The API
tests check behaviour against the whole database.
"""

import pytest
from sqlalchemy import select

from app.models import CraftsmanTemplateRate, SystemSetting, Template, User
from app.schemas.ranking import WhatCanIBuildParams
from app.services.listing_links import refresh_links
from app.services.template_spec import TEMPLATES_DIR
from app.services.what_can_i_build import NO_PIN, PRICE_NOTE, what_can_i_build
from tests.actors import PIN, make_actor
from tests.helpers import API

AT_PIN = WhatCanIBuildParams(lat=PIN["lat"], lng=PIN["lng"])
LAHORE = {"lat": 31.5204, "lng": 74.3587}  # about 300 km from the fixture sellers
ORDER = ("feasible", "possible_with_extras")

FEASIBLE = {"wall-shelf", "low-stool", "small-table", "plant-stand", "tile-coasters", "tile-trivet", "tile-tray",
            "key-holder", "tile-planter", "wall-cabinet"}
WITH_EXTRAS = {"small-bookcase", "storage-box", "picture-frame", "serving-tray"}
NEAR_KEYS = {"ply18_half", "kikar25_long", "tile300"}  # the "near" fixture seller's listings
FAR_KEYS = {"ply12_half", "kikar25_short", "deodar18"}  # about 12 km away


@pytest.fixture
def fx(db, loaded_templates, engine_listings):
    refresh_links(db, engine_listings.values())
    return engine_listings


def run(db, user, fx, params=AT_PIN):
    return what_can_i_build(db, user, params, listing_ids=fx.values())


def keys_used(page, fx) -> set[str]:
    names = {v: k for k, v in fx.items()}
    return {names[i] for item in page["items"] for i in item["listing_ids"]}


YAML_SLUGS = {f.stem for f in TEMPLATES_DIR.glob("*.yaml")}  # other tests publish probe templates


def verdicts(page) -> dict[str, str]:
    return {i["slug"]: i["verdict"] for i in page["items"] if i["slug"] in YAML_SLUGS}


def assert_ranked(page):
    keys = [(ORDER.index(i["verdict"]), -i["rank"]["score"]) for i in page["items"]]
    assert keys == sorted(keys)


def user_of(db, actor) -> User:
    return db.get(User, actor.user_id)


# ---------- T30 on the fixed fixture ----------

def test_t30_expected_templates_for_a_buyer(client, db, fx):
    page = run(db, user_of(db, make_actor(client, db, "buyer")), fx)
    assert page["nearby_listings"] == 9 and page["reasons"] == []
    v = verdicts(page)
    assert {s for s, x in v.items() if x == "feasible"} == FEASIBLE
    assert {s for s, x in v.items() if x == "possible_with_extras"} == WITH_EXTRAS
    assert set(v) == YAML_SLUGS and len(v) == 14  # every template can use some nearby listing
    assert_ranked(page)
    shelf = next(i for i in page["items"] if i["slug"] == "wall-shelf")
    assert shelf["listing_ids"] == [fx["ply18_half"]] and shelf["suggested_price"] is None


def test_t30_own_listings_are_excluded(client, db, fx):
    near = db.scalar(select(User).where(User.email == "seller-near@engine-fixture.example.com"))
    page = run(db, near, fx)
    assert page["nearby_listings"] == 6
    assert not keys_used(page, fx) & NEAR_KEYS  # C17
    v = verdicts(page)
    assert "tile-coasters" not in v  # its only tile listing is the user's own
    assert v["wall-shelf"] == "feasible"
    shelf = next(i for i in page["items"] if i["slug"] == "wall-shelf")
    assert shelf["listing_ids"] == [fx["block18"]]  # the next-best 18 mm sheet
    assert v["tile-tray"] == v["tile-trivet"] == "possible_with_extras"  # no tiles left, so they are bought new
    assert_ranked(page)


def test_t30_listings_outside_the_radius_are_not_used(client, db, fx):
    setting = db.get(SystemSetting, "what_can_i_build_radius_km")
    old = setting.value
    try:
        setting.value = 5  # near (0 km) and mid (4 km) only
        db.commit()
        page = run(db, user_of(db, make_actor(client, db, "buyer")), fx)
        assert page["radius_km"] == 5 and page["nearby_listings"] == 6
        assert not keys_used(page, fx) & FAR_KEYS
        assert page["items"] and all(i["verdict"] in ORDER for i in page["items"])
    finally:
        setting.value = old
        db.commit()


def test_t30_no_pin_or_nothing_nearby(client, db, fx):
    buyer = user_of(db, make_actor(client, db, "buyer"))
    page = run(db, buyer, fx, WhatCanIBuildParams())
    assert page["destination"].kind == "none" and page["items"] == [] and page["reasons"] == [NO_PIN]  # D6
    page = run(db, buyer, fx, WhatCanIBuildParams(**LAHORE))
    assert page["nearby_listings"] == 0 and page["items"] == [] and "No active listings" in page["reasons"][0]


def test_t30_craftsman_gets_a_suggested_price(client, db, fx):
    actor = make_actor(client, db, "craftsman")  # approved, workshop pin at PIN
    shelf_id = db.scalar(select(Template.id).where(Template.slug == "wall-shelf"))
    db.add(CraftsmanTemplateRate(craftsman_id=actor.craftsman_id, template_id=shelf_id, labour_fee=1500))
    db.commit()
    page = run(db, user_of(db, actor), fx, WhatCanIBuildParams())  # no lat/lng: the workshop pin
    assert page["destination"].kind == "craftsman_workshop" and page["destination"].craftsman_id == actor.craftsman_id
    shelf = next(i for i in page["items"] if i["slug"] == "wall-shelf")
    assert shelf["suggested_price"] == {"labour_fee": 1500, "plan_total": shelf["total_cost"],
                                        "price": shelf["total_cost"] + 1500, "note": PRICE_NOTE}
    assert all(i["suggested_price"] is None for i in page["items"] if i["slug"] != "wall-shelf")  # no rate


def test_pending_craftsman_gets_no_price_and_no_workshop_pin(client, db, fx):
    actor = make_actor(client, db, "pending_craftsman")
    shelf_id = db.scalar(select(Template.id).where(Template.slug == "wall-shelf"))
    db.add(CraftsmanTemplateRate(craftsman_id=actor.craftsman_id, template_id=shelf_id, labour_fee=1500))
    db.commit()
    assert run(db, user_of(db, actor), fx, WhatCanIBuildParams())["destination"].kind == "none"
    page = run(db, user_of(db, actor), fx)
    assert all(i["suggested_price"] is None for i in page["items"])


# ---------- the API ----------

def test_api_uses_the_saved_pin_and_ranks(client, db, fx):
    buyer = make_actor(client, db, "buyer")
    r = client.get(f"{API}/plans/what-can-i-build", headers=buyer.headers)
    assert r.status_code == 200, r.text  # not swallowed by /plans/{plan_id}
    assert r.json()["destination"]["kind"] == "none" and r.json()["reasons"] == [NO_PIN]
    client.put(f"{API}/me/preferences", json={"location": PIN}, headers=buyer.headers)
    page = client.get(f"{API}/plans/what-can-i-build", headers=buyer.headers).json()
    assert page["destination"]["kind"] == "saved_pin" and page["nearby_listings"] >= 9
    assert page["items"] and all(i["verdict"] in ORDER and i["listing_ids"] for i in page["items"])
    assert_ranked(page)
    assert page["weights"] == {"savings": 0, "preference": 40, "availability": 35, "distance": 25}
    assert "savings" not in page["items"][0]["rank"]  # DB9


def test_api_filters_paging_and_access(client, db, fx):
    buyer = make_actor(client, db, "buyer")
    url = f"{API}/plans/what-can-i-build"
    page = client.get(url, params={**PIN, "category": "shelves"}, headers=buyer.headers).json()
    assert page["items"] and {i["category"]["slug"] for i in page["items"]} == {"shelves"}
    page = client.get(url, params={**PIN, "limit": 2}, headers=buyer.headers).json()
    assert len(page["items"]) == 2 and page["total"] >= 2
    assert client.get(url).status_code == 401
    assert client.get(url, headers=make_actor(client, db, "admin").headers).status_code == 403
    assert client.get(url, params={"lat": 30}, headers=buyer.headers).status_code == 422
