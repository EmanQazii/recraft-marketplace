"""Admin dispute queue and resolution (task 5.10, C32).

Parties raise order disputes through order_flow.raise_dispute. The admin reads the order and
its status history (the evidence; chat joins it in phase 21) and picks one of the fixed
outcomes. Resolution locks the order row, then the dispute row, so it cannot race another
resolution or an order action; it writes the status history and the admin log in the same
transaction.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Dispute, Order, User
from app.schemas.common import PageParams, paginate
from app.services import order_flow
from app.services import orders as order_svc
from app.services.admin_log import log_admin_action


def _now() -> datetime:
    return datetime.now(UTC)


def _party(user: User, role: str) -> dict[str, Any]:
    return dict(user_id=user.id, name=user.full_name, phone=user.phone, role=role)


def _row(db: Session, d: Dispute) -> dict[str, Any]:
    raiser = db.get(User, d.raised_by)
    order_summary = None
    if d.order_id is not None:
        order = db.get(Order, d.order_id)
        provider, provider_user = order_svc.provider_of(db, order)
        buyer = db.get(User, order.buyer_id)
        if raiser.id == order.buyer_id:
            raised_by, other = _party(raiser, "buyer"), _party(provider_user, "provider")
        else:
            raised_by, other = _party(raiser, "provider"), _party(buyer, "buyer")
        order_summary = dict(id=order.id, order_type=order.order_type, status=order.status,
                             delivery_method=order.delivery_method, total=order.total,
                             provider_name=provider["name"], buyer_name=buyer.full_name,
                             completed_at=order.completed_at)
    else:  # job disputes: phase 19
        raise AppError("NOT_FOUND", details={"dispute_id": d.id, "reason": "Job disputes are not available yet."})
    return dict(id=d.id, subject="order" if d.order_id is not None else "job", order_id=d.order_id,
                job_id=d.job_id, status=d.status, reason=d.reason, raised_by=raised_by, other_party=other,
                outcome=d.outcome, resolution_note=d.resolution_note, restore_stock=d.restore_stock,
                resolved_by=d.resolved_by, created_at=d.created_at, resolved_at=d.resolved_at,
                order=order_summary)


def queue(db: Session, params: PageParams, status: str, subject: str | None,
          order_id: int | None) -> tuple[list[dict[str, Any]], int]:
    """open: oldest first, so nothing waits forever. resolved: most recent decision first."""
    stmt = select(Dispute).where(Dispute.status == status)
    if subject == "order":
        stmt = stmt.where(Dispute.order_id.is_not(None))
    elif subject == "job":
        stmt = stmt.where(Dispute.job_id.is_not(None))
    if order_id is not None:
        stmt = stmt.where(Dispute.order_id == order_id)
    if status == "open":
        stmt = stmt.order_by(Dispute.created_at, Dispute.id)
    else:
        stmt = stmt.order_by(Dispute.resolved_at.desc(), Dispute.id.desc())
    rows, total = paginate(db, stmt, params)
    return [_row(db, r[0]) for r in rows], total


def detail(db: Session, admin: User, dispute_id: int) -> dict[str, Any]:
    d = db.get(Dispute, dispute_id)
    if d is None:
        raise AppError("NOT_FOUND", details={"dispute_id": dispute_id})
    db.refresh(d)
    out = _row(db, d)
    out["order_detail"] = order_svc.order_out(db, admin, db.get(Order, d.order_id)) if d.order_id else None
    return out


def resolve(db: Session, admin: User, dispute_id: int, outcome: str, note: str, restore_stock: bool
            ) -> dict[str, Any]:
    now = _now()
    d = db.get(Dispute, dispute_id)
    if d is None:
        raise AppError("NOT_FOUND", details={"dispute_id": dispute_id})
    if d.order_id is None:
        raise AppError("NOT_FOUND", details={"dispute_id": d.id, "reason": "Job disputes are not available yet."})
    try:
        order_flow.lock_order(db, d.order_id)  # order first, as every order action does
        d = db.scalars(select(Dispute).where(Dispute.id == dispute_id).with_for_update()
                       .execution_options(populate_existing=True)).one()
        if d.status != "open":
            raise AppError("DISPUTE_NOT_OPEN", details={"dispute_id": d.id, "outcome": d.outcome})
        order = order_flow.resolve_order_dispute(db, admin, d, outcome, note, restore_stock, now)
        d.status, d.outcome, d.resolution_note = "resolved", outcome, note
        d.restore_stock = restore_stock
        d.resolved_by, d.resolved_at = admin.id, now
        log_admin_action(db, admin, "order_dispute.resolve", "order", order.id, note,
                         {"dispute_id": d.id, "outcome": outcome, "restore_stock": restore_stock})
        db.commit()
    except Exception:
        db.rollback()
        raise
    return detail(db, admin, dispute_id)
