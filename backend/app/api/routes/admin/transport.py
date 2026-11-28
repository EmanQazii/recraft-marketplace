"""Transport queue for platform-arranged orders (task 5.11, C43)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page, PageParams
from app.schemas.transport import TransportDetailOut, TransportOut, TransportStatus, TransportUpdateIn
from app.services import transport as svc

router = APIRouter(prefix="/transport")


@router.get("", response_model=Page[TransportOut])
def transport_queue(status: list[TransportStatus] = Query(default_factory=list),
                    q: str | None = Query(default=None, max_length=100,
                                          description="Buyer name, transporter name or drop-off address"),
                    page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Default: every open row (pending, arranged, in_transit), oldest first."""
    items, total = svc.queue(db, page, status, q)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{order_id}", response_model=TransportDetailOut)
def transport_detail(order_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """With the formula re-run under today's settings, and the full order."""
    return svc.detail(db, admin, order_id)


@router.put("/{order_id}", response_model=TransportDetailOut)
def update_transport(order_id: int, body: TransportUpdateIn, admin: User = Depends(require_admin),
                     db: Session = Depends(get_db)):
    """Record the arrangement and set the final fee (C43). A new fee moves a placed order to
    fee_revised; the buyer has fee_revision_hold_hours to accept or decline (T32). Logged."""
    return svc.update(db, admin, order_id, body)
