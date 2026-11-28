"""Portfolio moderation (UC-06): review queue, detail, approve, reject."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import NoteIn, ReasonIn
from app.schemas.common import Page, PageParams
from app.schemas.craftsmen import AdminPortfolioOut, ModerationStatus
from app.services import craftsmen as svc

router = APIRouter(prefix="/portfolio")


@router.get("", response_model=Page[AdminPortfolioOut])
def portfolio_queue(
    status: list[ModerationStatus] = Query(default=["pending"], description="Repeat for several"),
    q: str | None = Query(default=None, max_length=100, description="Item title or craftsman name"),
    craftsman_id: int | None = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
):
    """pending only (default) is oldest change first; otherwise newest change first."""
    items, total = svc.admin_queue(db, page, sorted(set(status)), q, craftsman_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{item_id}", response_model=AdminPortfolioOut)
def portfolio_detail(item_id: int, db: Session = Depends(get_db)):
    return svc.admin_detail(db, item_id)


@router.post("/{item_id}/approve", response_model=AdminPortfolioOut)
def approve(item_id: int, body: NoteIn | None = None, admin: User = Depends(require_admin),
            db: Session = Depends(get_db)):
    """pending -> approved. The item needs at least one photo."""
    return svc.admin_action(db, admin, item_id, "approve", body.note if body else None)


@router.post("/{item_id}/reject", response_model=AdminPortfolioOut)
def reject(item_id: int, body: ReasonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """pending or approved -> rejected. The reason is shown to the craftsman, who can edit and resubmit."""
    return svc.admin_action(db, admin, item_id, "reject", body.reason)
