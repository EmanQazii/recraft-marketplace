"""Notifications (task 6.6, module 14): tell users when something needs their action.

A notification is created by the same service that makes the state change, inside the same
transaction, so a change that commits always has its notification and a change that rolls
back never does. Every state change already runs under a row lock (order, job, request,
profile, listing, product, portfolio item), so two requests cannot both record the same
change, and each event creates exactly one notification for each person it concerns.

Who is told: the other party, never the person who acted. A change made by the system (an
expiry, the job starting once materials are in, a reminder) or by the admin (a fee, a
dispute decision, moderation) concerns both parties, or the owner.

Chips match the Activity chips (C31): buying for the buyer or customer, selling for a seller,
crafting for a craftsman (requests, jobs and product orders), general for the account itself
(profile approval and suspension, which come before or decide whether a chip is shown).

In-app only: push and email are future work (module 14).
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import CraftsmanProfile, Job, Notification, Order, SellerProfile, ServiceRequest, User
from app.models.enums import NOTIFICATION_CHIPS
from app.schemas.common import PageParams, paginate

BUYING, SELLING, CRAFTING, GENERAL = "buying", "selling", "crafting", "general"
TITLE_MAX = 160


def _now() -> datetime:
    return datetime.now(UTC)


def _rs(amount: int) -> str:
    return f"Rs {amount:,}"


# ---------- creating ----------

def notify(db: Session, user_id: int, type_: str, chip: str, title: str, body: str | None = None,
           payload: dict[str, Any] | None = None) -> Notification:
    """Adds one notification; the caller commits with the change it reports."""
    row = Notification(user_id=user_id, type=type_, chip=chip, title=title[:TITLE_MAX], body=body or None,
                       payload=payload)
    db.add(row)
    return row


def _send(db: Session, recipients: list[tuple[int, str]], actor_id: int | None, type_: str, title: str,
          body: str | None, payload: dict[str, Any]) -> None:
    """One notification per recipient (user id, chip), skipping the person who acted."""
    seen: set[int] = set()
    for user_id, chip in recipients:
        if user_id == actor_id or user_id in seen:
            continue
        seen.add(user_id)
        notify(db, user_id, type_, chip, title, body, payload)


# ---------- orders (5.4 to 5.11) ----------

def _order_parties(db: Session, order: Order) -> list[tuple[int, str]]:
    if order.seller_id is not None:
        provider = (db.scalar(select(SellerProfile.user_id).where(SellerProfile.id == order.seller_id)), SELLING)
    else:
        provider = (db.scalar(select(CraftsmanProfile.user_id).where(CraftsmanProfile.id == order.craftsman_id)),
                    CRAFTING)
    return [(order.buyer_id, BUYING), provider]


ORDER_TITLES = {
    "confirmed": "Order #{id} was confirmed",
    "fee_revised": "New delivery fee for order #{id}: {fee}",
    "rejected": "Order #{id} was rejected",
    "cancelled": "Order #{id} was cancelled",
    "expired": "Order #{id} expired",
    "ready": "Order #{id} is ready for pickup",
    "out_for_delivery": "Order #{id} is out for delivery",
    "completed": "Order #{id} is completed",
    "disputed": "Order #{id} is disputed",
}


def order_placed(db: Session, order: Order) -> None:
    """New order: the provider must confirm, reject or revise the fee."""
    parties = _order_parties(db, order)
    _send(db, parties[1:], order.buyer_id, "order.placed", f"New order #{order.id} ({_rs(order.total)})",
          order.buyer_note, {"order_id": order.id, "job_id": order.job_id})


def order_moved(db: Session, order: Order, before: str, to: str, actor_id: int | None, note: str | None) -> None:
    if before == "disputed":
        type_, title = "order.dispute_resolved", f"Dispute on order #{order.id} resolved: {to}"
    else:
        type_ = f"order.{to}"
        title = ORDER_TITLES[to].format(id=order.id, fee=_rs(order.delivery_fee))
    _send(db, _order_parties(db, order), actor_id, type_, title, note,
          {"order_id": order.id, "from": before, "to": to, "job_id": order.job_id})


def transport_changed(db: Session, order: Order, status: str, admin_id: int) -> None:
    """The admin booked or changed platform-arranged transport (5.11)."""
    title = {"arranged": f"Transport for order #{order.id} is booked",
             "pending": f"Transport for order #{order.id} is being rearranged",
             "delivered": f"Transport for order #{order.id} is delivered",
             "cancelled": f"Transport for order #{order.id} was cancelled"}.get(
        status, f"Transport for order #{order.id}: {status}")
    _send(db, _order_parties(db, order), admin_id, "order.transport", title, None,
          {"order_id": order.id, "transport_status": status})


# ---------- requests and quotes (6.1 to 6.3) ----------

def _craftsman_user(db: Session, craftsman_id: int) -> int:
    return db.scalar(select(CraftsmanProfile.user_id).where(CraftsmanProfile.id == craftsman_id))


def _craftsman_name(db: Session, craftsman_id: int) -> str:
    return db.scalar(select(CraftsmanProfile.display_name).where(CraftsmanProfile.id == craftsman_id))


def request_received(db: Session, req: ServiceRequest, craftsman_id: int) -> None:
    notify(db, _craftsman_user(db, craftsman_id), "request.received", CRAFTING,
           f"New request: {req.title}", "Send a quote or decline it.",
           {"request_id": req.id})


def open_job_posted(db: Session, req: ServiceRequest, craftsman_id: int) -> None:
    """A public job was posted near the craftsman's workshop."""
    notify(db, _craftsman_user(db, craftsman_id), "request.open_job", CRAFTING,
           f"New job near you: {req.title}", "See it on your job board and send a quote.",
           {"request_id": req.id})


def request_cancelled(db: Session, req: ServiceRequest, craftsman_id: int) -> None:
    notify(db, _craftsman_user(db, craftsman_id), "request.cancelled", CRAFTING,
           f"Request withdrawn: {req.title}", None, {"request_id": req.id})


def request_declined(db: Session, req: ServiceRequest, craftsman_id: int, reason: str | None) -> None:
    notify(db, req.customer_id, "request.declined", BUYING,
           f"{_craftsman_name(db, craftsman_id)} declined: {req.title}", reason, {"request_id": req.id})


def request_closed(db: Session, req: ServiceRequest, craftsman_id: int) -> None:
    """Another craftsman's quote was accepted."""
    notify(db, _craftsman_user(db, craftsman_id), "request.closed", CRAFTING,
           f"Request closed: {req.title}", "The customer accepted another quote.", {"request_id": req.id})


def invitation_expired(db: Session, req: ServiceRequest, craftsman_id: int) -> None:
    """No answer within request_response_hours: both sides."""
    payload = {"request_id": req.id, "craftsman_id": craftsman_id}
    notify(db, req.customer_id, "request.no_response", BUYING,
           f"{_craftsman_name(db, craftsman_id)} did not answer: {req.title}", None, payload)
    notify(db, _craftsman_user(db, craftsman_id), "request.expired", CRAFTING,
           f"Request expired: {req.title}", "It was not answered in time.", payload)


def quote_received(db: Session, req: ServiceRequest, craftsman_id: int, quote_id: int, version: int,
                   total: int) -> None:
    revised = version > 1
    who = _craftsman_name(db, craftsman_id)
    notify(db, req.customer_id, "quote.revised" if revised else "quote.received", BUYING,
           f"{'Revised quote' if revised else 'Quote'} from {who}: {_rs(total)}", req.title,
           {"request_id": req.id, "quote_id": quote_id, "version": version})


def quote_expiring(db: Session, req: ServiceRequest, craftsman_id: int, quote_id: int,
                   valid_until: datetime) -> None:
    notify(db, req.customer_id, "quote.expiring", BUYING,
           f"Quote from {_craftsman_name(db, craftsman_id)} expires soon", req.title,
           {"request_id": req.id, "quote_id": quote_id, "valid_until": valid_until.isoformat()})


def quote_expired(db: Session, req: ServiceRequest, craftsman_id: int, quote_id: int) -> None:
    payload = {"request_id": req.id, "quote_id": quote_id}
    notify(db, req.customer_id, "quote.expired", BUYING,
           f"Quote from {_craftsman_name(db, craftsman_id)} expired", req.title, payload)
    notify(db, _craftsman_user(db, craftsman_id), "quote.expired", CRAFTING,
           f"Your quote expired: {req.title}", None, payload)


def quote_accepted(db: Session, req: ServiceRequest, job: Job) -> None:
    notify(db, _craftsman_user(db, job.craftsman_id), "quote.accepted", CRAFTING,
           f"Quote accepted: job #{job.id}", req.title, {"request_id": req.id, "job_id": job.id,
                                                         "status": job.status})


# ---------- jobs (6.4, 6.5) ----------

def _job_parties(db: Session, job: Job) -> list[tuple[int, str]]:
    return [(job.customer_id, BUYING), (_craftsman_user(db, job.craftsman_id), CRAFTING)]


JOB_TITLES = {
    "in_progress": "Work has started on job #{id}",
    "materials_pending": "Materials re-sourced for job #{id}",
    "ready": "Job #{id} is ready",
    "completed": "Job #{id} is completed",
    "cancelled": "Job #{id} was cancelled",
    "disputed": "Job #{id} is disputed",
}


def job_moved(db: Session, job: Job, before: str, to: str, actor_id: int | None, note: str | None) -> None:
    """Leaving accepted is part of the acceptance, which quote_accepted already reports."""
    if before == "accepted":
        return
    if before == "disputed":
        type_, title = "job.dispute_resolved", f"Dispute on job #{job.id} resolved: {to}"
    else:
        type_ = "job.resourced" if to == before else f"job.{to}"
        title = JOB_TITLES[to].format(id=job.id)
    _send(db, _job_parties(db, job), actor_id, type_, title, note, {"job_id": job.id, "from": before, "to": to})


def job_payment(db: Session, job: Job, kind: str, amount: int, actor_id: int) -> None:
    label = {"advance": "Advance", "final": "Final payment"}.get(kind, "Payment")
    _send(db, _job_parties(db, job), actor_id, "job.payment_recorded",
          f"{label} of {_rs(amount)} recorded on job #{job.id}", None,
          {"job_id": job.id, "kind": kind, "amount": amount})


def job_handover(db: Session, job: Job, kind: str, description: str, actor_id: int) -> None:
    label = {"material": "Material handover", "piece": "Piece handover", "leftover": "Leftover material"}[kind]
    _send(db, _job_parties(db, job), actor_id, "job.handover_recorded", f"{label} recorded on job #{job.id}",
          description, {"job_id": job.id, "kind": kind})


def job_ready_reminder(db: Session, job: Job) -> None:
    """C38: the piece has been ready for job_ready_reminder_days. Both parties."""
    _send(db, _job_parties(db, job), None, "job.ready_reminder", f"Job #{job.id} is still waiting for handover",
          "The piece has been ready for a while; arrange collection or delivery.", {"job_id": job.id})


# ---------- moderation (2.4, 3.x, 4.x) ----------

PROFILE_TITLES = {
    "approve": "Your {label} profile is approved",
    "reject": "Your {label} profile was not approved",
    "suspend": "Your {label} profile is suspended",
    "unsuspend": "Your {label} profile is active again",
}
ITEM_TITLES = {
    "approve": "{label} approved: {title}",
    "reject": "{label} not approved: {title}",
    "remove": "{label} removed: {title}",
}


def profile_moderated(db: Session, kind: str, profile_id: int, owner_id: int, action: str,
                      reason: str | None) -> None:
    notify(db, owner_id, f"profile.{action}", GENERAL, PROFILE_TITLES[action].format(label=kind), reason,
           {"profile_kind": kind, "profile_id": profile_id})


def item_moderated(db: Session, item_type: str, item_id: int, title: str, owner_id: int, action: str,
                   reason: str | None) -> None:
    """A listing (selling), product or portfolio item (crafting) was approved, rejected or removed."""
    chip = SELLING if item_type == "listing" else CRAFTING
    label = {"listing": "Listing", "product": "Product", "portfolio_item": "Portfolio item"}[item_type]
    notify(db, owner_id, f"{item_type}.{action}", chip, ITEM_TITLES[action].format(label=label, title=title),
           reason, {f"{item_type}_id": item_id})


# ---------- reviews (6.7) ----------

def _review_payload(review) -> dict[str, Any]:
    return {"review_id": review.id, "job_id": review.job_id, "order_id": review.order_id,
            "product_id": review.product_id, "craftsman_id": review.craftsman_id, "seller_id": review.seller_id}


def review_received(db: Session, review, reviewee_user_id: int) -> None:
    """To the craftsman (crafting chip) or the seller (selling chip) who was reviewed."""
    stars = "star" if review.rating == 1 else "stars"
    chip = SELLING if review.seller_id is not None else CRAFTING
    notify(db, reviewee_user_id, "review.received", chip, f"New review: {review.rating} {stars}",
           review.comment, _review_payload(review))


def review_replied(db: Session, review, reviewee_name: str) -> None:
    notify(db, review.reviewer_id, "review.replied", BUYING, f"{reviewee_name} replied to your review",
           review.reply, _review_payload(review))


def review_moderated(db: Session, review, action: str, reason: str | None) -> None:
    """The admin hid a review or showed it again; the reviewer is told."""
    title = "Your review was hidden" if action == "hide" else "Your review is visible again"
    notify(db, review.reviewer_id, f"review.{action}", GENERAL, title, reason, _review_payload(review))


# ---------- reports (5.12) ----------

def report_handled(db: Session, report) -> None:
    """The admin acted on a report or dismissed it; the reporter is told. The admin's note is
    internal (it goes to the admin log), so only the outcome is shown."""
    if report.status == "actioned":
        title, body = "Thanks for your report", "We looked into it and took action."
    else:
        title, body = "Your report was reviewed", "We looked into it and found nothing that breaks the rules."
    notify(db, report.reporter_id, f"report.{report.status}", GENERAL, title, body,
           {"report_id": report.id, "target_type": report.target_type, "target_id": report.target_id})


# ---------- reading (GET /notifications) ----------

def list_for(db: Session, user: User, params: PageParams, chip: str | None,
             unread: bool) -> tuple[list[Notification], int]:
    """Newest first."""
    stmt = select(Notification).where(Notification.user_id == user.id)
    if chip is not None:
        stmt = stmt.where(Notification.chip == chip)
    if unread:
        stmt = stmt.where(Notification.read_at.is_(None))
    rows, total = paginate(db, stmt.order_by(Notification.created_at.desc(), Notification.id.desc()), params)
    return [r[0] for r in rows], total


def unread_counts(db: Session, user: User) -> dict[str, Any]:
    counts = dict.fromkeys(NOTIFICATION_CHIPS, 0)
    for chip, n in db.execute(select(Notification.chip, func.count()).where(
            Notification.user_id == user.id, Notification.read_at.is_(None)).group_by(Notification.chip)):
        counts[chip] = n
    return {"total": sum(counts.values()), "chips": counts}


def mark_read(db: Session, user: User, notification_id: int) -> Notification:
    """Idempotent: a notification already read keeps its first read time. Another user's
    notification is 404, so ids cannot be probed."""
    row = db.get(Notification, notification_id)
    if row is None or row.user_id != user.id:
        raise AppError("NOT_FOUND", details={"notification_id": notification_id})
    if row.read_at is None:
        row.read_at = _now()
        db.commit()
        db.refresh(row)
    return row


def mark_all_read(db: Session, user: User, chip: str | None) -> int:
    stmt = update(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))
    if chip is not None:
        stmt = stmt.where(Notification.chip == chip)
    n = db.execute(stmt.values(read_at=_now())).rowcount
    db.commit()
    return n
