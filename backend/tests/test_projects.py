"""Templates read API (task 2.7): only published templates are visible; filters combine."""

import uuid

import pytest
from sqlalchemy import select, update

from app.models import Template
from tests.helpers import API


@pytest.fixture(autouse=True)
def _templates(loaded_templates):
    return loaded_templates


def _slugs(client, **params) -> list[str]:
    r = client.get(f"{API}/projects", params={"limit": 100, **params})
    assert r.status_code == 200, r.text
    return [i["slug"] for i in r.json()["items"]]


def test_feed_lists_published_templates(client):
    r = client.get(f"{API}/projects", params={"limit": 100})
    body = r.json()
    assert body["total"] >= 8 and body["limit"] == 100
    card = next(i for i in body["items"] if i["slug"] == "small-table")
    assert card["category"]["slug"] == "tables"
    assert card["difficulty"] == "medium" and card["part_count"] == 4 and card["est_hours"] == 5.0
    assert card["cover_is_illustration"] is False
    assert "status" not in card and "source_hash" not in card


def test_draft_and_archived_templates_are_hidden(client, db):
    t = db.scalar(select(Template).where(Template.slug == "storage-box"))
    try:
        for status in ("draft", "archived"):
            db.execute(update(Template).where(Template.id == t.id).values(status=status))
            db.commit()
            assert "storage-box" not in _slugs(client)
            assert client.get(f"{API}/projects/storage-box").status_code == 404
    finally:
        db.execute(update(Template).where(Template.id == t.id).values(status="published"))
        db.commit()
    assert "storage-box" in _slugs(client)


def test_filters(client):
    tiles = _slugs(client, category="tile-crafts")
    assert set(tiles) >= {"tile-coasters", "tile-tray"} and "wall-shelf" not in tiles
    both = _slugs(client, category=["tile-crafts", "tables"])
    assert {"tile-coasters", "small-table"} <= set(both)

    medium = _slugs(client, difficulty="medium")
    assert {"small-table", "tile-tray", "storage-box"} <= set(medium) and "wall-shelf" not in medium
    assert "tile-tray" in _slugs(client, difficulty="medium", category="tile-crafts")
    assert "tile-coasters" not in _slugs(client, difficulty="medium", category="tile-crafts")

    assert "tile-coasters" in _slugs(client, tag="Gift")
    assert "small-table" not in _slugs(client, tag="gift")
    assert "picture-frame" in _slugs(client, q="frame")
    assert "serving-tray" in _slugs(client, q="KITCHEN")  # tag text matches too
    assert _slugs(client, q="no-such-thing-" + uuid.uuid4().hex) == []
    quick = _slugs(client, max_hours=2)
    assert "tile-coasters" in quick and "small-table" not in quick


def test_sorts(client):
    ordered = _slugs(client, sort="quickest", category=["tile-crafts", "tables"])
    assert ordered.index("tile-coasters") < ordered.index("tile-tray") < ordered.index("small-table")
    newest = _slugs(client, sort="newest")
    assert len(newest) == len(set(newest)) >= 8


@pytest.mark.parametrize("params", [{"sort": "price"}, {"difficulty": "expert"}, {"limit": 0}, {"colour": "red"},
                                    {"max_hours": -1}])
def test_bad_params(client, params):
    r = client.get(f"{API}/projects", params=params)
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_detail(client):
    r = client.get(f"{API}/projects/small-table")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["title"] == "Small side table" and d["safety_note"].startswith("Not yet reviewed")
    assert [p["key"] for p in d["parameters"]] == ["W", "D", "H"]
    assert d["parameters"][0] == {"key": "W", "label": "Width", "unit": "mm", "min": 500, "default": 600,
                                  "max": 900, "step": 50}
    parts = {p["key"]: p for p in d["parts"]}
    assert (parts["top"]["default_length_mm"], parts["top"]["default_width_mm"]) == (600, 500)
    assert (parts["leg"]["default_length_mm"], parts["leg"]["quantity"]) == (432, 4)
    assert parts["leg"]["length_formula"] == "H - 18"
    assert parts["leg"]["material_category"] == "solid-wood"
    assert parts["leg"]["allowed_material_types"] == ["kikar", "sheesham", "deodar"]
    assert parts["top"]["grain_along_length"] is True and parts["top"]["min_condition"] == "B"
    assert len(d["steps"]) == 5
    glue = next(e for e in d["extras"] if e["name"] == "Wood glue")
    assert glue["est_unit_price"] == 450 and glue["price_is_estimate"] is True and glue["unit"] == "piece"
    assert d["estimate_note"]


def test_unknown_project_is_404(client):
    r = client.get(f"{API}/projects/no-such-project")
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"


def test_template_categories(client):
    r = client.get(f"{API}/template-categories")
    assert r.status_code == 200
    slugs = [c["slug"] for c in r.json()]
    seeded = ["shelves", "tables", "plant-stands", "trays", "frames", "storage", "tile-crafts", "seating"]
    assert [s for s in slugs if s in seeded] == seeded
