"""Listings: create, edit, images, the status flow (task 1.4) and admin moderation (2.4).

Every status change goes through _move(), which allows only these moves:

    draft          -> pending_review   seller submits (needs a photo, a pickup pin and stock)
    pending_review -> active           admin approves (the seller profile must be approved)
    pending_review -> rejected         admin rejects, with a reason shown to the seller
    rejected       -> draft            the seller edits a rejected listing
    active         -> pending_review   the seller changes a matching field: material type,
                                       length, width, thickness, grade or photos
    active         -> sold_out         seller marks sold out, or stock reaches 0
    active         -> archived         seller archives
    archived       -> draft            seller relists
    sold_out       -> active           stock restoration only (restore_stock)
    any but archived -> archived       admin removes, with a reason

Anything else returns ILLEGAL_TRANSITION (409). Every move writes a listing_events row; admin
moves also write admin_logs, in the same transaction.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import lat_lng, pin_or_none
from app.models import Image, Listing, ListingEvent, MaterialCategory, MaterialType, SellerProfile, User
from app.schemas.common import PageParams, paginate
from app.schemas.listings import ListingIn, ListingOut, MaterialTypeBrief
from app.services import images as img_svc
from app.services import notifications
from app.services.admin_log import log_admin_action

MOVES: set[tuple[str, str]] = {
    ("draft", "pending_review"), ("pending_review", "active"), ("pending_review", "rejected"),
    ("rejected", "draft"), ("active", "pending_review"), ("active", "sold_out"), ("active", "archived"),
    ("archived", "draft"), ("sold_out", "active"),
    # admin removal
    ("draft", "archived"), ("pending_review", "archived"), ("rejected", "archived"), ("sold_out", "archived"),
}
SELLER_ACTIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "submit": (("draft",), "pending_review"),
    "archive": (("active",), "archived"),
    "mark_sold_out": (("active",), "sold_out"),
    "relist": (("archived",), "draft"),
}
ADMIN_ACTIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "approve": (("pending_review",), "active"),
    "reject": (("pending_review",), "rejected"),
    "remove": (("draft", "pending_review", "active", "rejected", "sold_out"), "archived"),
}
EDITABLE = ("draft", "pending_review", "rejected", "active")
# Changing one of these on an active listing sends it back to review (1.4). Photos count too.
MATCHING_FIELDS = ("material_type_id", "length_mm", "width_mm", "thickness_mm", "grade")
_PLAIN_FIELDS = ("title", "description", "quantity", "colour", "finish", "price", "weight_override_kg")
OWNER = "listing_id"


def _now() -> datetime:
    return datetime.now(UTC)


# ---------- status flow ----------

def _move(db: Session, listing: Listing, to: str, actor_id: int | None, data: dict[str, Any] | None = None) -> None:
    before = listing.status
    if (before, to) not in MOVES:
        raise AppError("ILLEGAL_TRANSITION", details={"from": before, "to": to})
    listing.status = to
    if to == "pending_review":
        listing.submitted_at = _now()
    db.add(ListingEvent(listing_id=listing.id, user_id=actor_id, event_type="status_change",
                        from_status=before, to_status=to, data=data))
    if to == "active":  # going live: work out which projects it can become (4.6)
        from app.services.listing_links import refresh_links  # here, as listing_links imports search -> listings

        # The session does not autoflush, and the link search reads only live listings from
        # the database, so the new status must be written first.
        db.flush()
        refresh_links(db, [listing.id], commit=False)


def _check_action(table: dict, action: str, listing: Listing) -> str:
    allowed_from, to = table[action]
    if listing.status not in allowed_from:
        raise AppError("ILLEGAL_TRANSITION", details={"from": listing.status, "to": to, "action": action})
    return to


def missing_for_submit(db: Session, listing: Listing) -> list[str]:
    missing = []
    if img_svc.count_for(db, OWNER, listing.id) == 0:
        missing.append("photo")
    if listing.location is None:
        missing.append("seller_location")
    if listing.quantity < 1:
        missing.append("quantity")
    return missing


def allowed_actions(status: str, seller_status: str) -> list[str]:
    if seller_status == "suspended":  # may wind down, not start new work (C24)
        return [a for a in ("archive", "mark_sold_out") if status in SELLER_ACTIONS[a][0]]
    actions = ["edit", "add_image"] if status in EDITABLE else []
    actions += [a for a, (src, _) in SELLER_ACTIONS.items() if status in src]
    return actions


# ---------- output ----------

def _material_briefs(db: Session, type_ids: set[int]) -> dict[int, MaterialTypeBrief]:
    rows = db.execute(
        select(MaterialType, MaterialCategory.slug)
        .join(MaterialCategory, MaterialCategory.id == MaterialType.category_id)
        .where(MaterialType.id.in_(type_ids))
    )
    return {t.id: MaterialTypeBrief(id=t.id, slug=t.slug, name=t.name, category_slug=cat, has_grain=t.has_grain)
            for t, cat in rows}


def weight_kg(listing: Listing, density: int | None) -> float | None:
    if listing.weight_override_kg is not None:
        return float(listing.weight_override_kg)
    if density is None:
        return None
    m3 = listing.length_mm * listing.width_mm * listing.thickness_mm / 1e9
    return round(m3 * density, 2)


def to_out_many(db: Session, listings: list[Listing], seller_status: dict[int, str] | None = None) -> list[ListingOut]:
    """One query each for pins, material types, densities and images, whatever the page size."""
    if not listings:
        return []
    ids = [x.id for x in listings]
    pins = {r.id: pin_or_none(r.lat, r.lng)
            for r in db.execute(select(Listing.id, *lat_lng(Listing.location)).where(Listing.id.in_(ids)))}
    type_ids = {x.material_type_id for x in listings}
    briefs = _material_briefs(db, type_ids)
    density = dict(db.execute(select(MaterialType.id, MaterialType.density_kg_m3)
                              .where(MaterialType.id.in_(type_ids))).all())
    imgs: dict[int, list[Image]] = {i: [] for i in ids}
    for im in db.scalars(select(Image).where(Image.listing_id.in_(ids)).order_by(Image.sort_order, Image.id)):
        imgs[im.listing_id].append(im)
    if seller_status is None:
        seller_ids = {x.seller_id for x in listings}
        seller_status = dict(db.execute(select(SellerProfile.id, SellerProfile.status)
                                        .where(SellerProfile.id.in_(seller_ids))).all())

    out = []
    for x in listings:
        missing = []
        if not imgs[x.id]:
            missing.append("photo")
        if pins[x.id] is None:
            missing.append("seller_location")
        if x.quantity < 1:
            missing.append("quantity")
        out.append(ListingOut(
            id=x.id, seller_id=x.seller_id, material_type=briefs[x.material_type_id], title=x.title,
            description=x.description, length_mm=x.length_mm, width_mm=x.width_mm, thickness_mm=x.thickness_mm,
            quantity=x.quantity, grade=x.grade, colour=x.colour, finish=x.finish, price=x.price,
            weight_override_kg=float(x.weight_override_kg) if x.weight_override_kg is not None else None,
            weight_kg=weight_kg(x, density.get(x.material_type_id)), delivery_available=x.delivery_available,
            location=pins[x.id], status=x.status, rejection_reason=x.rejection_reason,
            submitted_at=x.submitted_at, published_at=x.published_at, created_at=x.created_at,
            updated_at=x.updated_at, images=[img_svc.to_out(i) for i in imgs[x.id]],
            missing_for_submit=missing if x.status in ("draft", "rejected") else [],
            allowed_actions=allowed_actions(x.status, seller_status.get(x.seller_id, "approved")),
        ))
    return out


def to_out(db: Session, listing: Listing) -> ListingOut:
    db.refresh(listing)  # pick up server-side updated_at after a commit
    return to_out_many(db, [listing])[0]


# ---------- seller side ----------

def _copy_pin(db: Session, listing: Listing, seller: SellerProfile) -> None:
    """The listing pin follows the seller pickup pin. Copied inside SQL, so the geography
    value never has to be decoded in Python."""
    listing.location = select(SellerProfile.location).where(SellerProfile.id == seller.id).scalar_subquery()
    db.flush()
    db.expire(listing, ["location"])  # reloaded from the row on next access


def _material_type(db: Session, type_id: int) -> MaterialType:
    t = db.get(MaterialType, type_id)
    if t is None:
        raise AppError("UNKNOWN_MATERIAL_TYPE", details={"material_type_id": type_id})
    return t


def get_own(db: Session, seller: SellerProfile, listing_id: int, *, for_update: bool = False) -> Listing:
    """404 when missing, NOT_OWNER (403) when it belongs to another seller."""
    listing = db.get(Listing, listing_id, with_for_update=for_update)
    if listing is None:
        raise AppError("NOT_FOUND", details={"listing_id": listing_id})
    if listing.seller_id != seller.id:
        raise AppError("NOT_OWNER")
    return listing


def _fields(body: ListingIn) -> dict[str, Any]:
    data = {f: getattr(body, f) for f in _PLAIN_FIELDS}
    data.update(material_type_id=body.material_type_id, length_mm=body.length_mm, width_mm=body.width_mm,
                thickness_mm=body.thickness_mm, grade=body.grade)
    return data


def create(db: Session, user: User, seller: SellerProfile, body: ListingIn) -> Listing:
    _material_type(db, body.material_type_id)
    delivery = body.delivery_available if body.delivery_available is not None else seller.offers_delivery
    listing = Listing(seller_id=seller.id, status="draft", delivery_available=delivery, **_fields(body))
    db.add(listing)
    db.flush()
    _copy_pin(db, listing, seller)
    db.commit()
    return listing


def _after_change(db: Session, listing: Listing, user: User, fields: list[str]) -> None:
    """A rejected listing returns to draft on any edit; an active one goes back to review
    when a matching field or a photo changes."""
    if listing.status == "rejected":
        _move(db, listing, "draft", user.id, {"cause": "edited", "fields": fields})
    elif listing.status == "active":
        matching = [f for f in fields if f in MATCHING_FIELDS or f == "photos"]
        if matching:
            _move(db, listing, "pending_review", user.id, {"cause": "matching_field_changed", "fields": matching})


def update(db: Session, user: User, seller: SellerProfile, listing_id: int, body: ListingIn) -> Listing:
    listing = get_own(db, seller, listing_id, for_update=True)
    if listing.status not in EDITABLE:
        raise AppError("LISTING_NOT_EDITABLE", details={"status": listing.status})
    if body.material_type_id != listing.material_type_id:
        _material_type(db, body.material_type_id)

    new = _fields(body)
    if body.delivery_available is not None:
        new["delivery_available"] = body.delivery_available
    changed = {}
    for k, v in new.items():
        old = getattr(listing, k)
        old = float(old) if k == "weight_override_kg" and old is not None else old
        if old != v:
            changed[k] = {"old": old, "new": v}
            setattr(listing, k, v)
    _copy_pin(db, listing, seller)  # keep the pin in step with the seller's pickup pin
    if changed:
        db.add(ListingEvent(listing_id=listing.id, user_id=user.id, event_type="edit",
                            data={"changes": changed}))
        _after_change(db, listing, user, list(changed))
    db.commit()
    return listing


def seller_action(db: Session, user: User, seller: SellerProfile, listing_id: int, action: str) -> Listing:
    listing = get_own(db, seller, listing_id, for_update=True)
    to = _check_action(SELLER_ACTIONS, action, listing)
    if action == "submit":
        _copy_pin(db, listing, seller)
        missing = missing_for_submit(db, listing)
        if missing:
            raise AppError("LISTING_INCOMPLETE", details={"missing": missing})
        listing.rejection_reason = None
    if action == "mark_sold_out":
        listing.quantity = 0  # restored stock then counts up from zero
    _move(db, listing, to, user.id, {"cause": action})
    db.commit()
    return listing


def list_own(
    db: Session, seller: SellerProfile, params: PageParams, status: str | None
) -> tuple[list[ListingOut], int]:
    stmt = (select(Listing).where(Listing.seller_id == seller.id)
            .order_by(Listing.updated_at.desc(), Listing.id.desc()))
    if status:
        stmt = stmt.where(Listing.status == status)
    rows, total = paginate(db, stmt, params)
    return to_out_many(db, [r[0] for r in rows], {seller.id: seller.status}), total


# ---------- images ----------

def _editable_for_photos(db: Session, seller: SellerProfile, listing_id: int) -> Listing:
    listing = get_own(db, seller, listing_id, for_update=True)
    if listing.status not in EDITABLE:
        raise AppError("LISTING_NOT_EDITABLE", details={"status": listing.status})
    return listing


def add_image(db: Session, user: User, seller: SellerProfile, listing_id: int, data: bytes,
              is_primary: bool | None) -> Listing:
    listing = _editable_for_photos(db, seller, listing_id)
    row = img_svc.add_image(db, user, OWNER, listing.id, data, is_primary)
    _after_change(db, listing, user, ["photos"])
    try:
        db.commit()
    except Exception:
        db.rollback()
        img_svc.discard_files(row)
        raise
    return listing


def set_primary_image(db: Session, user: User, seller: SellerProfile, listing_id: int, image_id: int) -> Listing:
    listing = _editable_for_photos(db, seller, listing_id)
    img_svc.set_primary(db, OWNER, listing.id, image_id)
    db.commit()  # which photo leads is not a matching change; no new review
    return listing


def remove_image(db: Session, user: User, seller: SellerProfile, listing_id: int, image_id: int) -> Listing:
    listing = _editable_for_photos(db, seller, listing_id)
    row = img_svc.remove_image(db, OWNER, listing.id, image_id)
    _after_change(db, listing, user, ["photos"])
    db.commit()
    img_svc.discard_files(row)
    return listing


# ---------- stock (used by orders in phase 15) ----------

def take_stock(db: Session, listing: Listing, qty: int, actor_id: int | None) -> None:
    """The caller holds the row lock (SELECT FOR UPDATE, ascending id order). Reaching 0
    marks the listing sold_out."""
    if qty < 1 or listing.status != "active" or qty > listing.quantity:
        raise AppError("CONFLICT", details={"listing_id": listing.id, "available": listing.quantity,
                                            "status": listing.status})
    listing.quantity -= qty
    if listing.quantity == 0:
        _move(db, listing, "sold_out", actor_id, {"cause": "stock_reached_zero"})


def restore_stock(db: Session, listing: Listing, qty: int, actor_id: int | None) -> None:
    """Gives stock back (cancel, reject, expiry). Only a sold_out listing becomes active
    again; an archived or moderated listing keeps its status (1.4, section 9)."""
    if qty < 1:
        raise ValueError(qty)
    listing.quantity += qty
    if listing.status == "sold_out":
        _move(db, listing, "active", actor_id, {"cause": "stock_restored", "qty": qty})


# ---------- admin side ----------

def _like(q: str) -> str:
    escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _seller_brief(seller: SellerProfile, owner: User) -> dict[str, Any]:
    return dict(id=seller.id, business_name=seller.business_name, status=seller.status, city=seller.city,
                user_id=owner.id, user_email=owner.email, user_full_name=owner.full_name)


def admin_queue(db: Session, params: PageParams, status: str, q: str | None, seller_id: int | None,
                material_type_id: int | None) -> tuple[list[dict[str, Any]], int]:
    """pending_review: oldest submission first. Other statuses: most recently changed first."""
    stmt = (select(Listing, SellerProfile, User)
            .join(SellerProfile, SellerProfile.id == Listing.seller_id)
            .join(User, User.id == SellerProfile.user_id)
            .where(Listing.status == status))
    if status == "pending_review":
        stmt = stmt.order_by(Listing.submitted_at.asc().nulls_last(), Listing.id)
    else:
        stmt = stmt.order_by(Listing.updated_at.desc(), Listing.id.desc())
    if q:
        stmt = stmt.where(or_(Listing.title.ilike(_like(q), escape="\\"),
                              SellerProfile.business_name.ilike(_like(q), escape="\\")))
    if seller_id is not None:
        stmt = stmt.where(Listing.seller_id == seller_id)
    if material_type_id is not None:
        stmt = stmt.where(Listing.material_type_id == material_type_id)
    rows, total = paginate(db, stmt, params)
    outs = to_out_many(db, [r[0] for r in rows], {r[1].id: r[1].status for r in rows})
    return [dict(listing=o, seller=_seller_brief(r[1], r[2])) for o, r in zip(outs, rows, strict=True)], total


def admin_detail(db: Session, listing_id: int) -> dict[str, Any]:
    listing = db.get(Listing, listing_id)
    if listing is None:
        raise AppError("NOT_FOUND", details={"listing_id": listing_id})
    db.refresh(listing)
    seller = db.get(SellerProfile, listing.seller_id)
    owner = db.get(User, seller.user_id)
    events = db.scalars(select(ListingEvent).where(ListingEvent.listing_id == listing.id,
                                                   ListingEvent.event_type != "view")
                        .order_by(ListingEvent.created_at.desc(), ListingEvent.id.desc()).limit(50))
    return dict(listing=to_out_many(db, [listing], {seller.id: seller.status})[0],
                seller=_seller_brief(seller, owner), events=list(events))


def admin_action(db: Session, admin: User, listing_id: int, action: str, reason: str | None) -> dict[str, Any]:
    listing = db.get(Listing, listing_id, with_for_update=True)
    if listing is None:
        raise AppError("NOT_FOUND", details={"listing_id": listing_id})
    to = _check_action(ADMIN_ACTIONS, action, listing)
    if action == "approve":
        seller = db.get(SellerProfile, listing.seller_id)
        if seller.status != "approved":
            raise AppError("SELLER_NOT_APPROVED", details={"seller_status": seller.status})
        missing = missing_for_submit(db, listing)  # a photo may have been removed while pending
        if missing:
            raise AppError("LISTING_INCOMPLETE", details={"missing": missing})
        listing.published_at = _now()
        listing.rejection_reason = None
    else:
        listing.rejection_reason = reason
    listing.reviewed_at = _now()
    listing.reviewed_by = admin.id
    before = listing.status
    _move(db, listing, to, admin.id, {"cause": f"admin_{action}", "reason": reason})
    log_admin_action(db, admin, f"listing.{action}", "listing", listing.id, reason,
                     {"from": before, "to": to, "seller_id": listing.seller_id})
    owner_id = db.scalar(select(SellerProfile.user_id).where(SellerProfile.id == listing.seller_id))
    notifications.item_moderated(db, "listing", listing.id, listing.title, owner_id, action, reason)
    db.commit()
    return admin_detail(db, listing.id)


# ---------- reference data ----------

def material_catalogue(db: Session) -> list[dict[str, Any]]:
    cats = list(db.scalars(select(MaterialCategory).order_by(MaterialCategory.sort_order, MaterialCategory.name)))
    types: dict[int, list] = {c.id: [] for c in cats}
    for t in db.scalars(select(MaterialType).order_by(MaterialType.name)):
        types.setdefault(t.category_id, []).append(t)
    return [dict(id=c.id, slug=c.slug, name=c.name, kind=c.kind,
                 types=[dict(id=t.id, slug=t.slug, name=t.name, density_kg_m3=t.density_kg_m3,
                             has_grain=t.has_grain) for t in types[c.id]]) for c in cats]
