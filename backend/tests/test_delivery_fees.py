"""Delivery fees (phase 16, task 5.3, C25, C26, O6): the platform transport formula, its
settings, and the per-method estimate shown before ordering."""

import pytest
from sqlalchemy import update

from app.engine.transport import RulesError, TransportClass, TransportRules, classify, estimate, parse_classes
from app.models import SellerProfile
from app.services.delivery import rules
from tests.actors import make_actor
from tests.helpers import API
from tests.test_order_flow import admin, placed, sellers  # noqa: F401 (fixtures)
from tests.test_orders import NEAR, cheap, code

ESTIMATE = f"{API}/delivery/estimate"
RULES = TransportRules(
    classes=(TransportClass("bike", 30, 1200, 150, 20), TransportClass("rickshaw", 500, 2500, 400, 35),
             TransportClass("pickup", 1500, 3700, 1200, 60), TransportClass("truck", None, None, 3500, 120)),
    loading_fee_per_100kg=100, long_distance_km=25, long_distance_percent=20, round_to=10)
SEEDED = [
    {"class": "motorbike", "max_kg": 30, "max_length_mm": 1200, "base_fee": 150, "per_km": 20},
    {"class": "loader_rickshaw", "max_kg": 500, "max_length_mm": 2500, "base_fee": 400, "per_km": 35},
    {"class": "pickup", "max_kg": 1500, "max_length_mm": 3700, "base_fee": 1200, "per_km": 60},
    {"class": "truck", "max_kg": None, "max_length_mm": None, "base_fee": 3500, "per_km": 120},
]


# ---------- the formula ----------

@pytest.mark.parametrize(("kg", "mm", "expected"), [
    (10, 1000, "bike"), (30, 1200, "bike"),  # limits are inclusive
    (10, 1220, "rickshaw"),  # too long for the bike, however light
    (31, 600, "rickshaw"), (500, 2440, "rickshaw"), (501, 2440, "pickup"),
    (200, 3000, "pickup"), (1600, 1000, "truck"), (5, 4000, "truck"), (5, None, "bike"),
])
def test_class_is_the_smallest_vehicle_that_fits(kg, mm, expected):
    assert classify(RULES, kg, mm).name == expected


def test_fee_is_base_plus_distance_rounded():
    e = estimate(RULES, 20, 4.26, 1000)
    assert e.transport_class == "bike" and e.fee == 240  # 150 + 20 x 4.26 = 235.2 -> 240
    assert e.breakdown == {"base_fee": 150, "distance_fee": 85, "loading_surcharge": 0, "long_distance_surcharge": 0}
    assert "estimate" in e.reason.lower() or "Estimated" in e.reason


def test_loading_surcharge_for_every_started_100kg_above_the_first():
    assert estimate(RULES, 100, 0, 1000).breakdown["loading_surcharge"] == 0
    assert estimate(RULES, 101, 0, 1000).breakdown["loading_surcharge"] == 100
    e = estimate(RULES, 250, 2, 2000)  # rickshaw: 400 + 70 + 2 x 100
    assert e.transport_class == "rickshaw" and e.fee == 670 and e.breakdown["loading_surcharge"] == 200


def test_long_distance_surcharge_past_the_threshold():
    assert estimate(RULES, 20, 25, 1000).breakdown["long_distance_surcharge"] == 0  # at the threshold: none
    e = estimate(RULES, 20, 30, 1000)  # (150 + 600) x 1.2 = 900
    assert e.fee == 900 and e.breakdown["long_distance_surcharge"] == 150


def test_no_estimate_without_weight_or_pin():
    e = estimate(RULES, None, 5, 1000)
    assert e.fee is None and e.transport_class is None and "weight" in e.reason
    e = estimate(RULES, 20, None, 1000)
    assert e.fee is None and e.transport_class == "bike" and "pin" in e.reason


@pytest.mark.parametrize("raw", [
    None, [], {"class": "x"}, [{"class": "a", "max_kg": None, "max_length_mm": None, "base_fee": 1}],
    [{"class": "a", "max_kg": None, "max_length_mm": None, "base_fee": -1, "per_km": 1}],
    [{"class": "a", "max_kg": None, "max_length_mm": None, "base_fee": 1.5, "per_km": 1}],
    [{"class": "a", "max_kg": None, "max_length_mm": None, "base_fee": True, "per_km": 1}],
    [{"class": " ", "max_kg": None, "max_length_mm": None, "base_fee": 1, "per_km": 1}],
    [{"class": "a", "max_kg": 10, "max_length_mm": None, "base_fee": 1, "per_km": 1}],  # last must take anything
    [{"class": "a", "max_kg": 1, "max_length_mm": 1, "base_fee": 1, "per_km": 1},
     {"class": "a", "max_kg": None, "max_length_mm": None, "base_fee": 1, "per_km": 1}],  # duplicate name
    [{"class": "a", "max_kg": None, "max_length_mm": None, "base_fee": 1, "per_km": 1, "extra": 1}],
])
def test_broken_class_lists_are_refused(raw):
    with pytest.raises(RulesError):
        parse_classes(raw)


def test_seeded_rules(db):
    r = rules(db)
    assert [c.name for c in r.classes] == ["motorbike", "loader_rickshaw", "pickup", "truck"]
    assert (r.loading_fee_per_100kg, r.long_distance_km, r.long_distance_percent, r.round_to) == (100, 25, 20, 10)


def test_admin_edits_are_checked_and_used(client, db, admin, sellers):  # noqa: F811
    url = f"{API}/admin/settings/transport_classes"
    broken = [{"class": "only", "max_kg": 10, "max_length_mm": None, "base_fee": 1, "per_km": 1}]
    r = client.put(url, headers=admin.headers, json={"value": broken})
    assert r.status_code == 422 and code(r) == "SETTING_VALUE_INVALID"
    assert "last class" in r.json()["error"]["details"]["reason"]
    assert client.put(url, headers=admin.headers, json={"value": 5}).status_code == 422
    flat = [{"class": "van", "max_kg": None, "max_length_mm": None, "base_fee": 1000, "per_km": 0}]
    try:
        assert client.put(url, headers=admin.headers, json={"value": flat}).status_code == 200
        listing = cheap(client, db, sellers(), admin)
        r = client.get(ESTIMATE, params={"listing_id": listing["id"], **NEAR})
        option = next(o for o in r.json()["options"] if o["method"] == "platform_arranged")
        assert r.json()["transport_class"] == "van" and option["fee"] == 1000
    finally:
        client.put(url, headers=admin.headers, json={"value": SEEDED})


# ---------- the estimate before ordering (C26) ----------

def _options(r) -> dict:
    return {o["method"]: o for o in r.json()["options"]}


def test_estimate_for_a_listing_with_a_pin(client, db, admin, sellers):  # noqa: F811
    listing = cheap(client, db, sellers(), admin, quantity=5)
    r = client.get(ESTIMATE, params={"listing_id": listing["id"], "quantity": 2, **NEAR})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["has_pin"] is True and 0.5 < out["distance_km"] < 2 and out["longest_mm"] == 1220
    assert out["weight_kg"] > 0 and out["transport_class"] == "loader_rickshaw" and "estimate" in out["note"]
    opts = _options(r)
    assert opts["pickup"] == {"method": "pickup", "available": True, "fee": 0, "reason": "Free: you collect.",
                              "breakdown": None}
    km = out["distance_km"]
    assert opts["seller_delivery"]["available"] and opts["seller_delivery"]["fee"] == 50 + int(10 * km + 0.5)
    assert opts["platform_arranged"]["fee"] == int((400 + 35 * km) / 10 + 0.5) * 10
    assert opts["platform_arranged"]["breakdown"]["base_fee"] == 400


def test_estimate_matches_what_the_order_stores(client, db, admin, placed):  # noqa: F811
    seller, buyer, listing, o = placed(method="platform_arranged", qty=1, quantity=2)
    r = client.get(ESTIMATE, params={"listing_id": listing["id"], **NEAR})
    assert _options(r)["platform_arranged"]["fee"] == o["suggested_fee"]
    assert r.json()["transport_class"] == o["transport_class"]


def test_without_a_pin_the_page_asks_for_one(client, db, admin, sellers):  # noqa: F811
    listing = cheap(client, db, sellers(), admin)
    r = client.get(ESTIMATE, params={"listing_id": listing["id"]})
    out = r.json()
    assert r.status_code == 200 and out["has_pin"] is False and out["distance_km"] is None
    opts = _options(r)
    assert opts["pickup"]["available"] and not opts["seller_delivery"]["available"]
    assert opts["platform_arranged"]["fee"] is None and "location pin" in opts["platform_arranged"]["reason"]


def test_signed_in_buyer_uses_the_saved_pin(client, db, admin, sellers):  # noqa: F811
    listing = cheap(client, db, sellers(), admin)
    buyer = make_actor(client, db, "buyer")
    assert client.put(f"{API}/me/preferences", headers=buyer.headers, json={"location": NEAR}).status_code == 200
    r = client.get(ESTIMATE, params={"listing_id": listing["id"]}, headers=buyer.headers)
    assert r.json()["has_pin"] is True and r.json()["distance_km"] is not None


def test_seller_delivery_shows_why_it_is_not_offered(client, db, admin, sellers):  # noqa: F811
    seller = sellers(delivers=False)
    listing = cheap(client, db, seller, admin)
    opts = _options(client.get(ESTIMATE, params={"listing_id": listing["id"], **NEAR}))
    assert opts["seller_delivery"]["available"] is False
    assert "does not offer delivery" in opts["seller_delivery"]["reason"]
    assert opts["platform_arranged"]["available"] is True  # the platform can still arrange it
    db.execute(update(SellerProfile).where(SellerProfile.id == seller.seller_id).values(offers_delivery=True,
                                                                                         delivery_radius_km=1))
    db.commit()
    far = {"lat": NEAR["lat"] + 0.1, "lng": NEAR["lng"]}  # about 11 km
    opts = _options(client.get(ESTIMATE, params={"listing_id": listing["id"], **far}))
    assert "delivers only within 1 km" in opts["seller_delivery"]["reason"]


def test_estimate_for_a_product(client, db, admin):  # noqa: F811
    from tests.actors import skill_category
    from tests.listing_helpers import image_bytes

    craftsman = make_actor(client, db, "craftsman")
    pid = client.post(f"{API}/products", headers=craftsman.headers, json={
        "category_id": skill_category(db, "shelves"), "title": "Estimate shelf", "price": 3000, "quantity": 3,
        "weight_kg": 12, "length_mm": 900, "width_mm": 250, "height_mm": 40}).json()["id"]
    client.post(f"{API}/products/{pid}/images", headers=craftsman.headers,
                files={"file": ("p.jpg", image_bytes((800, 600)), "image/jpeg")})
    client.post(f"{API}/products/{pid}/submit", headers=craftsman.headers)
    assert client.get(ESTIMATE, params={"product_id": pid, **NEAR}).status_code == 404  # not live yet
    client.post(f"{API}/admin/products/{pid}/approve", headers=admin.headers)
    out = client.get(ESTIMATE, params={"product_id": pid, "quantity": 2, **NEAR}).json()
    assert out["weight_kg"] == 24 and out["longest_mm"] == 900 and out["transport_class"] == "motorbike"


def test_estimate_input_checks(client, db, admin, sellers):  # noqa: F811
    listing = cheap(client, db, sellers(), admin)
    assert client.get(ESTIMATE).status_code == 422
    assert client.get(ESTIMATE, params={"listing_id": listing["id"], "product_id": 1}).status_code == 422
    assert client.get(ESTIMATE, params={"listing_id": listing["id"], "lat": 30.1}).status_code == 422
    assert client.get(ESTIMATE, params={"listing_id": listing["id"], "quantity": 0}).status_code == 422
    assert client.get(ESTIMATE, params={"listing_id": 999999}).status_code == 404


def test_seller_delivery_orders_record_the_transport_class(client, db, placed):  # noqa: F811
    _, _, _, o = placed(method="seller_delivery")
    assert o["transport_class"] == "loader_rickshaw" and o["transport"] is None
    _, _, _, pickup = placed()
    assert pickup["transport_class"] is None
