"""Listings (phase 5): create and edit, the status flow (1.4), images (1.5), my listings and
ownership (2.5), and capability rules for creating and winding down listings."""

import pytest
from PIL import Image as PILImage
from sqlalchemy import select

from app.models import Image, Listing, ListingEvent
from app.services import listings as svc
from tests.actors import PIN, make_actor
from tests.helpers import API
from tests.listing_helpers import (
    active_listing,
    create_listing,
    fetch,
    image_bytes,
    listing_body,
    submitted_listing,
    upload,
)


@pytest.fixture
def seller(client, db):
    return make_actor(client, db, "seller")


@pytest.fixture
def admin(client, db):
    return make_actor(client, db, "admin")


def _status(client, h, lid):
    return client.get(f"{API}/sellers/me/listings/{lid}", headers=h).json()["status"]


# ---------- create and edit ----------

def test_create_draft_with_units(client, db, seller):
    r = client.post(f"{API}/listings", headers=seller.headers, json=listing_body(
        db, length="8", width="4", size_unit="ft", thickness="3/4", thickness_unit="in",
        title="  Ply   sheet ", colour=" ", weight_override_kg=None))
    assert r.status_code == 201, r.text
    out = r.json()
    assert (out["length_mm"], out["width_mm"], out["thickness_mm"]) == (2438, 1219, 19)
    assert out["status"] == "draft" and out["title"] == "Ply sheet" and out["colour"] is None
    assert out["material_type"]["slug"] == "plywood" and out["material_type"]["category_slug"] == "sheet-boards"
    assert abs(out["location"]["lat"] - PIN["lat"]) < 1e-6  # copied from the seller pickup pin
    assert out["missing_for_submit"] == ["photo"]
    assert out["allowed_actions"] == ["edit", "add_image", "submit"]
    # 2.438 x 1.219 x 0.019 m3 x 600 kg/m3
    assert out["weight_kg"] == pytest.approx(33.88, abs=0.01)
    assert out["delivery_available"] is False  # seller profile does not offer delivery


def test_value_with_own_unit_and_validation(client, db, seller):
    out = create_listing(client, seller.headers, db, length="8 ft", width="1220", thickness="18mm",
                         weight_override_kg=12.5)
    assert (out["length_mm"], out["width_mm"], out["thickness_mm"]) == (2438, 1220, 18)
    assert out["weight_kg"] == 12.5

    for bad in ({"length": "lots"}, {"thickness": 900}, {"grade": "D"}, {"quantity": 0}, {"price": -1},
                {"length": 20, "size_unit": "ft"}):
        r = client.post(f"{API}/listings", headers=seller.headers, json=listing_body(db, **bad))
        assert r.status_code == 422, bad
    r = client.post(f"{API}/listings", headers=seller.headers, json=listing_body(db, material_type_id=999999))
    assert r.status_code == 422 and r.json()["error"]["code"] == "UNKNOWN_MATERIAL_TYPE"


def test_input_schema_has_no_mm_fields():
    from app.main import app

    props = app.openapi()["components"]["schemas"]["ListingIn"]["properties"]
    assert "length" in props and "length_mm" not in props


# ---------- status flow (1.4) ----------

def test_full_flow(client, db, seller, admin):
    lid = create_listing(client, seller.headers, db)["id"]
    r = client.post(f"{API}/listings/{lid}/submit", headers=seller.headers)
    assert r.status_code == 422 and r.json()["error"]["details"] == {"missing": ["photo"]}

    assert upload(client, seller.headers, lid).status_code == 201
    r = client.post(f"{API}/listings/{lid}/submit", headers=seller.headers)
    assert r.json()["status"] == "pending_review" and r.json()["submitted_at"]
    assert r.json()["allowed_actions"] == ["edit", "add_image"]

    r = client.post(f"{API}/admin/listings/{lid}/approve", headers=admin.headers)
    assert r.json()["listing"]["status"] == "active" and r.json()["listing"]["published_at"]

    r = client.post(f"{API}/listings/{lid}/sold-out", headers=seller.headers)
    assert r.json()["status"] == "sold_out" and r.json()["quantity"] == 0
    assert r.json()["allowed_actions"] == []

    events = db.scalars(select(ListingEvent.to_status).where(
        ListingEvent.listing_id == lid, ListingEvent.event_type == "status_change").order_by(ListingEvent.id))
    assert list(events) == ["pending_review", "active", "sold_out"]


def test_archive_and_relist(client, db, seller, admin):
    lid = active_listing(client, seller.headers, admin.headers, db)["id"]
    assert client.post(f"{API}/listings/{lid}/archive", headers=seller.headers).json()["status"] == "archived"
    r = client.put(f"{API}/listings/{lid}", headers=seller.headers, json=listing_body(db))
    assert r.status_code == 409 and r.json()["error"]["code"] == "LISTING_NOT_EDITABLE"
    r = client.post(f"{API}/listings/{lid}/relist", headers=seller.headers)
    assert r.json()["status"] == "draft"
    assert client.post(f"{API}/listings/{lid}/submit", headers=seller.headers).json()["status"] == "pending_review"


ILLEGAL = [
    ("draft", "archive"), ("draft", "sold-out"), ("draft", "relist"),
    ("pending_review", "submit"), ("pending_review", "archive"), ("pending_review", "relist"),
    ("active", "submit"), ("active", "relist"),
    ("sold_out", "submit"), ("sold_out", "archive"), ("sold_out", "relist"), ("sold_out", "sold-out"),
    ("archived", "submit"), ("archived", "archive"), ("archived", "sold-out"),
]


@pytest.mark.parametrize(("state", "action"), ILLEGAL)
def test_illegal_moves_return_409(client, db, seller, admin, state, action):
    if state == "draft":
        lid = create_listing(client, seller.headers, db)["id"]
    elif state == "pending_review":
        lid = submitted_listing(client, seller.headers, db)["id"]
    else:
        lid = active_listing(client, seller.headers, admin.headers, db)["id"]
        if state == "sold_out":
            client.post(f"{API}/listings/{lid}/sold-out", headers=seller.headers)
        elif state == "archived":
            client.post(f"{API}/listings/{lid}/archive", headers=seller.headers)
    assert _status(client, seller.headers, lid) == state
    r = client.post(f"{API}/listings/{lid}/{action}", headers=seller.headers)
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "ILLEGAL_TRANSITION"
    assert r.json()["error"]["details"]["from"] == state


def test_rejected_edit_returns_to_draft(client, db, seller, admin):
    lid = submitted_listing(client, seller.headers, db)["id"]
    r = client.post(f"{API}/admin/listings/{lid}/reject", headers=admin.headers, json={"reason": "Photo is blurry"})
    assert r.json()["listing"]["status"] == "rejected"
    mine = client.get(f"{API}/sellers/me/listings/{lid}", headers=seller.headers).json()
    assert mine["rejection_reason"] == "Photo is blurry" and mine["missing_for_submit"] == []
    # Resubmitting needs an edit first (rejected -> draft -> pending_review).
    assert client.post(f"{API}/listings/{lid}/submit", headers=seller.headers).status_code == 409
    r = client.put(f"{API}/listings/{lid}", headers=seller.headers, json=listing_body(db, price=1000))
    assert r.json()["status"] == "draft"
    r = client.post(f"{API}/listings/{lid}/submit", headers=seller.headers)
    assert r.json()["status"] == "pending_review" and r.json()["rejection_reason"] is None


@pytest.mark.parametrize(("change", "back_to_review"), [
    ({"price": 900}, False), ({"quantity": 5}, False), ({"title": "New title here"}, False),
    ({"description": "Clean edges"}, False), ({"colour": "brown"}, False),
    ({"thickness": 12}, True), ({"length": 1300}, True), ({"width": 500}, True), ({"grade": "A"}, True),
    ({"length": 1200, "size_unit": "mm"}, False),  # same value, nothing changed
])
def test_matching_field_change_on_active(client, db, seller, admin, change, back_to_review):
    lid = active_listing(client, seller.headers, admin.headers, db)["id"]
    r = client.put(f"{API}/listings/{lid}", headers=seller.headers, json=listing_body(db, **change))
    assert r.status_code == 200
    assert r.json()["status"] == ("pending_review" if back_to_review else "active")


def test_material_type_change_and_photo_change_on_active(client, db, seller, admin):
    from tests.listing_helpers import material_type_id

    lid = active_listing(client, seller.headers, admin.headers, db)["id"]
    r = client.put(f"{API}/listings/{lid}", headers=seller.headers,
                   json=listing_body(db, material_type_id=material_type_id(db, "blockboard")))
    assert r.json()["status"] == "pending_review"

    lid = active_listing(client, seller.headers, admin.headers, db)["id"]
    assert upload(client, seller.headers, lid).json()["status"] == "pending_review"
    edit = db.scalars(select(ListingEvent).where(ListingEvent.listing_id == lid,
                                                 ListingEvent.to_status == "pending_review")
                      .order_by(ListingEvent.id.desc())).first()
    assert edit.data["fields"] == ["photos"]


def test_edit_event_records_changes(client, db, seller):
    lid = create_listing(client, seller.headers, db)["id"]
    client.put(f"{API}/listings/{lid}", headers=seller.headers, json=listing_body(db, price=999))
    ev = db.scalars(select(ListingEvent).where(ListingEvent.listing_id == lid,
                                               ListingEvent.event_type == "edit")).one()
    assert ev.data == {"changes": {"price": {"old": 1100, "new": 999}}}


# ---------- stock helpers (used by orders in phase 15) ----------

def test_stock_take_and_restore(client, db, seller, admin):
    lid = active_listing(client, seller.headers, admin.headers, db, quantity=2)["id"]
    listing = db.get(Listing, lid, with_for_update=True)
    svc.take_stock(db, listing, 2, None)
    assert listing.status == "sold_out" and listing.quantity == 0
    svc.restore_stock(db, listing, 1, None)
    assert listing.status == "active" and listing.quantity == 1
    db.commit()

    # An archived listing keeps its status when stock comes back.
    client.post(f"{API}/listings/{lid}/archive", headers=seller.headers)
    db.expire_all()
    listing = db.get(Listing, lid, with_for_update=True)
    svc.restore_stock(db, listing, 3, None)
    assert listing.status == "archived" and listing.quantity == 4
    db.rollback()


# ---------- images (1.5) ----------

def test_upload_resizes_and_serves(client, db, seller):
    lid = create_listing(client, seller.headers, db)["id"]
    r = upload(client, seller.headers, lid, image_bytes((3200, 1600)))
    assert r.status_code == 201, r.text
    img = r.json()["images"][0]
    assert img["is_primary"] is True  # the first photo becomes primary
    assert (img["width"], img["height"]) == (1600, 800) and img["content_type"] == "image/jpeg"

    main, thumb = fetch(client, img["url"]), fetch(client, img["thumb_url"])
    assert main.status_code == 200 and thumb.status_code == 200
    from io import BytesIO
    assert PILImage.open(BytesIO(thumb.content)).size == (400, 200)


def test_png_with_transparency_and_webp(client, db, seller):
    lid = create_listing(client, seller.headers, db)["id"]
    png = image_bytes((300, 300), fmt="PNG", mode="RGBA", color=(0, 0, 0, 0))
    r = upload(client, seller.headers, lid, png, filename="a.png", content_type="image/png")
    assert r.status_code == 201 and r.json()["images"][0]["content_type"] == "image/jpeg"
    r = upload(client, seller.headers, lid, image_bytes((50, 40), fmt="WEBP"), filename="b.webp")
    assert r.status_code == 201 and len(r.json()["images"]) == 2


def test_second_primary_rejected_and_switch(client, db, seller):
    lid = create_listing(client, seller.headers, db)["id"]
    first = upload(client, seller.headers, lid, is_primary=True).json()["images"][0]
    r = upload(client, seller.headers, lid, is_primary=True)
    assert r.status_code == 409 and r.json()["error"]["code"] == "PRIMARY_IMAGE_EXISTS"
    imgs = upload(client, seller.headers, lid).json()["images"]
    assert [i["is_primary"] for i in imgs] == [True, False]

    second = imgs[1]["id"]
    r = client.post(f"{API}/listings/{lid}/images/{second}/primary", headers=seller.headers)
    assert [(i["id"], i["is_primary"]) for i in r.json()["images"]] == [(first["id"], False), (second, True)]

    # Deleting the primary promotes the next photo and removes the files.
    r = client.delete(f"{API}/listings/{lid}/images/{second}", headers=seller.headers)
    assert [(i["id"], i["is_primary"]) for i in r.json()["images"]] == [(first["id"], True)]
    assert db.get(Image, second) is None


def test_deleted_image_files_are_gone(client, db, seller):
    lid = create_listing(client, seller.headers, db)["id"]
    img = upload(client, seller.headers, lid).json()["images"][0]
    client.delete(f"{API}/listings/{lid}/images/{img['id']}", headers=seller.headers)
    assert fetch(client, img["url"]).status_code == 404
    assert fetch(client, img["thumb_url"]).status_code == 404


@pytest.mark.parametrize(("data", "name", "ctype"), [
    (b"not an image at all", "x.jpg", "image/jpeg"),
    (b"", "empty.jpg", "image/jpeg"),
    (b"GIF89a" + b"\x00" * 20, "x.gif", "image/gif"),
])
def test_bad_files_rejected(client, db, seller, data, name, ctype):
    lid = create_listing(client, seller.headers, db)["id"]
    r = upload(client, seller.headers, lid, data, filename=name, content_type=ctype)
    assert r.status_code == 422 and r.json()["error"]["code"] == "IMAGE_INVALID"


def test_gif_is_rejected_even_if_valid(client, db, seller):
    lid = create_listing(client, seller.headers, db)["id"]
    r = upload(client, seller.headers, lid, image_bytes((10, 10), fmt="GIF", mode="P", color=1), filename="a.gif")
    assert r.status_code == 422 and r.json()["error"]["code"] == "IMAGE_INVALID"


def test_size_and_count_limits(client, db, seller, monkeypatch):
    from app.core.config import get_settings

    lid = create_listing(client, seller.headers, db)["id"]
    monkeypatch.setattr(get_settings(), "image_max_upload_mb", 0)
    r = upload(client, seller.headers, lid)
    assert r.status_code == 413 and r.json()["error"]["code"] == "IMAGE_TOO_LARGE"
    monkeypatch.undo()

    monkeypatch.setattr(get_settings(), "image_max_per_item", 2)
    small = image_bytes((20, 20))
    assert upload(client, seller.headers, lid, small).status_code == 201
    assert upload(client, seller.headers, lid, small).status_code == 201
    r = upload(client, seller.headers, lid, small)
    assert r.status_code == 409 and r.json()["error"]["code"] == "IMAGE_LIMIT_REACHED"


def test_exif_gps_is_stripped(client, db, seller):
    import io

    src = PILImage.new("RGB", (100, 50), (10, 20, 30))
    exif = PILImage.Exif()
    exif[0x0112] = 6  # orientation: rotate 90 degrees
    exif[0x8825] = {2: (30.0, 9.0, 27.0)}  # GPS IFD
    buf = io.BytesIO()
    src.save(buf, "JPEG", exif=exif)

    lid = create_listing(client, seller.headers, db)["id"]
    img = upload(client, seller.headers, lid, buf.getvalue()).json()["images"][0]
    assert (img["width"], img["height"]) == (50, 100)  # turned upright
    stored = PILImage.open(io.BytesIO(fetch(client, img["url"]).content))
    assert not stored.getexif()


# ---------- my listings and ownership (2.5) ----------

def test_my_listings_filter_and_pages(client, db, seller):
    other = make_actor(client, db, "seller")
    a = create_listing(client, seller.headers, db, title="First one")["id"]
    b = submitted_listing(client, seller.headers, db, title="Second one")["id"]
    create_listing(client, other.headers, db)

    r = client.get(f"{API}/sellers/me/listings", headers=seller.headers)
    assert r.json()["total"] == 2 and [x["id"] for x in r.json()["items"]] == [b, a]
    r = client.get(f"{API}/sellers/me/listings", headers=seller.headers, params={"status": "draft"})
    assert [x["id"] for x in r.json()["items"]] == [a]
    r = client.get(f"{API}/sellers/me/listings", headers=seller.headers, params={"limit": 1, "offset": 1})
    assert r.json()["total"] == 2 and [x["id"] for x in r.json()["items"]] == [a]
    assert client.get(f"{API}/sellers/me/listings", headers=seller.headers,
                      params={"status": "gone"}).status_code == 422


def test_seller_b_cannot_touch_seller_a_listing(client, db, seller):
    b = make_actor(client, db, "seller")
    lid = create_listing(client, seller.headers, db)["id"]
    img = upload(client, seller.headers, lid).json()["images"][0]["id"]
    for method, path, kw in [
        ("PUT", f"/listings/{lid}", {"json": listing_body(db)}),
        ("POST", f"/listings/{lid}/submit", {}),
        ("POST", f"/listings/{lid}/archive", {}),
        ("POST", f"/listings/{lid}/sold-out", {}),
        ("POST", f"/listings/{lid}/relist", {}),
        ("POST", f"/listings/{lid}/images", {"files": {"file": ("a.jpg", image_bytes((10, 10)), "image/jpeg")}}),
        ("POST", f"/listings/{lid}/images/{img}/primary", {}),
        ("DELETE", f"/listings/{lid}/images/{img}", {}),
        ("GET", f"/sellers/me/listings/{lid}", {}),
    ]:
        r = client.request(method, f"{API}{path}", headers=b.headers, **kw)
        assert r.status_code == 403 and r.json()["error"]["code"] == "NOT_OWNER", (method, path, r.text)
    assert client.put(f"{API}/listings/999999", headers=b.headers, json=listing_body(db)).status_code == 404


def test_image_of_another_listing_is_not_found(client, db, seller):
    l1 = create_listing(client, seller.headers, db)["id"]
    l2 = create_listing(client, seller.headers, db)["id"]
    img = upload(client, seller.headers, l1).json()["images"][0]["id"]
    assert client.delete(f"{API}/listings/{l2}/images/{img}", headers=seller.headers).status_code == 404


# ---------- capabilities ----------

@pytest.mark.parametrize(("role", "code"), [
    ("buyer", "CAPABILITY_REQUIRED"), ("craftsman", "CAPABILITY_REQUIRED"),
    ("pending_seller", "CAPABILITY_PENDING"), ("suspended_seller", "PROFILE_SUSPENDED"),
    ("admin", "ADMIN_NOT_ALLOWED"),
])
def test_who_cannot_create(client, db, role, code):
    actor = make_actor(client, db, role)
    r = client.post(f"{API}/listings", headers=actor.headers, json=listing_body(db))
    assert r.status_code == 403 and r.json()["error"]["code"] == code
    if role != "admin":
        assert r.json()["error"]["details"]["reason"]


def test_seller_craftsman_can_create(client, db):
    actor = make_actor(client, db, "seller_craftsman")
    assert client.post(f"{API}/listings", headers=actor.headers, json=listing_body(db)).status_code == 201


def test_suspended_seller_can_wind_down(client, db, seller, admin):
    lid = active_listing(client, seller.headers, admin.headers, db)["id"]
    lid2 = active_listing(client, seller.headers, admin.headers, db)["id"]
    r = client.post(f"{API}/admin/profiles/seller/{seller.seller_id}/suspend", headers=admin.headers,
                    json={"reason": "Too many complaints"})
    assert r.status_code == 200

    mine = client.get(f"{API}/sellers/me/listings", headers=seller.headers)
    assert mine.status_code == 200
    assert mine.json()["items"][0]["allowed_actions"] == ["archive", "mark_sold_out"]
    assert client.put(f"{API}/listings/{lid}", headers=seller.headers,
                      json=listing_body(db)).json()["error"]["code"] == "PROFILE_SUSPENDED"
    assert upload(client, seller.headers, lid).json()["error"]["code"] == "PROFILE_SUSPENDED"
    assert client.post(f"{API}/listings/{lid}/archive", headers=seller.headers).json()["status"] == "archived"
    assert client.post(f"{API}/listings/{lid2}/sold-out", headers=seller.headers).json()["status"] == "sold_out"
    assert client.post(f"{API}/listings/{lid}/relist", headers=seller.headers).status_code == 403


def test_material_types_endpoint(client):
    r = client.get(f"{API}/material-types")
    assert r.status_code == 200
    cats = {c["slug"]: c for c in r.json()}
    assert list(cats) == ["sheet-boards", "solid-wood", "tiles", "other"]
    ply = next(t for t in cats["sheet-boards"]["types"] if t["slug"] == "plywood")
    assert ply["density_kg_m3"] == 600 and ply["has_grain"] is True
    assert {t["slug"] for t in cats["solid-wood"]["types"]} >= {"kikar", "sheesham", "deodar"}
