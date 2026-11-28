"""Dispute queue (task 5.10, C32): orders now, jobs from phase 19."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page, PageParams
from app.schemas.disputes import DisputeDetailOut, DisputeOut, DisputeResolveIn, DisputeStatus, DisputeSubject
from app.services import disputes as svc

router = APIRouter(prefix="/disputes")


@router.get("", response_model=Page[DisputeOut])
def dispute_queue(status: DisputeStatus = "open", subject: DisputeSubject | None = None,
                  order_id: int | None = None, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """open (default) is oldest first; resolved is the most recent decision first."""
    items, total = svc.queue(db, page, status, subject, order_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{dispute_id}", response_model=DisputeDetailOut)
def dispute_detail(dispute_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """With the full order and its status history, the evidence for the decision."""
    return svc.detail(db, admin, dispute_id)


@router.post("/{dispute_id}/resolve", response_model=DisputeDetailOut)
def resolve(dispute_id: int, body: DisputeResolveIn, admin: User = Depends(require_admin),
            db: Session = Depends(get_db)):
    """disputed -> completed, cancelled or settled, with a note for both parties. Stock goes
    back on sale only for cancelled with restore_stock. Logged. 409 DISPUTE_NOT_OPEN if it was
    already resolved."""
    return svc.resolve(db, admin, dispute_id, body.outcome, body.note, body.restore_stock)
