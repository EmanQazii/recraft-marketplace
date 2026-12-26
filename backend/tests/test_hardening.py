"""Phase 24, task 7.3: permission sweep, auth rate limits and request size limits.

Routes are read from the app's OpenAPI schema, so routes added later are swept too. A new
route that answers anonymous callers must be added to PUBLIC on purpose.
"""

import re

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.limits import limiter
from app.main import app
from tests.actors import ROLES, make_actor
from tests.helpers import API, register

PUBLIC = {
    ("POST", "/auth/login"), ("POST", "/auth/logout"), ("POST", "/auth/refresh"), ("POST", "/auth/register"),
    ("GET", "/health"), ("GET", "/meta/error-codes"),
    ("GET", "/craftsmen"), ("GET", "/craftsmen/{craftsman_id}"), ("GET", "/craftsmen/{craftsman_id}/reviews"),
    ("GET", "/listings"), ("GET", "/listings/{listing_id}"), ("GET", "/listings/{listing_id}/projects"),
    ("GET", "/products"), ("GET", "/products/categories"), ("GET", "/products/{product_id}"),
    ("GET", "/products/{product_id}/reviews"), ("GET", "/sellers/{seller_id}/reviews"),
    ("GET", "/projects"), ("GET", "/projects/{slug}"), ("POST", "/plans/preview"),
    ("GET", "/delivery/estimate"), ("GET", "/material-types"), ("GET", "/template-categories"),
    ("POST", "/units/convert"), ("POST", "/units/parse"),
}


def _routes() -> list[tuple[str, str, str]]:
    """(method, template without the prefix, concrete path) for every mounted route."""
    out = []
    for raw, ops in sorted(app.openapi()["paths"].items()):
        path = re.sub(r"\{(\w+)\}", lambda m: "seller" if m.group(1) == "kind" else "999999", raw)
        out.extend((m.upper(), raw.removeprefix(API), path) for m in sorted(ops))
    return out


ROUTES = _routes()
_IDS = [f"{m} {t}" for m, t, _ in ROUTES]


def _body(method: str):
    return {} if method in ("POST", "PUT", "PATCH") else None


@pytest.fixture(scope="module")
def mclient():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture(scope="module")
def actors(mclient):
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        return {role: make_actor(mclient, db, role) for role in ROLES}


def test_public_list_matches_the_app():
    known = {(m, t) for m, t, _ in ROUTES}
    assert PUBLIC <= known, PUBLIC - known
    assert len(ROUTES) > 100


@pytest.mark.parametrize(("method", "template", "path"), ROUTES, ids=_IDS)
def test_anonymous_sweep(mclient, method, template, path):
    r = mclient.request(method, path, json=_body(method))
    assert r.status_code < 500, r.text
    if (method, template) in PUBLIC:
        assert r.status_code != 401, f"public route asks for login: {method} {template}"
    else:
        assert r.status_code == 401, f"{method} {template} answered anonymous with {r.status_code}"
        assert r.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize(("method", "template", "path"), ROUTES, ids=_IDS)
def test_role_sweep_never_errors(mclient, actors, method, template, path):
    """Every role on every route, with ids that do not exist: refused or 4xx, never a 5xx."""
    for role in ROLES:
        r = mclient.request(method, path, json=_body(method), headers=actors[role].headers)
        assert r.status_code < 500, f"{role} on {method} {template}: {r.status_code} {r.text}"
        assert r.status_code != 401, f"{role} rejected as anonymous on {method} {template}"
        if r.status_code >= 400:
            assert set(r.json()) == {"error"}, r.text


# ---------- rate limits ----------

@pytest.fixture
def limits(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "rate_limit_enabled", True)
    for bucket in ("login", "register", "refresh"):
        monkeypatch.setattr(s, f"{bucket}_limit", 3)
    limiter.reset()
    yield s
    limiter.reset()


def _code(r) -> str:
    return r.json()["error"]["code"]


def _login(client, email: str, password: str = "x"):
    return client.post(f"{API}/auth/login", json={"email": email, "password": password})


def test_login_limited_per_email(client, limits):
    email = register(client)["user"]["email"]
    limiter.reset()  # registering above counted nothing for login, but keep the start clean
    for _ in range(3):
        assert _code(_login(client, email, "wrong-pass")) == "INVALID_CREDENTIALS"
    r = _login(client, email.upper(), "secret-pass-1")  # even the right password waits
    assert r.status_code == 429 and _code(r) == "RATE_LIMITED"
    assert int(r.headers["Retry-After"]) >= 1 and r.json()["error"]["details"]["retry_after_seconds"] >= 1


def test_login_limited_per_address(client, limits, monkeypatch):
    monkeypatch.setattr(limits, "login_limit", 2)
    for i in range(2):
        _login(client, f"nobody-{i}@example.com")
    assert _login(client, "someone-else@example.com").status_code == 429


def test_register_and_refresh_limited(client, limits):
    tokens = [register(client)["tokens"] for _ in range(3)]
    r = client.post(f"{API}/auth/register", json={"full_name": "Late", "phone": "+923001234567",
                                                  "email": "late@example.com", "password": "secret-pass-1"})
    assert r.status_code == 429 and _code(r) == "RATE_LIMITED"

    for t in tokens:
        assert client.post(f"{API}/auth/refresh", json={"refresh_token": t["refresh_token"]}).status_code == 200
    r = client.post(f"{API}/auth/refresh", json={"refresh_token": tokens[0]["refresh_token"]})
    assert r.status_code == 429


def test_window_expires(client, limits, monkeypatch):
    import app.core.limits as mod

    clock = [1000.0]
    monkeypatch.setattr(mod.time, "monotonic", lambda: clock[0])
    for _ in range(3):
        _login(client, "clock@example.com")
    assert _login(client, "clock@example.com").status_code == 429
    clock[0] += limits.login_window_seconds + 1
    assert _login(client, "clock@example.com").status_code == 401


def test_limits_off_by_setting(client):
    assert get_settings().rate_limit_enabled is False  # conftest: every test shares one address
    for _ in range(12):
        _login(client, "off@example.com")
    assert _login(client, "off@example.com").status_code == 401


# ---------- request size ----------

@pytest.fixture
def small_body(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "max_body_kb", 1)
    monkeypatch.setattr(s, "image_max_upload_mb", 1)
    return s


def test_json_body_over_cap(client, small_body):
    r = _login(client, "big@example.com", "x" * 2000)
    assert r.status_code == 413 and _code(r) == "REQUEST_TOO_LARGE"
    assert r.json()["error"]["details"]["max_bytes"] == 1024


def test_chunked_body_over_cap(client, small_body):
    def chunks():
        for _ in range(4):
            yield b"x" * 512

    r = client.post(f"{API}/auth/login", content=chunks(), headers={"content-type": "application/json"})
    assert r.status_code == 413 and _code(r) == "REQUEST_TOO_LARGE"


def test_small_body_passes(client, small_body):
    assert _login(client, "small@example.com").status_code == 401


def test_multipart_allows_one_image_but_not_more(client, small_body):
    url = f"{API}/listings/999999/images"
    ok = client.post(url, files={"file": ("a.jpg", b"x" * 900_000, "image/jpeg")})
    assert ok.status_code == 401  # under the cap: reaches the route and its auth check
    big = client.post(url, files={"file": ("a.jpg", b"x" * 1_200_000, "image/jpeg")})
    assert big.status_code == 413 and _code(big) == "REQUEST_TOO_LARGE"
