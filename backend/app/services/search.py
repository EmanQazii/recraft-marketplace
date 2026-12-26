"""Public marketplace search and listing detail (task 2.3).

Only listings buyers can act on are public: status active (or sold_out when in_stock=false),
from an approved seller whose account is active. Distances are straight-line PostGIS
estimates (DB5, O4), measured from the lat/lng in the query or else the buyer's saved pin.
"""

import re
from typing import Any

from sqlalchemy import Select, and_, false, func, literal, literal_column, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import lat_lng
from app.models import (
    BuyerPreferences,
    Image,
    Listing,
    ListingEvent,
    MaterialCategory,
    MaterialType,
    SellerProfile,
    User,
)
from app.schemas.search import DISTANCE_NOTE, ListingCard, SearchParams
from app.services import images as img_svc
from app.services.listings import _material_briefs, weight_kg
from app.services.settings import get_setting

PUBLIC_STATUSES = ("active", "sold_out")
_WORD = re.compile(r"\w+", re.UNICODE)
_CFG = literal_column("'english'::regconfig")
_SIMPLE = literal_column("'simple'::regconfig")  # unstemmed, for prefixes the stemmer rewrites


def _escape_like(s: str) -> str:
    return "%" + s.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _words(q: str | None) -> list[str]:
    """Letters, digits and underscores only, so query text can never carry tsquery operators."""
    return _WORD.findall(q or "")[:8]


def _prefix(words: list[str]):
    return func.to_tsquery(_CFG, " & ".join(f"{w}:*" for w in words))


def _text_filter(words: list[str]):
    """Every word must match, as a prefix, in the listing text (GIN index) or in the material
    type name, so 'oak ply' finds an oak-coloured plywood listing. A stop word such as 'the'
    becomes an empty English query (numnode 0) and is skipped.

    Each word is tried stemmed and unstemmed: the English stemmer rewrites some prefixes
    ('ply' becomes 'pli', which is not a prefix of 'plywood'), and the unstemmed form still
    matches those."""
    conds = []
    for w in words:
        english = _prefix([w])
        wq = english.op("||")(func.to_tsquery(_SIMPLE, f"{w}:*"))  # tsquery OR
        type_ids = select(MaterialType.id).where(func.to_tsvector(_CFG, MaterialType.name).op("@@")(wq))
        conds.append(or_(func.numnode(english) == 0, Listing.search_vector.op("@@")(wq),
                         Listing.material_type_id.in_(type_ids)))
    return and_(*conds)


# ---------- origin ----------

def resolve_origin(db: Session, user: User | None, lat: float | None, lng: float | None):
    """Returns (geography expression, source) or (None, None)."""
    if lat is not None and lng is not None:
        return _geog(lat, lng), "query"
    if user is not None:
        row = db.execute(select(*lat_lng(BuyerPreferences.location))
                         .where(BuyerPreferences.user_id == user.id,
                                BuyerPreferences.location.is_not(None))).first()
        if row is not None:
            return _geog(row.lat, row.lng), "buyer_pin"
    return None, None


def _geog(lat: float, lng: float):
    return func.ST_GeogFromText(literal(f"SRID=4326;POINT({float(lng)} {float(lat)})"))


def _km(metres: float | None) -> float | None:
    return None if metres is None else round(metres / 1000, 1)


# ---------- search ----------

def _public(stmt: Select, in_stock: bool) -> Select:
    stmt = (stmt.join(SellerProfile, SellerProfile.id == Listing.seller_id)
            .join(User, User.id == SellerProfile.user_id)
            .where(SellerProfile.status == "approved", User.is_active.is_(True)))
    if in_stock:
        return stmt.where(Listing.status == "active", Listing.quantity > 0)
    return stmt.where(Listing.status.in_(PUBLIC_STATUSES))


def search(db: Session, user: User | None, p: SearchParams) -> dict[str, Any]:
    origin, source = resolve_origin(db, user, p.lat, p.lng)
    if origin is None and (p.radius_km is not None or p.sort == "nearest"):
        raise AppError("LOCATION_REQUIRED", details={
            "reason": "Pass lat and lng, or save a location pin in your preferences."})

    distance = func.ST_Distance(Listing.location, origin) if origin is not None else literal(None)
    words = _words(p.q)
    tsq = _prefix(words) if words else None
    rank = func.ts_rank_cd(Listing.search_vector, tsq) if tsq is not None else literal(0)

    stmt = _public(select(Listing, SellerProfile, distance.label("distance_m")), p.in_stock)
    stmt = stmt.join(MaterialType, MaterialType.id == Listing.material_type_id)
    if p.q and tsq is None:
        stmt = stmt.where(false())  # only punctuation: nothing can match
    if words:
        stmt = stmt.where(_text_filter(words))
    if p.category:
        stmt = stmt.join(MaterialCategory, MaterialCategory.id == MaterialType.category_id).where(
            MaterialCategory.slug.in_(p.category))
    if p.material_type_id:
        stmt = stmt.where(Listing.material_type_id.in_(p.material_type_id))
    if p.min_price is not None:
        stmt = stmt.where(Listing.price >= p.min_price)
    if p.max_price is not None:
        stmt = stmt.where(Listing.price <= p.max_price)
    if p.thickness_mm is not None:
        tol = int(get_setting(db, "thickness_tolerance_mm"))
        stmt = stmt.where(Listing.thickness_mm.between(p.thickness_mm - tol, p.thickness_mm + tol))
    if p.min_length_mm is not None or p.min_width_mm is not None:
        a, b = p.min_length_mm or 0, p.min_width_mm or 0
        stmt = stmt.where(or_(and_(Listing.length_mm >= a, Listing.width_mm >= b),
                              and_(Listing.length_mm >= b, Listing.width_mm >= a)))
    if p.grade:
        stmt = stmt.where(Listing.grade.in_(p.grade))
    if p.colour:
        stmt = stmt.where(Listing.colour.ilike(_escape_like(p.colour), escape="\\"))
    if p.finish:
        stmt = stmt.where(Listing.finish.ilike(_escape_like(p.finish), escape="\\"))
    if p.delivery_available is not None:
        stmt = stmt.where(Listing.delivery_available.is_(p.delivery_available))
    if p.radius_km is not None:
        stmt = stmt.where(func.ST_DWithin(Listing.location, origin, p.radius_km * 1000))

    newest = (Listing.published_at.desc().nulls_last(), Listing.id.desc())
    if p.sort == "newest":
        order = newest
    elif p.sort == "price_asc":
        order = (Listing.price.asc(), Listing.id.asc())
    elif p.sort == "price_desc":
        order = (Listing.price.desc(), Listing.id.desc())
    elif p.sort == "nearest":
        order = (distance.asc(), Listing.id.asc())
    else:  # best_match
        order = ((rank.desc(),) if tsq is not None else ()) + \
                ((distance.asc(),) if origin is not None else ()) + newest
    stmt = stmt.order_by(*order)

    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = list(db.execute(stmt.limit(p.limit).offset(p.offset)))
    return dict(items=_cards(db, rows), total=total, limit=p.limit, offset=p.offset, origin=source,
                distance_note=DISTANCE_NOTE if source else None)


def _primary_images(db: Session, ids: list[int]) -> dict[int, Image]:
    """The primary photo, or the first one if none is flagged."""
    out: dict[int, Image] = {}
    stmt = (select(Image).where(Image.listing_id.in_(ids))
            .order_by(Image.listing_id, Image.is_primary.desc(), Image.sort_order, Image.id))
    for im in db.scalars(stmt):
        out.setdefault(im.listing_id, im)
    return out


def _cards(db: Session, rows: list) -> list[ListingCard]:
    if not rows:
        return []
    listings = [r[0] for r in rows]
    briefs = _material_briefs(db, {x.material_type_id for x in listings})
    images = _primary_images(db, [x.id for x in listings])
    return [ListingCard(
        id=x.id, title=x.title, material_type=briefs[x.material_type_id], length_mm=x.length_mm,
        width_mm=x.width_mm, thickness_mm=x.thickness_mm, grade=x.grade, colour=x.colour, finish=x.finish,
        price=x.price, quantity=x.quantity, in_stock=x.status == "active" and x.quantity > 0,
        delivery_available=x.delivery_available,
        image=img_svc.to_out(images[x.id]) if x.id in images else None,
        seller=dict(id=seller.id, business_name=seller.business_name, city=seller.city),
        distance_km=_km(dist), published_at=x.published_at,
    ) for x, seller, dist in rows]


# ---------- detail ----------

def detail(db: Session, user: User | None, listing_id: int, lat: float | None, lng: float | None) -> dict[str, Any]:
    """Public listings for everyone; the owner and admins also see non-public ones (a preview).
    Every view by someone other than the owner writes a listing_events row (2.3, stats in 7.1)."""
    origin, source = resolve_origin(db, user, lat, lng)
    distance = func.ST_Distance(Listing.location, origin) if origin is not None else literal(None)
    row = db.execute(select(Listing, SellerProfile, User, distance.label("distance_m"))
                     .join(SellerProfile, SellerProfile.id == Listing.seller_id)
                     .join(User, User.id == SellerProfile.user_id)
                     .where(Listing.id == listing_id)).first()
    if row is None:
        raise AppError("NOT_FOUND", details={"listing_id": listing_id})
    listing, seller, owner, dist = row
    is_own = user is not None and user.id == owner.id
    public = listing.status in PUBLIC_STATUSES and seller.status == "approved" and owner.is_active
    if not public and not (is_own or (user is not None and user.is_admin)):
        raise AppError("NOT_FOUND", details={"listing_id": listing_id})

    if public and not is_own:
        db.add(ListingEvent(listing_id=listing.id, user_id=user.id if user else None, event_type="view",
                            data={"origin": source} if source else None))
        db.commit()

    material = db.get(MaterialType, listing.material_type_id)
    active = db.scalar(select(func.count()).select_from(Listing).where(
        Listing.seller_id == seller.id, Listing.status == "active"))
    images = db.scalars(select(Image).where(Image.listing_id == listing.id)
                        .order_by(Image.is_primary.desc(), Image.sort_order, Image.id))
    km = _km(dist)
    within = None
    if km is not None:
        within = bool(seller.offers_delivery and listing.delivery_available and
                      (seller.delivery_radius_km is None or km <= seller.delivery_radius_km))
    return dict(
        id=listing.id, title=listing.title, description=listing.description,
        material_type=_material_briefs(db, {listing.material_type_id})[listing.material_type_id],
        length_mm=listing.length_mm, width_mm=listing.width_mm, thickness_mm=listing.thickness_mm,
        grade=listing.grade, colour=listing.colour, finish=listing.finish, price=listing.price,
        quantity=listing.quantity, in_stock=listing.status == "active" and listing.quantity > 0,
        status=listing.status, weight_kg=weight_kg(listing, material.density_kg_m3),
        delivery_available=listing.delivery_available, images=[img_svc.to_out(i) for i in images],
        seller=dict(id=seller.id, business_name=seller.business_name, city=seller.city,
                    offers_delivery=seller.offers_delivery, delivery_radius_km=seller.delivery_radius_km,
                    delivery_base_fee=seller.delivery_base_fee, delivery_fee_per_km=seller.delivery_fee_per_km,
                    active_listings=active, member_since=seller.created_at,
                    rating_avg=float(seller.rating_avg) if seller.rating_avg is not None else None,
                    rating_count=seller.rating_count),
        distance_km=km, origin=source, distance_note=DISTANCE_NOTE if source else None,
        within_delivery_radius=within, is_own=is_own, published_at=listing.published_at,
    )
