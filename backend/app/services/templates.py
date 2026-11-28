"""Templates read API (task 2.7), admin template publishing, and the price-baseline editor.

The public feed and detail show published templates only. The admin sees every status.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Select, any_, func, literal, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.engine.formula import FormulaError, compile_formula
from app.models import (
    MaterialCategory,
    MaterialType,
    PriceBaseline,
    Template,
    TemplateCategory,
    TemplateExtra,
    TemplatePart,
    User,
)
from app.schemas.common import PageParams, paginate
from app.schemas.templates import (
    ESTIMATE_NOTE,
    PriceBaselineCreate,
    PriceBaselineUpdate,
    ProjectParams,
)
from app.services.admin_log import log_admin_action

# action -> (allowed from, to)
TEMPLATE_ACTIONS = {
    "publish": ({"draft", "archived"}, "published"),
    "unpublish": ({"published"}, "draft"),
}


def _like(q: str) -> str:
    return "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def categories(db: Session) -> list[TemplateCategory]:
    return list(db.scalars(select(TemplateCategory).order_by(TemplateCategory.sort_order, TemplateCategory.name)))


# ---------- cards and detail ----------

def _part_count():
    return (select(func.count()).where(TemplatePart.template_id == Template.id)
            .correlate(Template).scalar_subquery().label("part_count"))


def _base() -> Select:
    return (select(Template, TemplateCategory, _part_count())
            .join(TemplateCategory, TemplateCategory.id == Template.category_id))


def _card(t: Template, cat: TemplateCategory, part_count: int) -> dict[str, Any]:
    return dict(
        id=t.id, slug=t.slug, title=t.title, difficulty=t.difficulty,
        category=dict(id=cat.id, slug=cat.slug, name=cat.name),
        est_hours=float(t.est_hours) if t.est_hours is not None else None, tags=list(t.tags),
        cover_image_url=t.cover_image_url, cover_is_illustration=t.cover_is_illustration, part_count=part_count,
        status=t.status, source_hash=t.source_hash, updated_at=t.updated_at,
    )


def _text_filter(stmt: Select, q: str | None) -> Select:
    if not q or not q.strip():
        return stmt
    pattern = _like(q)
    return stmt.where(or_(Template.slug.ilike(pattern, escape="\\"),
                          Template.title.ilike(pattern, escape="\\"),
                          Template.description.ilike(pattern, escape="\\"),
                          func.array_to_string(Template.tags, " ").ilike(pattern, escape="\\")))


def feed(db: Session, p: ProjectParams) -> tuple[list[dict[str, Any]], int]:
    stmt = _text_filter(_base().where(Template.status == "published"), p.q)
    if p.category:
        stmt = stmt.where(TemplateCategory.slug.in_(p.category))
    if p.difficulty:
        stmt = stmt.where(Template.difficulty.in_(p.difficulty))
    if p.tag:
        stmt = stmt.where(literal(" ".join(p.tag.lower().split())) == any_(Template.tags))
    if p.max_hours is not None:
        stmt = stmt.where(Template.est_hours <= p.max_hours)
    order = {
        "title": (Template.title, Template.id),
        "newest": (Template.created_at.desc(), Template.id.desc()),
        "quickest": (Template.est_hours.asc().nulls_last(), Template.title, Template.id),
    }[p.sort]
    rows, total = paginate(db, stmt.order_by(*order), PageParams(limit=p.limit, offset=p.offset))
    return [_card(*r) for r in rows], total


def cards_for(db: Session, template_ids: list[int]) -> list[dict[str, Any]]:
    """Cards for these templates that are published, ordered by title."""
    if not template_ids:
        return []
    rows = db.execute(_base().where(Template.id.in_(template_ids), Template.status == "published")
                      .order_by(Template.title, Template.id))
    return [_card(*r) for r in rows]


def published_cards(db: Session) -> list[dict[str, Any]]:
    rows = db.execute(_base().where(Template.status == "published").order_by(Template.title, Template.id))
    return [_card(*r) for r in rows]


def _detail(db: Session, t: Template) -> dict[str, Any]:
    cat = db.get(TemplateCategory, t.category_id)
    params = t.parameters
    defaults = {p["key"]: p["default"] for p in params}
    keys = set(defaults)
    parts = []
    for part, mcat in db.execute(
        select(TemplatePart, MaterialCategory)
        .join(MaterialCategory, MaterialCategory.id == TemplatePart.material_category_id)
        .where(TemplatePart.template_id == t.id).order_by(TemplatePart.sort_order, TemplatePart.id)
    ):
        try:
            length = compile_formula(part.length_formula, keys).evaluate_mm(defaults)
            width = compile_formula(part.width_formula, keys).evaluate_mm(defaults)
        except FormulaError as exc:  # validated on load, so this means the row was edited by hand
            raise AppError("INTERNAL_ERROR", details={"template": t.slug, "part": part.key}) from exc
        parts.append(dict(
            key=part.key, name=part.name, material_category=mcat.slug, material_category_name=mcat.name,
            allowed_material_types=list(part.allowed_material_types), thickness_mm=part.thickness_mm,
            length_formula=part.length_formula, width_formula=part.width_formula, quantity=part.quantity,
            grain_along_length=part.grain_along_length, min_condition=part.min_condition,
            default_length_mm=length, default_width_mm=width,
        ))
    extras = []
    for extra, base in db.execute(
        select(TemplateExtra, PriceBaseline).outerjoin(PriceBaseline, PriceBaseline.id == TemplateExtra.baseline_id)
        .where(TemplateExtra.template_id == t.id).order_by(TemplateExtra.id)
    ):
        extras.append(dict(
            name=extra.name, quantity=float(extra.quantity), notes=extra.notes,
            unit=base.unit if base else None, est_unit_price=base.unit_price if base else None,
            price_is_estimate=not (base and base.is_verified),
        ))
    return dict(
        **_card(t, cat, len(parts)), description=t.description, safety_note=t.safety_note,
        parameters=params, parts=parts, steps=list(t.steps), extras=extras,
        estimate_note=ESTIMATE_NOTE if any(e["price_is_estimate"] for e in extras) else None,
    )


def public_detail(db: Session, slug: str) -> dict[str, Any]:
    t = db.scalar(select(Template).where(Template.slug == slug, Template.status == "published"))
    if t is None:
        raise AppError("NOT_FOUND", details={"slug": slug})
    return _detail(db, t)


# ---------- admin: templates ----------

def admin_list(db: Session, page: PageParams, status: str | None, q: str | None,
               category: str | None) -> tuple[list[dict[str, Any]], int]:
    stmt = _text_filter(_base(), q)
    if status:
        stmt = stmt.where(Template.status == status)
    if category:
        stmt = stmt.where(TemplateCategory.slug == category)
    rows, total = paginate(db, stmt.order_by(Template.title, Template.id), page)
    return [_card(*r) for r in rows], total


def admin_detail(db: Session, template_id: int) -> dict[str, Any]:
    t = db.get(Template, template_id)
    if t is None:
        raise AppError("NOT_FOUND", details={"template_id": template_id})
    return _detail(db, t)


def admin_action(db: Session, admin: User, template_id: int, action: str, reason: str | None) -> dict[str, Any]:
    t = db.get(Template, template_id, with_for_update=True)
    if t is None:
        raise AppError("NOT_FOUND", details={"template_id": template_id})
    allowed, to = TEMPLATE_ACTIONS[action]
    if t.status not in allowed:
        raise AppError("ILLEGAL_TRANSITION", details={"from": t.status, "action": action})
    before, t.status = t.status, to
    log_admin_action(db, admin, f"template.{action}", "template", t.id, reason,
                     {"from": before, "to": to, "slug": t.slug})
    if to == "published":  # listings that can now become this project (4.6)
        from app.services.listing_links import refresh_links  # here, as listing_links imports this module

        refresh_links(db, commit=False)
    db.commit()
    db.refresh(t)
    return _detail(db, t)


# ---------- admin: price baseline ----------

def baseline_list(db: Session, page: PageParams, q: str | None, is_verified: bool | None,
                  material_type_id: int | None) -> tuple[list[PriceBaseline], int]:
    stmt = select(PriceBaseline)
    if q and q.strip():
        stmt = stmt.where(or_(PriceBaseline.key.ilike(_like(q), escape="\\"),
                              PriceBaseline.name.ilike(_like(q), escape="\\")))
    if is_verified is not None:
        stmt = stmt.where(PriceBaseline.is_verified.is_(is_verified))
    if material_type_id is not None:
        stmt = stmt.where(PriceBaseline.material_type_id == material_type_id)
    rows, total = paginate(db, stmt.order_by(PriceBaseline.key), page)
    return [r[0] for r in rows], total


def _check_material_type(db: Session, material_type_id: int | None) -> None:
    if material_type_id is not None and db.get(MaterialType, material_type_id) is None:
        raise AppError("UNKNOWN_MATERIAL_TYPE", details={"material_type_id": material_type_id})


def _snapshot(b: PriceBaseline) -> dict[str, Any]:
    return dict(name=b.name, material_type_id=b.material_type_id, thickness_mm=b.thickness_mm, unit=b.unit,
                unit_price=b.unit_price, sheet_length_mm=b.sheet_length_mm, sheet_width_mm=b.sheet_width_mm,
                source=b.source, is_verified=b.is_verified)


def baseline_create(db: Session, admin: User, body: PriceBaselineCreate) -> PriceBaseline:
    if db.scalar(select(PriceBaseline.id).where(PriceBaseline.key == body.key)) is not None:
        raise AppError("BASELINE_KEY_EXISTS", details={"key": body.key})
    _check_material_type(db, body.material_type_id)
    data = body.model_dump(exclude={"is_verified"})
    b = PriceBaseline(**data, is_verified=bool(body.is_verified))
    if b.is_verified:
        b.verified_at = datetime.now(UTC)
    db.add(b)
    db.flush()
    log_admin_action(db, admin, "price_baseline.create", "price_baseline", b.id, None,
                     {"key": b.key, "after": _snapshot(b)})
    db.commit()
    db.refresh(b)
    return b


def baseline_update(db: Session, admin: User, baseline_id: int, body: PriceBaselineUpdate) -> PriceBaseline:
    b = db.get(PriceBaseline, baseline_id, with_for_update=True)
    if b is None:
        raise AppError("NOT_FOUND", details={"baseline_id": baseline_id})
    changes = body.model_dump(exclude_unset=True)
    for f in ("name", "unit", "unit_price"):  # required columns
        if f in changes and changes[f] is None:
            raise AppError("VALIDATION_ERROR", details={"field": f, "msg": "cannot be null"})
    if "material_type_id" in changes:
        _check_material_type(db, changes["material_type_id"])
    before = _snapshot(b)
    verified = changes.pop("is_verified", None)
    for k, v in changes.items():
        setattr(b, k, v)
    if (b.sheet_length_mm is None) != (b.sheet_width_mm is None):
        raise AppError("VALIDATION_ERROR", details={"msg": "sheet_length_mm and sheet_width_mm go together"})
    price_changed = b.unit_price != before["unit_price"]
    if verified is True:
        b.is_verified = True
        if not before["is_verified"] or price_changed:
            b.verified_at = datetime.now(UTC)
    elif verified is False or price_changed:
        b.is_verified = False
        b.verified_at = None
    after = _snapshot(b)
    diff = {k: {"from": before[k], "to": after[k]} for k in after if before[k] != after[k]}
    if diff:
        log_admin_action(db, admin, "price_baseline.update", "price_baseline", b.id, None,
                         {"key": b.key, "changes": diff})
    db.commit()
    db.refresh(b)
    return b
