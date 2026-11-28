"""Plan service (section 7.1): loads candidates, sellers, baselines and extras from the
database and runs the engine. Candidate selection is task 3.4.

The plan endpoints (app.services.plans), the projects ranking (app.services.ranking) and the
can-become links (app.services.listing_links) all run through compute_plan.
"""

from collections.abc import Iterable, Sequence
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.geo import Pin, haversine_km, lat_lng
from app.engine.fit import FitSettings
from app.engine.parts import ParameterError, PartRequirement, generate_parts
from app.engine.plan import ExtraItem, PlanOutcome, evaluate, invalid_parameters
from app.engine.search import Seller
from app.engine.sourcing import Candidate, NewStock, group_parts, serves
from app.models import Listing, MaterialCategory, MaterialType, PriceBaseline, SellerProfile, Template, TemplateExtra
from app.services.plan_inputs import fit_settings, published_template, template_definitions
from app.services.settings import get_setting

CANDIDATES_PER_GROUP = 25  # cheapest matching listings kept per part group


def candidate_listings(db: Session, parts: Sequence[PartRequirement], settings: FitSettings, *,
                       user_id: int | None = None, listing_ids: Iterable[int] | None = None,
                       per_group: int | None = CANDIDATES_PER_GROUP) -> list[Candidate]:
    """Task 3.4: listings that may supply at least one part. Active, quantity above 0, from an
    approved seller, same material category, thickness within tolerance (D1), an allowed
    material type (E12), grade at or above the part's min_condition (E13), and never the
    requesting user's own listings (C17). listing_ids narrows the pool (engine fixture tests).
    per_group keeps the cheapest few per part group; None keeps all (can-become links)."""
    groups = group_parts(parts)
    if not groups:
        return []
    tol = settings.thickness_tolerance_mm
    stmt = (
        select(Listing, MaterialType.slug, MaterialCategory.slug)
        .join(MaterialType, MaterialType.id == Listing.material_type_id)
        .join(MaterialCategory, MaterialCategory.id == MaterialType.category_id)
        .join(SellerProfile, SellerProfile.id == Listing.seller_id)
        .where(Listing.status == "active", Listing.quantity > 0, SellerProfile.status == "approved",
               or_(*(and_(MaterialCategory.slug == g.category,
                          Listing.thickness_mm.between(g.thickness_mm - tol, g.thickness_mm + tol))
                     for g in groups)))
        .order_by(Listing.price, Listing.id)
    )
    if user_id is not None:
        stmt = stmt.where(SellerProfile.user_id != user_id)
    if listing_ids is not None:
        stmt = stmt.where(Listing.id.in_(list(listing_ids)))

    rows = [
        Candidate(listing_id=row.id, seller_id=row.seller_id, title=row.title, category=cat,
                  material_type=mtype, thickness_mm=row.thickness_mm, length_mm=row.length_mm,
                  width_mm=row.width_mm, grade=row.grade, quantity=row.quantity, price=row.price,
                  delivery_available=row.delivery_available)
        for row, mtype, cat in db.execute(stmt)
    ]
    kept: dict[int, Candidate] = {}
    for g in groups:
        matching = [c for c in rows if any(serves(p, c, tol) for p in g.parts)]
        kept.update((c.listing_id, c) for c in matching[:per_group])
    return sorted(kept.values(), key=lambda c: (c.price, c.listing_id))


def load_sellers(db: Session, seller_ids: Iterable[int], destination: Pin | None) -> dict[int, Seller]:
    ids = sorted(set(seller_ids))
    if not ids:
        return {}
    lat, lng = lat_lng(SellerProfile.location)
    out = {}
    for p, plat, plng in db.execute(select(SellerProfile, lat, lng).where(SellerProfile.id.in_(ids))):
        distance = None
        if destination is not None and plat is not None and plng is not None:
            distance = haversine_km(Pin(lat=plat, lng=plng), destination)
        out[p.id] = Seller(p.id, p.business_name or f"Seller {p.id}", distance, p.offers_delivery,
                           p.delivery_radius_km, p.delivery_base_fee, p.delivery_fee_per_km)
    return out


def material_baselines(db: Session) -> list[NewStock]:
    """Baseline rows that describe a whole new sheet, plank or tile (7.3)."""
    rows = db.execute(
        select(PriceBaseline, MaterialType.slug, MaterialCategory.slug)
        .join(MaterialType, MaterialType.id == PriceBaseline.material_type_id)
        .join(MaterialCategory, MaterialCategory.id == MaterialType.category_id)
        .where(PriceBaseline.thickness_mm.is_not(None), PriceBaseline.sheet_length_mm.is_not(None))
    )
    return [NewStock(b.key, b.name, cat, mtype, b.thickness_mm, b.sheet_length_mm, b.sheet_width_mm,
                     b.unit_price, b.unit, b.is_verified) for b, mtype, cat in rows]


def template_extras(db: Session, template: Template) -> list[ExtraItem]:
    rows = db.execute(
        select(TemplateExtra, PriceBaseline)
        .outerjoin(PriceBaseline, PriceBaseline.id == TemplateExtra.baseline_id)
        .where(TemplateExtra.template_id == template.id).order_by(TemplateExtra.id)
    )
    return [ExtraItem(e.name, float(e.quantity), b.key if b else None, b.name if b else None,
                      b.unit_price if b else None, bool(b and b.is_verified), e.notes) for e, b in rows]


def compute_plan(db: Session, template: Template, params: dict[str, Any] | None = None, quantity: Any = 1, *,
                 destination: Pin | None = None, budget: int | None = None, user_id: int | None = None,
                 listing_ids: Iterable[int] | None = None) -> PlanOutcome:
    """The full pipeline for one template. Invalid parameters give a not_feasible outcome with
    the problems listed (E10); nothing is written to the database (E7)."""
    defs, part_defs = template_definitions(db, template)
    try:
        resolved, parts = generate_parts(defs, part_defs, params, quantity)
    except ParameterError as exc:
        return invalid_parameters(params, quantity, exc.problems, budget)
    settings = fit_settings(db)
    candidates = candidate_listings(db, parts, settings, user_id=user_id, listing_ids=listing_ids)
    sellers = load_sellers(db, (c.seller_id for c in candidates), destination)
    return evaluate(parts, params=resolved, quantity=quantity, candidates=candidates, sellers=sellers,
                    baselines=material_baselines(db), extras=template_extras(db, template), settings=settings,
                    budget=budget)


def plan_for(db: Session, slug: str, params: dict[str, Any] | None = None, quantity: Any = 1,
             **kwargs: Any) -> tuple[Template, PlanOutcome]:
    template = published_template(db, slug)
    return template, compute_plan(db, template, params, quantity, **kwargs)


def savings_visible(db: Session) -> bool:
    """DB9: savings stay out of every response until the baseline is validated."""
    return bool(get_setting(db, "savings_verified"))
