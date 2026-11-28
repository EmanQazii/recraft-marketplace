"""Every /admin route: only the admin gets through. Every other role gets 403 ADMIN_REQUIRED,
and an anonymous request gets 401 (phase 4 exit check).

Routes are read from the app itself, so admin routes added in later phases are covered
without editing this file.
"""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.actors import ROLES, make_actor
from tests.helpers import API

_PARAMS = {"kind": "seller", "key": "max_open_orders_per_buyer"}
_BODY = {"reason": "Access matrix probe", "note": None, "value": 3}


def _admin_routes() -> list[tuple[str, str]]:
    """Read from the OpenAPI schema, which lists every mounted route."""
    out = []
    for raw, ops in sorted(app.openapi()["paths"].items()):
        if raw.startswith(f"{API}/admin"):
            path = re.sub(r"\{(\w+)\}", lambda m: _PARAMS.get(m.group(1), "999999"), raw)
            out.extend((m.upper(), path) for m in sorted(ops))
    return out


ROUTES = _admin_routes()


def test_admin_routes_found():
    assert len(ROUTES) >= 14, ROUTES


@pytest.fixture(scope="module")
def mclient():
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture(scope="module")
def actors(mclient):
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        return {role: make_actor(mclient, db, role) for role in ROLES}


@pytest.mark.parametrize(("method", "path"), ROUTES, ids=[f"{m} {p}" for m, p in ROUTES])
def test_admin_access_matrix(mclient, actors, method, path):
    body = _BODY if method in ("POST", "PUT") else None
    r = mclient.request(method, path, json=body)
    assert r.status_code == 401 and r.json()["error"]["code"] == "UNAUTHORIZED"

    for role in ROLES:
        r = mclient.request(method, path, json=body, headers=actors[role].headers)
        if role == "admin":
            assert r.status_code not in (401, 403), f"admin on {method} {path}: {r.status_code} {r.text}"
        else:
            assert r.status_code == 403, f"{role} on {method} {path}: {r.status_code}"
            assert r.json()["error"]["code"] == "ADMIN_REQUIRED"
