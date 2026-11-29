"""Finished products (phase 13, UC-11, C8, C20): craftsman management, public search and
detail, and admin moderation (UC-06). Products reuse the listing status flow:

    draft          -> pending_review   craftsman submits (a photo, the workshop pin, stock and a
                                       category on the product_category_whitelist setting)
    pending_review -> active           admin approves (the craftsman profile must be approved)
    pending_review -> rejected         admin rejects, with a reason shown to the craftsman
    rejected       -> draft            the craftsman edits a rejected product
    active         -> pending_review   the craftsman changes the category, a size or the photos
    active         -> sold_out         craftsman marks sold out, or stock reaches 0
    active/sold_out -> archived        craftsman archives
    archived       -> draft            craftsman relists
    sold_out       -> active           craftsman restocks, or stock is given back
    any but archived -> archived       admin removes, with a reason

Anything else returns ILLEGAL_TRANSITION (409). Admin moves write admin_logs in the same
transaction. Creating and changing products needs an approved craftsman profile; a
suspended one can still archive, mark sold out and see its products (C24).
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import and_, false, func, literal, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import lat_lng, pin_or_none
from app.models import CraftsmanProfile, Image, Product, TemplateCategory, User
from app.schemas.common import PageParams, paginate
from app.schemas.products import ProductCard, ProductIn, ProductOut, ProductSearchParams
from app.schemas.search import DISTANCE_NOTE
from app.schemas.templates import TemplateCategoryOut
from app.services import images as img_svc
from app.services import notifications, reclaimed
from app.services.admin_log import log_admin_action
from app.services.search import _CFG, _SIMPLE, _km, _prefix, _words, resolve_origin
from app.services.settings import get_setting

OWNER = "product_id"
PUBLIC_STATUSES = ("active", "sold_out")
MOVES: set[tuple[str, str]] = {
    ("draft", "pending_review"), ("pending_review", "active"), ("pending_review", "rejected"),
    ("rejected", "draft"), ("active", "pending_review"), ("active", "sold_out"), ("active", "archived"),
    ("archived", "draft"), ("sold_out", "active"), ("sold_out", "archived"),
    # admin removal
    ("draft", "archived"), ("pending_review", "archived"), ("rejected", "archived"),
}
CRAFTSMAN_ACTIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "submit": (("draft",), "pending_review"),
    "archive": (("active", "sold_out"), "archived"),
    "mark_sold_out": (("active",), "sold_out"),
    "relist": (("archived",), "draft"),
}
WIND_DOWN = ("archive", "mark_sold_out")  # allowed while suspended (C24)
ADMIN_ACTIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "approve": (("pending_review",), "active"),
    "reject": (("pending_review",), "rejected"),
    "remove": (("draft", "pending_review", "active", "rejected", "sold_out"), "archived"),
}
EDITABLE = ("draft", "pending_review", "rejected", "active")
# Changing one of these on an active product sends it back to review. Photos count too.
REVIEW_FIELDS = ("category_id", "length_mm", "width_mm", "height_mm")
_FIELDS = ("category_id", "title", "description", "price", "quantity", "length_mm", "width_mm", "height_mm",
           "weight_kg")


def _now() -> datetime:
    return datetime.now(UTC)


def _like(q: str) -> str:
    escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


# ---------- categories (C20) ----------

def whitelist(db: Session) -> list[str]:
    return list(get_setting(db, "product_category_whitelist"))


def allowed_categories(db: Session) -> list[TemplateCategory]:
    """The categories a product may use, in display order."""
    return list(db.scalars(select(TemplateCategory).where(TemplateCategory.slug.in_(whitelist(db)))
                           .order_by(TemplateCategory.sort_order, TemplateCategory.name)))


def _check_category(db: Session, category_id: int) -> TemplateCategory:
    cat = db.get(TemplateCategory, category_id)
    if cat is None:
        raise AppError("UNKNOWN_CATEGORY", details={"category_ids": [category_id]})
    allowed = whitelist(db)
    if cat.slug not in allowed:
        raise AppError("PRODUCT_CATEGORY_NOT_ALLOWED", details={"category": cat.slug, "allowed": allowed})
    return cat


def _categories(db: Session, ids: set[int]) -> dict[int, TemplateCategoryOut]:
    rows = db.scalars(select(TemplateCategory).where(TemplateCategory.id.in_(ids))) if ids else []
    return {c.id: TemplateCategoryOut.model_validate(c) for c in rows}


# ---------- status flow ----------

def _move(product: Product, to: str) -> None:
    if (product.status, to) not in MOVES:
        raise AppError("ILLEGAL_TRANSITION", details={"from": product.status, "to": to})
    product.status = to
    if to == "pending_review":
        product.submitted_at = _now()


def _check_action(table: dict, action: str, product: Product) -> str:
    allowed_from, to = table[action]
    if product.status not in allowed_from:
        raise AppError("ILLEGAL_TRANSITION", details={"from": product.status, "to": to, "action": action})
    return to


def _missing(has_photo: bool, has_pin: bool, quantity: int, category_ok: bool) -> list[str]:
    missing = []
    if not has_photo:
        missing.append("photo")
    if not has_pin:
        missing.append("workshop_location")
    if quantity < 1:
        missing.append("quantity")
    if not category_ok:
        missing.append("category")
    return missing


def _check_ready(db: Session, product: Product) -> None:
    """Raises when the product cannot go to review or go live. The category is checked again
    because the admin may have narrowed the whitelist since the product was created."""
    _check_category(db, product.category_id)
    missing = _missing(img_svc.count_for(db, OWNER, product.id) > 0, product.location is not None,
                       product.quantity, True)
    if missing:
        raise AppError("PRODUCT_INCOMPLETE", details={"missing": missing})


def allowed_actions(status: str, craftsman_status: str) -> list[str]:
    if craftsman_status == "suspended":
        return [a for a in WIND_DOWN if status in CRAFTSMAN_ACTIONS[a][0]]
    actions = ["edit", "add_image"] if status in EDITABLE else []
    actions += [a for a, (src, _) in CRAFTSMAN_ACTIONS.items() if status in src]
    if status in ("active", "sold_out"):
        actions.append("restock")
    return actions


# ---------- output ----------

def to_out_many(db: Session, products: list[Product], craftsman_status: dict[int, str] | None = None
                ) -> list[ProductOut]:
    """One query each for pins, categories and images, whatever the page size."""
    if not products:
        return []
    ids = [p.id for p in products]
    pins = {r.id: pin_or_none(r.lat, r.lng)
            for r in db.execute(select(Product.id, *lat_lng(Product.location)).where(Product.id.in_(ids)))}
    cats = _categories(db, {p.category_id for p in products})
    allowed = set(whitelist(db))
    imgs: dict[int, list[Image]] = {i: [] for i in ids}
    for im in db.scalars(select(Image).where(Image.product_id.in_(ids)).order_by(Image.sort_order, Image.id)):
        imgs[im.product_id].append(im)
    if craftsman_status is None:
        craftsman_status = dict(db.execute(select(CraftsmanProfile.id, CraftsmanProfile.status).where(
            CraftsmanProfile.id.in_({p.craftsman_id for p in products}))).all())
    tags = reclaimed.tags_for(db, products)

    out = []
    for p in products:
        cat = cats[p.category_id]
        missing = _missing(bool(imgs[p.id]), pins[p.id] is not None, p.quantity, cat.slug in allowed)
        out.append(ProductOut(
            id=p.id, craftsman_id=p.craftsman_id, category=cat, title=p.title, description=p.description,
            price=p.price, quantity=p.quantity, length_mm=p.length_mm, width_mm=p.width_mm, height_mm=p.height_mm,
            weight_kg=float(p.weight_kg) if p.weight_kg is not None else None,
            delivery_available=p.delivery_available, location=pins[p.id], status=p.status,
            rejection_reason=p.rejection_reason, submitted_at=p.submitted_at, reviewed_at=p.reviewed_at,
            published_at=p.published_at, created_at=p.created_at, updated_at=p.updated_at,
            images=[img_svc.to_out(i) for i in imgs[p.id]],
            missing_for_submit=missing if p.status in ("draft", "rejected") else [],
            allowed_actions=allowed_actions(p.status, craftsman_status.get(p.craftsman_id, "approved")),
            reclaimed=tags.get(p.id),
        ))
    return out


def to_out(db: Session, product: Product) -> ProductOut:
    db.refresh(product)  # pick up server-side updated_at after a commit
    return to_out_many(db, [product])[0]


# ---------- craftsman side ----------

def _copy_pin(db: Session, product: Product, craftsman: CraftsmanProfile) -> None:
    """The product pin follows the workshop pin, copied inside SQL."""
    product.location = (select(CraftsmanProfile.location).where(CraftsmanProfile.id == craftsman.id)
                        .scalar_subquery())
    db.flush()
    db.expire(product, ["location"])


def get_own(db: Session, craftsman: CraftsmanProfile, product_id: int, *, for_update: bool = False) -> Product:
    """404 when missing, NOT_OWNER (403) when it belongs to another craftsman."""
    product = db.get(Product, product_id, with_for_update=for_update)
    if product is None:
        raise AppError("NOT_FOUND", details={"product_id": product_id})
    if product.craftsman_id != craftsman.id:
        raise AppError("NOT_OWNER")
    return product


def create(db: Session, craftsman: CraftsmanProfile, body: ProductIn) -> Product:
    _check_category(db, body.category_id)
    delivery = body.delivery_available if body.delivery_available is not None else craftsman.offers_delivery
    product = Product(craftsman_id=craftsman.id, status="draft", delivery_available=delivery,
                      **{f: getattr(body, f) for f in _FIELDS})
    db.add(product)
    db.flush()
    _copy_pin(db, product, craftsman)
    db.commit()
    return product


def _after_change(product: Product, fields: list[str]) -> None:
    """A rejected product returns to draft on any edit; an active one goes back to review when
    its category, a size or a photo changes."""
    if product.status == "rejected":
        _move(product, "draft")
    elif product.status == "active" and any(f in REVIEW_FIELDS or f == "photos" for f in fields):
        _move(product, "pending_review")


def update(db: Session, craftsman: CraftsmanProfile, product_id: int, body: ProductIn) -> Product:
    product = get_own(db, craftsman, product_id, for_update=True)
    if product.status not in EDITABLE:
        raise AppError("PRODUCT_NOT_EDITABLE", details={"status": product.status})
    if body.category_id != product.category_id:
        _check_category(db, body.category_id)
    new = {f: getattr(body, f) for f in _FIELDS}
    if body.delivery_available is not None:
        new["delivery_available"] = body.delivery_available
    changed = []
    for k, v in new.items():
        old = getattr(product, k)
        old = float(old) if k == "weight_kg" and old is not None else old
        if old != v:
            changed.append(k)
            setattr(product, k, v)
    _copy_pin(db, product, craftsman)  # keep the pin in step with the workshop pin
    if changed:
        _after_change(product, changed)
    db.commit()
    return product


def craftsman_action(db: Session, craftsman: CraftsmanProfile, product_id: int, action: str) -> Product:
    product = get_own(db, craftsman, product_id, for_update=True)
    to = _check_action(CRAFTSMAN_ACTIONS, action, product)
    if action == "submit":
        _copy_pin(db, product, craftsman)
        _check_ready(db, product)
        product.rejection_reason = None
    if action == "mark_sold_out":
        product.quantity = 0
    _move(product, to)
    db.commit()
    return product


def restock(db: Session, craftsman: CraftsmanProfile, product_id: int, quantity: int) -> Product:
    """Sets the stock of an active or sold-out product. A sold-out product goes live again
    without review: nothing the admin checked has changed."""
    product = get_own(db, craftsman, product_id, for_update=True)
    if product.status not in ("active", "sold_out"):
        raise AppError("ILLEGAL_TRANSITION", details={"from": product.status, "action": "restock"})
    product.quantity = quantity
    if product.status == "sold_out":
        _move(product, "active")
    db.commit()
    return product


def list_own(db: Session, craftsman: CraftsmanProfile, params: PageParams, status: str | None
             ) -> tuple[list[ProductOut], int]:
    stmt = (select(Product).where(Product.craftsman_id == craftsman.id)
            .order_by(Product.updated_at.desc(), Product.id.desc()))
    if status:
        stmt = stmt.where(Product.status == status)
    rows, total = paginate(db, stmt, params)
    return to_out_many(db, [r[0] for r in rows], {craftsman.id: craftsman.status}), total


# ---------- images ----------

def _editable_for_photos(db: Session, craftsman: CraftsmanProfile, product_id: int) -> Product:
    product = get_own(db, craftsman, product_id, for_update=True)
    if product.status not in EDITABLE:
        raise AppError("PRODUCT_NOT_EDITABLE", details={"status": product.status})
    return product


def add_image(db: Session, user: User, craftsman: CraftsmanProfile, product_id: int, data: bytes,
              is_primary: bool | None) -> Product:
    product = _editable_for_photos(db, craftsman, product_id)
    row = img_svc.add_image(db, user, OWNER, product.id, data, is_primary)
    _after_change(product, ["photos"])
    try:
        db.commit()
    except Exception:
        db.rollback()
        img_svc.discard_files(row)
        raise
    return product


def set_primary_image(db: Session, craftsman: CraftsmanProfile, product_id: int, image_id: int) -> Product:
    product = _editable_for_photos(db, craftsman, product_id)
    img_svc.set_primary(db, OWNER, product.id, image_id)
    db.commit()  # which photo leads is not a change the admin must see again
    return product


def remove_image(db: Session, craftsman: CraftsmanProfile, product_id: int, image_id: int) -> Product:
    product = _editable_for_photos(db, craftsman, product_id)
    row = img_svc.remove_image(db, OWNER, product.id, image_id)
    _after_change(product, ["photos"])
    db.commit()
    img_svc.discard_files(row)
    return product


# ---------- stock (used by orders in phase 15) ----------

def take_stock(db: Session, product: Product, qty: int) -> None:
    """The caller holds the row lock (SELECT FOR UPDATE, ascending id order). Reaching 0
    marks the product sold_out."""
    if qty < 1 or product.status != "active" or qty > product.quantity:
        raise AppError("CONFLICT", details={"product_id": product.id, "available": product.quantity,
                                            "status": product.status})
    product.quantity -= qty
    if product.quantity == 0:
        _move(product, "sold_out")


def restore_stock(db: Session, product: Product, qty: int) -> None:
    """Gives stock back (cancel, reject, expiry). Only a sold_out product becomes active again;
    an archived or moderated product keeps its status (section 9)."""
    if qty < 1:
        raise ValueError(qty)
    product.quantity += qty
    if product.status == "sold_out":
        _move(product, "active")


# ---------- public search and detail ----------

def _public(stmt, in_stock: bool):
    stmt = (stmt.join(CraftsmanProfile, CraftsmanProfile.id == Product.craftsman_id)
            .join(User, User.id == CraftsmanProfile.user_id)
            .where(CraftsmanProfile.status == "approved", User.is_active.is_(True)))
    if in_stock:
        return stmt.where(Product.status == "active", Product.quantity > 0)
    return stmt.where(Product.status.in_(PUBLIC_STATUSES))


def _text_filter(words: list[str]):
    """Every word must match, as a prefix, in the product text or the category name. Each word is
    tried stemmed and unstemmed, as in listing search."""
    conds = []
    for w in words:
        english = _prefix([w])
        wq = english.op("||")(func.to_tsquery(_SIMPLE, f"{w}:*"))
        cat_ids = select(TemplateCategory.id).where(func.to_tsvector(_CFG, TemplateCategory.name).op("@@")(wq))
        conds.append(or_(func.numnode(english) == 0, Product.search_vector.op("@@")(wq),
                         Product.category_id.in_(cat_ids)))
    return and_(*conds)


def _primary_images(db: Session, ids: list[int]) -> dict[int, Image]:
    out: dict[int, Image] = {}
    if ids:
        stmt = (select(Image).where(Image.product_id.in_(ids))
                .order_by(Image.product_id, Image.is_primary.desc(), Image.sort_order, Image.id))
        for im in db.scalars(stmt):
            out.setdefault(im.product_id, im)
    return out


def _rating(p) -> float | None:
    return float(p.rating_avg) if p.rating_avg is not None else None


def _brief(c: CraftsmanProfile) -> dict[str, Any]:
    return dict(id=c.id, display_name=c.display_name, city=c.city, rating_avg=_rating(c),
                rating_count=c.rating_count)


def search(db: Session, user: User | None, p: ProductSearchParams) -> dict[str, Any]:
    origin, source = resolve_origin(db, user, p.lat, p.lng)
    if origin is None and (p.radius_km is not None or p.sort == "nearest"):
        raise AppError("LOCATION_REQUIRED", details={
            "reason": "Pass lat and lng, or save a location pin in your preferences."})

    distance = func.ST_Distance(Product.location, origin) if origin is not None else literal(None)
    words = _words(p.q)
    tsq = _prefix(words) if words else None
    rank = func.ts_rank_cd(Product.search_vector, tsq) if tsq is not None else literal(0)

    stmt = _public(select(Product, CraftsmanProfile, distance.label("distance_m")), p.in_stock)
    if p.q and tsq is None:
        stmt = stmt.where(false())  # only punctuation: nothing can match
    if words:
        stmt = stmt.where(_text_filter(words))
    if p.category:
        stmt = stmt.where(Product.category_id.in_(
            select(TemplateCategory.id).where(TemplateCategory.slug.in_(p.category))))
    if p.craftsman_id is not None:
        stmt = stmt.where(Product.craftsman_id == p.craftsman_id)
    if p.min_price is not None:
        stmt = stmt.where(Product.price >= p.min_price)
    if p.max_price is not None:
        stmt = stmt.where(Product.price <= p.max_price)
    if p.delivery_available is not None:
        stmt = stmt.where(Product.delivery_available.is_(p.delivery_available))
    if p.reclaimed is not None:
        stmt = stmt.where(reclaimed.has_tag() if p.reclaimed else ~reclaimed.has_tag())
    if p.radius_km is not None:
        stmt = stmt.where(func.ST_DWithin(Product.location, origin, p.radius_km * 1000))

    newest = (Product.published_at.desc().nulls_last(), Product.id.desc())
    if p.sort == "newest":
        order = newest
    elif p.sort == "price_asc":
        order = (Product.price.asc(), Product.id.asc())
    elif p.sort == "price_desc":
        order = (Product.price.desc(), Product.id.desc())
    elif p.sort == "nearest":
        order = (distance.asc(), Product.id.asc())
    elif p.sort == "rating":
        order = (Product.rating_avg.desc().nulls_last(), Product.rating_count.desc(), *newest)
    else:  # best_match
        order = ((rank.desc(),) if tsq is not None else ()) + \
                ((distance.asc(),) if origin is not None else ()) + newest
    rows, total = paginate(db, stmt.order_by(*order), PageParams(limit=p.limit, offset=p.offset))

    cats = _categories(db, {r[0].category_id for r in rows})
    images = _primary_images(db, [r[0].id for r in rows])
    flags = reclaimed.card_flags(db, [r[0] for r in rows])
    items = [ProductCard(
        id=x.id, title=x.title, category=cats[x.category_id], price=x.price, quantity=x.quantity,
        in_stock=x.status == "active" and x.quantity > 0, length_mm=x.length_mm, width_mm=x.width_mm,
        height_mm=x.height_mm, delivery_available=x.delivery_available, rating_avg=_rating(x),
        rating_count=x.rating_count, image=img_svc.to_out(images[x.id]) if x.id in images else None,
        craftsman=_brief(c), distance_km=_km(dist), published_at=x.published_at,
        reclaimed=flags.get(x.id, (False, False))[0], reclaimed_verified=flags.get(x.id, (False, False))[1],
    ) for x, c, dist in rows]
    return dict(items=items, total=total, limit=p.limit, offset=p.offset, origin=source,
                distance_note=DISTANCE_NOTE if source else None)


def detail(db: Session, user: User | None, product_id: int, lat: float | None, lng: float | None) -> dict[str, Any]:
    """Public products for everyone; the owner and admins also see non-public ones (a preview).
    The workshop pin is never returned, only the distance."""
    origin, source = resolve_origin(db, user, lat, lng)
    distance = func.ST_Distance(Product.location, origin) if origin is not None else literal(None)
    row = db.execute(select(Product, CraftsmanProfile, User, distance.label("distance_m"))
                     .join(CraftsmanProfile, CraftsmanProfile.id == Product.craftsman_id)
                     .join(User, User.id == CraftsmanProfile.user_id)
                     .where(Product.id == product_id)).first()
    if row is None:
        raise AppError("NOT_FOUND", details={"product_id": product_id})
    product, c, owner, dist = row
    is_own = user is not None and user.id == owner.id
    public = product.status in PUBLIC_STATUSES and c.status == "approved" and owner.is_active
    if not public and not (is_own or (user is not None and user.is_admin)):
        raise AppError("NOT_FOUND", details={"product_id": product_id})

    active = db.scalar(select(func.count()).select_from(Product).where(
        Product.craftsman_id == c.id, Product.status == "active"))
    images = db.scalars(select(Image).where(Image.product_id == product.id)
                        .order_by(Image.is_primary.desc(), Image.sort_order, Image.id))
    km = _km(dist)
    within = None
    if km is not None:
        within = bool(c.offers_delivery and product.delivery_available and
                      (c.delivery_radius_km is None or km <= c.delivery_radius_km))
    return dict(
        id=product.id, title=product.title, description=product.description,
        category=_categories(db, {product.category_id})[product.category_id], price=product.price,
        quantity=product.quantity, in_stock=product.status == "active" and product.quantity > 0,
        status=product.status, length_mm=product.length_mm, width_mm=product.width_mm,
        height_mm=product.height_mm, weight_kg=float(product.weight_kg) if product.weight_kg is not None else None,
        delivery_available=product.delivery_available, rating_avg=_rating(product),
        rating_count=product.rating_count, images=[img_svc.to_out(i) for i in images],
        craftsman=dict(**_brief(c), offers_delivery=c.offers_delivery, delivery_radius_km=c.delivery_radius_km,
                       delivery_base_fee=c.delivery_base_fee, delivery_fee_per_km=c.delivery_fee_per_km,
                       active_products=active, member_since=owner.created_at),
        distance_km=km, origin=source, distance_note=DISTANCE_NOTE if source else None,
        within_delivery_radius=within, is_own=is_own, published_at=product.published_at,
        reclaimed=reclaimed.public(reclaimed.tags_for(db, [product]).get(product.id)),
    )


# ---------- admin side ----------

def _admin_row(c: CraftsmanProfile, owner: User, out: ProductOut) -> dict[str, Any]:
    return dict(product=out, craftsman=dict(id=c.id, display_name=c.display_name, status=c.status,
                                            user_id=owner.id, user_email=owner.email))


def admin_queue(db: Session, params: PageParams, status: str, q: str | None, craftsman_id: int | None,
                category_id: int | None) -> tuple[list[dict[str, Any]], int]:
    """pending_review: oldest submission first. Other statuses: most recently changed first."""
    stmt = (select(Product, CraftsmanProfile, User)
            .join(CraftsmanProfile, CraftsmanProfile.id == Product.craftsman_id)
            .join(User, User.id == CraftsmanProfile.user_id)
            .where(Product.status == status))
    if status == "pending_review":
        stmt = stmt.order_by(Product.submitted_at.asc().nulls_last(), Product.id)
    else:
        stmt = stmt.order_by(Product.updated_at.desc(), Product.id.desc())
    if q:
        stmt = stmt.where(or_(Product.title.ilike(_like(q), escape="\\"),
                              CraftsmanProfile.display_name.ilike(_like(q), escape="\\")))
    if craftsman_id is not None:
        stmt = stmt.where(Product.craftsman_id == craftsman_id)
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    rows, total = paginate(db, stmt, params)
    outs = to_out_many(db, [r[0] for r in rows], {r[1].id: r[1].status for r in rows})
    return [_admin_row(c, u, o) for (_, c, u), o in zip(rows, outs, strict=True)], total


def admin_detail(db: Session, product_id: int) -> dict[str, Any]:
    product = db.get(Product, product_id)
    if product is None:
        raise AppError("NOT_FOUND", details={"product_id": product_id})
    db.refresh(product)
    c = db.get(CraftsmanProfile, product.craftsman_id)
    owner = db.get(User, c.user_id)
    return _admin_row(c, owner, to_out_many(db, [product], {c.id: c.status})[0])


def admin_action(db: Session, admin: User, product_id: int, action: str, reason: str | None) -> dict[str, Any]:
    product = db.get(Product, product_id, with_for_update=True)
    if product is None:
        raise AppError("NOT_FOUND", details={"product_id": product_id})
    to = _check_action(ADMIN_ACTIONS, action, product)
    if action == "approve":
        c = db.get(CraftsmanProfile, product.craftsman_id)
        if c.status != "approved":
            raise AppError("CRAFTSMAN_NOT_APPROVED", details={"craftsman_status": c.status})
        _check_ready(db, product)  # a photo may have gone, or the whitelist narrowed, while pending
        product.published_at = _now()
        product.rejection_reason = None
    else:
        product.rejection_reason = reason
    product.reviewed_at = _now()
    product.reviewed_by = admin.id
    before = product.status
    _move(product, to)
    log_admin_action(db, admin, f"product.{action}", "product", product.id, reason,
                     {"from": before, "to": to, "craftsman_id": product.craftsman_id})
    owner_id = db.scalar(select(CraftsmanProfile.user_id).where(CraftsmanProfile.id == product.craftsman_id))
    notifications.item_moderated(db, "product", product.id, product.title, owner_id, action, reason)
    db.commit()
    return admin_detail(db, product.id)
