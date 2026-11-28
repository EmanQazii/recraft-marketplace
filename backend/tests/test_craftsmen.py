"""Craftsman layer (phase 12): activation with a portfolio (3.7), services and labour rates
(3.9), portfolio moderation (UC-06), and the directory and public profile (3.8)."""

import pytest
from sqlalchemy import select, update

from app.core.geo import Pin, haversine_km, lat_lng
from app.models import AdminLog, CraftsmanProfile, Image, PortfolioItem, Template, User
from app.schemas.craftsmen import RATE_NOTE
from app.services import craftsmen as craftsmen_svc
from scripts import seed_demo
from tests.actors import PIN, make_actor, skill_category
from tests.helpers import API
from tests.listing_helpers import image_bytes

ME = f"{API}/craftsmen/me"


def add_item(client, headers, title="Kikar side table", **over):
    r = client.post(f"{ME}/portfolio", headers=headers, json={"title": title, **over})
    assert r.status_code == 201, r.text
    return r.json()


def add_photo(client, headers, item_id, **form):
    return client.post(f"{ME}/portfolio/{item_id}/images", headers=headers, data=form,
                       files={"file": ("p.jpg", image_bytes((800, 600)), "image/jpeg")})


def approve_item(client, admin, item_id):
    r = client.post(f"{API}/admin/portfolio/{item_id}/approve", headers=admin.headers)
    assert r.status_code == 200, r.text
    return r.json()


def public(client, craftsman_id, **params):
    return client.get(f"{API}/craftsmen/{craftsman_id}", params=params)


def code(r) -> str:
    return r.json()["error"]["code"]


# ---------- 3.7 activation with a portfolio ----------

def test_activation_with_a_portfolio_photo_then_approval(client, db):
    """Exit check for 3.7: a pending profile keeps full buyer access; approval adds the craftsman capability."""
    user = make_actor(client, db, "buyer")
    r = client.post(ME, headers=user.headers, json={"display_name": "Ustad Kareem", "location": PIN,
                                                   "skill_category_ids": [skill_category(db)]})
    assert r.status_code == 201 and "portfolio_item_with_photo" in r.json()["missing_for_approval"]
    cid = r.json()["id"]
    assert code(client.post(f"{ME}/submit", headers=user.headers)) == "PROFILE_INCOMPLETE"

    item = add_item(client, user.headers)  # a draft profile can build its portfolio
    assert item["status"] == "pending" and item["images"] == []
    assert add_photo(client, user.headers, item["id"]).status_code == 201
    assert client.get(ME, headers=user.headers).json()["missing_for_approval"] == []
    assert client.post(f"{ME}/submit", headers=user.headers).json()["status"] == "pending"

    # Pending: buyer features still work, craftsman features are locked with a reason.
    assert client.get(f"{API}/projects/for-me", headers=user.headers).status_code == 200
    r = client.put(f"{ME}/rates", headers=user.headers, json={"rates": []})
    assert r.status_code == 403 and code(r) == "CAPABILITY_PENDING"
    assert public(client, cid).status_code == 404  # not in public until approved

    admin = make_actor(client, db, "admin")
    r = client.post(f"{API}/admin/profiles/craftsman/{cid}/approve", headers=admin.headers)
    assert r.status_code == 200, r.text
    caps = client.get(f"{API}/me/capabilities", headers=user.headers).json()
    assert caps["craftsman"]["active"] and caps["features"]["manage_craft"]["allowed"]
    assert client.put(f"{ME}/rates", headers=user.headers, json={"rates": []}).status_code == 200

    # The profile is public now, but the pending item is not shown until it is approved.
    assert public(client, cid).json()["portfolio"] == []
    approve_item(client, admin, item["id"])
    shown = public(client, cid).json()
    assert [p["id"] for p in shown["portfolio"]] == [item["id"]] and len(shown["portfolio"][0]["images"]) == 1
    assert shown["cover"]["id"] == shown["portfolio"][0]["images"][0]["id"]


def test_portfolio_moderation_cycle(client, db):
    c, admin = make_actor(client, db, "craftsman"), make_actor(client, db, "admin")
    item = add_item(client, c.headers, description="Made from offcuts", category_id=skill_category(db))
    r = client.post(f"{API}/admin/portfolio/{item['id']}/approve", headers=admin.headers)
    assert r.status_code == 422 and code(r) == "PORTFOLIO_INCOMPLETE"  # needs a photo

    add_photo(client, c.headers, item["id"])
    queue = client.get(f"{API}/admin/portfolio", headers=admin.headers,
                       params={"craftsman_id": c.craftsman_id}).json()
    assert [i["item"]["id"] for i in queue["items"]] == [item["id"]]
    assert queue["items"][0]["craftsman"]["id"] == c.craftsman_id
    assert approve_item(client, admin, item["id"])["item"]["status"] == "approved"
    r = client.post(f"{API}/admin/portfolio/{item['id']}/approve", headers=admin.headers)
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"

    # An edit goes back to review and leaves the public profile until approved again.
    r = client.put(f"{ME}/portfolio/{item['id']}", headers=c.headers, json={"title": "Kikar side table, oiled"})
    assert r.json()["status"] == "pending"
    assert public(client, c.craftsman_id).json()["portfolio"] == []

    # Rejected with a reason the owner sees; editing again resubmits it.
    r = client.post(f"{API}/admin/portfolio/{item['id']}/reject", headers=admin.headers,
                    json={"reason": "Photo does not show the item"})
    assert r.json()["item"]["status"] == "rejected"
    mine = client.get(f"{ME}/portfolio", headers=c.headers).json()
    assert mine[0]["rejection_reason"] == "Photo does not show the item"
    add_photo(client, c.headers, item["id"])
    mine = client.get(f"{ME}/portfolio", headers=c.headers).json()
    assert mine[0]["status"] == "pending" and mine[0]["rejection_reason"] is None

    approve_item(client, admin, item["id"])
    r = client.post(f"{API}/admin/portfolio/{item['id']}/reject", headers=admin.headers,
                    json={"reason": "Copied photo"})
    assert r.json()["item"]["status"] == "rejected"  # an approved item can be taken down
    actions = db.scalars(select(AdminLog.action).where(AdminLog.entity_type == "portfolio_item",
                                                       AdminLog.entity_id == item["id"])
                         .order_by(AdminLog.id)).all()
    assert actions == ["portfolio_item.approve", "portfolio_item.reject", "portfolio_item.approve",
                       "portfolio_item.reject"]


def test_photos_primary_and_removal(client, db):
    c, admin = make_actor(client, db, "craftsman"), make_actor(client, db, "admin")
    item = add_item(client, c.headers)
    first = add_photo(client, c.headers, item["id"]).json()["images"][0]
    second = add_photo(client, c.headers, item["id"]).json()["images"][1]
    assert first["is_primary"] and not second["is_primary"]
    r = client.post(f"{ME}/portfolio/{item['id']}/images/{second['id']}/primary", headers=c.headers)
    assert [i["is_primary"] for i in r.json()["images"]] == [False, True]

    approve_item(client, admin, item["id"])
    r = client.delete(f"{ME}/portfolio/{item['id']}/images/{first['id']}", headers=c.headers)
    assert r.json()["status"] == "approved"  # removing one of two photos needs no review
    r = client.delete(f"{ME}/portfolio/{item['id']}/images/{second['id']}", headers=c.headers)
    assert r.json()["status"] == "pending" and r.json()["images"] == []  # the last one does

    assert client.delete(f"{ME}/portfolio/{item['id']}", headers=c.headers).status_code == 204
    db.expire_all()
    assert db.get(PortfolioItem, item["id"]) is None
    assert db.scalar(select(Image.id).where(Image.portfolio_item_id == item["id"])) is None


def test_portfolio_ownership_suspension_and_limits(client, db, monkeypatch):
    a, b = make_actor(client, db, "craftsman"), make_actor(client, db, "craftsman")
    item = add_item(client, a.headers)
    assert client.put(f"{ME}/portfolio/{item['id']}", headers=b.headers, json={"title": "Mine now"}).status_code == 404
    assert client.delete(f"{ME}/portfolio/{item['id']}", headers=b.headers).status_code == 404
    assert add_photo(client, b.headers, item["id"]).status_code == 404

    r = client.post(f"{ME}/portfolio", headers=a.headers, json={"title": "Box", "category_id": 999999})
    assert code(r) == "UNKNOWN_CATEGORY"
    assert code(client.post(f"{ME}/portfolio", headers=make_actor(client, db, "buyer").headers,
                            json={"title": "Box"})) == "PROFILE_NOT_FOUND"
    assert client.get(f"{ME}/portfolio", headers=make_actor(client, db, "admin").headers).status_code == 403

    monkeypatch.setattr(craftsmen_svc, "MAX_PORTFOLIO_ITEMS", 1)
    r = client.post(f"{ME}/portfolio", headers=a.headers, json={"title": "Second"})
    assert code(r) == "PORTFOLIO_LIMIT_REACHED"

    s = make_actor(client, db, "suspended_craftsman")
    r = client.post(f"{ME}/portfolio", headers=s.headers, json={"title": "New work"})
    assert r.status_code == 403 and code(r) == "PROFILE_SUSPENDED"
    db.add(PortfolioItem(craftsman_id=s.craftsman_id, title="Old work", status="approved"))
    db.commit()
    old = client.get(f"{ME}/portfolio", headers=s.headers).json()[0]
    assert code(client.put(f"{ME}/portfolio/{old['id']}", headers=s.headers, json={"title": "x" * 5})) \
        == "PROFILE_SUSPENDED"
    assert client.delete(f"{ME}/portfolio/{old['id']}", headers=s.headers).status_code == 204  # removing is allowed


# ---------- 3.9 services and labour rates ----------

def test_services_replace_the_list(client, db):
    c = make_actor(client, db, "craftsman")
    body = {"services": [
        {"title": "Custom shelves", "category_id": skill_category(db), "base_price": 2500},
        {"title": "Table repair", "is_active": False},
    ]}
    r = client.put(f"{ME}/services", headers=c.headers, json=body)
    assert r.status_code == 200, r.text
    assert [s["title"] for s in r.json()["services"]] == ["Custom shelves", "Table repair"]
    assert all(s["service_type"] == "workshop" for s in r.json()["services"])
    assert [s["title"] for s in public(client, c.craftsman_id).json()["services"]] == ["Custom shelves"]

    r = client.put(f"{ME}/services", headers=c.headers, json={"services": [{"title": "Frames"}]})
    assert [s["title"] for s in r.json()["services"]] == ["Frames"]
    on_site = {"services": [{"title": "Tiling", "service_type": "on_site"}]}
    r = client.put(f"{ME}/services", headers=c.headers, json=on_site)
    assert r.status_code == 422  # on-site work is out of scope
    r = client.put(f"{ME}/services", headers=c.headers, json={"services": [{"title": "Box", "category_id": 999999}]})
    assert code(r) == "UNKNOWN_CATEGORY"
    assert client.get(f"{ME}/services", headers=c.headers).json()["services"][0]["title"] == "Frames"


def test_rates_and_access(client, db, loaded_templates):
    c = make_actor(client, db, "craftsman")
    r = client.put(f"{ME}/rates", headers=c.headers, json={"rates": [
        {"template_slug": "wall-shelf", "labour_fee": 1500, "notes": "Includes wall fixing"},
        {"template_slug": "tile-coasters", "labour_fee": 400},
    ]})
    assert r.status_code == 200, r.text
    rates = {x["template_slug"]: x for x in r.json()["rates"]}
    assert rates["wall-shelf"]["labour_fee"] == 1500 and rates["wall-shelf"]["note"] == RATE_NOTE
    assert {x["template_slug"] for x in public(client, c.craftsman_id).json()["rates"]} == set(rates)

    r = client.put(f"{ME}/rates", headers=c.headers,
                   json={"rates": [{"template_slug": "tile-coasters", "labour_fee": 450}]})
    assert [(x["template_slug"], x["labour_fee"]) for x in r.json()["rates"]] == [("tile-coasters", 450)]
    r = client.put(f"{ME}/rates", headers=c.headers, json={"rates": [{"template_slug": "no-such", "labour_fee": 1}]})
    assert code(r) == "UNKNOWN_TEMPLATE" and r.json()["error"]["details"]["template_slugs"] == ["no-such"]
    dup = {"rates": [{"template_slug": "wall-shelf", "labour_fee": 1},
                     {"template_slug": "wall-shelf", "labour_fee": 2}]}
    assert client.put(f"{ME}/rates", headers=c.headers, json=dup).status_code == 422
    neg = {"rates": [{"template_slug": "wall-shelf", "labour_fee": -1}]}
    assert client.put(f"{ME}/rates", headers=c.headers, json=neg).status_code == 422

    buyer, susp = make_actor(client, db, "buyer"), make_actor(client, db, "suspended_craftsman")
    assert code(client.put(f"{ME}/rates", headers=buyer.headers, json={"rates": []})) == "CAPABILITY_REQUIRED"
    assert client.get(f"{ME}/rates", headers=susp.headers).status_code == 200  # can still read (C24)
    assert code(client.put(f"{ME}/rates", headers=susp.headers, json={"rates": []})) == "PROFILE_SUSPENDED"
    assert code(client.put(f"{ME}/services", headers=susp.headers, json={"services": []})) == "PROFILE_SUSPENDED"


# ---------- 3.8 directory and public profile ----------

GULGASHT = {"lat": 30.2205, "lng": 71.4740}  # a Multan area about 3 km from Chowk Kumharan


def _seed(db, images: bool):
    seed_demo.seed(db, images=images)
    yield {c.display_name.removeprefix(seed_demo.TAG).strip(): c for c in db.scalars(
        select(CraftsmanProfile).join(User, User.id == CraftsmanProfile.user_id)
        .where(User.email.like(f"%@{seed_demo.DOMAIN}")))}
    seed_demo.remove_seed(db)


@pytest.fixture
def seeded(db, loaded_templates):
    yield from _seed(db, images=False)  # fast: ranking does not need photos


@pytest.fixture
def seeded_with_photos(db, loaded_templates):
    yield from _seed(db, images=True)  # portfolio items without photos are not public


def directory(client, **params):
    r = client.get(f"{API}/craftsmen", params={"q": seed_demo.TAG, "limit": 50, **params})
    assert r.status_code == 200, r.text
    return r.json()


def names(page) -> list[str]:
    return [i["display_name"].removeprefix(seed_demo.TAG).strip() for i in page["items"]]


def test_ranking_against_the_seeded_craftsmen(client, db, seeded):
    """Exit check for 3.8 (C10): skill match with the template's category, then distance."""
    page = directory(client, template="wall-shelf", **GULGASHT)
    assert page["total"] == 6 and page["origin"] == "query" and page["template"]["slug"] == "shelves"
    shelves = {"Ustad Akram Carpentry", "Javed Furniture Repairs", "Rehman Custom Joinery"}
    assert set(names(page)[:3]) == shelves and names(page)[2] == "Ustad Akram Carpentry"  # about 6 km away
    assert [i["skill_match"] for i in page["items"]] == [1, 1, 1, 0, 0, 0]
    assert all(i["labour_fee"] for i in page["items"][:3])  # the seed gives rates for their skills

    # Within each skill group, nearest first, matching distances worked out here.
    origin = Pin(**GULGASHT)
    pins = {cid: Pin(lat=la, lng=ln) for cid, la, ln in db.execute(
        select(CraftsmanProfile.id, *lat_lng(CraftsmanProfile.location))
        .where(CraftsmanProfile.id.in_([c.id for c in seeded.values()])))}
    for group in (page["items"][:3], page["items"][3:]):
        km = [haversine_km(origin, pins[i["id"]]) for i in group]
        assert km == sorted(km)
        assert [i["distance_km"] for i in group] == pytest.approx([round(k, 1) for k in km], abs=0.15)

    # nearest puts distance first, whatever the skill.
    km = [i["distance_km"] for i in directory(client, template="wall-shelf", sort="nearest", **GULGASHT)["items"]]
    assert km == sorted(km)


def test_rating_and_availability_break_ties_without_a_pin(client, db, seeded):
    ratings = {"Ustad Akram Carpentry": 4.0, "Javed Furniture Repairs": 4.8, "Saima Home Crafts": 4.9,
               "Bilal Woodshop": 3.5, "Nadia Tile Studio": 3.5}
    for name, rating in ratings.items():
        db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == seeded[name].id)
                   .values(rating_avg=rating, rating_count=3))
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == seeded["Bilal Woodshop"].id)
               .values(is_available=False))
    db.commit()

    page = directory(client, template="wall-shelf")  # anonymous, no pin: distance is skipped (D6)
    assert page["origin"] is None and page["distance_note"] and all(i["distance_km"] is None for i in page["items"])
    assert names(page) == ["Javed Furniture Repairs", "Ustad Akram Carpentry", "Rehman Custom Joinery",  # skill
                           "Saima Home Crafts", "Nadia Tile Studio", "Bilal Woodshop"]  # rating, then available

    assert names(directory(client, sort="rating"))[:2] == ["Saima Home Crafts", "Javed Furniture Repairs"]
    assert set(names(directory(client, min_rating=4.5))) == {"Saima Home Crafts", "Javed Furniture Repairs"}
    assert "Bilal Woodshop" not in names(directory(client, available=True))
    assert names(directory(client, available=False)) == ["Bilal Woodshop"]


def test_directory_filters(client, db, seeded):
    tile = directory(client, skill="tile-crafts")
    assert set(names(tile)) == {"Saima Home Crafts", "Nadia Tile Studio"}
    assert all(i["skill_match"] == 1 and "tile-crafts" in {s["slug"] for s in i["skills"]} for i in tile["items"])
    both = directory(client, skill=["tile-crafts", "trays"])
    matched = dict(zip(names(both), (i["skill_match"] for i in both["items"]), strict=True))
    assert matched["Saima Home Crafts"] == matched["Nadia Tile Studio"] == 2  # they have both skills
    assert set(names(both)[:2]) == {"Saima Home Crafts", "Nadia Tile Studio"}  # so they rank first
    assert names(directory(client, q=f"{seed_demo.TAG} Bilal")) == ["Bilal Woodshop"]

    near = directory(client, radius_km=4, **GULGASHT)
    assert near["items"] and all(i["distance_km"] <= 4 for i in near["items"])
    assert set(names(near)) == {"Javed Furniture Repairs", "Rehman Custom Joinery"}  # Chowk Kumharan

    assert code(client.get(f"{API}/craftsmen", params={"radius_km": 5})) == "LOCATION_REQUIRED"
    assert code(client.get(f"{API}/craftsmen", params={"sort": "nearest"})) == "LOCATION_REQUIRED"
    assert client.get(f"{API}/craftsmen", params={"template": "no-such"}).status_code == 404
    assert client.get(f"{API}/craftsmen", params={"lat": 30}).status_code == 422

    # The signed-in user's saved pin is the origin when no lat/lng is passed.
    buyer = make_actor(client, db, "buyer")
    client.put(f"{API}/me/preferences", json={"location": GULGASHT}, headers=buyer.headers)
    r = client.get(f"{API}/craftsmen", params={"q": seed_demo.TAG, "sort": "nearest"}, headers=buyer.headers)
    assert r.json()["origin"] == "buyer_pin" and r.json()["items"][0]["distance_km"] < 4


def test_only_approved_active_craftsmen_are_public(client, db, seeded_with_photos):
    javed = seeded_with_photos["Javed Furniture Repairs"]
    profile = public(client, javed.id, **GULGASHT).json()
    assert "location" not in profile and profile["distance_km"] < 4  # the pin itself is never shown
    assert len(profile["portfolio"]) == 2 and profile["rates"] and profile["rates"][0]["note"] == RATE_NOTE
    assert {s["slug"] for s in profile["skills"]} == {"storage", "shelves", "seating"}

    for status in ("suspended", "pending"):
        db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == javed.id).values(status=status))
        db.commit()
        assert public(client, javed.id).status_code == 404
        assert "Javed Furniture Repairs" not in names(directory(client))
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == javed.id).values(status="approved"))
    db.execute(update(User).where(User.id == javed.user_id).values(is_active=False))
    db.commit()
    assert public(client, javed.id).status_code == 404 and len(directory(client)["items"]) == 5

    # Rates only for published templates.
    db.execute(update(User).where(User.id == javed.user_id).values(is_active=True))
    shelf = db.scalar(select(Template).where(Template.slug == "wall-shelf"))
    shelf.status = "draft"
    db.commit()
    try:
        assert "wall-shelf" not in {r["template_slug"] for r in public(client, javed.id).json()["rates"]}
    finally:
        shelf.status = "published"
        db.commit()
