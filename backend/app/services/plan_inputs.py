"""Turns template rows and system settings into plain engine inputs (tasks 3.2 and 3.3).

The engine modules never touch the database; the plan service (phase 9) calls these helpers
and passes the results in.
"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.engine.fit import FitStrategy, strategy_for
from app.engine.parts import ParameterDef, ParameterError, PartDef, PartRequirement, generate_parts, part_def
from app.models import MaterialCategory, Template, TemplatePart
from app.services.settings import get_setting


@dataclass(frozen=True)
class FitSettings:
    kerf_mm: int
    edge_allowance_mm: int
    breakage_percent: float
    thickness_tolerance_mm: int

    def strategy(self, kind: str) -> FitStrategy:
        return strategy_for(kind, kerf_mm=self.kerf_mm, edge_allowance_mm=self.edge_allowance_mm,
                            breakage_percent=self.breakage_percent)


def fit_settings(db: Session) -> FitSettings:
    """Read from system_settings, never hard-coded (catalogue: settings)."""
    return FitSettings(
        kerf_mm=int(get_setting(db, "default_kerf_mm")),
        edge_allowance_mm=int(get_setting(db, "edge_allowance_mm")),
        breakage_percent=float(get_setting(db, "tile_breakage_allowance_percent")),
        thickness_tolerance_mm=int(get_setting(db, "thickness_tolerance_mm")),
    )


def published_template(db: Session, slug: str) -> Template:
    t = db.scalar(select(Template).where(Template.slug == slug, Template.status == "published"))
    if t is None:
        raise AppError("NOT_FOUND", details={"slug": slug})
    return t


def template_definitions(db: Session, template: Template) -> tuple[list[ParameterDef], list[PartDef]]:
    params = [ParameterDef.from_dict(p) for p in template.parameters]
    keys = {p.key for p in params}
    rows = db.execute(
        select(TemplatePart, MaterialCategory.slug, MaterialCategory.kind)
        .join(MaterialCategory, MaterialCategory.id == TemplatePart.material_category_id)
        .where(TemplatePart.template_id == template.id)
        .order_by(TemplatePart.sort_order, TemplatePart.id)
    ).all()
    parts = [
        part_def(p.key, p.name, slug, kind, p.allowed_material_types, p.thickness_mm, p.length_formula,
                 p.width_formula, keys, quantity=p.quantity, grain_along_length=p.grain_along_length,
                 min_condition=p.min_condition)
        for p, slug, kind in rows
    ]
    return params, parts


def build_parts(db: Session, template: Template, given: dict[str, Any] | None,
                quantity: int = 1) -> tuple[dict[str, int], list[PartRequirement]]:
    """Check parameters and size every part. Bad input becomes INVALID_PARAMETERS (422)."""
    defs, parts = template_definitions(db, template)
    try:
        return generate_parts(defs, parts, given, quantity)
    except ParameterError as exc:
        raise AppError("INVALID_PARAMETERS", str(exc), details={"problems": exc.problems}) from exc
