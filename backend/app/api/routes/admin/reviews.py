"""Review moderation (C41): list, hide with a reason, show again."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import NoteIn, ReasonIn
from app.schemas.common import Page, PageParams
from app.schemas.reviews import AdminReviewOut
from app.services import reviews as svc

router = APIRouter(prefix="/reviews")


@router.get("", response_model=Page[AdminReviewOut])
def review_list(hidden: bool | None = Query(default=None, description="true for hidden only, false for visible"),
                craftsman_id: int | None = None, seller_id: int | None = None,
                max_rating: int | None = Query(default=None, ge=1, le=5),
                page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Newest first; hidden reviews are included unless hidden=false."""
    items, total = svc.admin_list(db, page, hidden, craftsman_id, max_rating, seller_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{review_id}", response_model=AdminReviewOut)
def review_detail(review_id: int, db: Session = Depends(get_db)):
    return svc.admin_one(db, svc.get(db, review_id))


@router.post("/{review_id}/hide", response_model=AdminReviewOut)
def hide(review_id: int, body: ReasonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Leaves the review out of public lists and averages. The reason goes to the reviewer and the log."""
    return svc.admin_one(db, svc.moderate(db, admin, review_id, "hide", body.reason))


@router.post("/{review_id}/unhide", response_model=AdminReviewOut)
def unhide(review_id: int, body: NoteIn | None = None, admin: User = Depends(require_admin),
           db: Session = Depends(get_db)):
    return svc.admin_one(db, svc.moderate(db, admin, review_id, "unhide", body.note if body else None))
