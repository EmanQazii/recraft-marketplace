"""Public search and listing detail (task 2.3). Exit check: each filter and sort has a test,
and detail records a listing_event.

The test database keeps rows between tests, so every test tags its listings with a unique
word and searches for it.
"""

import random
import string

import pytest
from sqlalchemy import select, update

from app.core.geo import Pin, to_point
from app.models import ListingEvent, SellerProfile, User
from tests.actors import make_actor
from tests.helpers import API
from tests.listing_helpers import active_listing, create_listing, material_type_id, submitted_listing

MULTAN = (30.1575, 71.5249)
LAHORE = (31.5204, 74.3587)  # about 290 km from Multan
NEARBY = (30.20, 71.47)  # about 7 km from Multan


def tag() -> str:
    return "zx" + "".join(random.choices(string.ascii_lowercase, k=10))


def move_seller(db, seller_id: int, lat: float, lng: float) -> None:
    db.execute(update(SellerProfile).where(SellerProfile.id == seller_id)
               .values(location=to_point(Pin(lat=lat, lng=lng))))
    db.commit()


def search(client, headers=None, **params):
    r = client.get(f"{API}/listings", params=params, headers=headers or {})
    assert r.status_code == 200, r.text
    return r.json()


def ids(body) -> list[int]:
    return [i["id"] for i in body["items"]]


@pytest.fixture
def seller(client, db):
    return make_actor(client, db, "seller")


@pytest.fixture
def admin(client, db):
    return make_actor(client, db, "admin")


@pytest.fixture
def live(client, db, seller, admin):
    """live(**fields) -> an active listing of `seller`."""
    def make(**over):
        return active_listing(client, seller.headers, admin.headers, db, **over)
    return make


# ---------- what is public ----------

def test_only_public_listings_are_found(client, db, seller, admin, live):
    t = tag()
    active = live(title=f"{t} active")["id"]
    sold = live(title=f"{t} sold")["id"]
    client.post(f"{API}/listings/{sold}/sold-out", headers=seller.headers)
    archived = live(title=f"{t} archived")["id"]
    client.post(f"{API}/listings/{archived}/archive", headers=seller.headers)
    create_listing(client, seller.headers, db, title=f"{t} draft")
    submitted_listing(client, seller.headers, db, title=f"{t} pending")

    assert ids(search(client, q=t)) == [active]
    body = search(client, q=t, in_stock="false", sort="price_asc")
    assert sorted(ids(body)) == sorted([active, sold])
    card = next(i for i in body["items"] if i["id"] == sold)
    assert card["in_stock"] is False and card["quantity"] == 0


def test_suspended_or_deactivated_seller_is_hidden(client, db, admin):
    t = tag()
    for status_change in ("suspend_profile", "deactivate_user"):
        s = make_actor(client, db, "seller")
        lid = active_listing(client, s.headers, admin.headers, db, title=f"{t} {status_change}")["id"]
        assert lid in ids(search(client, q=t))
        if status_change == "suspend_profile":
            db.execute(update(SellerProfile).where(SellerProfile.id == s.seller_id).values(status="suspended"))
        else:
            db.execute(update(User).where(User.id == s.user_id).values(is_active=False))
        db.commit()
        assert lid not in ids(search(client, q=t))
        assert client.get(f"{API}/listings/{lid}").status_code == 404


def test_card_shape(client, live):
    t = tag()
    lid = live(title=f"{t} card", colour="Walnut")["id"]
    card = search(client, q=t)["items"][0]
    assert card["id"] == lid and card["material_type"]["slug"] == "plywood"
    assert card["seller"] == {"id": card["seller"]["id"], "business_name": "Leftover Ply Co", "city": "Multan"}
    assert card["image"]["thumb_url"].endswith("_thumb.jpg")
    assert card["distance_km"] is None and card["in_stock"] is True and card["published_at"]


def test_bad_token_is_401_but_no_token_is_fine(client):
    assert client.get(f"{API}/listings").status_code == 200
    r = client.get(f"{API}/listings", headers={"Authorization": "Bearer nonsense"})
    assert r.status_code == 401


# ---------- text ----------

def test_text_matches_title_description_and_material(client, db, live):
    t = tag()
    title = live(title=f"{t} offcut")["id"]
    desc = live(title="Plain sheet", description=f"Clean edges {t}")["id"]
    mdf = live(title=f"{t} board", material_type_id=material_type_id(db, "mdf"))["id"]

    assert set(ids(search(client, q=t))) == {title, desc, mdf}
    assert set(ids(search(client, q=t[:7]))) >= {title, desc, mdf}  # prefix
    assert set(ids(search(client, q=f"{t} plywood"))) == {title, desc}  # word in the material name
    assert ids(search(client, q=f"{t} mdf")) == [mdf]
    assert set(ids(search(client, q=f"the {t}"))) == {title, desc, mdf}  # stop word skipped
    assert search(client, q=f"{t} & | !")["total"] == 3  # operators are ignored, not injected
    assert search(client, q="!!! ???")["total"] == 0


def test_prefix_that_the_stemmer_rewrites_still_matches(client, db, live):
    """'ply' stems to 'pli' in English, which is not a prefix of 'plywood'."""
    t = tag()
    mdf = material_type_id(db, "mdf")
    hit = live(title=f"{t} plywood edge", material_type_id=mdf)["id"]
    live(title=f"{t} board", material_type_id=mdf)
    assert ids(search(client, q=f"{t} ply")) == [hit]
    assert hit in ids(search(client, q=f"{t} plyw"))


def test_best_match_ranks_title_above_description(client, live):
    t = tag()
    in_desc = live(title="Sheet one", description=f"{t}")["id"]
    in_title = live(title=f"{t} sheet")["id"]
    assert ids(search(client, q=t)) == [in_title, in_desc]
    assert ids(search(client, q=t, sort="newest")) == [in_title, in_desc]
    in_desc_newer = live(title="Sheet two", description=f"{t}")["id"]
    assert ids(search(client, q=t))[0] == in_title
    assert ids(search(client, q=t, sort="newest"))[0] == in_desc_newer


# ---------- filters ----------

def test_category_and_material_type(client, db, live):
    t = tag()
    ply = live(title=f"{t} ply")["id"]
    oak = live(title=f"{t} oak", material_type_id=material_type_id(db, "sheesham"))["id"]
    assert ids(search(client, q=t, category="sheet-boards")) == [ply]
    assert ids(search(client, q=t, category="solid-wood")) == [oak]
    assert set(ids(search(client, q=t, category=["sheet-boards", "solid-wood"]))) == {ply, oak}
    assert ids(search(client, q=t, material_type_id=material_type_id(db, "sheesham"))) == [oak]
    assert search(client, q=t, category="no-such-category")["total"] == 0


def test_price_range(client, live):
    t = tag()
    cheap, mid, dear = (live(title=f"{t} {p}", price=p)["id"] for p in (500, 1000, 2000))
    assert set(ids(search(client, q=t, min_price=1000))) == {mid, dear}
    assert set(ids(search(client, q=t, max_price=1000))) == {cheap, mid}
    assert ids(search(client, q=t, min_price=600, max_price=1500)) == [mid]
    r = client.get(f"{API}/listings", params={"min_price": 10, "max_price": 5})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_thickness_uses_tolerance_setting(client, live):
    t = tag()
    by_mm = {mm: live(title=f"{t} {mm}", thickness=mm)["id"] for mm in (16, 17, 18, 19, 20)}
    assert set(ids(search(client, q=t, thickness_mm=18))) == {by_mm[17], by_mm[18], by_mm[19]}


def test_min_length_and_width_either_way_round(client, live):
    t = tag()
    big = live(title=f"{t} big", length=2400, width=1200)["id"]
    narrow = live(title=f"{t} narrow", length=2400, width=300)["id"]
    small = live(title=f"{t} small", length=500, width=400)["id"]
    assert set(ids(search(client, q=t, min_length_mm=1000, min_width_mm=500))) == {big}
    assert set(ids(search(client, q=t, min_length_mm=500, min_width_mm=1000))) == {big}  # rotated
    assert set(ids(search(client, q=t, min_length_mm=450))) == {big, narrow, small}
    assert set(ids(search(client, q=t, min_width_mm=450))) == {big, narrow, small}  # 2400 side covers it
    assert set(ids(search(client, q=t, min_length_mm=1000, min_width_mm=350))) == {big}


def test_grade_colour_finish_delivery(client, live):
    t = tag()
    a = live(title=f"{t} a", grade="A", colour="Dark Walnut", finish="Laminated", delivery_available=True)["id"]
    b = live(title=f"{t} b", grade="B", colour="white", finish="raw", delivery_available=False)["id"]
    c = live(title=f"{t} c", grade="C")["id"]
    assert ids(search(client, q=t, grade="A")) == [a]
    assert set(ids(search(client, q=t, grade=["A", "C"]))) == {a, c}
    assert ids(search(client, q=t, colour="walnut")) == [a]
    assert ids(search(client, q=t, colour="WHI")) == [b]
    assert ids(search(client, q=t, finish="lamin")) == [a]
    assert search(client, q=t, colour="%")["total"] == 0  # LIKE wildcards are literal
    assert ids(search(client, q=t, delivery_available="true")) == [a]
    assert set(ids(search(client, q=t, delivery_available="false"))) == {b, c}
    assert client.get(f"{API}/listings", params={"grade": "Z"}).status_code == 422


# ---------- distance ----------

@pytest.fixture
def spread(client, db, admin):
    """Listings at Multan, 7 km away and in Lahore, from three sellers."""
    t = tag()
    out = {}
    for name, (lat, lng), price in (("multan", MULTAN, 900), ("nearby", NEARBY, 700), ("lahore", LAHORE, 500)):
        s = make_actor(client, db, "seller")
        move_seller(db, s.seller_id, lat, lng)
        out[name] = active_listing(client, s.headers, admin.headers, db, title=f"{t} {name}", price=price)["id"]
    return t, out


def test_radius_and_distance(client, spread):
    t, L = spread
    lat, lng = MULTAN
    body = search(client, q=t, lat=lat, lng=lng, radius_km=50)
    assert set(ids(body)) == {L["multan"], L["nearby"]}
    assert body["origin"] == "query" and "Straight-line" in body["distance_note"]
    km = {i["id"]: i["distance_km"] for i in body["items"]}
    assert km[L["multan"]] == 0.0 and 5 < km[L["nearby"]] < 10
    lahore = search(client, q=t, lat=lat, lng=lng, sort="price_asc")["items"][0]
    assert lahore["id"] == L["lahore"] and 250 < lahore["distance_km"] < 330


def test_sorts(client, spread):
    t, L = spread
    lat, lng = MULTAN
    assert ids(search(client, q=t, lat=lat, lng=lng, sort="nearest")) == [L["multan"], L["nearby"], L["lahore"]]
    assert ids(search(client, q=t, sort="price_asc")) == [L["lahore"], L["nearby"], L["multan"]]
    assert ids(search(client, q=t, sort="price_desc")) == [L["multan"], L["nearby"], L["lahore"]]
    assert ids(search(client, q=t, sort="newest")) == [L["lahore"], L["nearby"], L["multan"]]
    # best_match with equal text rank falls back to nearest, then newest
    assert ids(search(client, q=t, lat=lat, lng=lng)) == [L["multan"], L["nearby"], L["lahore"]]
    assert ids(search(client, q=t)) == [L["lahore"], L["nearby"], L["multan"]]


def test_buyer_pin_is_the_default_origin(client, db, spread):
    t, L = spread
    buyer = make_actor(client, db, "buyer")
    r = client.put(f"{API}/me/preferences", headers=buyer.headers,
                   json={"location": {"lat": LAHORE[0], "lng": LAHORE[1]}})
    assert r.status_code == 200, r.text
    body = search(client, buyer.headers, q=t, sort="nearest")
    assert body["origin"] == "buyer_pin" and ids(body)[0] == L["lahore"]
    # explicit lat/lng wins over the saved pin
    body = search(client, buyer.headers, q=t, sort="nearest", lat=MULTAN[0], lng=MULTAN[1])
    assert body["origin"] == "query" and ids(body)[0] == L["multan"]


@pytest.mark.parametrize("params", [{"sort": "nearest"}, {"radius_km": 10}])
def test_distance_needs_an_origin(client, db, params):
    buyer = make_actor(client, db, "buyer")  # no saved pin
    for headers in ({}, buyer.headers):
        r = client.get(f"{API}/listings", params=params, headers=headers)
        assert r.status_code == 422 and r.json()["error"]["code"] == "LOCATION_REQUIRED"


def test_lat_needs_lng(client):
    assert client.get(f"{API}/listings", params={"lat": 30}).status_code == 422
    assert client.get(f"{API}/listings", params={"lat": 91, "lng": 0}).status_code == 422
    assert client.get(f"{API}/listings", params={"unknown": 1}).status_code == 422


# ---------- pagination ----------

def test_pagination(client, live):
    t = tag()
    made = [live(title=f"{t} {i}", price=100 + i)["id"] for i in range(5)]
    first = search(client, q=t, sort="price_asc", limit=2)
    second = search(client, q=t, sort="price_asc", limit=2, offset=2)
    last = search(client, q=t, sort="price_asc", limit=2, offset=4)
    assert first["total"] == 5 and first["limit"] == 2
    assert ids(first) + ids(second) + ids(last) == made
    assert client.get(f"{API}/listings", params={"limit": 101}).status_code == 422


# ---------- detail and view events ----------

def _views(db, listing_id):
    db.expire_all()
    return list(db.scalars(select(ListingEvent).where(ListingEvent.listing_id == listing_id,
                                                      ListingEvent.event_type == "view")
                          .order_by(ListingEvent.id)))


def test_detail_records_views_but_not_the_owners(client, db, seller, live):
    lid = live(title="Detail sheet", description="Two clean faces")["id"]
    r = client.get(f"{API}/listings/{lid}")
    assert r.status_code == 200
    body = r.json()
    assert body["description"] == "Two clean faces" and body["is_own"] is False
    assert body["seller"]["business_name"] == "Leftover Ply Co" and body["seller"]["active_listings"] >= 1
    assert body["weight_kg"] == pytest.approx(1.2 * 0.6 * 0.018 * 600, abs=0.01)
    assert len(body["images"]) == 1 and body["distance_km"] is None
    assert "rejection_reason" not in body and "allowed_actions" not in body

    views = _views(db, lid)
    assert len(views) == 1 and views[0].user_id is None

    buyer = make_actor(client, db, "buyer")
    client.get(f"{API}/listings/{lid}", headers=buyer.headers)
    assert [v.user_id for v in _views(db, lid)] == [None, buyer.user_id]

    own = client.get(f"{API}/listings/{lid}", headers=seller.headers).json()
    assert own["is_own"] is True and len(_views(db, lid)) == 2


def test_detail_hides_non_public_except_from_owner_and_admin(client, db, seller, admin):
    lid = create_listing(client, seller.headers, db)["id"]
    assert client.get(f"{API}/listings/{lid}").status_code == 404
    other = make_actor(client, db, "buyer")
    assert client.get(f"{API}/listings/{lid}", headers=other.headers).status_code == 404
    assert client.get(f"{API}/listings/{lid}", headers=seller.headers).json()["status"] == "draft"
    assert client.get(f"{API}/listings/{lid}", headers=admin.headers).status_code == 200
    assert _views(db, lid) == []
    assert client.get(f"{API}/listings/999999").status_code == 404


def test_detail_distance_and_delivery_radius(client, db, seller, live):
    db.execute(update(SellerProfile).where(SellerProfile.id == seller.seller_id)
               .values(offers_delivery=True, delivery_radius_km=20, delivery_base_fee=300, delivery_fee_per_km=25))
    db.commit()
    lid = live(title="Delivered sheet", delivery_available=True)["id"]
    near = client.get(f"{API}/listings/{lid}", params={"lat": NEARBY[0], "lng": NEARBY[1]}).json()
    assert 5 < near["distance_km"] < 10 and near["within_delivery_radius"] is True
    assert near["seller"]["delivery_base_fee"] == 300 and near["origin"] == "query"
    far = client.get(f"{API}/listings/{lid}", params={"lat": LAHORE[0], "lng": LAHORE[1]}).json()
    assert far["within_delivery_radius"] is False
    assert client.get(f"{API}/listings/{lid}", params={"lat": 30}).status_code == 422
