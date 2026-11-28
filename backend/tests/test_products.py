"""Finished products (phase 13, UC-11, C8, C20). Exit check: only approved products are
visible, and a user without the craftsman capability gets 403."""

from contextlib import contextmanager

import pytest
from sqlalchemy import select, update

from app.core.errors import AppError
from app.core.geo import Pin, haversine_km
from app.models import AdminLog, CraftsmanProfile, Product, SystemSetting, User
from app.schemas.products import SAFETY_NOTE
from app.services import products as product_svc
from tests.actors import PIN, make_actor, skill_category
from tests.helpers import API
from tests.listing_helpers import image_bytes

P = f"{API}/products"


def code(r) -> str:
    return r.json()["error"]["code"]


def body(db, **over) -> dict:
    b = {"category_id": skill_category(db, "shelves"), "title": "Floating shelf", "price": 4500, "quantity": 2,
         "length_mm": 900, "width_mm": 220, "height_mm": 40}
    b.update(over)
    return b


def create(client, headers, db, **over) -> dict:
    r = client.post(P, headers=headers, json=body(db, **over))
    assert r.status_code == 201, r.text
    return r.json()


def photo(client, headers, pid):
    return client.post(f"{P}/{pid}/images", headers=headers,
                       files={"file": ("p.jpg", image_bytes((800, 600)), "image/jpeg")})


def submitted(client, headers, db, **over) -> dict:
    p = create(client, headers, db, **over)
    assert photo(client, headers, p["id"]).status_code == 201
    r = client.post(f"{P}/{p['id']}/submit", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def active(client, headers, admin, db, **over) -> dict:
    p = submitted(client, headers, db, **over)
    r = client.post(f"{API}/admin/products/{p['id']}/approve", headers=admin.headers)
    assert r.status_code == 200, r.text
    return r.json()["product"]


@contextmanager
def whitelist(db, slugs):
    row = db.get(SystemSetting, "product_category_whitelist")
    before = list(row.value)
    row.value = slugs
    db.commit()
    try:
        yield
    finally:
        db.refresh(row)
        row.value = before
        db.commit()


@pytest.fixture
def craftsman(client, db):
    return make_actor(client, db, "craftsman")


@pytest.fixture
def admin(client, db):
    return make_actor(client, db, "admin")


# ---------- exit check: access ----------

def test_only_craftsmen_can_list_products(client, db, craftsman):
    """Without the craftsman capability: 403 on every craftsman route; anonymous: 401."""
    pid = create(client, craftsman.headers, db)["id"]
    assert client.post(P, json=body(db)).status_code == 401

    for role, expected in (("buyer", "CAPABILITY_REQUIRED"), ("seller", "CAPABILITY_REQUIRED"),
                           ("pending_craftsman", "CAPABILITY_PENDING"),
                           ("suspended_craftsman", "PROFILE_SUSPENDED")):
        a = make_actor(client, db, role)
        for r in (client.post(P, headers=a.headers, json=body(db)),
                  client.put(f"{P}/{pid}", headers=a.headers, json=body(db)),
                  client.post(f"{P}/{pid}/submit", headers=a.headers),
                  photo(client, a.headers, pid)):
            assert r.status_code == 403 and code(r) == expected, (role, r.text)
        r = client.get(f"{API}/craftsmen/me/products", headers=a.headers)
        if role == "suspended_craftsman":
            assert r.status_code == 200 and r.json()["total"] == 0  # can still see its own (C24)
        else:
            assert r.status_code == 403 and code(r) == expected

    other = make_actor(client, db, "craftsman")
    r = client.put(f"{P}/{pid}", headers=other.headers, json=body(db))
    assert r.status_code == 403 and code(r) == "NOT_OWNER"
    assert client.get(f"{API}/craftsmen/me/products/{pid}", headers=other.headers).status_code == 403


def test_suspended_craftsman_can_wind_down(client, db, craftsman, admin):
    a = active(client, craftsman.headers, admin, db, title="Wind down one")
    b = active(client, craftsman.headers, admin, db, title="Wind down two")
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == craftsman.craftsman_id)
               .values(status="suspended"))
    db.commit()

    mine = client.get(f"{API}/craftsmen/me/products", headers=craftsman.headers).json()
    assert {p["id"]: p["allowed_actions"] for p in mine["items"]} == {
        a["id"]: ["archive", "mark_sold_out"], b["id"]: ["archive", "mark_sold_out"]}
    assert client.post(f"{P}/{a['id']}/sold-out", headers=craftsman.headers).json()["status"] == "sold_out"
    assert client.post(f"{P}/{b['id']}/archive", headers=craftsman.headers).json()["status"] == "archived"
    r = client.post(f"{P}/{a['id']}/restock", headers=craftsman.headers, json={"quantity": 3})
    assert r.status_code == 403 and code(r) == "PROFILE_SUSPENDED"


# ---------- exit check: visibility ----------

def test_only_approved_products_are_visible(client, db, craftsman, admin):
    draft = create(client, craftsman.headers, db, title="Visibility draft")
    pending = submitted(client, craftsman.headers, db, title="Visibility pending")
    rejected = submitted(client, craftsman.headers, db, title="Visibility rejected")
    client.post(f"{API}/admin/products/{rejected['id']}/reject", headers=admin.headers,
                json={"reason": "Photo is blurry"})
    live = active(client, craftsman.headers, admin, db, title="Visibility live")
    sold = active(client, craftsman.headers, admin, db, title="Visibility sold")
    client.post(f"{P}/{sold['id']}/sold-out", headers=craftsman.headers)

    def ids(**params):
        r = client.get(P, params={"craftsman_id": craftsman.craftsman_id, **params})
        assert r.status_code == 200, r.text
        return {p["id"] for p in r.json()["items"]}

    assert ids() == {live["id"]}
    assert ids(in_stock=False) == {live["id"], sold["id"]}

    stranger = make_actor(client, db, "buyer")
    for p in (draft, pending, rejected):
        assert client.get(f"{P}/{p['id']}").status_code == 404
        assert client.get(f"{P}/{p['id']}", headers=stranger.headers).status_code == 404
        # the owner and admins can preview
        assert client.get(f"{P}/{p['id']}", headers=craftsman.headers).json()["is_own"] is True
        assert client.get(f"{P}/{p['id']}", headers=admin.headers).status_code == 200
    assert client.get(f"{P}/{sold['id']}").json()["in_stock"] is False

    # a suspended craftsman or deactivated account hides every product
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == craftsman.craftsman_id)
               .values(status="suspended"))
    db.commit()
    assert ids() == set() and client.get(f"{P}/{live['id']}").status_code == 404
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == craftsman.craftsman_id)
               .values(status="approved"))
    db.execute(update(User).where(User.id == craftsman.user_id).values(is_active=False))
    db.commit()
    assert ids() == set()


# ---------- lifecycle and moderation ----------

def test_submit_review_reject_edit_approve(client, db, craftsman, admin):
    p = create(client, craftsman.headers, db, title="Lifecycle shelf", weight_kg=2.5)
    assert p["status"] == "draft" and p["missing_for_submit"] == ["photo"]
    assert p["location"] == PIN and p["delivery_available"] is False and p["weight_kg"] == 2.5
    r = client.post(f"{P}/{p['id']}/submit", headers=craftsman.headers)
    assert r.status_code == 422 and code(r) == "PRODUCT_INCOMPLETE" and r.json()["error"]["details"] == {
        "missing": ["photo"]}

    assert photo(client, craftsman.headers, p["id"]).status_code == 201
    p = client.post(f"{P}/{p['id']}/submit", headers=craftsman.headers).json()
    assert p["status"] == "pending_review" and p["submitted_at"] is not None
    later = submitted(client, craftsman.headers, db, title="Lifecycle later")

    q = client.get(f"{API}/admin/products", headers=admin.headers,
                   params={"craftsman_id": craftsman.craftsman_id}).json()
    assert [i["product"]["id"] for i in q["items"]] == [p["id"], later["id"]]  # oldest submission first
    assert q["items"][0]["craftsman"]["display_name"] == "Ustad Workshop"
    q = client.get(f"{API}/admin/products", headers=admin.headers,
                   params={"craftsman_id": craftsman.craftsman_id, "q": "later"}).json()
    assert [i["product"]["id"] for i in q["items"]] == [later["id"]]

    r = client.post(f"{API}/admin/products/{p['id']}/reject", headers=admin.headers, json={"reason": "Too dark"})
    assert r.json()["product"]["status"] == "rejected"
    mine = client.get(f"{API}/craftsmen/me/products/{p['id']}", headers=craftsman.headers).json()
    assert mine["rejection_reason"] == "Too dark" and mine["allowed_actions"] == ["edit", "add_image"]

    edited = client.put(f"{P}/{p['id']}", headers=craftsman.headers, json=body(db, title="Lifecycle shelf v2"))
    assert edited.json()["status"] == "draft"
    p = client.post(f"{P}/{p['id']}/submit", headers=craftsman.headers).json()
    assert p["rejection_reason"] is None

    r = client.post(f"{API}/admin/products/{p['id']}/approve", headers=admin.headers, json={"note": "Good"})
    assert r.status_code == 200 and r.json()["product"]["status"] == "active"
    assert r.json()["product"]["published_at"] is not None
    logs = list(db.scalars(select(AdminLog).where(AdminLog.entity_type == "product", AdminLog.entity_id == p["id"])
                           .order_by(AdminLog.id)))
    assert [(x.action, x.note) for x in logs] == [("product.reject", "Too dark"), ("product.approve", "Good")]
    assert logs[1].data == {"from": "pending_review", "to": "active", "craftsman_id": craftsman.craftsman_id}

    # a price or stock change stays live; a size, category or photo change goes back to review
    r = client.put(f"{P}/{p['id']}", headers=craftsman.headers, json=body(db, title="Lifecycle shelf v2", price=4000))
    assert r.json()["status"] == "active" and r.json()["price"] == 4000
    r = client.put(f"{P}/{p['id']}", headers=craftsman.headers,
                   json=body(db, title="Lifecycle shelf v2", price=4000, height_mm=60))
    assert r.json()["status"] == "pending_review"
    client.post(f"{API}/admin/products/{p['id']}/approve", headers=admin.headers)
    assert photo(client, craftsman.headers, p["id"]).json()["status"] == "pending_review"

    r = client.post(f"{API}/admin/products/{p['id']}/remove", headers=admin.headers, json={"reason": "Duplicate"})
    assert r.json()["product"]["status"] == "archived" and r.json()["product"]["rejection_reason"] == "Duplicate"
    r = client.post(f"{API}/admin/products/{p['id']}/approve", headers=admin.headers)
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"


def test_approve_needs_approved_craftsman_and_photo(client, db, craftsman, admin):
    p = submitted(client, craftsman.headers, db)
    img = p["images"][0]["id"]
    assert client.delete(f"{P}/{p['id']}/images/{img}", headers=craftsman.headers).status_code == 200
    r = client.post(f"{API}/admin/products/{p['id']}/approve", headers=admin.headers)
    assert r.status_code == 422 and code(r) == "PRODUCT_INCOMPLETE"

    photo(client, craftsman.headers, p["id"])
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == craftsman.craftsman_id)
               .values(status="suspended"))
    db.commit()
    r = client.post(f"{API}/admin/products/{p['id']}/approve", headers=admin.headers)
    assert r.status_code == 409 and code(r) == "CRAFTSMAN_NOT_APPROVED"


def test_category_whitelist(client, db, craftsman, admin):
    """C20: only whitelisted categories at create, category change, submit and approve."""
    unlisted = skill_category(db, "zz-not-for-sale")
    r = client.post(P, headers=craftsman.headers, json=body(db, category_id=unlisted))
    assert r.status_code == 422 and code(r) == "PRODUCT_CATEGORY_NOT_ALLOWED"
    r = client.post(P, headers=craftsman.headers, json=body(db, category_id=999999))
    assert r.status_code == 422 and code(r) == "UNKNOWN_CATEGORY"
    cats = [c["slug"] for c in client.get(f"{P}/categories").json()]
    assert "shelves" in cats and "zz-not-for-sale" not in cats

    pending = submitted(client, craftsman.headers, db, title="Whitelist pending")
    draft = create(client, craftsman.headers, db, title="Whitelist draft")
    photo(client, craftsman.headers, draft["id"])
    r = client.put(f"{P}/{draft['id']}", headers=craftsman.headers, json=body(db, category_id=unlisted))
    assert r.status_code == 422 and code(r) == "PRODUCT_CATEGORY_NOT_ALLOWED"

    with whitelist(db, ["tables"]):
        assert [c["slug"] for c in client.get(f"{P}/categories").json()] == ["tables"]
        r = client.post(f"{API}/admin/products/{pending['id']}/approve", headers=admin.headers)
        assert r.status_code == 422 and code(r) == "PRODUCT_CATEGORY_NOT_ALLOWED"
        mine = client.get(f"{API}/craftsmen/me/products/{draft['id']}", headers=craftsman.headers).json()
        assert mine["missing_for_submit"] == ["category"]
        r = client.post(f"{P}/{draft['id']}/submit", headers=craftsman.headers)
        assert r.status_code == 422 and code(r) == "PRODUCT_CATEGORY_NOT_ALLOWED"
        # an edit that keeps the category is still allowed
        r = client.put(f"{P}/{draft['id']}", headers=craftsman.headers, json=body(db, price=100))
        assert r.status_code == 200
    assert client.post(f"{P}/{draft['id']}/submit", headers=craftsman.headers).status_code == 200


# ---------- stock ----------

def test_sold_out_restock_archive_relist(client, db, craftsman, admin):
    p = active(client, craftsman.headers, admin, db)
    p = client.post(f"{P}/{p['id']}/sold-out", headers=craftsman.headers).json()
    assert p["status"] == "sold_out" and p["quantity"] == 0 and "restock" in p["allowed_actions"]
    r = client.put(f"{P}/{p['id']}", headers=craftsman.headers, json=body(db))
    assert r.status_code == 409 and code(r) == "PRODUCT_NOT_EDITABLE"

    p = client.post(f"{P}/{p['id']}/restock", headers=craftsman.headers, json={"quantity": 4}).json()
    assert p["status"] == "active" and p["quantity"] == 4  # no new review
    p = client.post(f"{P}/{p['id']}/archive", headers=craftsman.headers).json()
    assert p["status"] == "archived"
    r = client.post(f"{P}/{p['id']}/restock", headers=craftsman.headers, json={"quantity": 1})
    assert r.status_code == 409 and code(r) == "ILLEGAL_TRANSITION"
    p = client.post(f"{P}/{p['id']}/relist", headers=craftsman.headers).json()
    assert p["status"] == "draft"


def test_take_and_restore_stock(client, db, craftsman, admin):
    pid = active(client, craftsman.headers, admin, db)["id"]
    product = db.get(Product, pid, with_for_update=True)
    with pytest.raises(AppError) as exc:
        product_svc.take_stock(db, product, 3)
    assert exc.value.code.code == "CONFLICT"
    product_svc.take_stock(db, product, 2)
    assert product.quantity == 0 and product.status == "sold_out"
    product_svc.restore_stock(db, product, 1)
    assert product.status == "active" and product.quantity == 1
    db.commit()


# ---------- search and detail ----------

def test_search_filters_and_detail(client, db, craftsman, admin):
    shelf = active(client, craftsman.headers, admin, db, title="Zebrawood floating shelf", price=4500)
    table = active(client, craftsman.headers, admin, db, title="Zebrawood side table", price=9500,
                   category_id=skill_category(db, "tables"), delivery_available=True)

    def ids(**params):
        r = client.get(P, params={"craftsman_id": craftsman.craftsman_id, **params})
        assert r.status_code == 200, r.text
        return [p["id"] for p in r.json()["items"]]

    assert set(ids(q="zebra")) == {shelf["id"], table["id"]}  # prefix match
    assert ids(q="zebra shelf") == [shelf["id"]]
    assert ids(q="tables") == [table["id"]]  # the category name matches too
    assert ids(category="tables") == [table["id"]]
    assert ids(min_price=5000) == [table["id"]] and ids(max_price=5000) == [shelf["id"]]
    assert ids(delivery_available=True) == [table["id"]]
    assert ids(sort="price_desc") == [table["id"], shelf["id"]]
    assert ids(q="!!!") == []

    here = {"lat": 30.20, "lng": 71.47}
    page = client.get(P, params={"craftsman_id": craftsman.craftsman_id, "sort": "nearest", **here}).json()
    km = haversine_km(Pin(**PIN), Pin(**here))
    card = page["items"][0]
    assert page["origin"] == "query" and page["safety_note"] == SAFETY_NOTE
    assert abs(card["distance_km"] - km) < 0.5 and "location" not in card
    assert card["craftsman"]["display_name"] == "Ustad Workshop" and card["image"] is not None
    r = client.get(P, params={"sort": "nearest"})
    assert r.status_code == 422 and code(r) == "LOCATION_REQUIRED"
    assert ids(radius_km=1, **here) == []

    d = client.get(f"{P}/{table['id']}", params=here).json()
    assert d["safety_note"] == SAFETY_NOTE and d["is_own"] is False and "location" not in d
    assert d["craftsman"]["active_products"] == 2 and len(d["images"]) == 1
    assert d["within_delivery_radius"] is False  # the craftsman does not offer delivery
    assert client.get(f"{P}/{table['id']}", headers=craftsman.headers).json()["is_own"] is True
