"""Product moderation (UC-06, product part): review queue, detail, approve, reject, remove."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import NoteIn, ReasonIn
from app.schemas.common import Page, PageParams
from app.schemas.products import AdminProductOut, ProductStatus
from app.services import products as svc

router = APIRouter(prefix="/products")


@router.get("", response_model=Page[AdminProductOut])
def product_queue(
    status: ProductStatus = "pending_review",
    q: str | None = Query(default=None, max_length=100, description="Title or craftsman name"),
    craftsman_id: int | None = None,
    category_id: int | None = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
):
    """pending_review (default) is oldest submission first; other statuses newest change first.
    missing_for_submit on each product shows a category that is no longer on the whitelist."""
    items, total = svc.admin_queue(db, page, status, q, craftsman_id, category_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{product_id}", response_model=AdminProductOut)
def product_detail(product_id: int, db: Session = Depends(get_db)):
    return svc.admin_detail(db, product_id)


@router.post("/{product_id}/approve", response_model=AdminProductOut)
def approve(product_id: int, body: NoteIn | None = None, admin: User = Depends(require_admin),
            db: Session = Depends(get_db)):
    """pending_review -> active. The craftsman must be approved, the product needs a photo,
    and its category must still be on the whitelist (C20)."""
    return svc.admin_action(db, admin, product_id, "approve", body.note if body else None)


@router.post("/{product_id}/reject", response_model=AdminProductOut)
def reject(product_id: int, body: ReasonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """pending_review -> rejected. The reason is shown to the craftsman."""
    return svc.admin_action(db, admin, product_id, "reject", body.reason)


@router.post("/{product_id}/remove", response_model=AdminProductOut)
def remove(product_id: int, body: ReasonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Any status except archived -> archived. The reason is shown to the craftsman; relisting
    goes through review again."""
    return svc.admin_action(db, admin, product_id, "remove", body.reason)
