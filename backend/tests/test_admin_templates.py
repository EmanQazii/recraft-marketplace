"""Admin template publishing and the price-baseline editor (phase 7)."""

import uuid

import pytest
import yaml
from sqlalchemy import select

from app.models import AdminLog, MaterialType, PriceBaseline, Template
from app.services.template_loader import load_templates
from tests.actors import make_actor
from tests.helpers import API
from tests.test_templates_pipeline import BASE


@pytest.fixture
def admin(client, db):
    return make_actor(client, db, "admin")


@pytest.fixture
def probe(db, tmp_path):
    """A template of its own, so publishing tests never hide the real ones."""
    slug = f"probe-{uuid.uuid4().hex[:8]}"
    (tmp_path / f"{slug}.yaml").write_text(yaml.safe_dump({**BASE, "slug": slug}), encoding="utf-8")
    load_templates(db, tmp_path)
    return db.scalar(select(Template).where(Template.slug == slug))


def _logs(db, entity_type, entity_id):
    return db.scalars(select(AdminLog).where(AdminLog.entity_type == entity_type, AdminLog.entity_id == entity_id)
                      .order_by(AdminLog.id)).all()


# ---------- templates ----------

def test_unpublish_and_publish(client, db, admin, probe):
    url = f"{API}/admin/templates/{probe.id}"
    assert client.get(f"{API}/projects/{probe.slug}").status_code == 200

    r = client.post(f"{url}/unpublish", headers=admin.headers, json={})
    assert r.status_code == 422  # a reason is required
    r = client.post(f"{url}/unpublish", headers=admin.headers, json={"reason": "Cut list needs a check"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "draft"
    assert client.get(f"{API}/projects/{probe.slug}").status_code == 404

    # The admin still sees it, with the full detail.
    r = client.get(url, headers=admin.headers)
    assert r.status_code == 200 and r.json()["status"] == "draft" and len(r.json()["parts"]) == 2
    listed = client.get(f"{API}/admin/templates", headers=admin.headers,
                        params={"status": "draft", "q": probe.slug, "limit": 100}).json()
    assert [i["slug"] for i in listed["items"]] == [probe.slug]

    r = client.post(f"{url}/unpublish", headers=admin.headers, json={"reason": "Again"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "ILLEGAL_TRANSITION"

    r = client.post(f"{url}/publish", headers=admin.headers)
    assert r.status_code == 200 and r.json()["status"] == "published"
    assert client.get(f"{API}/projects/{probe.slug}").status_code == 200
    assert client.post(f"{url}/publish", headers=admin.headers).status_code == 409

    logs = _logs(db, "template", probe.id)
    assert [x.action for x in logs] == ["template.unpublish", "template.publish"]
    assert logs[0].note == "Cut list needs a check" and logs[0].data == {"from": "published", "to": "draft",
                                                                         "slug": probe.slug}


def test_publish_from_archived(client, db, admin, probe):
    probe.status = "archived"
    db.commit()
    r = client.post(f"{API}/admin/templates/{probe.id}/publish", headers=admin.headers, json={"note": "Back"})
    assert r.status_code == 200 and r.json()["status"] == "published"


def test_admin_template_list_filters(client, admin, loaded_templates):
    r = client.get(f"{API}/admin/templates", headers=admin.headers, params={"category": "tile-crafts", "limit": 100})
    assert r.status_code == 200
    slugs = {i["slug"] for i in r.json()["items"]}
    assert {"tile-coasters", "tile-tray"} <= slugs and "wall-shelf" not in slugs
    assert all(i["status"] and i["source_hash"] for i in r.json()["items"])


def test_unknown_template_is_404(client, admin):
    assert client.get(f"{API}/admin/templates/999999", headers=admin.headers).status_code == 404
    r = client.post(f"{API}/admin/templates/999999/publish", headers=admin.headers)
    assert r.status_code == 404


# ---------- price baseline ----------

def test_baseline_list_has_seeded_estimates(client, admin):
    r = client.get(f"{API}/admin/price-baselines", headers=admin.headers, params={"q": "plywood-18", "limit": 100})
    assert r.status_code == 200
    row = next(i for i in r.json()["items"] if i["key"] == "plywood-18-sheet")
    assert row["is_verified"] is False and row["unit"] == "sheet"
    assert (row["sheet_length_mm"], row["sheet_width_mm"]) == (2440, 1220)
    unverified = client.get(f"{API}/admin/price-baselines", headers=admin.headers,
                            params={"is_verified": False, "limit": 100}).json()
    assert unverified["total"] >= 20


def test_baseline_create_and_update(client, db, admin):
    key = f"probe-{uuid.uuid4().hex[:8]}"
    ply = db.scalar(select(MaterialType.id).where(MaterialType.slug == "plywood"))
    body = {"key": key, "name": "Probe ply 9 mm sheet", "unit": "sheet", "unit_price": 4200, "thickness_mm": 9,
            "material_type_id": ply, "sheet_length_mm": 2440, "sheet_width_mm": 1220}
    r = client.post(f"{API}/admin/price-baselines", headers=admin.headers, json=body)
    assert r.status_code == 201, r.text
    row = r.json()
    assert row["is_verified"] is False and row["verified_at"] is None

    r = client.post(f"{API}/admin/price-baselines", headers=admin.headers, json=body)
    assert r.status_code == 409 and r.json()["error"]["code"] == "BASELINE_KEY_EXISTS"

    url = f"{API}/admin/price-baselines/{row['id']}"
    r = client.put(url, headers=admin.headers,
                   json={"unit_price": 4400, "is_verified": True, "source": "Shop A, 28 Nov 2026"})
    assert r.status_code == 200, r.text
    v = r.json()
    assert (v["unit_price"], v["is_verified"], v["source"]) == (4400, True, "Shop A, 28 Nov 2026")
    assert v["verified_at"] is not None

    # A name-only edit keeps the check; a new price without is_verified clears it.
    assert client.put(url, headers=admin.headers, json={"name": "Probe ply 9 mm"}).json()["is_verified"] is True
    cleared = client.put(url, headers=admin.headers, json={"unit_price": 4500}).json()
    assert cleared["is_verified"] is False and cleared["verified_at"] is None

    actions = [x.action for x in _logs(db, "price_baseline", row["id"])]
    assert actions == ["price_baseline.create", "price_baseline.update", "price_baseline.update",
                       "price_baseline.update"]
    last = _logs(db, "price_baseline", row["id"])[-1].data
    assert last["changes"]["unit_price"] == {"from": 4400, "to": 4500}
    assert last["changes"]["is_verified"] == {"from": True, "to": False}


@pytest.mark.parametrize(("body", "status", "code"), [
    ({"key": "Bad Key", "name": "Thing", "unit": "piece", "unit_price": 1}, 422, "VALIDATION_ERROR"),
    ({"key": "probe-x", "name": "Thing", "unit": "tonne", "unit_price": 1}, 422, "VALIDATION_ERROR"),
    ({"key": "probe-x", "name": "Thing", "unit": "piece", "unit_price": -5}, 422, "VALIDATION_ERROR"),
    ({"key": "probe-x", "name": "Thing", "unit": "sheet", "unit_price": 5, "sheet_length_mm": 2440}, 422,
     "VALIDATION_ERROR"),
    ({"key": "probe-x", "name": "Thing", "unit": "piece", "unit_price": 5, "material_type_id": 999999}, 422,
     "UNKNOWN_MATERIAL_TYPE"),
])
def test_baseline_create_rejects(client, admin, body, status, code):
    r = client.post(f"{API}/admin/price-baselines", headers=admin.headers, json=body)
    assert r.status_code == status and r.json()["error"]["code"] == code


def test_baseline_update_rejects(client, db, admin):
    b = db.scalar(select(PriceBaseline).where(PriceBaseline.key == "wood-glue"))
    url = f"{API}/admin/price-baselines/{b.id}"
    assert client.put(url, headers=admin.headers, json={"key": "renamed"}).status_code == 422  # key is fixed
    assert client.put(url, headers=admin.headers, json={"unit_price": None}).status_code == 422
    assert client.put(url, headers=admin.headers, json={"sheet_length_mm": 100}).status_code == 422
    assert client.put(f"{API}/admin/price-baselines/999999", headers=admin.headers,
                      json={"unit_price": 5}).status_code == 404
    db.refresh(b)
    assert b.sheet_length_mm is None and b.unit_price == 450
