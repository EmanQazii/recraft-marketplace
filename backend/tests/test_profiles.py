from sqlalchemy import update

from app.models import Image, PortfolioItem, SellerProfile
from tests.actors import PIN, make_actor, skill_category
from tests.helpers import API, auth_header, register
from tests.listing_helpers import active_listing, create_listing


def _user(client):
    return auth_header(register(client)["tokens"])


def test_seller_create_get_update(client):
    h = _user(client)
    assert client.get(f"{API}/sellers/me", headers=h).json()["error"]["code"] == "PROFILE_NOT_FOUND"

    r = client.post(f"{API}/sellers/me", headers=h, json={
        "business_name": "  Ali   Timber ", "location": PIN, "offers_delivery": True,
        "delivery_radius_km": 15, "delivery_base_fee": 300, "delivery_fee_per_km": 25,
    })
    assert r.status_code == 201
    out = r.json()
    assert out["status"] == "draft" and out["business_name"] == "Ali Timber"
    assert abs(out["location"]["lat"] - PIN["lat"]) < 1e-6
    assert out["missing_for_approval"] == []

    r = client.put(f"{API}/sellers/me", headers=h, json={"business_name": "Ali Timber 2"})
    assert r.json()["business_name"] == "Ali Timber 2"
    assert r.json()["location"] is None and r.json()["missing_for_approval"] == ["location"]

    assert client.post(f"{API}/sellers/me", headers=h, json={"business_name": "Again"}).status_code == 409


def test_seller_submit_flow(client, db):
    h = _user(client)
    client.post(f"{API}/sellers/me", headers=h, json={"business_name": "No Pin Yet"})
    r = client.post(f"{API}/sellers/me/submit", headers=h)
    assert r.status_code == 422
    assert r.json()["error"] == {"code": "PROFILE_INCOMPLETE", "message": r.json()["error"]["message"],
                                 "details": {"missing": ["location"]}}

    client.put(f"{API}/sellers/me", headers=h, json={"business_name": "Has Pin", "location": PIN})
    r = client.post(f"{API}/sellers/me/submit", headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "pending" and r.json()["submitted_at"]

    # Submitting again while pending is an illegal transition.
    r = client.post(f"{API}/sellers/me/submit", headers=h)
    assert r.status_code == 409 and r.json()["error"]["details"] == {"from": "pending", "to": "pending"}

    # A rejected profile can be fixed and resubmitted.
    pid = client.get(f"{API}/sellers/me", headers=h).json()["id"]
    db.execute(update(SellerProfile).where(SellerProfile.id == pid)
               .values(status="rejected", rejection_reason="Blurry pin"))
    db.commit()
    assert client.get(f"{API}/sellers/me", headers=h).json()["rejection_reason"] == "Blurry pin"
    r = client.post(f"{API}/sellers/me/submit", headers=h)
    assert r.json()["status"] == "pending" and r.json()["rejection_reason"] is None


def test_craftsman_skills_and_validation(client, db):
    h = _user(client)
    cat = skill_category(db, "tables")
    r = client.post(f"{API}/craftsmen/me", headers=h, json={
        "display_name": "Karim Woodworks", "location": PIN, "skill_category_ids": [cat, cat], "bio": "20 years",
    })
    assert r.status_code == 201
    assert r.json()["skill_category_ids"] == [cat] and r.json()["is_available"] is True

    r = client.put(f"{API}/craftsmen/me", headers=h, json={"display_name": "Karim", "skill_category_ids": [999999]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "UNKNOWN_CATEGORY"
    # The failed update changed nothing.
    assert client.get(f"{API}/craftsmen/me", headers=h).json()["display_name"] == "Karim Woodworks"


def test_craftsman_submit_needs_skills_pin_and_portfolio_photo(client, db):
    """C2: approval needs a skill list, a workshop pin and a portfolio item with photos."""
    h = _user(client)
    r = client.post(f"{API}/craftsmen/me", headers=h, json={"display_name": "New Maker"})
    pid = r.json()["id"]
    assert set(r.json()["missing_for_approval"]) == {"location", "skills", "portfolio_item_with_photo"}

    client.put(f"{API}/craftsmen/me", headers=h, json={
        "display_name": "New Maker", "location": PIN, "skill_category_ids": [skill_category(db)]})
    r = client.post(f"{API}/craftsmen/me/submit", headers=h)
    assert r.json()["error"]["details"]["missing"] == ["portfolio_item_with_photo"]

    # A portfolio item without a photo is not enough (portfolio endpoints arrive in phase 12).
    item = PortfolioItem(craftsman_id=pid, title="Bookshelf")
    db.add(item)
    db.commit()
    assert client.post(f"{API}/craftsmen/me/submit", headers=h).status_code == 422

    db.add(Image(portfolio_item_id=item.id, storage_key=f"p/{item.id}.jpg", thumb_key=f"p/{item.id}_t.jpg",
                 content_type="image/jpeg", size_bytes=100, width=10, height=10, is_primary=True))
    db.commit()
    r = client.post(f"{API}/craftsmen/me/submit", headers=h)
    assert r.status_code == 200 and r.json()["status"] == "pending"


def test_profiles_require_auth(client):
    assert client.get(f"{API}/sellers/me").status_code == 401
    assert client.post(f"{API}/craftsmen/me", json={"display_name": "X Y"}).status_code == 401


def test_one_person_can_hold_both_profiles(client, db):
    h = _user(client)
    assert client.post(f"{API}/sellers/me", headers=h, json={"business_name": "Both Co"}).status_code == 201
    assert client.post(f"{API}/craftsmen/me", headers=h, json={"display_name": "Both Maker"}).status_code == 201
    caps = client.get(f"{API}/me/capabilities", headers=h).json()
    assert caps["seller"]["status"] == "draft" and caps["craftsman"]["status"] == "draft"
    assert caps["features"]["list_material"]["reason"].startswith("Finish your seller profile")


LAHORE = {"lat": 31.5204, "lng": 74.3587}


def test_moving_the_pickup_point_moves_the_listings(client, db):
    seller, other, admin = (make_actor(client, db, r) for r in ("seller", "seller", "admin"))
    live = active_listing(client, seller.headers, admin.headers, db)
    draft = create_listing(client, seller.headers, db)
    theirs = create_listing(client, other.headers, db)

    def listing(actor, listing_id):
        return client.get(f"{API}/sellers/me/listings/{listing_id}", headers=actor.headers).json()

    # Saving the profile without moving leaves the listings untouched.
    body = {"business_name": "Leftover Ply Co", "location": PIN, "city": "Multan"}
    assert client.put(f"{API}/sellers/me", headers=seller.headers, json=body).status_code == 200
    assert listing(seller, live["id"])["updated_at"] == live["updated_at"]

    r = client.put(f"{API}/sellers/me", headers=seller.headers, json={**body, "location": LAHORE, "city": "Lahore"})
    assert r.status_code == 200 and r.json()["status"] == "approved"
    for listing_id, status in ((live["id"], "active"), (draft["id"], "draft")):
        out = listing(seller, listing_id)
        assert abs(out["location"]["lat"] - LAHORE["lat"]) < 1e-6 and out["status"] == status
    assert abs(listing(other, theirs["id"])["location"]["lat"] - PIN["lat"]) < 1e-6


def test_moving_the_workshop_moves_the_products(client, db):
    craftsman = make_actor(client, db, "craftsman")
    product = client.post(f"{API}/products", headers=craftsman.headers, json={
        "category_id": skill_category(db, "shelves"), "title": "Floating shelf", "price": 4500, "quantity": 2,
        "length_mm": 900, "width_mm": 220, "height_mm": 40}).json()
    r = client.put(f"{API}/craftsmen/me", headers=craftsman.headers, json={
        "display_name": "Ustad Workshop", "location": LAHORE, "skill_category_ids": [skill_category(db)]})
    assert r.status_code == 200 and r.json()["status"] == "approved"
    out = client.get(f"{API}/craftsmen/me/products/{product['id']}", headers=craftsman.headers).json()
    assert abs(out["location"]["lat"] - LAHORE["lat"]) < 1e-6
