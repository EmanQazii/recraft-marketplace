"""Job lifecycle (task 6.4, section 9) and the job sweep (task 6.5).

After acceptance (services/jobs) a job has one state:

    accepted          -> materials_pending  system: the job has linked material orders
    accepted          -> in_progress        system: no linked orders
    materials_pending -> in_progress        system: every linked order is confirmed
    materials_pending -> materials_pending  customer: re-sourced after a linked order failed (T25)
    materials_pending -> cancelled          customer: after a linked order failed, with a settlement (C42)
    in_progress       -> ready              craftsman: the piece is finished; leg 2 starts
    in_progress       -> cancelled          customer or craftsman, with a settlement (C42)
    in_progress       -> disputed           customer, job_overdue_dispute_days past the agreed date (C38)
    ready             -> completed          craftsman, confirming the final payment (C7)
    ready             -> disputed           customer at any time; craftsman job_craftsman_dispute_days
                                            after ready (C38)
    completed         -> disputed           either party within dispute_window_days (C32)
    disputed          -> completed, cancelled or settled   admin (services/disputes)

Every move goes through move(), which writes job_status_history and notifies the other
party (both for a system or admin move; 6.6). Any other move is 409
ILLEGAL_TRANSITION (T21). No job is cancelled automatically: once work starts the piece may
already be made. A job is disputed at most once, like an order.

Payments are recorded, never processed (C7): the craftsman records the advance and other
cash received, and the final payment when completing. Either party records handovers:
customer material reaching the workshop, the finished piece, and the leftover material,
which belongs to whoever paid for it (C18).

A linked order that is rejected, cancelled or expires leaves the job in materials_pending,
and the customer decides: re-source (new linked orders, services/jobs.resource) or cancel
with a settlement. The failed order is marked resourced_at so it no longer holds the job.

Locks: a job action locks the job row first, then its linked orders in id order, then their
listings in id order. An order action on a linked order locks the job row before the order
(order_flow.lock_order), so the two always agree and cannot deadlock. Order expiry never
writes the job, so the order sweep does not need the job lock.

The sweep (6.5) runs in the same APScheduler worker as order expiry and claims rows the same
way (FOR UPDATE SKIP LOCKED, recheck, commit each). It stores expired invitations and quotes
(request_response_hours, quote_validity_hours), which reads already apply lazily, and stamps
the 7-day ready reminder (job_ready_reminder_days) and the quote-expiring reminder
(quote_expiry_reminder_hours before validity ends), each sent once and notified (6.6).
The two dispute options of C38 need no stored state: they appear in actions once due.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import and_, exists, func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import (
    CraftsmanProfile,
    Dispute,
    Job,
    JobHandover,
    JobPayment,
    JobSettlement,
    JobStatusHistory,
    Listing,
    Order,
    OrderItem,
    Quote,
    RequestInvitation,
    ServiceRequest,
    User,
)
from app.services import notifications, order_flow
from app.services import orders as orders_svc
from app.services import requests as requests_svc
from app.services.settings import get_setting

CUSTOMER, CRAFTSMAN, ADMIN, SYSTEM = "customer", "craftsman", "admin", "system"

# Section 9. Keys are (from, to); anything else is ILLEGAL_TRANSITION.
TRANSITIONS: dict[tuple[str, str], frozenset[str]] = {
    ("accepted", "materials_pending"): frozenset({SYSTEM}),
    ("accepted", "in_progress"): frozenset({SYSTEM}),
    ("materials_pending", "in_progress"): frozenset({SYSTEM}),
    ("materials_pending", "materials_pending"): frozenset({CUSTOMER}),  # re-sourced
    ("materials_pending", "cancelled"): frozenset({CUSTOMER}),  # only after a linked order failed
    ("in_progress", "ready"): frozenset({CRAFTSMAN}),
    ("in_progress", "cancelled"): frozenset({CUSTOMER, CRAFTSMAN}),
    ("in_progress", "disputed"): frozenset({CUSTOMER}),  # overdue (C38)
    ("ready", "completed"): frozenset({CRAFTSMAN}),
    ("ready", "disputed"): frozenset({CUSTOMER, CRAFTSMAN}),  # craftsman after 10 days (C38)
    ("completed", "disputed"): frozenset({CUSTOMER, CRAFTSMAN}),  # within the window (C32)
    ("disputed", "completed"): frozenset({ADMIN}),
    ("disputed", "cancelled"): frozenset({ADMIN}),
    ("disputed", "settled"): frozenset({ADMIN}),
}
CLOSED = ("completed", "cancelled", "settled")
# Linked order states: past confirmation (the material is bought) or failed.
CONFIRMED_ON = ("confirmed", "ready", "out_for_delivery", "completed", "disputed", "settled")
FAILED = ("rejected", "cancelled", "expired")
# Linked orders a job cancellation calls off: the customer is their buyer. An order already
# out for delivery arrives anyway; the settlement covers it.
CANCELLABLE = ("placed", "fee_revised", "confirmed", "ready")
PAYMENT_STATUSES = ("materials_pending", "in_progress", "ready")
HANDOVER_STATUSES = {
    "material": ("materials_pending", "in_progress"),
    "piece": ("ready", "completed"),
    "leftover": ("ready", "completed", "cancelled", "settled"),
}


def _now() -> datetime:
    return datetime.now(UTC)


# ---------- the machine ----------

def move(db: Session, job: Job, to: str, actor: str, actor_id: int | None, *, note: str | None = None,
         now: datetime | None = None) -> None:
    """The only way a job changes status. The caller holds the job row lock and commits."""
    now = now or _now()
    before = job.status
    actors = TRANSITIONS.get((before, to))
    if actors is None or actor not in actors:
        raise AppError("ILLEGAL_TRANSITION", details={"from": before, "to": to, "actor": actor})
    job.status = to
    if to == "in_progress" and job.started_at is None:
        job.started_at = now
        timeline = db.scalar(select(Quote.timeline_days).where(Quote.id == job.quote_id))
        job.agreed_date = (now + timedelta(days=timeline)).date()
    if to == "ready":
        job.ready_at = now
    if to == "completed" and job.completed_at is None:
        job.completed_at = now  # a dispute resolved as completed keeps the first date
    job.closed_at = now if to in CLOSED else None  # a disputed job is open again
    db.add(JobStatusHistory(job_id=job.id, from_status=before, to_status=to, actor_type=actor,
                            actor_id=actor_id, note=note))
    notifications.job_moved(db, job, before, to, actor_id, note)
    db.flush()


def _illegal(job: Job, to: str, actor: str, reason: str | None = None) -> AppError:
    details: dict[str, Any] = {"from": job.status, "to": to, "actor": actor}
    if reason:
        details["reason"] = reason
    return AppError("ILLEGAL_TRANSITION", details=details)


def _check(job: Job, to: str, actor: str) -> None:
    if actor not in TRANSITIONS.get((job.status, to), ()):
        raise _illegal(job, to, actor)


def lock_job(db: Session, job_id: int) -> Job:
    job = db.scalars(select(Job).where(Job.id == job_id).with_for_update()
                     .execution_options(populate_existing=True)).first()
    if job is None:
        raise AppError("NOT_FOUND", details={"job_id": job_id})
    return job


def party(db: Session, user: User, job: Job) -> str:
    """customer or craftsman (a suspended craftsman too: it is about existing work, C24)."""
    if user.id == job.customer_id:
        return CUSTOMER
    if user.id == db.scalar(select(CraftsmanProfile.user_id).where(CraftsmanProfile.id == job.craftsman_id)):
        return CRAFTSMAN
    raise AppError("NOT_A_PARTY")


# ---------- linked material orders ----------

def linked(db: Session, job: Job, *, lock: bool = False) -> list[Order]:
    stmt = select(Order).where(Order.job_id == job.id).order_by(Order.id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return list(db.scalars(stmt))


def failed_orders(orders: list[Order]) -> list[Order]:
    """Failed linked orders still waiting for the customer's decision."""
    return [o for o in orders if o.status in FAILED and o.resourced_at is None]


def _materials_in(orders: list[Order]) -> bool:
    return all(o.status in CONFIRMED_ON for o in orders if not (o.status in FAILED and o.resourced_at))


def advance_if_ready(db: Session, job: Job, now: datetime) -> bool:
    """materials_pending -> in_progress once every linked order that still counts is
    confirmed. The caller holds the job lock."""
    if job.status != "materials_pending" or not _materials_in(linked(db, job)):
        return False
    move(db, job, "in_progress", SYSTEM, None, note="All linked material orders are confirmed", now=now)
    return True


def on_linked_order_confirmed(db: Session, order: Order, now: datetime) -> None:
    """Called by order_flow.move when a linked order reaches confirmed. order_flow.lock_order
    already holds the job row lock."""
    job = db.get(Job, order.job_id)
    advance_if_ready(db, job, now)


# ---------- disputes (C32, C38) ----------

def _days(db: Session, key: str) -> timedelta:
    return timedelta(days=int(get_setting(db, key)))


def _dispute_blocker(db: Session, job: Job, actor: str, now: datetime) -> tuple[str, dict[str, Any]] | None:
    """None when this party can dispute the job now, else (error code, details)."""
    if actor not in TRANSITIONS.get((job.status, "disputed"), ()):
        return "ILLEGAL_TRANSITION", {"from": job.status, "to": "disputed", "actor": actor}
    if db.scalar(select(Dispute.id).where(Dispute.job_id == job.id).limit(1)) is not None:
        return "DISPUTE_EXISTS", {"job_id": job.id}
    opens = closes = None
    if job.status == "in_progress":  # the customer, once the job is overdue
        if job.agreed_date is None:
            return "ILLEGAL_TRANSITION", {"from": job.status, "to": "disputed", "actor": actor}
        start = datetime.combine(job.agreed_date, datetime.min.time(), tzinfo=UTC)
        opens = start + _days(db, "job_overdue_dispute_days")
    elif job.status == "ready" and actor == CRAFTSMAN:
        opens = job.ready_at + _days(db, "job_craftsman_dispute_days")
    elif job.status == "completed":
        closes = job.completed_at + _days(db, "dispute_window_days")
    if opens is not None and now < opens:
        return "DISPUTE_NOT_YET", {"job_id": job.id, "opens_at": opens.isoformat()}
    if closes is not None and now >= closes:
        return "DISPUTE_WINDOW_CLOSED", {"job_id": job.id, "closed_at": closes.isoformat()}
    return None


def raise_dispute(db: Session, user: User, job_id: int, reason: str) -> Job:
    now = _now()
    try:
        job = lock_job(db, job_id)
        actor = party(db, user, job)
        blocked = _dispute_blocker(db, job, actor, now)
        if blocked is not None:
            raise AppError(blocked[0], details=blocked[1])
        reason = order_flow._clean(reason)
        if not reason:
            raise AppError("REASON_REQUIRED", details={"action": "dispute"})
        db.add(Dispute(job_id=job.id, raised_by=user.id, reason=reason))
        move(db, job, "disputed", actor, user.id, note=reason, now=now)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return job


def resolve_job_dispute(db: Session, admin: User, dispute: Dispute, outcome: str, note: str,
                        now: datetime) -> Job:
    """disputed -> completed, cancelled or settled. The caller holds the job and dispute
    locks, logs the action and commits."""
    job = lock_job(db, dispute.job_id)
    if job.status != "disputed":
        raise _illegal(job, outcome, ADMIN)
    move(db, job, outcome, ADMIN, admin.id, note=note, now=now)
    return job


# ---------- party actions ----------

def _paid(db: Session, job: Job) -> int:
    return int(db.scalar(select(func.coalesce(func.sum(JobPayment.amount), 0)).where(JobPayment.job_id == job.id)))


def _invalid(field: str, msg: str) -> AppError:
    return AppError("VALIDATION_ERROR", details={"errors": [{"loc": ["body", field], "msg": msg}]})


def _when(value: datetime | None, field: str, now: datetime) -> datetime:
    if value is None:
        return now
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    if value > now + timedelta(minutes=5):
        raise _invalid(field, "Cannot be in the future")
    return value


def _run(db: Session, fn):
    try:
        out = fn()
        db.commit()
        return out
    except Exception:
        db.rollback()
        raise


def mark_ready(db: Session, user: User, job_id: int, note: str | None) -> Job:
    """in_progress -> ready: the piece is finished. Leg 2 (collect or craftsman delivery) starts."""
    def go():
        job = lock_job(db, job_id)
        actor = party(db, user, job)
        move(db, job, "ready", actor, user.id, note=note or "The piece is ready")
        return job
    return _run(db, go)


def complete(db: Session, user: User, job_id: int, final_amount: int | None, note: str | None) -> Job:
    """ready -> completed: the craftsman confirms the final payment (C7)."""
    def go():
        now = _now()
        job = lock_job(db, job_id)
        actor = party(db, user, job)
        _check(job, "completed", actor)
        paid = _paid(db, job)
        amount = max(job.agreed_total - paid, 0) if final_amount is None else final_amount
        if paid + amount > job.agreed_total:
            raise AppError("PAYMENT_EXCEEDS_TOTAL", details={"agreed_total": job.agreed_total, "paid": paid,
                                                             "amount": amount})
        if amount:
            db.add(JobPayment(job_id=job.id, kind="final", amount=amount, recorded_by=user.id, received_at=now,
                              note=note))
        job.final_received = True
        move(db, job, "completed", actor, user.id, note=note or f"Final payment Rs {amount:,} received", now=now)
        return job
    return _run(db, go)


def cancel(db: Session, user: User, job_id: int, reason: str, materials_spent: int, refund_amount: int,
           leftover_handling: str | None) -> Job:
    """in_progress -> cancelled (either party), or materials_pending -> cancelled (the
    customer, after a linked order failed). Always with a settlement note (C42). Linked
    orders that have not shipped are cancelled and their stock released."""
    def go():
        now = _now()
        job = lock_job(db, job_id)
        actor = party(db, user, job)
        _check(job, "cancelled", actor)
        orders = linked(db, job, lock=True)
        if job.status == "materials_pending" and not failed_orders(orders):
            raise _illegal(job, "cancelled", actor, "The customer can cancel during materials_pending only "
                                                    "after a linked order was rejected, cancelled or expired.")
        paid = _paid(db, job)
        if refund_amount > paid:
            raise _invalid("refund_amount", f"Cannot be more than the Rs {paid:,} paid so far")
        _call_off(db, job, [o for o in orders if o.status in CANCELLABLE], now)
        db.add(JobSettlement(job_id=job.id, materials_spent=materials_spent, refund_amount=refund_amount,
                             leftover_handling=leftover_handling, note=reason, recorded_by=user.id))
        move(db, job, "cancelled", actor, user.id, note=reason, now=now)
        return job
    return _run(db, go)


def _call_off(db: Session, job: Job, orders: list[Order], now: datetime) -> None:
    """Cancels linked orders as their buyer (the customer). Every listing is locked in
    ascending id order first, so restoring several orders cannot deadlock with a placement."""
    if not orders:
        return
    lids = db.scalars(select(OrderItem.listing_id).where(OrderItem.order_id.in_([o.id for o in orders]),
                                                         OrderItem.listing_id.is_not(None)))
    orders_svc.lock_rows(db, Listing, sorted(set(lids)))
    for o in orders:
        order_flow.move(db, o, "cancelled", order_flow.BUYER, job.customer_id,
                        note=f"Job #{job.id} was cancelled", now=now)


def record_payment(db: Session, user: User, job_id: int, kind: str, amount: int, received_at: datetime | None,
                   note: str | None) -> Job:
    """The craftsman records cash received: an advance or another payment (C7)."""
    def go():
        now = _now()
        job = lock_job(db, job_id)
        if party(db, user, job) != CRAFTSMAN:
            raise AppError("NOT_A_PARTY", details={"reason": "The craftsman records the payments they receive."})
        if job.status not in PAYMENT_STATUSES:
            raise AppError("JOB_RECORD_NOT_ALLOWED", details={"status": job.status, "record": "payment",
                                                              "allowed": list(PAYMENT_STATUSES)})
        paid = _paid(db, job)
        if paid + amount > job.agreed_total:
            raise AppError("PAYMENT_EXCEEDS_TOTAL", details={"agreed_total": job.agreed_total, "paid": paid,
                                                             "amount": amount})
        db.add(JobPayment(job_id=job.id, kind=kind, amount=amount, recorded_by=user.id,
                          received_at=_when(received_at, "received_at", now), note=order_flow._clean(note)))
        if kind == "advance":
            job.advance_amount += amount
            job.advance_received = True
        notifications.job_payment(db, job, kind, amount, user.id)
        db.flush()
        return job
    return _run(db, go)


def record_handover(db: Session, user: User, job_id: int, kind: str, description: str,
                    handed_at: datetime | None, note: str | None) -> Job:
    """Either party records a handover (see HANDOVER_STATUSES for when)."""
    def go():
        now = _now()
        job = lock_job(db, job_id)
        party(db, user, job)
        if job.status not in HANDOVER_STATUSES[kind]:
            raise AppError("JOB_RECORD_NOT_ALLOWED", details={"status": job.status, "record": f"handover:{kind}",
                                                              "allowed": list(HANDOVER_STATUSES[kind])})
        db.add(JobHandover(job_id=job.id, kind=kind, description=description, note=order_flow._clean(note),
                           recorded_by=user.id, handed_at=_when(handed_at, "handed_at", now)))
        notifications.job_handover(db, job, kind, description, user.id)
        db.flush()
        return job
    return _run(db, go)


# ---------- what the viewer can do ----------

def available_actions(db: Session, viewer: User, job: Job, now: datetime | None = None) -> list[str]:
    now = now or _now()
    if viewer.is_admin:
        return []
    try:
        actor = party(db, viewer, job)
    except AppError:
        return []
    out: list[str] = []
    failed = bool(failed_orders(linked(db, job))) if job.status == "materials_pending" else False
    if actor == CUSTOMER and failed:
        out += ["resource", "cancel"]
    if actor == CRAFTSMAN and job.status == "in_progress":
        out.append("ready")
    if actor == CRAFTSMAN and job.status == "ready":
        out.append("complete")
    if job.status == "in_progress":
        out.append("cancel")
    if actor == CRAFTSMAN and job.status in PAYMENT_STATUSES:
        out.append("record_payment")
    if any(job.status in statuses for statuses in HANDOVER_STATUSES.values()):
        out.append("record_handover")
    if _dispute_blocker(db, job, actor, now) is None:
        out.append("dispute")
    return out


# ---------- the job sweep (6.5) ----------

def _due_requests(now: datetime):
    overdue_invitation = exists().where(
        RequestInvitation.request_id == ServiceRequest.id,
        RequestInvitation.status == "requested", RequestInvitation.expires_at <= now)
    lapsed_quote = exists().where(
        RequestInvitation.request_id == ServiceRequest.id, RequestInvitation.status == "quoted",
        Quote.invitation_id == RequestInvitation.id, and_(Quote.status == "active", Quote.valid_until <= now))
    # A public job off the board with no live quote closes too.
    lapsed_board = and_(
        ServiceRequest.visibility == "open", ServiceRequest.open_until <= now,
        ~exists().where(RequestInvitation.request_id == ServiceRequest.id,
                        RequestInvitation.status.in_(("requested", "quoted"))))
    return ServiceRequest.status == "open", overdue_invitation | lapsed_quote | lapsed_board


def expire_requests(db: Session, now: datetime | None = None, limit: int = 500) -> list[int]:
    """Stores the invitation and quote expiries that reads apply lazily (C37), and closes
    requests left with nothing live. Returns the request ids touched."""
    now = now or _now()
    done: list[int] = []
    seen: set[int] = set()
    while len(done) < limit:
        rid = db.scalar(select(ServiceRequest.id).where(*_due_requests(now), ServiceRequest.id.notin_(seen or {-1}))
                        .order_by(ServiceRequest.id).limit(1).with_for_update(skip_locked=True,
                                                                              of=ServiceRequest))
        if rid is None:
            break
        seen.add(rid)
        try:
            requests_svc.lock_all(db, rid, now)  # rechecks and stores under the same locks as every write
            db.commit()
        except Exception:
            db.rollback()
            raise
        done.append(rid)
    db.rollback()
    return done


def ready_reminders(db: Session, now: datetime | None = None, limit: int = 500) -> list[int]:
    """Reminds both parties of jobs ready for job_ready_reminder_days (C38), once:
    ready_reminder_sent_at marks it sent."""
    now = now or _now()
    cutoff = now - _days(db, "job_ready_reminder_days")
    done: list[int] = []
    seen: set[int] = set()
    while len(done) < limit:
        job = db.scalars(select(Job).where(Job.status == "ready", Job.ready_reminder_sent_at.is_(None),
                                           Job.ready_at <= cutoff, Job.id.notin_(seen or {-1}))
                         .order_by(Job.ready_at, Job.id).limit(1).with_for_update(skip_locked=True)
                         .execution_options(populate_existing=True)).first()
        if job is None:
            break
        seen.add(job.id)
        if job.status != "ready" or job.ready_reminder_sent_at is not None:
            db.rollback()
            continue
        job.ready_reminder_sent_at = now
        notifications.job_ready_reminder(db, job)
        db.commit()
        done.append(job.id)
    db.rollback()
    return done


def quote_reminders(db: Session, now: datetime | None = None, limit: int = 500) -> list[int]:
    """Tells the customer once when a live quote has quote_expiry_reminder_hours left (module
    14). Claims each quote with SKIP LOCKED and rechecks it under the lock; nothing else is
    locked after it, so it cannot deadlock with a request write. Returns the quote ids."""
    now = now or _now()
    horizon = now + timedelta(hours=int(get_setting(db, "quote_expiry_reminder_hours")))
    done: list[int] = []
    seen: set[int] = set()
    while len(done) < limit:
        quote = db.scalars(select(Quote).where(
            Quote.status == "active", Quote.expiry_reminder_sent_at.is_(None), Quote.valid_until > now,
            Quote.valid_until <= horizon, Quote.id.notin_(seen or {-1}))
            .order_by(Quote.valid_until, Quote.id).limit(1).with_for_update(skip_locked=True)
            .execution_options(populate_existing=True)).first()
        if quote is None:
            break
        seen.add(quote.id)
        inv = db.get(RequestInvitation, quote.invitation_id)
        req = db.get(ServiceRequest, inv.request_id)
        if (quote.status != "active" or quote.expiry_reminder_sent_at is not None or quote.valid_until <= now
                or inv.status != "quoted" or req.status != "open"):
            db.rollback()
            continue
        quote.expiry_reminder_sent_at = now
        notifications.quote_expiring(db, req, inv.craftsman_id, quote.id, quote.valid_until)
        db.commit()
        done.append(quote.id)
    db.rollback()
    return done


@dataclass
class SweepResult:
    requests: list[int]
    reminders: list[int]
    quote_reminders: list[int]


def sweep(db: Session, now: datetime | None = None) -> SweepResult:
    now = now or _now()
    return SweepResult(requests=expire_requests(db, now), reminders=ready_reminders(db, now),
                       quote_reminders=quote_reminders(db, now))
