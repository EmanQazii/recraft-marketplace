"""Order lifecycle (tasks 5.4 to 5.7): the state machine of section 8, provider and buyer
actions, and the expiry sweep.

Every move goes through move(), which checks the transition table, writes an
order_status_history row, sets the next expiry and restores stock when the table says so.
Any move not in the table is 409 ILLEGAL_TRANSITION.

Concurrency: an action locks the order row (SELECT ... FOR UPDATE) and re-reads its status
before moving, then locks the listing or product rows in ascending id order to restore
stock. Because a terminal status has no way out (except the admin dispute exit, phase 16),
stock is restored at most once however many requests or sweep workers race.

The sweep claims due orders one at a time with FOR UPDATE SKIP LOCKED, so several workers
can run it at once; each order is rechecked and expired in its own transaction. An action on
an order that is past its expiry but not yet swept expires it on the spot and answers 409
ORDER_EXPIRED, so correctness never waits for the sweep.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import CraftsmanProfile, Listing, Order, OrderItem, OrderStatusHistory, Product, SellerProfile, User
from app.models.orders import OPEN_ORDER_STATUS
from app.services import listings as listing_svc
from app.services import products as product_svc
from app.services.settings import get_setting

BUYER, PROVIDER, ADMIN, SYSTEM = "buyer", "provider", "admin", "system"
DELIVERY_METHODS_SHIPPED = ("seller_delivery", "platform_arranged")


@dataclass(frozen=True)
class Move:
    actors: frozenset[str]
    restores: bool  # stock goes back to the listings or products


def _m(*actors: str, restores: bool = False) -> Move:
    return Move(frozenset(actors), restores)


# Section 8. Keys are (from, to); anything else is ILLEGAL_TRANSITION.
TRANSITIONS: dict[tuple[str, str], Move] = {
    ("placed", "confirmed"): _m(PROVIDER),
    ("placed", "fee_revised"): _m(PROVIDER, ADMIN),  # admin only for platform-arranged (C43)
    ("placed", "rejected"): _m(PROVIDER, restores=True),
    ("placed", "cancelled"): _m(BUYER, restores=True),
    ("placed", "expired"): _m(SYSTEM, restores=True),
    ("fee_revised", "confirmed"): _m(BUYER),  # buyer accepts the fee
    ("fee_revised", "cancelled"): _m(BUYER, restores=True),  # buyer declines
    ("fee_revised", "expired"): _m(SYSTEM, restores=True),
    ("confirmed", "ready"): _m(PROVIDER),  # pickup
    ("confirmed", "out_for_delivery"): _m(PROVIDER),  # delivery
    ("confirmed", "cancelled"): _m(BUYER, PROVIDER, restores=True),
    ("confirmed", "expired"): _m(SYSTEM, restores=True),
    ("ready", "completed"): _m(PROVIDER),  # cash received
    ("ready", "expired"): _m(SYSTEM, restores=True),  # not collected
    ("ready", "cancelled"): _m(BUYER, PROVIDER, restores=True),
    ("out_for_delivery", "completed"): _m(PROVIDER),
    ("out_for_delivery", "cancelled"): _m(PROVIDER, restores=True),  # delivery failed
    # Disputes (C32): the endpoints arrive with task 5.10 in phase 16.
    ("ready", "disputed"): _m(BUYER, PROVIDER),
    ("out_for_delivery", "disputed"): _m(BUYER, PROVIDER),
    ("completed", "disputed"): _m(BUYER, PROVIDER),  # within dispute_window_days
    ("disputed", "completed"): _m(ADMIN),
    ("disputed", "cancelled"): _m(ADMIN),  # stock back only when the admin sets restore_stock
    ("disputed", "settled"): _m(ADMIN),
}

# Which setting sets the automatic expiry when an order enters a status (5.7). Other
# statuses never expire on their own.
EXPIRY_HOURS = {
    "placed": "order_expiry_placed_hours",
    "fee_revised": "fee_revision_hold_hours",
    "confirmed": "order_expiry_confirmed_hours",
    "ready": "order_expiry_ready_hours",
}
EXPIRING = tuple(EXPIRY_HOURS)
REASON_REQUIRED = {("confirmed", "cancelled"), ("ready", "cancelled"), ("out_for_delivery", "cancelled"),
                   ("placed", "rejected")}

# Actions offered to each side, as action -> (from statuses, to status).
PROVIDER_ACTIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "confirm": (("placed",), "confirmed"),
    "reject": (("placed",), "rejected"),
    "revise_fee": (("placed",), "fee_revised"),
    "mark_ready": (("confirmed",), "ready"),
    "out_for_delivery": (("confirmed",), "out_for_delivery"),
    "complete": (("ready", "out_for_delivery"), "completed"),
    "cancel": (("confirmed", "ready", "out_for_delivery"), "cancelled"),
}
BUYER_ACTIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "accept_fee": (("fee_revised",), "confirmed"),
    "decline_fee": (("fee_revised",), "cancelled"),
    "cancel": (("placed", "confirmed", "ready"), "cancelled"),
}
# A suspended provider can still finish or cancel open work, but not take on more (C24).
SUSPENDED_BLOCKED = ("confirm", "revise_fee")


def _now() -> datetime:
    return datetime.now(UTC)


# ---------- the machine ----------

def move(db: Session, order: Order, to: str, actor: str, actor_id: int | None, *, note: str | None = None,
         restore_stock: bool | None = None, now: datetime | None = None) -> None:
    """The only way an order changes status after placement. The caller holds the order row
    lock and commits."""
    now = now or _now()
    before = order.status
    rule = TRANSITIONS.get((before, to))
    if rule is None or actor not in rule.actors:
        raise AppError("ILLEGAL_TRANSITION", details={"from": before, "to": to, "actor": actor})
    order.status = to
    hours_key = EXPIRY_HOURS.get(to)
    order.expires_at = now + timedelta(hours=int(get_setting(db, hours_key))) if hours_key else None
    if to == "confirmed":
        order.confirmed_at = now  # phones are shared from here on (D4)
    if to == "completed":
        order.completed_at = now
    if to not in OPEN_ORDER_STATUS:
        order.closed_at = now
    if to in ("rejected", "cancelled") and note:
        order.cancel_reason = note
    db.add(OrderStatusHistory(order_id=order.id, from_status=before, to_status=to, actor_type=actor,
                              actor_id=actor_id, note=note))
    if (rule.restores if restore_stock is None else restore_stock):
        _restore(db, order, actor_id)
    db.flush()


def _restore(db: Session, order: Order, actor_id: int | None) -> None:
    """Gives every item's quantity back, locking rows in ascending id order. A sold_out item
    becomes active again; archived or moderated items keep their status (section 8)."""
    by_listing: dict[int, int] = defaultdict(int)
    by_product: dict[int, int] = defaultdict(int)
    for item in db.scalars(select(OrderItem).where(OrderItem.order_id == order.id)):
        if item.listing_id is not None:
            by_listing[item.listing_id] += item.quantity
        else:
            by_product[item.product_id] += item.quantity
    for model, wanted in ((Listing, by_listing), (Product, by_product)):
        if not wanted:
            continue
        rows = db.scalars(select(model).where(model.id.in_(sorted(wanted))).order_by(model.id)
                          .with_for_update().execution_options(populate_existing=True))
        for row in rows:
            if model is Listing:
                listing_svc.restore_stock(db, row, wanted[row.id], actor_id)
            else:
                product_svc.restore_stock(db, row, wanted[row.id])


def _lock_order(db: Session, order_id: int) -> Order:
    order = db.scalars(select(Order).where(Order.id == order_id).with_for_update()
                       .execution_options(populate_existing=True)).first()
    if order is None:
        raise AppError("NOT_FOUND", details={"order_id": order_id})
    return order


def _overdue(order: Order, now: datetime) -> bool:
    return order.status in EXPIRING and order.expires_at is not None and order.expires_at <= now


def _expire(db: Session, order: Order, now: datetime) -> None:
    move(db, order, "expired", SYSTEM, None, note="No action before the deadline", now=now)


# ---------- who is acting ----------

def provider_user_id(db: Session, order: Order) -> tuple[int, str]:
    """(user id, profile status) of the order's provider."""
    if order.seller_id is not None:
        row = db.execute(select(SellerProfile.user_id, SellerProfile.status)
                         .where(SellerProfile.id == order.seller_id)).one()
    else:
        row = db.execute(select(CraftsmanProfile.user_id, CraftsmanProfile.status)
                         .where(CraftsmanProfile.id == order.craftsman_id)).one()
    return row.user_id, row.status


def available_actions(db: Session, viewer: User, order: Order) -> list[str]:
    """What the viewer can do next, for the app's buttons. The server still checks each one."""
    if viewer.is_admin:
        return []
    if viewer.id == order.buyer_id:
        return [a for a, (src, _) in BUYER_ACTIONS.items() if order.status in src]
    provider_id, profile_status = provider_user_id(db, order)
    if viewer.id != provider_id:
        return []
    out = []
    for action, (src, _) in PROVIDER_ACTIONS.items():
        if order.status not in src or (profile_status == "suspended" and action in SUSPENDED_BLOCKED):
            continue
        if action == "mark_ready" and order.delivery_method != "pickup":
            continue
        if action == "out_for_delivery" and order.delivery_method not in DELIVERY_METHODS_SHIPPED:
            continue
        if action == "revise_fee" and order.delivery_method != "seller_delivery":
            continue
        out.append(action)
    return out


def _check_action(db: Session, order: Order, now: datetime, actions: dict, action: str) -> str:
    if _overdue(order, now):
        deadline = order.expires_at
        _expire(db, order, now)
        db.commit()
        raise AppError("ORDER_EXPIRED", details={"order_id": order.id, "expired_at": deadline.isoformat()})
    src, to = actions[action]
    if order.status not in src:
        raise AppError("ILLEGAL_TRANSITION", details={"from": order.status, "action": action})
    return to


def _clean(text: str | None) -> str | None:
    return " ".join(text.split()) or None if text else None


# ---------- provider actions (5.5) ----------

def provider_action(db: Session, user: User, order_id: int, action: str, *, reason: str | None = None,
                    fee: int | None = None) -> Order:
    """Only the user who owns the order's seller or craftsman profile. confirm and revise_fee
    are blocked while that profile is suspended; finishing or cancelling open work is not."""
    now = _now()
    order = _lock_order(db, order_id)
    provider_id, profile_status = provider_user_id(db, order)
    if user.id != provider_id:
        raise AppError("NOT_A_PARTY")
    if profile_status == "suspended" and action in SUSPENDED_BLOCKED:
        raise AppError("PROFILE_SUSPENDED")
    to = _check_action(db, order, now, PROVIDER_ACTIONS, action)
    reason = _clean(reason)
    if (order.status, to) in REASON_REQUIRED and not reason:
        raise AppError("REASON_REQUIRED", details={"action": action})
    if action == "mark_ready" and order.delivery_method != "pickup":
        raise AppError("ILLEGAL_TRANSITION", details={
            "from": order.status, "action": action, "reason": "Delivery orders go out_for_delivery, not ready."})
    if action == "out_for_delivery" and order.delivery_method not in DELIVERY_METHODS_SHIPPED:
        raise AppError("ILLEGAL_TRANSITION", details={
            "from": order.status, "action": action, "reason": "Pickup orders are marked ready, not sent out."})
    if action == "revise_fee":
        _revise_fee(order, fee)
    move(db, order, to, PROVIDER, user.id, note=reason, now=now)
    db.commit()
    return order


def _revise_fee(order: Order, fee: int | None) -> None:
    """O3: only while placed, only for provider delivery (the admin prices platform-arranged
    transport, phase 16; pickup is always free). The buyer then has fee_revision_hold_hours
    to accept or decline."""
    if order.delivery_method != "seller_delivery":
        raise AppError("FEE_NOT_REVISABLE", details={"delivery_method": order.delivery_method})
    if fee is None:
        raise AppError("VALIDATION_ERROR", details={"errors": [{"loc": ["body", "fee"], "msg": "fee is required"}]})
    if fee == order.delivery_fee:
        raise AppError("FEE_NOT_REVISABLE", details={"reason": "The new fee is the same as the current fee.",
                                                     "delivery_fee": fee})
    order.previous_fee = order.delivery_fee
    order.delivery_fee = fee
    order.total = order.items_total + fee


# ---------- buyer actions (5.6) ----------

def buyer_action(db: Session, user: User, order_id: int, action: str, *, reason: str | None = None) -> Order:
    """Only the order's buyer. Declining a revised fee cancels the order and restores stock."""
    now = _now()
    order = _lock_order(db, order_id)
    if user.id != order.buyer_id:
        raise AppError("NOT_A_PARTY")
    to = _check_action(db, order, now, BUYER_ACTIONS, action)
    reason = _clean(reason)
    if (order.status, to) in REASON_REQUIRED and not reason:
        raise AppError("REASON_REQUIRED", details={"action": action})
    if action == "decline_fee":
        reason = reason or "Buyer declined the revised delivery fee"
    move(db, order, to, BUYER, user.id, note=reason, now=now)
    db.commit()
    return order


# ---------- expiry sweep (5.7) ----------

def expire_due(db: Session, now: datetime | None = None, limit: int = 500) -> list[int]:
    """Expires every order whose deadline has passed and restores its stock. Safe to run from
    several workers at once: each order is claimed with FOR UPDATE SKIP LOCKED, its status and
    expiry are rechecked under the lock, and it is committed on its own. Returns the ids."""
    now = now or _now()
    done: list[int] = []
    seen: set[int] = set()
    while len(done) < limit:
        order = db.scalars(
            select(Order).where(Order.status.in_(EXPIRING), Order.expires_at <= now, Order.id.notin_(seen or {-1}))
            .order_by(Order.expires_at, Order.id).limit(1)
            .with_for_update(skip_locked=True).execution_options(populate_existing=True)).first()
        if order is None:
            break
        seen.add(order.id)
        if not _overdue(order, now):  # moved on since the query ran
            db.rollback()
            continue
        try:
            _expire(db, order, now)
            db.commit()
        except Exception:
            db.rollback()
            raise
        done.append(order.id)
    db.rollback()  # release a claim-free transaction
    return done
