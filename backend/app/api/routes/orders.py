"""Orders: placement from a saved plan, a listing or a product (5.2, UC-09) with the open-order
limits (5.8), and the status flow (5.4 to 5.6, section 8).

Provider (the seller, or the craftsman for product orders): confirm, reject, revise-fee,
ready (pickup), out-for-delivery (delivery), complete (cash received), cancel.
Buyer: accept-fee, decline-fee, cancel. Either party: dispute (5.10). Each answers the
updated order. A move that the
state machine does not allow is 409 ILLEGAL_TRANSITION; an order past its deadline is 409
ORDER_EXPIRED (it expires there and then, and its stock is released).

Anyone signed in except an admin can buy. Your own listings and products cannot be ordered
(C17), and phone numbers are shared only once an order is confirmed (D4).
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import Order, User
from app.schemas.common import Page, PageParams
from app.schemas.orders import (
    DisputeIn,
    OrderActionIn,
    OrderOut,
    OrderRole,
    OrderStatus,
    PlacementOut,
    PlaceOrderIn,
    ReviseFeeIn,
)
from app.services import order_flow as flow
from app.services import orders as svc

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=PlacementOut, status_code=status.HTTP_201_CREATED)
def place_order(body: PlaceOrderIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Reserves the stock at once. A plan is recomputed against current stock and prices; if
    anything changed the answer is 409 STALE_PLAN with the updated plan in details.plan, and
    nothing is reserved (E5). One order per seller, all in one group. Each order is placed
    and expires after order_expiry_placed_hours unless the provider acts.

    Limits (O1): at most max_open_orders_per_buyer open orders (1 after noshow_limit orders
    expired after confirmation), and one open order per listing or product. Orders linked to
    a job do not count (C36)."""
    return svc.place(db, user, body)


@router.get("", response_model=Page[OrderOut])
def my_orders(role: OrderRole = "buying", status: list[OrderStatus] = Query(default_factory=list),
              open_only: bool = Query(default=False, alias="open"), page: PageParams = Depends(),
              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """buying: orders you placed; selling: orders to your seller profile; crafting: product
    orders to your craftsman profile. Newest first. open=true keeps only open orders."""
    items, total = svc.list_orders(db, user, role, status, open_only, page)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{order_id}", response_model=OrderOut)
def order_detail(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The buyer, the provider or an admin. Items are the snapshot taken at placement."""
    return svc.get_order(db, user, order_id)


# ---------- provider actions (5.5) ----------

def _provider(db: Session, user: User, order_id: int, action: str, body: OrderActionIn | None = None) -> OrderOut:
    order = flow.provider_action(db, user, order_id, action, reason=body.reason if body else None)
    return svc.order_out(db, user, order)


@router.post("/{order_id}/confirm", response_model=OrderOut)
def confirm(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """placed -> confirmed. Phone numbers are shared from here (D4). The order then expires
    after order_expiry_confirmed_hours unless it moves on. Not while your profile is suspended.
    Platform-arranged orders wait for the admin's fee first: 409 TRANSPORT_FEE_PENDING."""
    return _provider(db, user, order_id, "confirm")


@router.post("/{order_id}/reject", response_model=OrderOut)
def reject(order_id: int, body: OrderActionIn | None = None, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    """placed -> rejected, with a reason. The stock is released. In a two-seller group the
    other order stays as it is; the buyer may cancel it (O2)."""
    return _provider(db, user, order_id, "reject", body)


@router.post("/{order_id}/revise-fee", response_model=OrderOut)
def revise_fee(order_id: int, body: ReviseFeeIn, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    """placed -> fee_revised (O3). Seller delivery only: pickup is free and platform-arranged
    transport is priced by the admin. The buyer has fee_revision_hold_hours to accept or
    decline. After confirmation the fee is fixed. Not while your profile is suspended."""
    order = flow.provider_action(db, user, order_id, "revise_fee", reason=body.reason, fee=body.fee)
    return svc.order_out(db, user, order)


@router.post("/{order_id}/ready", response_model=OrderOut)
def mark_ready(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """confirmed -> ready for pickup. Pickup orders only. Expires after order_expiry_ready_hours
    if not collected."""
    return _provider(db, user, order_id, "mark_ready")


@router.post("/{order_id}/out-for-delivery", response_model=OrderOut)
def out_for_delivery(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """confirmed -> out_for_delivery. Delivery orders only. Platform-arranged orders need the
    transport arranged by the admin first: 409 TRANSPORT_NOT_ARRANGED."""
    return _provider(db, user, order_id, "out_for_delivery")


@router.post("/{order_id}/complete", response_model=OrderOut)
def complete(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """ready or out_for_delivery -> completed: you received the cash. Payments are recorded,
    never processed (C7)."""
    return _provider(db, user, order_id, "complete")


# ---------- buyer actions (5.6) ----------

@router.post("/{order_id}/accept-fee", response_model=OrderOut)
def accept_fee(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """fee_revised -> confirmed at the revised fee."""
    return svc.order_out(db, user, flow.buyer_action(db, user, order_id, "accept_fee"))


@router.post("/{order_id}/decline-fee", response_model=OrderOut)
def decline_fee(order_id: int, body: OrderActionIn | None = None, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    """fee_revised -> cancelled. The stock is released."""
    reason = body.reason if body else None
    return svc.order_out(db, user, flow.buyer_action(db, user, order_id, "decline_fee", reason=reason))


@router.post("/{order_id}/received", response_model=OrderOut)
def received(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Buyer: ready or out_for_delivery -> completed: you have the items. The provider can
    still complete it themselves; if the items never came, dispute the order instead."""
    return svc.order_out(db, user, flow.buyer_action(db, user, order_id, "received"))


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel(order_id: int, body: OrderActionIn | None = None, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    """Buyer: from placed (no reason needed), confirmed or ready (reason needed). Provider:
    from confirmed, ready or out_for_delivery (delivery failed), with a reason. The stock is
    released."""
    reason = body.reason if body else None
    order = db.get(Order, order_id)
    if order is not None and order.buyer_id == user.id:
        return svc.order_out(db, user, flow.buyer_action(db, user, order_id, "cancel", reason=reason))
    return svc.order_out(db, user, flow.provider_action(db, user, order_id, "cancel", reason=reason))


# ---------- disputes (5.10) ----------

@router.post("/{order_id}/dispute", response_model=OrderOut)
def dispute(order_id: int, body: DisputeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The buyer or the provider: ready or out_for_delivery -> disputed, or completed ->
    disputed within dispute_window_days of completion (C32). The order is on hold until the
    admin decides (completed, cancelled or settled). An order is disputed at most once: 409
    DISPUTE_EXISTS. After the window: 409 DISPUTE_WINDOW_CLOSED."""
    return svc.order_out(db, user, flow.raise_dispute(db, user, order_id, body.reason))
