"""Admin listing moderation (2.4, listing part). Exit check for the listing side of phase 4/5:
'Admin logs in and approves a listing', with an admin_logs row in the same transaction."""

import pytest
from sqlalchemy import select, update

from app.models import AdminLog, SellerProfile
from tests.actors import make_actor
from tests.helpers import API
from tests.listing_helpers import active_listing, create_listing, submitted_listing


@pytest.fixture
def seller(client, db):
    return make_actor(client, db, "seller")


@pytest.fixture
def admin(client, db):
    return make_actor(client, db, "admin")


def _log(db, listing_id, action):
    return db.scalars(select(AdminLog).where(AdminLog.entity_type == "listing", AdminLog.entity_id == listing_id,
                                             AdminLog.action == f"listing.{action}")).one()


def test_queue_oldest_first_with_seller(client, db, seller, admin):
    a = submitted_listing(client, seller.headers, db, title="Queue first")["id"]
    b = submitted_listing(client, seller.headers, db, title="Queue second")["id"]
    create_listing(client, seller.headers, db)  # drafts are not in the queue

    r = client.get(f"{API}/admin/listings", headers=admin.headers, params={"seller_id": seller.seller_id})
    assert r.status_code == 200
    items = r.json()["items"]
    assert [i["listing"]["id"] for i in items] == [a, b] and r.json()["total"] == 2
    assert items[0]["seller"]["business_name"] == "Leftover Ply Co" and items[0]["seller"]["status"] == "approved"

    r = client.get(f"{API}/admin/listings", headers=admin.headers,
                   params={"seller_id": seller.seller_id, "q": "second"})
    assert [i["listing"]["id"] for i in r.json()["items"]] == [b]
    r = client.get(f"{API}/admin/listings", headers=admin.headers,
                   params={"seller_id": seller.seller_id, "status": "draft"})
    assert r.json()["total"] == 1


def test_approve_logs_and_shows_events(client, db, seller, admin):
    lid = submitted_listing(client, seller.headers, db)["id"]
    r = client.post(f"{API}/admin/listings/{lid}/approve", headers=admin.headers, json={"note": "Looks good"})
    assert r.status_code == 200
    body = r.json()
    assert body["listing"]["status"] == "active"
    assert [e["to_status"] for e in body["events"]][:2] == ["active", "pending_review"]
    log = _log(db, lid, "approve")
    assert log.admin_id == admin.user_id and log.note == "Looks good"
    assert log.data == {"from": "pending_review", "to": "active", "seller_id": seller.seller_id}

    detail = client.get(f"{API}/admin/listings/{lid}", headers=admin.headers).json()
    assert detail["listing"]["id"] == lid and detail["seller"]["id"] == seller.seller_id


def test_reject_needs_reason(client, db, seller, admin):
    lid = submitted_listing(client, seller.headers, db)["id"]
    assert client.post(f"{API}/admin/listings/{lid}/reject", headers=admin.headers, json={}).status_code == 422
    r = client.post(f"{API}/admin/listings/{lid}/reject", headers=admin.headers, json={"reason": "Wrong category"})
    assert r.json()["listing"]["status"] == "rejected"
    assert r.json()["listing"]["rejection_reason"] == "Wrong category"
    assert _log(db, lid, "reject").note == "Wrong category"


def test_remove_from_active_and_sold_out(client, db, seller, admin):
    lid = active_listing(client, seller.headers, admin.headers, db)["id"]
    r = client.post(f"{API}/admin/listings/{lid}/remove", headers=admin.headers, json={"reason": "Fake photos"})
    assert r.json()["listing"]["status"] == "archived"
    assert client.get(f"{API}/sellers/me/listings/{lid}",
                      headers=seller.headers).json()["rejection_reason"] == "Fake photos"
    r = client.post(f"{API}/admin/listings/{lid}/remove", headers=admin.headers, json={"reason": "Again please"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "ILLEGAL_TRANSITION"

    lid = active_listing(client, seller.headers, admin.headers, db)["id"]
    client.post(f"{API}/listings/{lid}/sold-out", headers=seller.headers)
    r = client.post(f"{API}/admin/listings/{lid}/remove", headers=admin.headers, json={"reason": "Spam listing"})
    assert r.json()["listing"]["status"] == "archived"


@pytest.mark.parametrize("action", ["approve", "reject"])
def test_only_pending_can_be_reviewed(client, db, seller, admin, action):
    lid = create_listing(client, seller.headers, db)["id"]
    r = client.post(f"{API}/admin/listings/{lid}/{action}", headers=admin.headers, json={"reason": "Some reason"})
    assert r.status_code == 409 and r.json()["error"]["details"]["from"] == "draft"
    assert db.scalar(select(AdminLog.id).where(AdminLog.entity_type == "listing", AdminLog.entity_id == lid)) is None


def test_approve_needs_approved_seller(client, db, seller, admin):
    lid = submitted_listing(client, seller.headers, db)["id"]
    db.execute(update(SellerProfile).where(SellerProfile.id == seller.seller_id).values(status="suspended"))
    db.commit()
    r = client.post(f"{API}/admin/listings/{lid}/approve", headers=admin.headers)
    assert r.status_code == 409 and r.json()["error"]["code"] == "SELLER_NOT_APPROVED"


def test_approve_rechecks_photos(client, db, seller, admin):
    listing = submitted_listing(client, seller.headers, db)
    img = listing["images"][0]["id"]
    client.delete(f"{API}/listings/{listing['id']}/images/{img}", headers=seller.headers)
    r = client.post(f"{API}/admin/listings/{listing['id']}/approve", headers=admin.headers)
    assert r.status_code == 422 and r.json()["error"]["details"] == {"missing": ["photo"]}


def test_missing_listing_is_404(client, admin):
    assert client.get(f"{API}/admin/listings/999999", headers=admin.headers).status_code == 404
    r = client.post(f"{API}/admin/listings/999999/approve", headers=admin.headers)
    assert r.status_code == 404
