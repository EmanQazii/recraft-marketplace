from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select

from app.core.config import get_settings
from app.models import RefreshToken, User
from tests.helpers import API, auth_header, register, unique_email


def test_register_returns_user_and_tokens(client):
    email = unique_email()
    data = register(client, email=email.upper())
    assert data["user"]["email"] == email  # stored lowercase
    assert data["user"]["is_admin"] is False
    assert data["tokens"]["token_type"] == "bearer"
    assert data["tokens"]["expires_in"] == get_settings().access_token_minutes * 60


def test_password_is_hashed_with_argon2(client, db):
    data = register(client)
    user = db.get(User, data["user"]["id"])
    assert user.password_hash.startswith("$argon2")
    assert "secret-pass-1" not in user.password_hash


def test_duplicate_email_409(client):
    email = unique_email()
    register(client, email=email)
    r = client.post(f"{API}/auth/register", json={"full_name": "Other", "phone": "03001234567",
                                                  "email": email.upper(), "password": "another-pass"})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "EMAIL_TAKEN"


def test_register_validation(client):
    r = client.post(f"{API}/auth/register", json={"full_name": "A", "phone": "12",
                                                  "email": "not-an-email", "password": "short"})
    assert r.status_code == 422
    locs = {tuple(e["loc"]) for e in r.json()["error"]["details"]["errors"]}
    assert {("body", "full_name"), ("body", "phone"), ("body", "email"), ("body", "password")} <= locs


def test_login_success_and_wrong_password(client):
    email = unique_email()
    register(client, email=email)
    ok = client.post(f"{API}/auth/login", json={"email": email, "password": "secret-pass-1"})
    assert ok.status_code == 200
    assert ok.json()["user"]["email"] == email

    bad = client.post(f"{API}/auth/login", json={"email": email, "password": "wrong-pass"})
    assert bad.status_code == 401
    assert bad.json()["error"]["code"] == "INVALID_CREDENTIALS"

    unknown = client.post(f"{API}/auth/login", json={"email": unique_email(), "password": "x"})
    assert unknown.status_code == 401
    assert unknown.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_me_requires_token(client):
    r = client.get(f"{API}/me")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "UNAUTHORIZED"

    r = client.get(f"{API}/me", headers={"Authorization": "Bearer garbage"})
    assert r.json()["error"]["code"] == "TOKEN_INVALID"


def test_me_returns_current_user(client):
    data = register(client)
    r = client.get(f"{API}/me", headers=auth_header(data["tokens"]))
    assert r.status_code == 200
    assert r.json()["id"] == data["user"]["id"]


def test_expired_access_token(client):
    data = register(client)
    s = get_settings()
    past = datetime.now(UTC) - timedelta(minutes=1)
    token = jwt.encode({"sub": str(data["user"]["id"]), "type": "access", "exp": past},
                       s.jwt_secret_key, algorithm=s.jwt_algorithm)
    r = client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "TOKEN_EXPIRED"


def test_refresh_rotates_token(client):
    tokens = register(client)["tokens"]
    r = client.post(f"{API}/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    new = r.json()
    assert new["refresh_token"] != tokens["refresh_token"]
    assert client.get(f"{API}/me", headers=auth_header(new)).status_code == 200


def test_reused_refresh_token_revokes_family(client, db):
    data = register(client)
    first = data["tokens"]["refresh_token"]
    second = client.post(f"{API}/auth/refresh", json={"refresh_token": first}).json()["refresh_token"]

    # Replaying the rotated token fails and kills every token of that user, including `second`.
    replay = client.post(f"{API}/auth/refresh", json={"refresh_token": first})
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "REFRESH_TOKEN_INVALID"
    assert client.post(f"{API}/auth/refresh", json={"refresh_token": second}).status_code == 401

    rows = db.scalars(select(RefreshToken).where(RefreshToken.user_id == data["user"]["id"])).all()
    assert rows and all(r.revoked_at is not None for r in rows)


def test_logout_revokes_refresh_token(client):
    tokens = register(client)["tokens"]
    assert client.post(f"{API}/auth/logout", json={"refresh_token": tokens["refresh_token"]}).status_code == 204
    r = client.post(f"{API}/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 401
    # Logging out twice is harmless.
    assert client.post(f"{API}/auth/logout", json={"refresh_token": tokens["refresh_token"]}).status_code == 204


def test_suspended_account_blocked(client, db):
    email = unique_email()
    data = register(client, email=email)
    user = db.get(User, data["user"]["id"])
    user.is_active = False
    db.commit()

    assert client.get(f"{API}/me", headers=auth_header(data["tokens"])).json()["error"]["code"] == \
        "ACCOUNT_SUSPENDED"
    r = client.post(f"{API}/auth/login", json={"email": email, "password": "secret-pass-1"})
    assert r.status_code == 403
    r = client.post(f"{API}/auth/refresh", json={"refresh_token": data["tokens"]["refresh_token"]})
    assert r.json()["error"]["code"] == "ACCOUNT_SUSPENDED"
