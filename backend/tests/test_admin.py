"""Phase 4: admin approval queue, profile actions, users, admin log and settings."""

import uuid

import pytest
from sqlalchemy import select, update

from app.models import AdminLog, Image, PortfolioItem, SellerProfile, User
from scripts import create_admin
from tests.actors import PIN, make_actor, skill_category
from tests.helpers import API, auth_header, register


@pytest.fixture
def admin(client, db):
    return make_actor(client, db, "admin")


def _name(prefix: str) -> str:
    return f"{prefix} {uuid.uuid4().hex[:8]}"


def _pending_seller(client, name=None):
    data = register(client)
    h = auth_header(data["tokens"])
    name = name or _name("Seller")
    r = client.post(f"{API}/sellers/me", headers=h, json={"business_name": name, "location": PIN, "city": "Multan"})
    assert client.post(f"{API}/sellers/me/submit", headers=h).status_code == 200
    return h, r.json()["id"], name, data["user"]


def _pending_craftsman(client, db):
    h = auth_header(register(client)["tokens"])
    name = _name("Maker")
    pid = client.post(f"{API}/craftsmen/me", headers=h, json={
        "display_name": name, "location": PIN, "skill_category_ids": [skill_category(db)]}).json()["id"]
    item = PortfolioItem(craftsman_id=pid, title="Shelf")
    db.add(item)
    db.commit()
    db.add(Image(portfolio_item_id=item.id, storage_key=f"p/{item.id}.jpg", thumb_key=f"p/{item.id}_t.jpg",
                 content_type="image/jpeg", size_bytes=100, width=10, height=10, is_primary=True))
    db.commit()
    assert client.post(f"{API}/craftsmen/me/submit", headers=h).status_code == 200
    return h, pid, name


def _caps(client, h):
    return client.get(f"{API}/me/capabilities", headers=h).json()


# ---------- exit check ----------

def test_exit_check_approval_changes_capabilities_and_logs(client, admin):
    h, pid, name, _ = _pending_seller(client)
    assert _caps(client, h)["features"]["list_material"]["allowed"] is False

    queue = client.get(f"{API}/admin/approvals", params={"q": name}, headers=admin.headers).json()
    assert queue["total"] == 1
    item = queue["items"][0]
    assert item["kind"] == "seller" and item["profile_id"] == pid and item["status"] == "pending"

    r = client.post(f"{API}/admin/profiles/seller/{pid}/approve", headers=admin.headers)
    assert r.status_code == 200, r.text
    assert r.json()["profile"]["status"] == "approved" and r.json()["profile"]["reviewed_at"]

    caps = _caps(client, h)
    assert caps["seller"]["active"] is True and caps["features"]["list_material"]["allowed"] is True
    assert "selling" in caps["activity_chips"]

    logs = client.get(f"{API}/admin/logs", params={"entity_type": "seller_profile", "entity_id": pid},
                      headers=admin.headers).json()
    assert logs["total"] == 1
    log = logs["items"][0]
    assert log["action"] == "seller_profile.approve" and log["admin_id"] == admin.user_id
    assert log["data"]["from"] == "pending" and log["data"]["to"] == "approved"

    # No longer in the pending queue.
    assert client.get(f"{API}/admin/approvals", params={"q": name}, headers=admin.headers).json()["total"] == 0


# ---------- profile actions ----------

def test_reject_needs_reason_and_owner_can_resubmit(client, db, admin):
    h, pid, _ = _pending_craftsman(client, db)
    url = f"{API}/admin/profiles/craftsman/{pid}"
    assert client.post(f"{url}/reject", headers=admin.headers).status_code == 422
    assert client.post(f"{url}/reject", json={"reason": "  "}, headers=admin.headers).status_code == 422

    r = client.post(f"{url}/reject", json={"reason": "Portfolio photo is   blurry"}, headers=admin.headers)
    assert r.status_code == 200
    assert r.json()["profile"]["rejection_reason"] == "Portfolio photo is blurry"
    assert r.json()["portfolio_item_count"] == 1

    own = client.get(f"{API}/craftsmen/me", headers=h).json()
    assert own["status"] == "rejected" and own["rejection_reason"] == "Portfolio photo is blurry"
    assert "not approved" in _caps(client, h)["features"]["quote_jobs"]["reason"]

    assert client.post(f"{API}/craftsmen/me/submit", headers=h).json()["status"] == "pending"
    assert client.post(f"{url}/approve", json={"note": "Fixed"}, headers=admin.headers).status_code == 200
    assert _caps(client, h)["craftsman"]["active"] is True


def test_suspend_and_unsuspend(client, admin):
    h, pid, _, _ = _pending_seller(client)
    url = f"{API}/admin/profiles/seller/{pid}"
    # Only an approved profile can be suspended.
    r = client.post(f"{url}/suspend", json={"reason": "Fake stock"}, headers=admin.headers)
    assert r.status_code == 409 and r.json()["error"]["details"] == {"from": "pending", "to": "suspended"}

    client.post(f"{url}/approve", headers=admin.headers)
    assert client.post(f"{url}/suspend", headers=admin.headers).status_code == 422  # reason required
    r = client.post(f"{url}/suspend", json={"reason": "Fake stock photos"}, headers=admin.headers)
    assert r.json()["profile"]["status"] == "suspended"
    assert r.json()["profile"]["suspended_reason"] == "Fake stock photos"
    caps = _caps(client, h)
    assert caps["seller"]["status"] == "suspended" and caps["features"]["list_material"]["allowed"] is False

    r = client.post(f"{url}/unsuspend", headers=admin.headers)
    assert r.json()["profile"]["status"] == "approved" and r.json()["profile"]["suspended_reason"] is None
    assert _caps(client, h)["features"]["list_material"]["allowed"] is True

    actions = [i["action"] for i in client.get(
        f"{API}/admin/logs", params={"entity_type": "seller_profile", "entity_id": pid},
        headers=admin.headers).json()["items"]]
    assert actions == ["seller_profile.unsuspend", "seller_profile.suspend", "seller_profile.approve"]


@pytest.mark.parametrize(("action", "body"), [("approve", None), ("reject", {"reason": "Not good"}),
                                               ("unsuspend", None)])
def test_illegal_moves_on_approved_profile(client, admin, action, body):
    _, pid, _, _ = _pending_seller(client)
    client.post(f"{API}/admin/profiles/seller/{pid}/approve", headers=admin.headers)
    r = client.post(f"{API}/admin/profiles/seller/{pid}/{action}", json=body or {"reason": "Not allowed"},
                    headers=admin.headers)
    assert r.status_code == 409 and r.json()["error"]["code"] == "ILLEGAL_TRANSITION"


def test_approve_rechecks_completeness(client, admin):
    h, pid, name, _ = _pending_seller(client)
    # The owner removes the pin while the profile is pending.
    client.put(f"{API}/sellers/me", headers=h, json={"business_name": name})
    r = client.post(f"{API}/admin/profiles/seller/{pid}/approve", headers=admin.headers)
    assert r.status_code == 422 and r.json()["error"]["details"] == {"missing": ["location"]}
    assert client.get(f"{API}/sellers/me", headers=h).json()["status"] == "pending"


def test_profile_detail_and_not_found(client, admin):
    _, pid, name, user = _pending_seller(client)
    r = client.get(f"{API}/admin/profiles/seller/{pid}", headers=admin.headers).json()
    assert r["kind"] == "seller" and r["profile"]["business_name"] == name
    assert r["owner"]["email"] == user["email"] and r["owner"]["phone"]
    assert abs(r["profile"]["location"]["lat"] - PIN["lat"]) < 1e-6

    assert client.get(f"{API}/admin/profiles/seller/999999", headers=admin.headers).status_code == 404
    assert client.get(f"{API}/admin/profiles/buyer/{pid}", headers=admin.headers).status_code == 422


def test_queue_filters_and_pagination(client, db, admin):
    tag = uuid.uuid4().hex[:8]
    for i in range(3):
        _pending_seller(client, name=f"Queue {tag} {i}")
    page = client.get(f"{API}/admin/approvals", params={"q": tag, "limit": 2}, headers=admin.headers).json()
    assert page["total"] == 3 and len(page["items"]) == 2 and page["limit"] == 2 and page["offset"] == 0
    names = [i["name"] for i in page["items"]]
    assert names == [f"Queue {tag} 0", f"Queue {tag} 1"]  # oldest submission first
    page2 = client.get(f"{API}/admin/approvals", params={"q": tag, "limit": 2, "offset": 2},
                       headers=admin.headers).json()
    assert [i["name"] for i in page2["items"]] == [f"Queue {tag} 2"]

    assert client.get(f"{API}/admin/approvals", params={"q": tag, "kind": "craftsman"},
                      headers=admin.headers).json()["total"] == 0
    _, cid, cname = _pending_craftsman(client, db)
    both = client.get(f"{API}/admin/approvals", params={"q": cname}, headers=admin.headers).json()
    assert both["items"][0]["kind"] == "craftsman" and both["items"][0]["profile_id"] == cid

    # LIKE wildcards in the search are taken literally.
    assert client.get(f"{API}/admin/approvals", params={"q": "%"}, headers=admin.headers).json()["total"] == 0
    assert client.get(f"{API}/admin/approvals", params={"limit": 0}, headers=admin.headers).status_code == 422
    assert client.get(f"{API}/admin/approvals", params={"limit": 101}, headers=admin.headers).status_code == 422


# ---------- users ----------

def test_users_search_and_deactivate(client, admin):
    data = register(client)
    email, uid, tokens = data["user"]["email"], data["user"]["id"], data["tokens"]
    h = auth_header(tokens)

    found = client.get(f"{API}/admin/users", params={"q": email}, headers=admin.headers).json()
    assert found["total"] == 1 and found["items"][0]["id"] == uid
    assert found["items"][0]["is_active"] is True and found["items"][0]["seller_status"] is None

    assert client.post(f"{API}/admin/users/{uid}/deactivate", headers=admin.headers).status_code == 422
    r = client.post(f"{API}/admin/users/{uid}/deactivate", json={"reason": "Spam listings"}, headers=admin.headers)
    assert r.status_code == 200 and r.json()["is_active"] is False

    # Signed out at once: access token, refresh token and login all fail.
    assert client.get(f"{API}/me", headers=h).json()["error"]["code"] == "ACCOUNT_SUSPENDED"
    assert client.post(f"{API}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    login = client.post(f"{API}/auth/login", json={"email": email, "password": "secret-pass-1"})
    assert login.json()["error"]["code"] == "ACCOUNT_SUSPENDED"

    r = client.post(f"{API}/admin/users/{uid}/deactivate", json={"reason": "Again"}, headers=admin.headers)
    assert r.status_code == 409

    assert client.post(f"{API}/admin/users/{uid}/activate", headers=admin.headers).json()["is_active"] is True
    assert client.post(f"{API}/auth/login", json={"email": email, "password": "secret-pass-1"}).status_code == 200

    inactive = client.get(f"{API}/admin/users", params={"q": email, "is_active": False},
                          headers=admin.headers).json()
    assert inactive["total"] == 0
    actions = [i["action"] for i in client.get(f"{API}/admin/logs", params={"entity_type": "user",
               "entity_id": uid}, headers=admin.headers).json()["items"]]
    assert actions == ["user.activate", "user.deactivate"]


def test_admin_cannot_deactivate_self(client, admin):
    r = client.post(f"{API}/admin/users/{admin.user_id}/deactivate", json={"reason": "Oops"},
                    headers=admin.headers)
    assert r.status_code == 409 and r.json()["error"]["code"] == "CANNOT_TARGET_SELF"
    assert client.get(f"{API}/admin/users/999999", headers=admin.headers).status_code == 404


def test_user_row_shows_profile_status(client, admin):
    _, _, _, user = _pending_seller(client)
    r = client.get(f"{API}/admin/users/{user['id']}", headers=admin.headers).json()
    assert r["seller_status"] == "pending" and r["craftsman_status"] is None


# ---------- settings ----------

def test_settings_editor(client, admin):
    url = f"{API}/admin/settings/max_open_requests"
    keys = [s["key"] for s in client.get(f"{API}/admin/settings", headers=admin.headers).json()]
    assert "max_open_requests" in keys and keys == sorted(keys)

    original = client.get(url, headers=admin.headers).json()["value"]
    try:
        r = client.put(url, json={"value": 5}, headers=admin.headers)
        assert r.status_code == 200 and r.json()["value"] == 5
        assert client.get(url, headers=admin.headers).json()["value"] == 5

        for bad, expected in (("5", "string"), (True, "boolean"), (2.5, "number"), (None, "null")):
            r = client.put(url, json={"value": bad}, headers=admin.headers)
            assert r.status_code == 422 and r.json()["error"]["details"]["got"] == expected, bad
        assert client.put(url, json={"value": -1}, headers=admin.headers).status_code == 422

        log = client.get(f"{API}/admin/logs", params={"action": "setting.update"}, headers=admin.headers)
        assert log.json()["items"][0]["data"] == {"key": "max_open_requests", "old": original, "new": 5}
    finally:
        client.put(url, json={"value": original}, headers=admin.headers)

    r = client.put(f"{API}/admin/settings/no_such_key", json={"value": 1}, headers=admin.headers)
    assert r.status_code == 404 and r.json()["error"]["code"] == "SETTING_NOT_FOUND"


def test_setting_bool_keeps_type(client, admin):
    url = f"{API}/admin/settings/savings_verified"
    assert client.get(url, headers=admin.headers).json()["value"] is False
    assert client.put(url, json={"value": 1}, headers=admin.headers).status_code == 422
    assert client.put(url, json={"value": False}, headers=admin.headers).status_code == 200


# ---------- create_admin script ----------

def test_create_admin_script(client, db, monkeypatch):
    data = register(client)
    email = data["user"]["email"]
    assert create_admin.main([email]) == 0
    me = client.get(f"{API}/me", headers=auth_header(data["tokens"])).json()
    assert me["is_admin"] is True
    assert create_admin.main([email, "--revoke"]) == 0

    # An account with a profile is not promoted (admins cannot sell or craft).
    h, _, _, user = _pending_seller(client)
    assert create_admin.main([user["email"]]) == 1

    new = f"admin-{uuid.uuid4().hex[:8]}@example.com"
    assert create_admin.main([new]) == 1  # needs --create
    monkeypatch.setenv("ADMIN_PASSWORD", "admin-pass-123")
    assert create_admin.main([new, "--create"]) == 0
    assert db.scalar(select(User.is_admin).where(User.email == new)) is True
    r = client.post(f"{API}/auth/login", json={"email": new, "password": "admin-pass-123"})
    assert r.status_code == 200 and r.json()["user"]["is_admin"] is True


def test_log_row_is_committed_with_the_change(client, db, admin):
    """A failed action writes no log row."""
    _, pid, _, _ = _pending_seller(client)
    db.execute(update(SellerProfile).where(SellerProfile.id == pid).values(status="draft"))
    db.commit()
    assert client.post(f"{API}/admin/profiles/seller/{pid}/approve", headers=admin.headers).status_code == 409
    rows = db.scalars(select(AdminLog).where(AdminLog.entity_type == "seller_profile",
                                             AdminLog.entity_id == pid)).all()
    assert rows == []
