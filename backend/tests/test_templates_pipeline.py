"""Template YAML validator (P1.6) and loader (task 2.6)."""

import copy
import uuid
from pathlib import Path

import pytest
import yaml
from sqlalchemy import select

from app.core.storage import get_storage
from app.models import Template, TemplateExtra, TemplatePart
from app.services.template_loader import TemplateLoadError, build_reference, load_templates
from app.services.template_spec import TEMPLATES_DIR, check_data, check_directory
from scripts import load_templates as load_script
from scripts import validate_templates as validate_script

BASE = {
    "slug": "probe", "name": "Probe shelf", "category": "shelves", "skill": "easy", "hours": 1,
    "tags": ["Probe", "probe", "Shelf"],
    "parameters": [{"key": "W", "label": "Width", "min": 400, "default": 600, "max": 800, "step": 50},
                   {"key": "D", "label": "Depth", "min": 150, "default": 200, "max": 250, "step": 50}],
    "parts": [{"key": "board", "name": "Board", "material": "sheet-boards", "allowed_types": ["plywood"],
               "thickness_mm": 18, "length": "W", "width": "D", "min_condition": "B"},
              {"key": "cleat", "name": "Cleat", "material": "sheet-boards", "thickness_mm": 18,
               "length": "W - 40", "width": 60}],
    "steps": ["Cut", "Fix"],
    "extras": [{"name": "Screws", "baseline": "screws-pack", "quantity": 1}],
}


def _spec(**changes):
    data = copy.deepcopy(BASE)
    data.update(changes)
    return data


def _write(directory: Path, data: dict) -> Path:
    path = directory / f"{data['slug']}.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


# ---------- validator ----------

def test_repository_templates_are_valid_offline_and_against_the_database(db):
    offline = check_directory(TEMPLATES_DIR)
    assert len(offline) >= 8
    assert [r.errors for r in offline if not r.ok] == []
    with_db = check_directory(TEMPLATES_DIR, build_reference(db))
    assert [(r.path.name, r.errors) for r in with_db if not r.ok] == []


def test_validate_script_passes(capsys):
    assert validate_script.main([]) == 0
    out = capsys.readouterr().out
    assert "FAIL" not in out and "templates valid" in out


def test_valid_probe_and_tag_normalising():
    r = check_data(_spec())
    assert r.ok, r.errors
    assert r.spec.tags == ["probe", "shelf"]
    assert r.spec.safety_note.startswith("Not yet reviewed")


@pytest.mark.parametrize(("changes", "message"), [
    ({"parts": [{**BASE["parts"][0], "length": "W ** 2"}]}, "only + - * /"),
    ({"parts": [{**BASE["parts"][0], "length": "X"}]}, "'X' is not a parameter"),
    ({"parts": [{**BASE["parts"][0], "length": "W - 500"}]}, "above 0"),  # fails at the W=400 corner
    ({"parts": [{**BASE["parts"][0], "width": "D - 200"}]}, "above 0"),  # fails at the default and min
    ({"parts": [BASE["parts"][0], BASE["parts"][0]]}, "part keys must be unique"),
    ({"parameters": [{**BASE["parameters"][0], "default": 625}, BASE["parameters"][1]]}, "whole number of steps"),
    ({"parameters": [{**BASE["parameters"][0], "default": 900}, BASE["parameters"][1]]}, "min <= default <= max"),
    ({"parameters": [BASE["parameters"][0], {**BASE["parameters"][1], "key": "W"}]}, "parameter keys must be unique"),
    ({"skill": "expert"}, "skill"),
    ({"steps": []}, "steps"),
    ({"surprise": 1}, "surprise"),
    ({"parts": [{**BASE["parts"][0], "min_condition": "D"}]}, "min_condition"),
    ({"parts": [{**BASE["parts"][0], "length": "W" + " + 1" * 40}]}, "120"),
])
def test_invalid_specs(changes, message):
    r = check_data(_spec(**changes))
    assert not r.ok
    assert any(message in e for e in r.errors), r.errors


def test_reference_checks(db):
    ref = build_reference(db)
    bad = _spec(category="rockets",
                parts=[{**BASE["parts"][0], "material": "metals"},
                       {**BASE["parts"][1], "allowed_types": ["kikar"]}],
                extras=[{"name": "Glitter", "baseline": "glitter-jar"}])
    errors = check_data(bad, ref=ref).errors
    assert any("category 'rockets'" in e for e in errors)
    assert any("'metals' does not exist" in e for e in errors)
    assert any("'kikar' is not in 'sheet-boards'" in e for e in errors)
    assert any("'glitter-jar' does not exist" in e for e in errors)


def test_file_name_must_match_slug(tmp_path):
    path = tmp_path / "other-name.yaml"
    path.write_text(yaml.safe_dump(_spec()), encoding="utf-8")
    results = check_directory(tmp_path)
    assert any("must be probe.yaml" in e for e in results[0].errors)


# ---------- loader ----------

def test_repository_templates_load_and_reload_unchanged(db, loaded_templates):
    assert loaded_templates.total >= 8
    report = load_templates(db)
    assert report.created == [] and report.updated == []
    assert len(report.unchanged) == loaded_templates.total
    assert load_templates(db, force=True).updated == report.unchanged
    slugs = set(db.scalars(select(Template.slug).where(Template.status == "published")))
    assert {"wall-shelf", "plant-stand", "small-table", "serving-tray", "picture-frame", "tile-coasters",
            "tile-tray", "storage-box"} <= slugs


def test_load_upserts_by_slug_and_keeps_admin_status(db, tmp_path):
    slug = f"probe-{uuid.uuid4().hex[:8]}"
    path = _write(tmp_path, _spec(slug=slug))

    assert load_templates(db, tmp_path).created == [slug]
    t = db.scalar(select(Template).where(Template.slug == slug))
    assert t.status == "published" and t.title == "Probe shelf" and t.source_hash
    parts = db.scalars(select(TemplatePart).where(TemplatePart.template_id == t.id)
                       .order_by(TemplatePart.sort_order)).all()
    assert [(p.key, p.length_formula, p.allowed_material_types) for p in parts] == [
        ("board", "W", ["plywood"]), ("cleat", "W - 40", [])]
    assert db.scalar(select(TemplateExtra.baseline_id).where(TemplateExtra.template_id == t.id)) is not None

    assert load_templates(db, tmp_path).unchanged == [slug]
    assert load_templates(db, tmp_path, force=True).updated == [slug]

    # The admin hides it; a changed file updates the content but keeps the status.
    t.status = "draft"
    db.commit()
    data = _spec(slug=slug, name="Probe shelf v2", parts=[BASE["parts"][0]])
    _write(tmp_path, data)
    assert load_templates(db, tmp_path).updated == [slug]
    db.expire_all()
    t = db.scalar(select(Template).where(Template.slug == slug))
    assert (t.title, t.status) == ("Probe shelf v2", "draft")
    assert db.scalars(select(TemplatePart.key).where(TemplatePart.template_id == t.id)).all() == ["board"]
    assert path.exists()


def test_cover_is_a_media_key_or_a_full_url(db, tmp_path):
    key_slug, url_slug = (f"probe-{uuid.uuid4().hex[:8]}" for _ in range(2))
    _write(tmp_path, _spec(slug=key_slug, cover_image="templates/probe.jpg"))
    _write(tmp_path, _spec(slug=url_slug, cover_image="https://example.com/probe.jpg"))
    load_templates(db, tmp_path)
    covers = dict(db.execute(select(Template.slug, Template.cover_image_url)
                             .where(Template.slug.in_([key_slug, url_slug]))).all())
    assert covers[key_slug] == get_storage().url("templates/probe.jpg")
    assert covers[key_slug].startswith("http") and covers[key_slug].endswith("/templates/probe.jpg")
    assert covers[url_slug] == "https://example.com/probe.jpg"


def test_one_invalid_file_means_nothing_is_written(db, tmp_path):
    good = f"probe-{uuid.uuid4().hex[:8]}"
    _write(tmp_path, _spec(slug=good))
    _write(tmp_path, _spec(slug=f"probe-bad-{uuid.uuid4().hex[:6]}", category="rockets"))
    with pytest.raises(TemplateLoadError, match="rockets"):
        load_templates(db, tmp_path)
    assert db.scalar(select(Template.id).where(Template.slug == good)) is None


def test_duplicate_slug_across_files(db, tmp_path):
    slug = f"probe-{uuid.uuid4().hex[:8]}"
    _write(tmp_path, _spec(slug=slug))
    (tmp_path / "copy.yaml").write_text(yaml.safe_dump(_spec(slug=slug)), encoding="utf-8")
    with pytest.raises(TemplateLoadError, match="also used by"):
        load_templates(db, tmp_path)


def test_load_script(tmp_path, capsys):
    slug = f"probe-{uuid.uuid4().hex[:8]}"
    _write(tmp_path, _spec(slug=slug))
    assert load_script.main(["--dir", str(tmp_path)]) == 0
    assert f"created   {slug}" in capsys.readouterr().out
    _write(tmp_path, _spec(slug=slug, category="rockets"))
    assert load_script.main(["--dir", str(tmp_path)]) == 1
