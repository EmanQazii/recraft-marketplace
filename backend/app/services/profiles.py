"""Seller and craftsman profiles share one activation pattern (C2):
draft -> pending (submit) -> approved | rejected (admin, phase 4); rejected -> pending (resubmit);
approved <-> suspended (admin). Activation never blocks normal buyer use."""

from datetime import UTC, datetime

from sqlalchemy import delete, exists, func, select
from sqlalchemy import update as sql_update
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import lat_lng, pin_or_none, to_point
from app.models import (
    CraftsmanProfile,
    CraftsmanSkill,
    Image,
    Listing,
    PortfolioItem,
    Product,
    SellerProfile,
    TemplateCategory,
    User,
)
from app.schemas.profiles import CraftsmanProfileIn, CraftsmanProfileOut, SellerProfileIn, SellerProfileOut
from app.services.capabilities import load_profile

MODELS = {"seller": SellerProfile, "craftsman": CraftsmanProfile}
SUBMITTABLE_FROM = ("draft", "rejected")
_COMMON = ("location", "address_text", "city", "offers_delivery", "delivery_radius_km",
           "delivery_base_fee", "delivery_fee_per_km")


def _skill_ids(db: Session, craftsman_id: int) -> list[int]:
    return list(db.scalars(
        select(CraftsmanSkill.category_id).where(CraftsmanSkill.craftsman_id == craftsman_id)
        .order_by(CraftsmanSkill.category_id)
    ))


def missing_for_approval(db: Session, kind: str, profile) -> list[str]:
    missing = []
    if profile.location is None:
        missing.append("location")
    if kind == "craftsman":
        if not _skill_ids(db, profile.id):
            missing.append("skills")
        has_portfolio_with_photo = db.scalar(select(exists().where(
            PortfolioItem.craftsman_id == profile.id,
            PortfolioItem.status != "rejected",
            exists().where(Image.portfolio_item_id == PortfolioItem.id),
        )))
        if not has_portfolio_with_photo:
            missing.append("portfolio_item_with_photo")
    return missing


def to_out(db: Session, kind: str, profile) -> SellerProfileOut | CraftsmanProfileOut:
    model = MODELS[kind]
    lat, lng = db.execute(select(*lat_lng(model.location)).where(model.id == profile.id)).one()
    data = {c: getattr(profile, c) for c in _COMMON if c != "location"}
    data.update(
        id=profile.id, status=profile.status, location=pin_or_none(lat, lng),
        submitted_at=profile.submitted_at, reviewed_at=profile.reviewed_at,
        rejection_reason=profile.rejection_reason, suspended_reason=profile.suspended_reason,
        missing_for_approval=missing_for_approval(db, kind, profile),
    )
    if kind == "seller":
        return SellerProfileOut(business_name=profile.business_name, **data)
    return CraftsmanProfileOut(
        display_name=profile.display_name, bio=profile.bio, years_experience=profile.years_experience,
        is_available=profile.is_available, skill_category_ids=_skill_ids(db, profile.id),
        rating_avg=float(profile.rating_avg) if profile.rating_avg is not None else None,
        rating_count=profile.rating_count, **data,
    )


def _apply(db: Session, kind: str, profile, body: SellerProfileIn | CraftsmanProfileIn) -> None:
    data = body.model_dump(exclude={"location", "skill_category_ids"})
    for k, v in data.items():
        setattr(profile, k, v)
    profile.location = to_point(body.location)
    if kind == "craftsman":
        ids = body.skill_category_ids
        if ids:
            found = db.scalar(select(func.count()).where(TemplateCategory.id.in_(ids)))
            if found != len(ids):
                raise AppError("UNKNOWN_CATEGORY", details={"skill_category_ids": ids})
        db.flush()  # make sure profile.id exists
        db.execute(delete(CraftsmanSkill).where(CraftsmanSkill.craftsman_id == profile.id))
        db.add_all(CraftsmanSkill(craftsman_id=profile.id, category_id=i) for i in ids)


def _move_items(db: Session, kind: str, profile) -> None:
    """Listings and products carry a copy of the owner's pin. When the pickup or workshop pin
    moves they move with it, so distances and delivery fees stay right. Their status is kept."""
    db.flush()  # the new pin is read back inside SQL
    item, owner = (Listing, Listing.seller_id) if kind == "seller" else (Product, Product.craftsman_id)
    model = MODELS[kind]
    pin = select(model.location).where(model.id == profile.id).scalar_subquery()
    db.execute(sql_update(item).where(owner == profile.id, item.location.is_distinct_from(pin)).values(location=pin)
               .execution_options(synchronize_session=False))


def get_own(db: Session, user: User, kind: str, *, for_update: bool = False):
    profile = load_profile(db, user.id, kind, for_update=for_update)
    if profile is None:
        raise AppError("PROFILE_NOT_FOUND", details={"profile": kind})
    return profile


def create(db: Session, user: User, kind: str, body):
    if load_profile(db, user.id, kind) is not None:
        raise AppError("PROFILE_EXISTS", details={"profile": kind})
    profile = MODELS[kind](user_id=user.id, status="draft")
    db.add(profile)
    _apply(db, kind, profile, body)
    db.commit()
    return profile


def update(db: Session, user: User, kind: str, body):
    profile = get_own(db, user, kind, for_update=True)
    if profile.status == "suspended":
        raise AppError("PROFILE_SUSPENDED")
    _apply(db, kind, profile, body)
    if body.location is not None:
        _move_items(db, kind, profile)
    db.commit()
    return profile


def submit(db: Session, user: User, kind: str):
    profile = get_own(db, user, kind, for_update=True)
    if profile.status not in SUBMITTABLE_FROM:
        raise AppError("ILLEGAL_TRANSITION", details={"from": profile.status, "to": "pending"})
    missing = missing_for_approval(db, kind, profile)
    if missing:
        raise AppError("PROFILE_INCOMPLETE", details={"missing": missing})
    profile.status = "pending"
    profile.submitted_at = datetime.now(UTC)
    profile.rejection_reason = None
    db.commit()
    return profile
