"""Listing moderation (2.4, listing part): review queue, detail, approve, reject, remove."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import AdminListingDetailOut, AdminListingOut, NoteIn, ReasonIn
from app.schemas.common import Page, PageParams
from app.schemas.listings import ListingStatus
from app.services import listings as svc

router = APIRouter(prefix="/listings")


@router.get("", response_model=Page[AdminListingOut])
def listing_queue(
    status: ListingStatus = "pending_review",
    q: str | None = Query(default=None, max_length=100, description="Title or seller business name"),
    seller_id: int | None = None,
    material_type_id: int | None = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
):
    """pending_review (default) is oldest submission first; other statuses newest change first."""
    items, total = svc.admin_queue(db, page, status, q, seller_id, material_type_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{listing_id}", response_model=AdminListingDetailOut)
def listing_detail(listing_id: int, db: Session = Depends(get_db)):
    return svc.admin_detail(db, listing_id)


@router.post("/{listing_id}/approve", response_model=AdminListingDetailOut)
def approve(listing_id: int, body: NoteIn | None = None, admin: User = Depends(require_admin),
            db: Session = Depends(get_db)):
    """pending_review -> active. The seller profile must be approved."""
    return svc.admin_action(db, admin, listing_id, "approve", body.note if body else None)


@router.post("/{listing_id}/reject", response_model=AdminListingDetailOut)
def reject(listing_id: int, body: ReasonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """pending_review -> rejected. The reason is shown to the seller."""
    return svc.admin_action(db, admin, listing_id, "reject", body.reason)


@router.post("/{listing_id}/remove", response_model=AdminListingDetailOut)
def remove(listing_id: int, body: ReasonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Any status except archived -> archived, e.g. a listing that breaks the rules. The
    reason is shown to the seller; relisting goes through review again."""
    return svc.admin_action(db, admin, listing_id, "remove", body.reason)
