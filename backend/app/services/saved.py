"""Saved items (task 4.11): a user keeps materials (listings), projects (templates), products
and craftsmen to come back to.

Saving needs the item to be public right now (the same rule as its public page, else 404).
Saving twice is harmless: the second call returns the row that exists. Unsaving is idempotent.
An item that stops being public later stays in the list, marked available=false, rather
than vanishing without a word. Up to MAX_SAVED items per user.
"""

from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.storage import get_storage
from app.models import (
    CraftsmanProfile,
    Image,
    Listing,
    Product,
    SavedItem,
    SellerProfile,
    Template,
    TemplateCategory,
    User,
)
from app.schemas.common import PageParams, paginate
from app.schemas.saved import MAX_SAVED, SavedItemOut
from app.services.craftsmen import _covers
from app.services.products import PUBLIC_STATUSES as PRODUCT_PUBLIC
from app.services.search import PUBLIC_STATUSES as LISTING_PUBLIC

TYPES = ("listing", "template", "product", "craftsman")


def _thumb(img: Image | None) -> str | None:
    return get_storage().url(img.thumb_key) if img is not None else None


def _primary(db: Session, col, ids: list[int]) -> dict[int, Image]:
    out: dict[int, Image] = {}
    if ids:
        for im in db.scalars(select(Image).where(col.in_(ids))
                             .order_by(col, Image.is_primary.desc(), Image.sort_order, Image.id)):
            out.setdefault(getattr(im, col.key), im)
    return out


# ---------- cards, one query per type ----------

def _listings(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(Listing, SellerProfile, User)
                      .join(SellerProfile, SellerProfile.id == Listing.seller_id)
                      .join(User, User.id == SellerProfile.user_id).where(Listing.id.in_(ids)))
    images = _primary(db, Image.listing_id, ids)
    out = {}
    for x, s, u in rows:
        public = x.status in LISTING_PUBLIC and s.status == "approved" and u.is_active
        out[x.id] = dict(available=public and x.status == "active" and x.quantity > 0, public=public,
                         title=x.title, subtitle=s.business_name, price=x.price, image_url=_thumb(images.get(x.id)))
    return out


def _products(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(Product, CraftsmanProfile, User)
                      .join(CraftsmanProfile, CraftsmanProfile.id == Product.craftsman_id)
                      .join(User, User.id == CraftsmanProfile.user_id).where(Product.id.in_(ids)))
    images = _primary(db, Image.product_id, ids)
    out = {}
    for x, c, u in rows:
        public = x.status in PRODUCT_PUBLIC and c.status == "approved" and u.is_active
        out[x.id] = dict(available=public and x.status == "active" and x.quantity > 0, public=public,
                         title=x.title, subtitle=c.display_name, price=x.price, image_url=_thumb(images.get(x.id)))
    return out


def _templates(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(Template, TemplateCategory.name)
                      .join(TemplateCategory, TemplateCategory.id == Template.category_id)
                      .where(Template.id.in_(ids)))
    return {t.id: dict(available=t.status == "published", public=t.status == "published", title=t.title,
                       subtitle=cat, price=None, image_url=t.cover_image_url, slug=t.slug) for t, cat in rows}


def _craftsmen(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(CraftsmanProfile, User).join(User, User.id == CraftsmanProfile.user_id)
                      .where(CraftsmanProfile.id.in_(ids)))
    covers = _covers(db, ids)
    out = {}
    for c, u in rows:
        public = c.status == "approved" and u.is_active
        out[c.id] = dict(available=public, public=public, title=c.display_name, subtitle=c.city, price=None,
                         image_url=_thumb(covers.get(c.id)))
    return out


_CARDS = {"listing": _listings, "product": _products, "template": _templates, "craftsman": _craftsmen}


def _cards(db: Session, pairs: list[tuple[str, int]]) -> dict[tuple[str, int], dict[str, Any]]:
    out: dict[tuple[str, int], dict[str, Any]] = {}
    for kind, build in _CARDS.items():
        ids = sorted({i for t, i in pairs if t == kind})
        if ids:
            out.update({(kind, i): card for i, card in build(db, ids).items()})
    return out


def _out(row: SavedItem, card: dict[str, Any] | None) -> SavedItemOut:
    if card is None:  # deleted since it was saved
        return SavedItemOut(item_type=row.item_type, item_id=row.item_id, saved_at=row.created_at, available=False,
                            title=None, subtitle=None, price=None, image_url=None)
    return SavedItemOut(item_type=row.item_type, item_id=row.item_id, saved_at=row.created_at,
                        **{k: v for k, v in card.items() if k != "public"})


# ---------- writing ----------

def save(db: Session, user: User, item_type: str, item_id: int) -> tuple[SavedItemOut, bool]:
    """(item, created). 404 when the item is not public, the same as its page."""
    card = _cards(db, [(item_type, item_id)]).get((item_type, item_id))
    if card is None or not card["public"]:
        raise AppError("NOT_FOUND", details={"item_type": item_type, "item_id": item_id})
    existing = db.scalar(select(SavedItem).where(SavedItem.user_id == user.id, SavedItem.item_type == item_type,
                                                 SavedItem.item_id == item_id))
    if existing is not None:
        return _out(existing, card), False
    count = db.scalar(select(func.count()).select_from(SavedItem).where(SavedItem.user_id == user.id))
    if count >= MAX_SAVED:
        raise AppError("SAVED_LIMIT_REACHED", details={"max": MAX_SAVED})
    row = SavedItem(user_id=user.id, item_type=item_type, item_id=item_id)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:  # the same save from another request got there first
        db.rollback()
        row = db.scalars(select(SavedItem).where(SavedItem.user_id == user.id, SavedItem.item_type == item_type,
                                                 SavedItem.item_id == item_id)).one()
        return _out(row, card), False
    db.refresh(row)
    return _out(row, card), True


def unsave(db: Session, user: User, item_type: str, item_id: int) -> None:
    db.execute(delete(SavedItem).where(SavedItem.user_id == user.id, SavedItem.item_type == item_type,
                                       SavedItem.item_id == item_id))
    db.commit()


# ---------- reading ----------

def list_for(db: Session, user: User, params: PageParams, item_type: str | None) -> tuple[list[SavedItemOut], int]:
    """Newest save first."""
    stmt = select(SavedItem).where(SavedItem.user_id == user.id).order_by(SavedItem.created_at.desc(),
                                                                         SavedItem.id.desc())
    if item_type:
        stmt = stmt.where(SavedItem.item_type == item_type)
    rows, total = paginate(db, stmt, params)
    saved = [r[0] for r in rows]
    cards = _cards(db, [(s.item_type, s.item_id) for s in saved])
    return [_out(s, cards.get((s.item_type, s.item_id))) for s in saved], total


def ids_for(db: Session, user: User) -> dict[str, list[int]]:
    out: dict[str, list[int]] = {t: [] for t in TYPES}
    for t, i in db.execute(select(SavedItem.item_type, SavedItem.item_id).where(SavedItem.user_id == user.id)
                           .order_by(SavedItem.item_type, SavedItem.item_id)):
        out[t].append(i)
    return out
