import uuid

API = "/api/v1"


def unique_email() -> str:
    return f"user-{uuid.uuid4().hex[:10]}@example.com"


def register(client, email: str | None = None, password: str = "secret-pass-1", **extra) -> dict:
    body = {"full_name": "Test User", "phone": "+923001234567", "email": email or unique_email(),
            "password": password, **extra}
    r = client.post(f"{API}/auth/register", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def auth_header(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}
