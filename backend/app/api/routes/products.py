"""Finished products (phase 13, UC-11): public search and detail, and craftsman management.

Creating and changing products needs an approved craftsman profile. A suspended craftsman
can still archive, mark products sold out and see their own products (C24). Ordering a
product arrives with orders in phase 15, with the craftsman as provider (C8, C33).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.api.guards import require_capability
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.models import CraftsmanProfile, User
from app.schemas.common import Page, PageParams
from app.schemas.products import (
    ProductDetail,
    ProductIn,
    ProductOut,
    ProductSearchPage,
    ProductSearchParams,
    ProductStatus,
    RestockIn,
    SourceOptionsOut,
    SourcesIn,
)
from app.schemas.templates import TemplateCategoryOut
from app.services import products as svc
from app.services import reclaimed

router = APIRouter(prefix="/products", tags=["products"])
mine = APIRouter(prefix="/craftsmen/me/products", tags=["products"])

craftsman_active = require_capability("craftsman")
craftsman_any = require_capability("craftsman", allow_suspended=True)


# ---------- public ----------

@router.get("", response_model=ProductSearchPage)
def search_products(params: Annotated[ProductSearchParams, Query()], user: User | None = Depends(get_optional_user),
                    db: Session = Depends(get_db)):
    """Public search. Shows active products from approved craftsmen with active accounts
    (sold-out ones too with in_stock=false). Distances use lat/lng or the signed-in user's pin."""
    return svc.search(db, user, params)


@router.get("/categories", response_model=list[TemplateCategoryOut])
def product_categories(db: Session = Depends(get_db)):
    """The categories a finished product may use: the product_category_whitelist setting (C20)."""
    return svc.allowed_categories(db)


@router.get("/{product_id}", response_model=ProductDetail)
def product_detail(product_id: int,
                   lat: Annotated[float | None, Query(ge=-90, le=90)] = None,
                   lng: Annotated[float | None, Query(ge=-180, le=180)] = None,
                   user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    """Product with all photos, the craftsman card and the safety note. The owner and admins can
    also open a product that is not public yet. The workshop pin is not shown, only a distance."""
    if (lat is None) != (lng is None):
        raise AppError("VALIDATION_ERROR", details={"reason": "Give both lat and lng, or neither"})
    return svc.detail(db, user, product_id, lat, lng)


# ---------- craftsman ----------

@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(body: ProductIn, craftsman: CraftsmanProfile = Depends(craftsman_active),
                   db: Session = Depends(get_db)):
    """Starts as draft. Add photos, then submit for review. The category must be on the
    whitelist (GET /products/categories)."""
    return svc.to_out(db, svc.create(db, craftsman, body))


@router.put("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, body: ProductIn, craftsman: CraftsmanProfile = Depends(craftsman_active),
                   db: Session = Depends(get_db)):
    """Replaces the editable fields. A rejected product returns to draft. On an active product,
    changing the category or a size sends it back to review."""
    return svc.to_out(db, svc.update(db, craftsman, product_id, body))


@router.post("/{product_id}/submit", response_model=ProductOut)
def submit_product(product_id: int, craftsman: CraftsmanProfile = Depends(craftsman_active),
                   db: Session = Depends(get_db)):
    """draft -> pending_review. Needs a photo, the workshop pin, stock and an allowed category."""
    return svc.to_out(db, svc.craftsman_action(db, craftsman, product_id, "submit"))


@router.post("/{product_id}/archive", response_model=ProductOut)
def archive_product(product_id: int, craftsman: CraftsmanProfile = Depends(craftsman_any),
                    db: Session = Depends(get_db)):
    """active or sold_out -> archived. Allowed while suspended."""
    return svc.to_out(db, svc.craftsman_action(db, craftsman, product_id, "archive"))


@router.post("/{product_id}/sold-out", response_model=ProductOut)
def mark_sold_out(product_id: int, craftsman: CraftsmanProfile = Depends(craftsman_any),
                  db: Session = Depends(get_db)):
    """active -> sold_out; quantity becomes 0. Allowed while suspended."""
    return svc.to_out(db, svc.craftsman_action(db, craftsman, product_id, "mark_sold_out"))


@router.post("/{product_id}/restock", response_model=ProductOut)
def restock_product(product_id: int, body: RestockIn, craftsman: CraftsmanProfile = Depends(craftsman_active),
                    db: Session = Depends(get_db)):
    """Sets the stock of an active or sold-out product; a sold-out one goes live again without review."""
    return svc.to_out(db, svc.restock(db, craftsman, product_id, body.quantity))


@router.post("/{product_id}/relist", response_model=ProductOut)
def relist_product(product_id: int, craftsman: CraftsmanProfile = Depends(craftsman_active),
                   db: Session = Depends(get_db)):
    """archived -> draft. Edit if needed and submit again for review."""
    return svc.to_out(db, svc.craftsman_action(db, craftsman, product_id, "relist"))


@router.put("/{product_id}/sources", response_model=ProductOut)
def set_sources(product_id: int, body: SourcesIn, craftsman: CraftsmanProfile = Depends(craftsman_active),
                db: Session = Depends(get_db)):
    """The "Made from reclaimed material" tag (C19): replaces the product's sources, up to 5;
    an empty list removes the tag. A source shows as verified only through a completed order.
    Options come from GET /craftsmen/me/products/source-options; listings from search."""
    return svc.to_out(db, reclaimed.set_sources(db, craftsman, product_id, body))


@router.post("/{product_id}/images", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def upload_image(product_id: int, file: UploadFile = File(description="JPEG, PNG or WebP"),
                 is_primary: bool | None = Form(default=None, description="Empty: the first photo becomes primary"),
                 craftsman: CraftsmanProfile = Depends(craftsman_active), user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    """Stored like listing photos (resized, metadata stripped). On an active product a new
    photo sends it back to review."""
    max_mb = get_settings().image_max_upload_mb
    data = file.file.read(max_mb * 1024 * 1024 + 1)
    if len(data) > max_mb * 1024 * 1024:
        raise AppError("IMAGE_TOO_LARGE", details={"max_mb": max_mb})
    return svc.to_out(db, svc.add_image(db, user, craftsman, product_id, data, is_primary))


@router.post("/{product_id}/images/{image_id}/primary", response_model=ProductOut)
def make_primary(product_id: int, image_id: int, craftsman: CraftsmanProfile = Depends(craftsman_active),
                 db: Session = Depends(get_db)):
    return svc.to_out(db, svc.set_primary_image(db, craftsman, product_id, image_id))


@router.delete("/{product_id}/images/{image_id}", response_model=ProductOut)
def delete_image(product_id: int, image_id: int, craftsman: CraftsmanProfile = Depends(craftsman_active),
                 db: Session = Depends(get_db)):
    """If it was the primary photo, the next one becomes primary. On an active product this
    sends it back to review."""
    return svc.to_out(db, svc.remove_image(db, craftsman, product_id, image_id))


@mine.get("", response_model=Page[ProductOut])
def my_products(status: ProductStatus | None = None, page: PageParams = Depends(),
                craftsman: CraftsmanProfile = Depends(craftsman_any), db: Session = Depends(get_db)):
    """Newest change first, every status unless filtered."""
    items, total = svc.list_own(db, craftsman, page, status)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@mine.get("/source-options", response_model=SourceOptionsOut)
def source_options(craftsman: CraftsmanProfile = Depends(craftsman_any), db: Session = Depends(get_db)):
    """Material orders and completed jobs the craftsman can link as a product's source."""
    return reclaimed.source_options(db, craftsman)


@mine.get("/{product_id}", response_model=ProductOut)
def my_product(product_id: int, craftsman: CraftsmanProfile = Depends(craftsman_any), db: Session = Depends(get_db)):
    return svc.to_out(db, svc.get_own(db, craftsman, product_id))
