"""Craftsman layer (phase 12).

Portfolio (3.7, UC-04): any craftsman profile that is not suspended manages its own items, so
a draft profile can add the photo it needs for approval. A new or edited item is pending, and
only approved items are public. Admins approve or reject each item (UC-06).

Services and labour rates (3.9, C15): an approved craftsman replaces the whole list in one PUT.
A rate is one fixed fee per published template at its default sizes, shown as an estimate.

Directory (3.8, C10): approved craftsmen with active accounts, filtered by skill, distance,
rating and availability. best_match ranks by skill match, then distance, then rating, then
availability; with a template, its category is the skill to match.
"""

from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, func, literal, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import (
    CraftsmanProfile,
    CraftsmanSkill,
    CraftsmanTemplateRate,
    Image,
    PortfolioItem,
    ServiceOffer,
    Template,
    TemplateCategory,
    User,
)
from app.schemas.common import PageParams, paginate
from app.schemas.craftsmen import (
    CraftsmanCard,
    CraftsmanPublic,
    DirectoryParams,
    PortfolioItemIn,
    PortfolioItemOut,
    PublicPortfolioItem,
    RateOut,
    RatesIn,
    ServiceOfferOut,
    ServicesIn,
)
from app.schemas.search import DISTANCE_NOTE
from app.schemas.templates import TemplateCategoryOut
from app.services import images, notifications
from app.services import profiles as profile_svc
from app.services.admin_log import log_admin_action
from app.services.search import resolve_origin

OWNER = "portfolio_item_id"
MAX_PORTFOLIO_ITEMS = 30
ADMIN_ACTIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "approve": (("pending",), "approved"),
    "reject": (("pending", "approved"), "rejected"),  # an approved item can be taken down
}
NO_ORIGIN_NOTE = "Add a location pin in your preferences (or pass lat and lng) to see distances."


def _now() -> datetime:
    return datetime.now(UTC)


def _like(q: str) -> str:
    escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _categories(db: Session, ids: Iterable[int | None]) -> dict[int, TemplateCategoryOut]:
    wanted = {i for i in ids if i is not None}
    if not wanted:
        return {}
    rows = db.scalars(select(TemplateCategory).where(TemplateCategory.id.in_(wanted)))
    return {c.id: TemplateCategoryOut.model_validate(c) for c in rows}


def _check_categories(db: Session, ids: Iterable[int | None]) -> None:
    wanted = {i for i in ids if i is not None}
    if wanted and len(_categories(db, wanted)) != len(wanted):
        raise AppError("UNKNOWN_CATEGORY", details={"category_ids": sorted(wanted)})


# ---------- portfolio (owner) ----------

def own_profile(db: Session, user: User, *, change: bool = False, for_update: bool = False) -> CraftsmanProfile:
    """change=True refuses a suspended profile: it cannot add or edit work (UC-04)."""
    profile = profile_svc.get_own(db, user, "craftsman", for_update=for_update)
    if change and profile.status == "suspended":
        raise AppError("PROFILE_SUSPENDED", details={"capability": "craftsman", "status": "suspended"})
    return profile


def _images_by_item(db: Session, item_ids: list[int]) -> dict[int, list[Image]]:
    out: dict[int, list[Image]] = defaultdict(list)
    if item_ids:
        for img in db.scalars(select(Image).where(Image.portfolio_item_id.in_(item_ids))
                              .order_by(Image.sort_order, Image.id)):
            out[img.portfolio_item_id].append(img)
    return out


def portfolio_out(db: Session, items: list[PortfolioItem]) -> list[PortfolioItemOut]:
    imgs = _images_by_item(db, [i.id for i in items])
    cats = _categories(db, (i.category_id for i in items))
    return [PortfolioItemOut(
        id=i.id, title=i.title, description=i.description, category=cats.get(i.category_id),
        status=i.status, rejection_reason=i.rejection_reason, reviewed_at=i.reviewed_at,
        created_at=i.created_at, updated_at=i.updated_at, images=[images.to_out(m) for m in imgs[i.id]],
    ) for i in items]


def list_portfolio(db: Session, user: User) -> list[PortfolioItemOut]:
    profile = own_profile(db, user)
    items = list(db.scalars(select(PortfolioItem).where(PortfolioItem.craftsman_id == profile.id)
                            .order_by(PortfolioItem.created_at.desc(), PortfolioItem.id.desc())))
    return portfolio_out(db, items)


def _own_item(db: Session, profile: CraftsmanProfile, item_id: int) -> PortfolioItem:
    item = db.get(PortfolioItem, item_id, with_for_update=True)
    if item is None or item.craftsman_id != profile.id:
        raise AppError("NOT_FOUND", details={"portfolio_item_id": item_id})
    return item


def _back_to_review(item: PortfolioItem) -> None:
    """New content is checked again before it is public. A rejected item that is edited is
    submitted again (UC-06)."""
    item.status = "pending"
    item.rejection_reason = None
    item.reviewed_at = None
    item.reviewed_by = None


def _item_result(db: Session, item: PortfolioItem) -> PortfolioItemOut:
    db.refresh(item)
    return portfolio_out(db, [item])[0]


def create_item(db: Session, user: User, body: PortfolioItemIn) -> PortfolioItemOut:
    profile = own_profile(db, user, change=True, for_update=True)  # the lock serialises the limit check
    count = db.scalar(select(func.count()).select_from(PortfolioItem).where(PortfolioItem.craftsman_id == profile.id))
    if count >= MAX_PORTFOLIO_ITEMS:
        raise AppError("PORTFOLIO_LIMIT_REACHED", details={"max": MAX_PORTFOLIO_ITEMS})
    _check_categories(db, [body.category_id])
    item = PortfolioItem(craftsman_id=profile.id, status="pending", **body.model_dump())
    db.add(item)
    db.commit()
    return _item_result(db, item)


def update_item(db: Session, user: User, item_id: int, body: PortfolioItemIn) -> PortfolioItemOut:
    profile = own_profile(db, user, change=True)
    item = _own_item(db, profile, item_id)
    _check_categories(db, [body.category_id])
    for k, v in body.model_dump().items():
        setattr(item, k, v)
    _back_to_review(item)
    db.commit()
    return _item_result(db, item)


def delete_item(db: Session, user: User, item_id: int) -> None:
    """Allowed while suspended too: removing work is never blocked."""
    profile = own_profile(db, user)
    item = _own_item(db, profile, item_id)
    files = images.images_for(db, OWNER, item.id)
    db.delete(item)  # image rows cascade in the database
    db.commit()
    for img in files:
        images.discard_files(img)


def add_item_image(db: Session, user: User, item_id: int, data: bytes, is_primary: bool | None) -> PortfolioItemOut:
    profile = own_profile(db, user, change=True)
    item = _own_item(db, profile, item_id)
    images.add_image(db, user, OWNER, item.id, data, is_primary)
    _back_to_review(item)
    db.commit()
    return _item_result(db, item)


def set_item_primary(db: Session, user: User, item_id: int, image_id: int) -> PortfolioItemOut:
    profile = own_profile(db, user, change=True)
    item = _own_item(db, profile, item_id)
    images.set_primary(db, OWNER, item.id, image_id)
    db.commit()
    return _item_result(db, item)


def remove_item_image(db: Session, user: User, item_id: int, image_id: int) -> PortfolioItemOut:
    """Removing a photo does not need review, unless it was the last one."""
    profile = own_profile(db, user)
    item = _own_item(db, profile, item_id)
    img = images.remove_image(db, OWNER, item.id, image_id)
    if images.count_for(db, OWNER, item.id) == 0 and item.status == "approved":
        _back_to_review(item)
    db.commit()
    images.discard_files(img)
    return _item_result(db, item)


# ---------- services and rates ----------

def get_services(db: Session, profile: CraftsmanProfile, *, active_only: bool = False) -> list[ServiceOfferOut]:
    stmt = select(ServiceOffer).where(ServiceOffer.craftsman_id == profile.id)
    if active_only:
        stmt = stmt.where(ServiceOffer.is_active.is_(True))
    return [ServiceOfferOut.model_validate(s) for s in db.scalars(stmt.order_by(ServiceOffer.id))]


def put_services(db: Session, profile: CraftsmanProfile, body: ServicesIn) -> list[ServiceOfferOut]:
    _check_categories(db, (s.category_id for s in body.services))
    db.execute(delete(ServiceOffer).where(ServiceOffer.craftsman_id == profile.id))
    db.add_all(ServiceOffer(craftsman_id=profile.id, **s.model_dump()) for s in body.services)
    db.commit()
    return get_services(db, profile)


def get_rates(db: Session, craftsman_id: int, template_ids: Iterable[int] | None = None) -> list[RateOut]:
    """Rates on published templates only, by template title."""
    stmt = (select(CraftsmanTemplateRate, Template)
            .join(Template, Template.id == CraftsmanTemplateRate.template_id)
            .where(CraftsmanTemplateRate.craftsman_id == craftsman_id, Template.status == "published")
            .order_by(Template.title, Template.id))
    if template_ids is not None:
        stmt = stmt.where(Template.id.in_(list(template_ids)))
    return [RateOut(template_id=t.id, template_slug=t.slug, template_title=t.title, labour_fee=r.labour_fee,
                    notes=r.notes) for r, t in db.execute(stmt)]


def put_rates(db: Session, profile: CraftsmanProfile, body: RatesIn) -> list[RateOut]:
    slugs = [r.template_slug for r in body.rates]
    found = dict(db.execute(select(Template.slug, Template.id)
                            .where(Template.slug.in_(slugs), Template.status == "published")).all())
    unknown = sorted(set(slugs) - set(found))
    if unknown:
        raise AppError("UNKNOWN_TEMPLATE", details={"template_slugs": unknown})
    db.execute(delete(CraftsmanTemplateRate).where(CraftsmanTemplateRate.craftsman_id == profile.id))
    db.add_all(CraftsmanTemplateRate(craftsman_id=profile.id, template_id=found[r.template_slug],
                                     labour_fee=r.labour_fee, notes=r.notes) for r in body.rates)
    db.commit()
    return get_rates(db, profile.id)


# ---------- directory and public profile ----------

def _public_craftsmen():
    return (select(CraftsmanProfile)
            .join(User, User.id == CraftsmanProfile.user_id)
            .where(CraftsmanProfile.status == "approved", User.is_active.is_(True)))


def _skills_by_craftsman(db: Session, ids: list[int]) -> dict[int, list[TemplateCategoryOut]]:
    out: dict[int, list[TemplateCategoryOut]] = defaultdict(list)
    if ids:
        rows = db.execute(select(CraftsmanSkill.craftsman_id, TemplateCategory)
                          .join(TemplateCategory, TemplateCategory.id == CraftsmanSkill.category_id)
                          .where(CraftsmanSkill.craftsman_id.in_(ids))
                          .order_by(TemplateCategory.sort_order, TemplateCategory.name))
        for cid, cat in rows:
            out[cid].append(TemplateCategoryOut.model_validate(cat))
    return out


def _covers(db: Session, ids: list[int]) -> dict[int, Image]:
    """The primary photo of each craftsman's newest approved portfolio item."""
    out: dict[int, Image] = {}
    if ids:
        rows = db.execute(select(PortfolioItem.craftsman_id, Image)
                          .join(Image, Image.portfolio_item_id == PortfolioItem.id)
                          .where(PortfolioItem.craftsman_id.in_(ids), PortfolioItem.status == "approved",
                                 Image.is_primary.is_(True))
                          .order_by(PortfolioItem.created_at.desc(), PortfolioItem.id.desc()))
        for cid, img in rows:
            out.setdefault(cid, img)
    return out


def _km(metres: float | None) -> float | None:
    return None if metres is None else round(metres / 1000, 1)


def _card_fields(c: CraftsmanProfile, distance_m: float | None, skills, cover: Image | None) -> dict[str, Any]:
    return dict(
        id=c.id, display_name=c.display_name, city=c.city, years_experience=c.years_experience,
        is_available=c.is_available, skills=skills,
        rating_avg=float(c.rating_avg) if c.rating_avg is not None else None, rating_count=c.rating_count,
        distance_km=_km(distance_m), offers_delivery=c.offers_delivery,
        cover=images.to_out(cover) if cover else None,
    )


def directory(db: Session, user: User | None, p: DirectoryParams) -> dict[str, Any]:
    origin, source = resolve_origin(db, user, p.lat, p.lng)
    if origin is None and (p.radius_km is not None or p.sort == "nearest"):
        raise AppError("LOCATION_REQUIRED", details={
            "reason": "Pass lat and lng, or save a location pin in your preferences."})

    template_cat, template_id = None, None
    wanted: list[int] = []
    if p.template:
        row = db.execute(select(Template.id, Template.category_id)
                         .where(Template.slug == p.template, Template.status == "published")).first()
        if row is None:
            raise AppError("NOT_FOUND", details={"template": p.template})
        template_id, cat_id = row
        wanted = [cat_id]
        template_cat = _categories(db, wanted).get(cat_id)
    skill_ids = list(db.scalars(select(TemplateCategory.id).where(TemplateCategory.slug.in_(p.skill)))) \
        if p.skill else []
    if not p.template:
        wanted = skill_ids

    distance = func.ST_Distance(CraftsmanProfile.location, origin) if origin is not None else literal(None)
    if wanted:
        match = (select(func.count()).select_from(CraftsmanSkill)
                 .where(CraftsmanSkill.craftsman_id == CraftsmanProfile.id,
                        CraftsmanSkill.category_id.in_(wanted))
                 .correlate(CraftsmanProfile).scalar_subquery())
    else:
        match = literal(0)
    stmt = _public_craftsmen().add_columns(distance.label("distance_m"), match.label("skill_match"))

    if p.skill:
        stmt = stmt.where(CraftsmanProfile.id.in_(
            select(CraftsmanSkill.craftsman_id).where(CraftsmanSkill.category_id.in_(skill_ids))))
    for word in (p.q or "").split():
        stmt = stmt.where(or_(CraftsmanProfile.display_name.ilike(_like(word), escape="\\"),
                              CraftsmanProfile.bio.ilike(_like(word), escape="\\")))
    if p.radius_km is not None:
        stmt = stmt.where(func.ST_DWithin(CraftsmanProfile.location, origin, p.radius_km * 1000))
    if p.min_rating is not None:
        stmt = stmt.where(CraftsmanProfile.rating_avg >= p.min_rating)
    if p.available is not None:
        stmt = stmt.where(CraftsmanProfile.is_available.is_(p.available))

    by_skill = match.desc()
    by_distance = distance.asc().nulls_last() if origin is not None else None
    by_rating = (CraftsmanProfile.rating_avg.desc().nulls_last(), CraftsmanProfile.rating_count.desc())
    by_available = CraftsmanProfile.is_available.desc()
    if p.sort == "nearest":
        order = [by_distance, by_skill, *by_rating, by_available]
    elif p.sort == "rating":
        order = [*by_rating, by_skill, by_distance, by_available]
    else:  # best_match (C10)
        order = [by_skill, by_distance, *by_rating, by_available]
    order = [o for o in order if o is not None]
    stmt = stmt.order_by(*order, CraftsmanProfile.display_name, CraftsmanProfile.id)

    rows, total = paginate(db, stmt, PageParams(limit=p.limit, offset=p.offset))
    ids = [r[0].id for r in rows]
    skills = _skills_by_craftsman(db, ids)
    covers = _covers(db, ids)
    fees: dict[int, int] = {}
    if template_id is not None and ids:
        fees = dict(db.execute(select(CraftsmanTemplateRate.craftsman_id, CraftsmanTemplateRate.labour_fee)
                               .where(CraftsmanTemplateRate.template_id == template_id,
                                      CraftsmanTemplateRate.craftsman_id.in_(ids))).all())
    items = [CraftsmanCard(**_card_fields(c, dist, skills[c.id], covers.get(c.id)), skill_match=m,
                           labour_fee=fees.get(c.id)) for c, dist, m in rows]
    return dict(items=items, total=total, limit=p.limit, offset=p.offset, origin=source,
                distance_note=DISTANCE_NOTE if source else NO_ORIGIN_NOTE, template=template_cat)


def public_profile(db: Session, user: User | None, craftsman_id: int, lat: float | None = None,
                   lng: float | None = None) -> CraftsmanPublic:
    origin, _ = resolve_origin(db, user, lat, lng)
    distance = func.ST_Distance(CraftsmanProfile.location, origin) if origin is not None else literal(None)
    row = db.execute(_public_craftsmen().add_columns(distance, User.created_at)
                     .where(CraftsmanProfile.id == craftsman_id)).first()
    if row is None:
        raise AppError("NOT_FOUND", details={"craftsman_id": craftsman_id})
    c, dist, member_since = row
    items = list(db.scalars(select(PortfolioItem)
                            .where(PortfolioItem.craftsman_id == c.id, PortfolioItem.status == "approved")
                            .order_by(PortfolioItem.created_at.desc(), PortfolioItem.id.desc())))
    imgs = _images_by_item(db, [i.id for i in items])
    cats = _categories(db, (i.category_id for i in items))
    portfolio = [PublicPortfolioItem(id=i.id, title=i.title, description=i.description,
                                     category=cats.get(i.category_id),
                                     images=[images.to_out(m) for m in imgs[i.id]])
                 for i in items if imgs[i.id]]  # an item whose photos were all removed waits for review
    return CraftsmanPublic(
        **_card_fields(c, dist, _skills_by_craftsman(db, [c.id])[c.id], _covers(db, [c.id]).get(c.id)),
        skill_match=0, bio=c.bio, delivery_radius_km=c.delivery_radius_km, delivery_base_fee=c.delivery_base_fee,
        delivery_fee_per_km=c.delivery_fee_per_km, member_since=member_since, portfolio=portfolio,
        services=get_services(db, c, active_only=True), rates=get_rates(db, c.id),
    )


# ---------- admin moderation ----------

def _admin_row(item: PortfolioItem, c: CraftsmanProfile, owner: User, out: PortfolioItemOut) -> dict[str, Any]:
    return dict(item=out, craftsman=dict(id=c.id, display_name=c.display_name, status=c.status,
                                         user_id=owner.id, user_email=owner.email))


def admin_queue(db: Session, params: PageParams, statuses: list[str], q: str | None,
                craftsman_id: int | None) -> tuple[list[dict[str, Any]], int]:
    """Only pending: oldest change first (a queue). Otherwise newest change first."""
    stmt = (select(PortfolioItem, CraftsmanProfile, User)
            .join(CraftsmanProfile, CraftsmanProfile.id == PortfolioItem.craftsman_id)
            .join(User, User.id == CraftsmanProfile.user_id)
            .where(PortfolioItem.status.in_(statuses)))
    if statuses == ["pending"]:
        stmt = stmt.order_by(PortfolioItem.updated_at.asc(), PortfolioItem.id)
    else:
        stmt = stmt.order_by(PortfolioItem.updated_at.desc(), PortfolioItem.id.desc())
    if q:
        stmt = stmt.where(or_(PortfolioItem.title.ilike(_like(q), escape="\\"),
                              CraftsmanProfile.display_name.ilike(_like(q), escape="\\")))
    if craftsman_id is not None:
        stmt = stmt.where(PortfolioItem.craftsman_id == craftsman_id)
    rows, total = paginate(db, stmt, params)
    outs = portfolio_out(db, [r[0] for r in rows])
    return [_admin_row(i, c, u, o) for (i, c, u), o in zip(rows, outs, strict=True)], total


def admin_detail(db: Session, item_id: int) -> dict[str, Any]:
    row = db.execute(select(PortfolioItem, CraftsmanProfile, User)
                     .join(CraftsmanProfile, CraftsmanProfile.id == PortfolioItem.craftsman_id)
                     .join(User, User.id == CraftsmanProfile.user_id)
                     .where(PortfolioItem.id == item_id)
                     .execution_options(populate_existing=True)).first()
    if row is None:
        raise AppError("NOT_FOUND", details={"portfolio_item_id": item_id})
    item, c, owner = row
    return _admin_row(item, c, owner, portfolio_out(db, [item])[0])


def admin_action(db: Session, admin: User, item_id: int, action: str, reason: str | None) -> dict[str, Any]:
    item = db.get(PortfolioItem, item_id, with_for_update=True)
    if item is None:
        raise AppError("NOT_FOUND", details={"portfolio_item_id": item_id})
    allowed_from, to = ADMIN_ACTIONS[action]
    if item.status not in allowed_from:
        raise AppError("ILLEGAL_TRANSITION", details={"from": item.status, "to": to})
    if action == "approve" and images.count_for(db, OWNER, item.id) == 0:
        raise AppError("PORTFOLIO_INCOMPLETE", details={"missing": ["photo"]})
    before = item.status
    item.status = to
    item.rejection_reason = reason if action == "reject" else None
    item.reviewed_at = _now()
    item.reviewed_by = admin.id
    log_admin_action(db, admin, f"portfolio_item.{action}", "portfolio_item", item.id, reason,
                     {"from": before, "to": to, "craftsman_id": item.craftsman_id})
    owner_id = db.scalar(select(CraftsmanProfile.user_id).where(CraftsmanProfile.id == item.craftsman_id))
    notifications.item_moderated(db, "portfolio_item", item.id, item.title, owner_id, action, reason)
    db.commit()
    return admin_detail(db, item.id)
