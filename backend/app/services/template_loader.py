"""Template loader (task 2.6): YAML files to the database, upserted by slug.

Every file is validated first, against the database's categories, material types and price
baseline keys. If any file fails, nothing is written. A file whose hash is unchanged since
the last load is skipped. Parts and extras are replaced on each changed load (nothing else
refers to their rows; quote lines keep the part key as text).

Status: a new template is published. An existing template keeps its status, so a template
the admin unpublished stays unpublished after a reload.
"""

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.storage import get_storage
from app.models import (
    MaterialCategory,
    MaterialType,
    PriceBaseline,
    Template,
    TemplateCategory,
    TemplateExtra,
    TemplatePart,
)
from app.services.template_spec import (
    TEMPLATES_DIR,
    CheckResult,
    Reference,
    TemplateSpec,
    check_data,
    template_files,
)


class TemplateLoadError(Exception):
    def __init__(self, results: list[CheckResult]):
        self.results = [r for r in results if not r.ok]
        lines = [f"{r.path.name if r.path else '?'}: {e}" for r in self.results for e in r.errors]
        super().__init__("Template validation failed:\n" + "\n".join(lines))


@dataclass
class LoadReport:
    created: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.created) + len(self.updated) + len(self.unchanged)


def build_reference(db: Session) -> Reference:
    materials: dict[str, set[str]] = {c.slug: set() for c in db.scalars(select(MaterialCategory))}
    pairs = select(MaterialCategory.slug, MaterialType.slug).join(
        MaterialType, MaterialType.category_id == MaterialCategory.id)
    for cat_slug, type_slug in db.execute(pairs):
        materials[cat_slug].add(type_slug)
    return Reference(
        categories=set(db.scalars(select(TemplateCategory.slug))),
        materials=materials,
        baselines=set(db.scalars(select(PriceBaseline.key))),
    )


def _read(paths: list[Path], ref: Reference) -> list[tuple[CheckResult, str]]:
    out = []
    seen: dict[str, Path] = {}
    for path in paths:
        raw = path.read_bytes()
        try:
            data = yaml.safe_load(raw.decode("utf-8"))
        except (UnicodeDecodeError, yaml.YAMLError) as exc:
            out.append((CheckResult(path=path, errors=[f"cannot read YAML: {exc}"]), ""))
            continue
        res = check_data(data, path, ref)
        if res.slug and res.slug in seen:
            res.errors.append(f"slug {res.slug!r} is also used by {seen[res.slug].name}")
        elif res.slug:
            seen[res.slug] = path
        out.append((res, hashlib.sha256(raw).hexdigest()))
    return out


def cover_url(cover: str | None) -> str | None:
    """A full URL is kept as written; anything else is a key in the media store, such as
    templates/tile-tray.jpg, and becomes that store's public URL for this environment."""
    if not cover or "://" in cover:
        return cover
    return get_storage().url(cover)


def _apply(db: Session, t: Template, spec: TemplateSpec, ids: dict, source_hash: str) -> None:
    t.category_id = ids["categories"][spec.category]
    t.title = spec.name
    t.description = spec.description.strip() if spec.description else None
    t.difficulty = spec.skill
    t.parameters = [p.model_dump() for p in spec.parameters]
    t.steps = list(spec.steps)
    t.tags = list(spec.tags)
    t.cover_image_url = cover_url(spec.cover_image)
    t.cover_is_illustration = spec.cover_is_illustration
    t.est_hours = spec.hours
    t.safety_note = " ".join(spec.safety_note.split())
    t.source_hash = source_hash
    db.flush()
    db.execute(delete(TemplatePart).where(TemplatePart.template_id == t.id))
    db.execute(delete(TemplateExtra).where(TemplateExtra.template_id == t.id))
    for i, p in enumerate(spec.parts):
        db.add(TemplatePart(
            template_id=t.id, key=p.key, name=p.name, material_category_id=ids["materials"][p.material],
            allowed_material_types=list(p.allowed_types), thickness_mm=p.thickness_mm,
            length_formula=p.length, width_formula=p.width, quantity=p.quantity,
            grain_along_length=p.grain_along_length, min_condition=p.min_condition, sort_order=i,
        ))
    for e in spec.extras:
        db.add(TemplateExtra(template_id=t.id, name=e.name, quantity=e.quantity, notes=e.notes,
                             baseline_id=ids["baselines"][e.baseline] if e.baseline else None))


def load_templates(db: Session, directory: Path = TEMPLATES_DIR, force: bool = False) -> LoadReport:
    """Validate every file, then upsert them all in one transaction. force reloads unchanged files."""
    ref = build_reference(db)
    read = _read(template_files(directory), ref)
    failed = [r for r, _ in read if not r.ok]
    if failed:
        raise TemplateLoadError(failed)

    ids = {
        "categories": dict(db.execute(select(TemplateCategory.slug, TemplateCategory.id)).all()),
        "materials": dict(db.execute(select(MaterialCategory.slug, MaterialCategory.id)).all()),
        "baselines": dict(db.execute(select(PriceBaseline.key, PriceBaseline.id)).all()),
    }
    report = LoadReport()
    try:
        for res, source_hash in read:
            spec = res.spec
            t = db.scalar(select(Template).where(Template.slug == spec.slug).with_for_update())
            if t is None:
                t = Template(slug=spec.slug, status="published")
                db.add(t)
                report.created.append(spec.slug)
            elif t.source_hash == source_hash and not force:
                report.unchanged.append(spec.slug)
                continue
            else:
                report.updated.append(spec.slug)
            _apply(db, t, spec, ids, source_hash)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return report
