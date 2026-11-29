"""Admin transport queue for platform-arranged orders (task 5.11, C43).

Placement adds a pending row for every platform-arranged order. The admin sees the pickup
and drop-off pins, weight, class and the formula's suggested fee, books a transporter
outside the platform, and records the name, phone, status and the final fee here. The final
fee goes through the fee_revised step (order_flow.admin_set_fee), so the buyer has
fee_revision_hold_hours to accept or decline (T32). The buyer pays the transporter in cash;
the platform never handles money.

Each update locks the order row, then the transport row, the same order as every other order
action, and writes the admin log in the same transaction. When the order closes the row
follows it (delivered or cancelled, in order_flow.move).
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import Pin, lat_lng, pin_or_none
from app.models import CraftsmanProfile, Listing, Order, OrderItem, Product, SellerProfile, TransportArrangement, User
from app.models.orders import OPEN_ORDER_STATUS
from app.schemas.common import PageParams, paginate
from app.schemas.transport import TransportUpdateIn
from app.services import delivery, notifications, order_flow
from app.services import orders as order_svc
from app.services.admin_log import log_admin_action

OPEN_TRANSPORT = ("pending", "arranged", "in_transit")
# Admin-set moves. cancelled is never set by hand: it follows the order when it closes.
FLOW: dict[str, tuple[str, ...]] = {
    "pending": ("arranged",),
    "arranged": ("pending", "in_transit"),
    "in_transit": ("delivered",),
}
ARRANGED = ("arranged", "in_transit", "delivered")


def _now() -> datetime:
    return datetime.now(UTC)


def _pin(db: Session, model, row_id: int, column: str = "location") -> Pin | None:
    row = db.execute(select(*lat_lng(getattr(model, column))).where(model.id == row_id)).first()
    return pin_or_none(row.lat, row.lng) if row else None


def _pickup_pin(db: Session, order: Order) -> Pin | None:
    """The first item's pin (copied from the provider's pickup or workshop pin), else the
    provider profile's pin."""
    item = db.scalars(select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id)).first()
    pin = None
    if item is not None:
        pin = _pin(db, Listing, item.listing_id) if item.listing_id else _pin(db, Product, item.product_id)
    if pin is None:
        model, pid = (SellerProfile, order.seller_id) if order.seller_id else (CraftsmanProfile, order.craftsman_id)
        pin = _pin(db, model, pid)
    return pin


def _longest(db: Session, order: Order) -> int | None:
    dims = db.execute(select(OrderItem.length_mm, OrderItem.width_mm, OrderItem.thickness_mm)
                      .where(OrderItem.order_id == order.id)).all()
    return delivery.longest_side(*(d for row in dims for d in row))


def _row(db: Session, t: TransportArrangement, order: Order) -> dict[str, Any]:
    provider, provider_user = order_svc.provider_of(db, order)
    buyer = db.get(User, order.buyer_id)
    return dict(
        order_id=order.id, order_type=order.order_type, order_status=order.status,
        order_expires_at=order.expires_at, status=t.status, is_arranged=order.is_arranged,
        provider=dict(name=provider["name"], phone=provider_user.phone),
        buyer=dict(name=buyer.full_name, phone=buyer.phone),
        pickup_location=_pickup_pin(db, order),
        dropoff_location=_pin(db, Order, order.id, "ship_to_location") if order.ship_to_location is not None else None,
        dropoff_address=order.ship_to_address,
        distance_km=float(order.distance_km) if order.distance_km is not None else None,
        weight_kg=float(order.weight_kg) if order.weight_kg is not None else None,
        transport_class=order.transport_class, suggested_fee=order.suggested_fee, delivery_fee=order.delivery_fee,
        final_fee=t.final_fee, transporter_name=t.transporter_name, transporter_phone=t.transporter_phone,
        notes=t.notes, created_at=t.created_at, updated_at=t.updated_at,
    )


def queue(db: Session, params: PageParams, status: list[str], q: str | None) -> tuple[list[dict[str, Any]], int]:
    """Default: every open row (pending, arranged, in_transit), oldest first."""
    stmt = (select(TransportArrangement, Order).join(Order, Order.id == TransportArrangement.order_id)
            .where(TransportArrangement.status.in_(status or OPEN_TRANSPORT))
            .order_by(TransportArrangement.created_at, TransportArrangement.id))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.join(User, User.id == Order.buyer_id).where(or_(
            User.full_name.ilike(like), TransportArrangement.transporter_name.ilike(like),
            Order.ship_to_address.ilike(like)))
    rows, total = paginate(db, stmt, params)
    return [_row(db, t, o) for t, o in rows], total


def _get(db: Session, order_id: int) -> tuple[TransportArrangement, Order]:
    order = db.get(Order, order_id)
    t = db.scalars(select(TransportArrangement).where(TransportArrangement.order_id == order_id)).first()
    if order is None or t is None:
        raise AppError("NOT_FOUND", details={"order_id": order_id})
    return t, order


def detail(db: Session, admin: User, order_id: int) -> dict[str, Any]:
    t, order = _get(db, order_id)
    db.refresh(t)
    db.refresh(order)
    est = delivery.platform_estimate(db, float(order.weight_kg) if order.weight_kg is not None else None,
                                     float(order.distance_km) if order.distance_km is not None else None,
                                     _longest(db, order))
    out = _row(db, t, order)
    out["estimate_now"] = dict(transport_class=est.transport_class, fee=est.fee, reason=est.reason,
                               breakdown=est.breakdown)
    out["order"] = order_svc.order_out(db, admin, order)
    return out


def update(db: Session, admin: User, order_id: int, body: TransportUpdateIn) -> dict[str, Any]:
    now = _now()
    _get(db, order_id)
    try:
        order = order_flow.lock_for_admin(db, order_id, now)
        t = db.scalars(select(TransportArrangement).where(TransportArrangement.order_id == order_id)
                       .with_for_update().execution_options(populate_existing=True)).one()
        if order.status not in OPEN_ORDER_STATUS or order.status == "disputed" or t.status not in OPEN_TRANSPORT:
            raise AppError("TRANSPORT_NOT_EDITABLE", details={"order_status": order.status, "status": t.status})
        changes: dict[str, Any] = {}
        for field in ("transporter_name", "transporter_phone", "notes"):
            if field in body.model_fields_set and getattr(t, field) != getattr(body, field):
                changes[field] = {"old": getattr(t, field), "new": getattr(body, field)}
                setattr(t, field, getattr(body, field))
        if body.final_fee is not None:
            moved = order_flow.admin_set_fee(db, admin, order, body.final_fee, body.note, now)
            changes["final_fee"] = {"old": t.final_fee, "new": body.final_fee, "order_moved": moved}
            t.final_fee = body.final_fee
        if body.status is not None and body.status != t.status:
            _move(order, t, body.status)
            notifications.transport_changed(db, order, body.status, admin.id)
            changes["status"] = {"old": t.status, "new": body.status}
            t.status = body.status
            order.is_arranged = body.status in ARRANGED
        if changes:
            t.admin_id = admin.id
            log_admin_action(db, admin, "transport.update", "order", order.id, body.note, changes)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return detail(db, admin, order_id)


def _move(order: Order, t: TransportArrangement, to: str) -> None:
    if to not in FLOW.get(t.status, ()):
        raise AppError("ILLEGAL_TRANSITION", details={"from": t.status, "to": to, "subject": "transport"})
    if to == "arranged":
        if order.status not in ("confirmed", "out_for_delivery"):
            raise AppError("ILLEGAL_TRANSITION", details={
                "from": t.status, "to": to, "subject": "transport", "order_status": order.status,
                "reason": "Book transport once the buyer has accepted the fee and the order is confirmed."})
        if not (t.transporter_name and t.transporter_phone):
            raise AppError("VALIDATION_ERROR", details={"errors": [{
                "loc": ["body", "transporter_phone"], "msg": "The transporter's name and phone are needed"}]})
    if to == "pending" and order.status != "confirmed":
        raise AppError("ILLEGAL_TRANSITION", details={
            "from": t.status, "to": to, "subject": "transport", "order_status": order.status,
            "reason": "The order is already out for delivery."})
