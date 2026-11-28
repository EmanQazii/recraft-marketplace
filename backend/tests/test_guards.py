"""Phase 3 exit check: T17 to T20 for buyer, seller, craftsman, seller plus craftsman,
pending, suspended and admin.

T17 runs here against the guards themselves on probe routes that use the real auth and
database dependencies. Each later phase adds its real routes to the same role matrix.
"""

import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.guards import forbid_self_dealing, require_buyer, require_capability, require_party
from app.core.errors import AppError
from app.main import app as real_app
from app.models import User
from tests.actors import ROLES, make_actor
from tests.helpers import API

probe = APIRouter(prefix="/probe")


@probe.get("/buyer")
def _buyer(user: User = Depends(require_buyer)):
    return {"ok": True}


@probe.get("/seller-new")
def _seller_new(p=Depends(require_capability("seller"))):
    return {"ok": True}


@probe.get("/seller-open")
def _seller_open(p=Depends(require_capability("seller", allow_suspended=True))):
    return {"ok": True}


@probe.get("/craftsman-new")
def _craftsman_new(p=Depends(require_capability("craftsman"))):
    return {"ok": True}


@probe.get("/craftsman-open")
def _craftsman_open(p=Depends(require_capability("craftsman", allow_suspended=True))):
    return {"ok": True}


@pytest.fixture(scope="module")
def probe_client():
    test_app = FastAPI()
    for handler_owner in (real_app,):
        test_app.exception_handlers.update(handler_owner.exception_handlers)
    test_app.include_router(probe)
    with TestClient(test_app, raise_server_exceptions=False) as c:
        yield c


Y, N = 200, 403
# Expected status per probe route and role (catalogue section 6.1, C24).
#                      buyer seller craft  both  p_sel p_cra s_sel s_cra admin
MATRIX = {
    "/probe/buyer":          (Y, Y, Y, Y, Y, Y, Y, Y, N),
    "/probe/seller-new":     (N, Y, N, Y, N, N, N, N, N),
    "/probe/seller-open":    (N, Y, N, Y, N, N, Y, N, N),
    "/probe/craftsman-new":  (N, N, Y, Y, N, N, N, N, N),
    "/probe/craftsman-open": (N, N, Y, Y, N, N, N, Y, N),
}


@pytest.fixture(scope="module")
def actors(client_module, db_module):
    return {role: make_actor(client_module, db_module, role) for role in ROLES}


@pytest.fixture(scope="module")
def client_module():
    with TestClient(real_app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture(scope="module")
def db_module():
    from app.db.session import SessionLocal

    s = SessionLocal()
    yield s
    s.close()


@pytest.mark.parametrize("path", MATRIX)
def test_t17_guard_matrix(probe_client, actors, path):
    for role, expected in zip(ROLES, MATRIX[path], strict=True):
        r = probe_client.get(path, headers=actors[role].headers)
        assert r.status_code == expected, f"{role} on {path}: {r.status_code} {r.text}"


def test_t17_guard_error_codes(probe_client, actors):
    code = lambda role, path: probe_client.get(path, headers=actors[role].headers).json()["error"]["code"]  # noqa: E731
    assert code("buyer", "/probe/seller-new") == "CAPABILITY_REQUIRED"
    assert code("pending_seller", "/probe/seller-new") == "CAPABILITY_PENDING"
    assert code("suspended_seller", "/probe/seller-new") == "PROFILE_SUSPENDED"
    assert code("admin", "/probe/buyer") == "ADMIN_NOT_ALLOWED"
    assert code("admin", "/probe/seller-new") == "ADMIN_NOT_ALLOWED"
    assert probe_client.get("/probe/buyer").json()["error"]["code"] == "UNAUTHORIZED"


def test_t17_real_routes_admin_cannot_activate_profiles(client_module, actors):
    h = actors["admin"].headers
    assert client_module.post(f"{API}/sellers/me", json={"business_name": "Admin Co"}, headers=h).status_code == 403
    assert client_module.post(f"{API}/craftsmen/me", json={"display_name": "Admin"}, headers=h).status_code == 403


def test_capabilities_per_role(client_module, actors):
    def caps(role):
        r = client_module.get(f"{API}/me/capabilities", headers=actors[role].headers)
        assert r.status_code == 200
        return r.json()

    buyer = caps("buyer")
    assert buyer["seller"]["status"] is None and buyer["craftsman"]["status"] is None
    assert buyer["activity_chips"] == ["buying"] and buyer["studio_chips"] == []
    assert buyer["features"]["place_orders"] == {"allowed": True, "reason": None}
    assert buyer["features"]["list_material"]["allowed"] is False

    both = caps("seller_craftsman")
    assert both["activity_chips"] == ["buying", "selling", "crafting"]
    assert both["studio_chips"] == ["sell", "craft", "stats"]
    assert all(f["allowed"] for f in both["features"].values())

    admin = caps("admin")
    assert admin["is_admin"] is True
    assert admin["activity_chips"] == [] and not any(f["allowed"] for f in admin["features"].values())


# ---------- T18: anti-self-dealing ----------

@pytest.mark.parametrize("action", ["buy_listing", "order_product", "request_service", "review_job"])
def test_t18_self_dealing_rejected(action):
    me = User(id=7)
    with pytest.raises(AppError) as exc:
        forbid_self_dealing(me, provider_user_id=7, action=action)
    assert exc.value.code.code == "SELF_DEALING" and exc.value.code.status == 403
    forbid_self_dealing(me, provider_user_id=8, action=action)  # someone else's item is fine


def test_require_party():
    alice, bob, admin = User(id=1, is_admin=False), User(id=2, is_admin=False), User(id=3, is_admin=True)
    require_party(alice, 1, 9)
    require_party(admin, 1, 9)
    with pytest.raises(AppError) as exc:
        require_party(bob, 1, 9)
    assert exc.value.code.code == "NOT_A_PARTY"


# ---------- T19: pending profile keeps full buyer access ----------

def test_t19_pending_craftsman(client_module, probe_client, actors):
    a = actors["pending_craftsman"]
    caps = client_module.get(f"{API}/me/capabilities", headers=a.headers).json()
    assert caps["craftsman"] == {"profile_id": a.craftsman_id, "status": "pending", "active": False}
    for feature in ("place_orders", "request_jobs", "what_can_i_build"):
        assert caps["features"][feature]["allowed"] is True
    for feature in ("list_products", "manage_craft", "quote_jobs"):
        f = caps["features"][feature]
        assert f["allowed"] is False and "waiting for admin approval" in f["reason"]
    assert "crafting" not in caps["activity_chips"] and "craft" not in caps["studio_chips"]

    # Buyer side works fully.
    assert client_module.get(f"{API}/me/preferences", headers=a.headers).status_code == 200
    assert probe_client.get("/probe/buyer", headers=a.headers).status_code == 200
    # Craftsman action locked, with the reason in the error details.
    r = probe_client.get("/probe/craftsman-new", headers=a.headers)
    assert r.status_code == 403
    assert r.json()["error"]["details"]["reason"] == caps["features"]["quote_jobs"]["reason"]


# ---------- T20: suspended profile with open work ----------

def test_t20_suspended_profile(client_module, probe_client, actors):
    for role, kind, open_chip, studio_chip in (
        ("suspended_seller", "seller", "selling", "sell"),
        ("suspended_craftsman", "craftsman", "crafting", "craft"),
    ):
        a = actors[role]
        # Cannot start new work (listings, products, quotes).
        r = probe_client.get(f"/probe/{kind}-new", headers=a.headers)
        assert r.status_code == 403 and r.json()["error"]["code"] == "PROFILE_SUSPENDED"
        # Can finish or cancel open work.
        assert probe_client.get(f"/probe/{kind}-open", headers=a.headers).status_code == 200

        caps = client_module.get(f"{API}/me/capabilities", headers=a.headers).json()
        assert open_chip in caps["activity_chips"]  # open work stays reachable
        assert studio_chip not in caps["studio_chips"]
        # A suspended profile cannot be edited by its owner.
        path = "sellers" if kind == "seller" else "craftsmen"
        body = {"business_name": "New Name"} if kind == "seller" else {"display_name": "New Name"}
        assert client_module.put(f"{API}/{path}/me", json=body, headers=a.headers).status_code == 403
