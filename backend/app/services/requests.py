"""Commission jobs before acceptance (tasks 6.1 and 6.2, section 9).

A customer sends one request to up to 3 approved craftsmen (C13). A template request attaches
one of the customer's saved plans; a custom request carries a description, sizes and photos
(C3). A customer has at most max_open_requests open requests (C36), and nobody can request
their own services (C17).

Each invitation has its own state until a quote is accepted:

    requested -> quoted     the craftsman sends quote version 1, valid quote_validity_hours
    requested -> declined   the craftsman says no
    requested -> expired    no answer within request_response_hours
    quoted    -> quoted     a re-quote: a new version, the old one superseded, validity restarts
    quoted    -> expired    the current version passed its validity
    any live  -> closed     the customer cancelled the request, or accepted another
                            craftsman's quote
    quoted    -> accepted   the customer accepted the current version (services/jobs, 6.3)

Expiry is applied lazily here: reads show an overdue invitation or quote as expired, and
every write stores it first. The job sweep (6.5, job_flow) stores it on a schedule. A
request with no live invitation left closes by itself (expired if any invitation expired,
else closed), so it stops counting toward the limit.

Every write locks the request row, then its invitations and quotes in id order, so two
writes to one request run one after the other. Phones stay hidden until acceptance (C40).

Public jobs (visibility open) invite nobody. They sit on the job board of every approved,
available craftsman within open_job_radius_km of the delivery pin until open_until
(open_job_days), or until open_job_max_quotes craftsmen have quoted. A craftsman's first quote
creates their invitation, already quoted; from there it is the same as an invited one. A
public job with no live quote closes once it leaves the board. "Not interested" hides it from
that craftsman's board only.

A material line that names a listing is in whole units at the listing's price, so that
acceptance can tell whether the price or the stock changed since the quote (T22).
"""

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import Pin, haversine_km, lat_lng, pin_or_none, to_point
from app.engine.search import Seller, estimate_delivery
from app.models import (
    CraftsmanProfile,
    CraftsmanTemplateRate,
    Job,
    Listing,
    PlanRun,
    Quote,
    QuoteLine,
    RequestHide,
    RequestInvitation,
    SellerProfile,
    ServiceRequest,
    Template,
    User,
)
from app.models.enums import MATERIAL_SOURCES
from app.schemas.common import PageParams, paginate
from app.schemas.plans import plan_result
from app.schemas.requests import (
    CONTACT_HIDDEN_NOTE,
    CONTACT_ON_JOB_NOTE,
    CraftsmanBriefOut,
    ExtraLineIn,
    InvitationOut,
    MaterialLineIn,
    OpenJobOut,
    QuoteDraftOut,
    QuoteIn,
    QuoteLineOut,
    QuoteOut,
    RequestIn,
    RequestOut,
    TemplateBriefOut,
)
from app.services import images, notifications
from app.services import plans as plans_svc
from app.services.capabilities import load_profile
from app.services.planner import compute_plan, savings_visible
from app.services.settings import get_setting

LIVE = ("requested", "quoted")
OWNER = "request_id"
ALLOWED_SOURCES: dict[str, frozenset[str]] = {
    "buyer_supplies": frozenset({"customer"}),
    "craftsman_sources": frozenset({"craftsman", "marketplace"}),
    "mixed": frozenset(MATERIAL_SOURCES),
}


def _now() -> datetime:
    return datetime.now(UTC)


def _hours(db: Session, key: str) -> timedelta:
    return timedelta(hours=float(get_setting(db, key)))


# ---------- loading and locking ----------

def _lock_request(db: Session, request_id: int) -> ServiceRequest:
    req = db.scalars(select(ServiceRequest).where(ServiceRequest.id == request_id).with_for_update()
                     .execution_options(populate_existing=True)).first()
    if req is None:
        raise AppError("NOT_FOUND", details={"request_id": request_id})
    return req


def _invitations(db: Session, request_id: int, *, lock: bool = False) -> list[RequestInvitation]:
    stmt = select(RequestInvitation).where(RequestInvitation.request_id == request_id).order_by(RequestInvitation.id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return list(db.scalars(stmt))


def _quotes(db: Session, invitation_ids: list[int], *, lock: bool = False) -> dict[int, list[Quote]]:
    """{invitation id: its versions, newest first}."""
    out: dict[int, list[Quote]] = {i: [] for i in invitation_ids}
    if not invitation_ids:
        return out
    stmt = select(Quote).where(Quote.invitation_id.in_(invitation_ids)).order_by(Quote.id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    for q in db.scalars(stmt):
        out[q.invitation_id].insert(0, q)
    return out


def _active(versions: list[Quote]) -> Quote | None:
    return next((q for q in versions if q.status == "active"), None)


def _craftsman(db: Session, user: User) -> CraftsmanProfile:
    profile = load_profile(db, user.id, "craftsman")
    if profile is None:
        raise AppError("NOT_A_PARTY")
    return profile


def _mine(invs: list[RequestInvitation], profile: CraftsmanProfile) -> RequestInvitation:
    inv = next((i for i in invs if i.craftsman_id == profile.id), None)
    if inv is None:
        raise AppError("NOT_A_PARTY")
    return inv


def _illegal(subject: str, current: str, to: str, **extra: Any) -> AppError:
    return AppError("ILLEGAL_TRANSITION", details={"subject": subject, "from": current, "to": to, **extra})


# ---------- lazy expiry ----------

def _overdue(inv: RequestInvitation, active: Quote | None, now: datetime) -> bool:
    if inv.status == "requested":
        return inv.expires_at is not None and inv.expires_at <= now
    if inv.status == "quoted":
        return active is not None and active.valid_until <= now
    return False


def _effective(inv: RequestInvitation, versions: list[Quote], now: datetime) -> str:
    return "expired" if _overdue(inv, _active(versions), now) else inv.status


def _on_board(req: ServiceRequest, now: datetime) -> bool:
    """A public job still on the job board (it may also have reached its quote limit)."""
    return req.visibility == "open" and req.open_until is not None and req.open_until > now


def _closed_status(req: ServiceRequest, statuses: list[str], now: datetime) -> str | None:
    """The status an open request takes when none of its invitations is live (and, for a
    public job, it has left the board), else None. A public job nobody quoted expires."""
    if any(s in LIVE for s in statuses) or _on_board(req, now):
        return None
    return "expired" if "expired" in statuses or not statuses else "closed"


def _accepting(db: Session, req: ServiceRequest, quote_count: int, now: datetime) -> bool:
    """New craftsmen can still quote this public job."""
    return (req.status == "open" and _on_board(req, now)
            and quote_count < int(get_setting(db, "open_job_max_quotes")))


def _settle(db: Session, req: ServiceRequest, invs: list[RequestInvitation], quotes: dict[int, list[Quote]],
            now: datetime) -> None:
    """Stores the overdue expiries (rows already locked), notifies them, and closes a request
    with nothing live. Reads only show expiry, so each one is notified once, when stored."""
    for inv in invs:
        active = _active(quotes.get(inv.id, []))
        if _overdue(inv, active, now):
            inv.status = "expired"
            if active is not None:
                active.status = "expired"
                notifications.quote_expired(db, req, inv.craftsman_id, active.id)
            else:
                notifications.invitation_expired(db, req, inv.craftsman_id)
    if req.status == "open":
        req.status = _closed_status(req, [i.status for i in invs], now) or "open"


def lock_all(db: Session, request_id: int, now: datetime):
    req = _lock_request(db, request_id)
    invs = _invitations(db, req.id, lock=True)
    quotes = _quotes(db, [i.id for i in invs], lock=True)
    _settle(db, req, invs, quotes, now)
    return req, invs, quotes


# ---------- 6.1 create, cancel, decline ----------

def _invitees(db: Session, user: User, ids: list[int], *, need_pin: bool) -> list[CraftsmanProfile]:
    lat, _ = lat_lng(CraftsmanProfile.location)
    rows = {c.id: (c, clat) for c, clat in db.execute(
        select(CraftsmanProfile, lat).where(CraftsmanProfile.id.in_(ids)))}
    out = []
    for cid in ids:
        c, clat = rows.get(cid, (None, None))
        if c is None or c.status != "approved":
            raise AppError("NOT_FOUND", details={"craftsman_id": cid})
        if c.user_id == user.id:
            raise AppError("SELF_DEALING", details={"action": "request_service", "craftsman_id": cid})
        if not c.is_available:
            raise AppError("CRAFTSMAN_UNAVAILABLE", details={"craftsman_id": cid, "name": c.display_name})
        if need_pin and clat is None:
            raise AppError("NO_WORKSHOP_PIN", details={"craftsman_id": cid})
        out.append(c)
    return out


NOTIFY_NEARBY = 20  # a new public job notifies at most this many of the closest craftsmen


def _nearby_craftsmen(db: Session, req: ServiceRequest, customer: User, limit: int) -> list[int]:
    """Approved, available craftsmen (not the customer) within open_job_radius_km of the
    job's delivery pin, closest first."""
    radius_m = float(get_setting(db, "open_job_radius_km")) * 1000
    dest = select(ServiceRequest.delivery_location).where(ServiceRequest.id == req.id).scalar_subquery()
    return list(db.scalars(
        select(CraftsmanProfile.id)
        .where(CraftsmanProfile.status == "approved", CraftsmanProfile.is_available.is_(True),
               CraftsmanProfile.user_id != customer.id, CraftsmanProfile.location.is_not(None),
               func.ST_DWithin(CraftsmanProfile.location, dest, radius_m))
        .order_by(func.ST_Distance(CraftsmanProfile.location, dest), CraftsmanProfile.id)
        .limit(limit)))


def _join_open_job(db: Session, req: ServiceRequest, invs: list[RequestInvitation], profile: CraftsmanProfile,
                   user: User, now: datetime) -> RequestInvitation:
    """A craftsman's first quote on a public job creates their invitation (C13 does not apply:
    the job is open to everyone nearby)."""
    if req.customer_id == user.id:
        raise AppError("SELF_DEALING", details={"action": "quote_own_job", "request_id": req.id})
    if not _accepting(db, req, len(invs), now):
        raise _illegal("request", req.status if req.status != "open" else "full", "quoted",
                       reason="This public job is no longer taking quotes.")
    if not _within_reach(db, req, profile):
        raise AppError("NOT_A_PARTY", details={"reason": "This job is outside your area."})
    inv = RequestInvitation(request_id=req.id, craftsman_id=profile.id, status="requested")
    db.add(inv)
    db.flush()
    invs.append(inv)
    return inv


def _within_reach(db: Session, req: ServiceRequest, profile: CraftsmanProfile) -> bool:
    radius_m = float(get_setting(db, "open_job_radius_km")) * 1000
    work = select(CraftsmanProfile.location).where(CraftsmanProfile.id == profile.id).scalar_subquery()
    return bool(db.scalar(select(func.ST_DWithin(ServiceRequest.delivery_location, work, radius_m))
                          .where(ServiceRequest.id == req.id)))


def _settle_open(db: Session, customer_id: int, now: datetime) -> int:
    """Applies lazy expiry to the customer's open requests and returns how many stay open."""
    ids = list(db.scalars(select(ServiceRequest.id).where(
        ServiceRequest.customer_id == customer_id, ServiceRequest.status == "open").order_by(ServiceRequest.id)))
    still_open = 0
    for rid in ids:
        req, _, _ = lock_all(db, rid, now)
        still_open += req.status == "open"
    return still_open


def create(db: Session, user: User, body: RequestIn) -> RequestOut:
    now = _now()
    try:
        # One request at a time per customer, so the limit cannot be raced.
        db.execute(select(User.id).where(User.id == user.id).with_for_update())
        current = _settle_open(db, user.id, now)
        limit = int(get_setting(db, "max_open_requests"))
        if current >= limit:
            raise AppError("REQUEST_LIMIT_REACHED", details={"limit": limit, "open": current})
        invitees = _invitees(db, user, body.craftsman_ids, need_pin=body.request_type == "template") \
            if body.visibility == "direct" else []
        template_id = run_id = None
        title = body.title
        if body.request_type == "template":
            run = db.get(PlanRun, body.plan_id)
            if run is None:
                raise AppError("NOT_FOUND", details={"plan_id": body.plan_id})
            if run.user_id != user.id:
                raise AppError("NOT_OWNER")
            template = db.get(Template, run.template_id)
            if template is None or template.status != "published":
                raise AppError("NOT_FOUND", details={"plan_id": body.plan_id,
                                                     "reason": "the project is no longer published"})
            template_id, run_id, title = template.id, run.id, title or template.title
        pin = body.delivery_location or plans_svc.saved_pin(db, user)
        if body.visibility == "open" and pin is None:
            # The board finds craftsmen by distance to the delivery pin.
            raise AppError("LOCATION_REQUIRED", details={
                "reason": "A public job needs a delivery pin: pass delivery_location or save one in your preferences."})
        open_until = now + timedelta(days=float(get_setting(db, "open_job_days"))) \
            if body.visibility == "open" else None
        req = ServiceRequest(
            customer_id=user.id, request_type=body.request_type, template_id=template_id, plan_run_id=run_id,
            title=title, description=body.description, sizes=body.sizes, material_mode=body.material_mode,
            budget=body.budget, delivery_location=to_point(pin), delivery_address=body.delivery_address,
            visibility=body.visibility, open_until=open_until)
        db.add(req)
        db.flush()
        if body.visibility == "open":
            for cid in _nearby_craftsmen(db, req, user, limit=NOTIFY_NEARBY):
                notifications.open_job_posted(db, req, cid)
        expires = now + _hours(db, "request_response_hours")
        for c in invitees:
            db.add(RequestInvitation(request_id=req.id, craftsman_id=c.id, expires_at=expires))
            notifications.request_received(db, req, c.id)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return get(db, user, req.id)


def cancel(db: Session, user: User, request_id: int) -> RequestOut:
    """The customer withdraws an open request: live invitations and active quotes close."""
    try:
        req, invs, quotes = lock_all(db, request_id, _now())
        if req.customer_id != user.id:
            raise AppError("NOT_OWNER")
        if req.status != "open":
            raise _illegal("request", req.status, "cancelled")
        req.status = "cancelled"
        for inv in invs:
            if inv.status in LIVE:
                inv.status = "closed"
                notifications.request_cancelled(db, req, inv.craftsman_id)
            for q in quotes[inv.id]:
                if q.status == "active":
                    q.status = "closed"
        db.commit()
    except Exception:
        db.rollback()
        raise
    return get(db, user, request_id)


def decline(db: Session, user: User, request_id: int, reason: str | None) -> RequestOut:
    """requested -> declined. A suspended craftsman can still decline (C24)."""
    profile = _craftsman(db, user)
    now = _now()
    try:
        req, invs, quotes = lock_all(db, request_id, now)
        inv = _mine(invs, profile)
        if inv.status == "expired":
            raise AppError("INVITATION_EXPIRED", details={"invitation_id": inv.id})
        if inv.status != "requested":
            raise _illegal("invitation", inv.status, "declined")
        inv.status, inv.responded_at = "declined", now
        inv.decline_reason = " ".join(reason.split()) or None if reason else None
        notifications.request_declined(db, req, inv.craftsman_id, inv.decline_reason)
        _settle(db, req, invs, quotes, now)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return get(db, user, request_id)


# ---------- 6.2 quotes ----------

def _quote_lines(db: Session, req: ServiceRequest, craftsman_user: User, body: QuoteIn) -> tuple[list[QuoteLine], int]:
    """The lines and the material estimate. Customer-supplied material is not in the estimate."""
    allowed = ALLOWED_SOURCES[req.material_mode]
    ids = sorted({m.listing_id for m in body.materials if m.listing_id is not None})
    listings = {lst.id: (lst, owner) for lst, owner in db.execute(
        select(Listing, SellerProfile.user_id).join(SellerProfile, SellerProfile.id == Listing.seller_id)
        .where(Listing.id.in_(ids or [-1])))}
    lines = [QuoteLine(line_type="labour", description="Labour", amount=body.labour_fee)]
    estimate = 0
    for i, m in enumerate(body.materials):
        if m.source not in allowed:
            raise AppError("MATERIAL_SOURCE_NOT_ALLOWED", details={
                "line": i, "source": m.source, "material_mode": req.material_mode, "allowed": sorted(allowed)})
        if m.listing_id is not None:
            listing, owner_id = listings.get(m.listing_id, (None, None))
            units = int(m.quantity)
            if listing is None or listing.status != "active" or listing.quantity <= 0:
                raise AppError("ITEM_UNAVAILABLE", details={"line": i, "listing_id": m.listing_id})
            payer = req.customer_id if m.source == "customer" else craftsman_user.id
            # Nobody buys their own listing (C17), and the customer is the buyer of every linked
            # order, so a listing of the customer's is never bought for them either.
            if owner_id in (payer, req.customer_id):
                raise AppError("SELF_DEALING", details={"action": "buy_listing", "line": i,
                                                         "listing_id": m.listing_id})
            if units > listing.quantity:
                raise AppError("ITEM_UNAVAILABLE", details={"line": i, "listing_id": listing.id,
                                                            "available": listing.quantity, "asked": units})
            if m.amount != units * listing.price:  # acceptance checks this price again (T22)
                raise AppError("PRICE_CHANGED", details={"line": i, "listing_id": listing.id, "unit_price":
                                                         listing.price, "expected_amount": units * listing.price})
        lines.append(QuoteLine(line_type="material", part_key=m.part_key, description=m.description,
                               material_source=m.source, listing_id=m.listing_id, quantity=m.quantity,
                               amount=m.amount))
        if m.source != "customer":
            estimate += m.amount
    for e in body.extras:
        lines.append(QuoteLine(line_type="extra", description=e.description, quantity=e.quantity, amount=e.amount))
        estimate += e.amount
    if body.leg2_method == "craftsman_delivery":
        lines.append(QuoteLine(line_type="delivery", description="Delivery of the finished piece (leg 2)",
                               amount=body.delivery_fee))
    return lines, estimate


def submit_quote(db: Session, user: User, profile: CraftsmanProfile, request_id: int, body: QuoteIn) -> RequestOut:
    """requested -> quoted (version 1), or quoted -> quoted (a new version; the active one is
    superseded and validity restarts). Needs an approved craftsman profile (C24)."""
    now = _now()
    try:
        req, invs, quotes = lock_all(db, request_id, now)
        if req.visibility == "open" and not any(i.craftsman_id == profile.id for i in invs):
            inv = _join_open_job(db, req, invs, profile, user, now)
            quotes[inv.id] = []
        inv = _mine(invs, profile)
        if inv.status == "expired":
            raise AppError("INVITATION_EXPIRED", details={"invitation_id": inv.id})
        if req.status != "open" or inv.status not in LIVE:
            raise _illegal("invitation", inv.status, "quoted", request_status=req.status)
        lines, estimate = _quote_lines(db, req, user, body)
        versions = quotes[inv.id]
        for q in versions:
            if q.status == "active":
                q.status = "superseded"
        db.flush()  # one active version per invitation (partial unique index)
        quote = Quote(
            invitation_id=inv.id, version=max((q.version for q in versions), default=0) + 1,
            labour_fee=body.labour_fee, material_estimate=estimate, delivery_fee=body.delivery_fee,
            total=body.labour_fee + estimate + body.delivery_fee, timeline_days=body.timeline_days,
            valid_until=now + _hours(db, "quote_validity_hours"), leg2_method=body.leg2_method,
            offcut_relist_consent=body.offcut_relist_consent, notes=body.notes, status="active")
        db.add(quote)
        db.flush()
        for line in lines:
            line.quote_id = quote.id
            db.add(line)
        inv.status = "quoted"
        inv.responded_at = inv.responded_at or now
        notifications.quote_received(db, req, inv.craftsman_id, quote.id, quote.version, quote.total)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return get(db, user, request_id)


def check_acceptable(req: ServiceRequest, inv: RequestInvitation, quote: Quote, now: datetime) -> None:
    """The quote can be accepted right now (used by acceptance in phase 18, T24). An expired
    version is 409 QUOTE_EXPIRED; a superseded or closed one, or a closed request, is 409
    ILLEGAL_TRANSITION."""
    if quote.status == "expired" or (quote.status == "active" and quote.valid_until <= now):
        raise AppError("QUOTE_EXPIRED", details={"quote_id": quote.id, "valid_until": quote.valid_until.isoformat()})
    if quote.status != "active":
        raise _illegal("quote", quote.status, "accepted", quote_id=quote.id)
    if req.status != "open" or inv.status != "quoted":
        raise _illegal("invitation", inv.status, "accepted", request_status=req.status)


def _pin(db: Session, model, row_id: int, column: str = "location") -> Pin | None:
    row = db.execute(select(*lat_lng(getattr(model, column))).where(model.id == row_id)).first()
    return pin_or_none(row.lat, row.lng) if row else None


def _leg2(db: Session, req: ServiceRequest, profile: CraftsmanProfile) -> tuple[str, int, str]:
    """Prefill for the leg-2 line (C28) from the craftsman's own delivery settings."""
    dest = _pin(db, ServiceRequest, req.id, "delivery_location") if req.delivery_location is not None else None
    work = _pin(db, CraftsmanProfile, profile.id)
    if dest is None or work is None:
        return "collect", 0, "No delivery pin on the request, so the customer collects. Add a delivery line if agreed."
    d = estimate_delivery(Seller(profile.id, profile.display_name, haversine_km(work, dest), profile.offers_delivery,
                                 profile.delivery_radius_km, profile.delivery_base_fee, profile.delivery_fee_per_km),
                          True)
    if d.method == "seller_delivery":
        return "craftsman_delivery", d.fee, d.reason
    return "collect", 0, d.reason


def quote_draft(db: Session, user: User, profile: CraftsmanProfile, request_id: int) -> QuoteDraftOut:
    req = db.get(ServiceRequest, request_id)
    if req is None:
        raise AppError("NOT_FOUND", details={"request_id": request_id})
    invs = _invitations(db, req.id)
    if not (req.visibility == "open" and _on_board(req, _now())):
        _mine(invs, profile)
    elif not any(i.craftsman_id == profile.id for i in invs) and not _within_reach(db, req, profile):
        raise AppError("NOT_A_PARTY", details={"reason": "This job is outside your area."})
    buyer_supplies = req.material_mode == "buyer_supplies"
    materials: list[MaterialLineIn] = []
    extras: list[ExtraLineIn] = []
    plan = None
    labour = None
    labour_note = "Custom request: price the labour from the description, sizes and photos."
    if req.request_type == "template":
        run = db.get(PlanRun, req.plan_run_id)
        template = db.get(Template, req.template_id)
        rate = db.get(CraftsmanTemplateRate, (profile.id, template.id))
        if rate is not None:
            labour = rate.labour_fee * run.quantity
            labour_note = (f"Your rate for {template.title} (Rs {rate.labour_fee:,} at the default sizes) x "
                           f"{run.quantity}. Adjust it for these sizes.")
        else:
            labour_note = f"You have no rate for {template.title} yet. Enter the labour fee."
        dest = plans_svc.workshop(db, profile.id)
        outcome = compute_plan(db, template, dict(run.params), run.quantity, destination=dest.pin,
                               budget=run.budget, user_id=req.customer_id)
        plan = plan_result(template, outcome, show_savings=savings_visible(db), destination=dest.out)
        own_sellers = set(db.scalars(select(SellerProfile.id).where(SellerProfile.user_id == user.id)))
        for s in plan.sources:
            source = "customer" if buyer_supplies else "craftsman" if s.seller_id in own_sellers else "marketplace"
            parts = ", ".join(p.name for p in s.parts)
            materials.append(MaterialLineIn(
                part_key=s.parts[0].key if len(s.parts) == 1 else None,
                description=f"{s.title} ({s.seller_name}) for {parts}"[:200], source=source,
                listing_id=None if source == "craftsman" else s.listing_id, quantity=s.units, amount=s.cost))
        for n in plan.missing:
            materials.append(MaterialLineIn(
                part_key=n.parts[0].key if len(n.parts) == 1 else None, description=f"{n.name} (bought new)"[:200],
                source="customer" if buyer_supplies else "craftsman", quantity=n.units, amount=n.cost))
        for e in plan.extras:
            extras.append(ExtraLineIn(description=e.name[:200], quantity=e.quantity if e.quantity > 0 else 1,
                                      amount=e.cost or 0))
    method, fee, note = _leg2(db, req, profile)
    return QuoteDraftOut(labour_fee=labour, labour_note=labour_note, materials=materials, extras=extras,
                         leg2_method=method, delivery_fee=fee, delivery_note=note,
                         valid_hours=int(get_setting(db, "quote_validity_hours")), plan=plan)


# ---------- photos for the request ----------

def add_request_image(db: Session, user: User, request_id: int, data: bytes, is_primary: bool | None) -> RequestOut:
    try:
        req = _lock_request(db, request_id)
        if req.customer_id != user.id:
            raise AppError("NOT_OWNER")
        if req.status != "open":
            raise _illegal("request", req.status, "open", reason="Photos can be added while the request is open.")
        images.add_image(db, user, OWNER, req.id, data, is_primary)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return get(db, user, request_id)


def remove_request_image(db: Session, user: User, request_id: int, image_id: int) -> RequestOut:
    try:
        req = _lock_request(db, request_id)
        if req.customer_id != user.id:
            raise AppError("NOT_OWNER")
        img = images.remove_image(db, OWNER, req.id, image_id)
        db.commit()
    except Exception:
        db.rollback()
        raise
    images.discard_files(img)
    return get(db, user, request_id)


# ---------- answers ----------

def _quote_out(q: Quote, lines: list[QuoteLine], now: datetime) -> QuoteOut:
    status = "expired" if q.status == "active" and q.valid_until <= now else q.status
    return QuoteOut(
        id=q.id, invitation_id=q.invitation_id, version=q.version, status=status, labour_fee=q.labour_fee,
        material_estimate=q.material_estimate, delivery_fee=q.delivery_fee, total=q.total,
        timeline_days=q.timeline_days, valid_until=q.valid_until, leg2_method=q.leg2_method,
        offcut_relist_consent=q.offcut_relist_consent, notes=q.notes, created_at=q.created_at,
        lines=[QuoteLineOut(id=ln.id, line_type=ln.line_type, part_key=ln.part_key, description=ln.description,
                            material_source=ln.material_source, listing_id=ln.listing_id,
                            quantity=float(ln.quantity), amount=ln.amount,
                            in_total=ln.material_source != "customer")
               for ln in lines])


def _role(user: User, req: ServiceRequest, invs: list[RequestInvitation],
          profile: CraftsmanProfile | None) -> str:
    if user.is_admin:
        return "admin"
    if user.id == req.customer_id:
        return "customer"
    if profile is not None and any(i.craftsman_id == profile.id for i in invs):
        return "craftsman"
    if profile is not None and profile.status == "approved" and req.visibility == "open" and req.status == "open":
        return "craftsman"  # a public job: any approved craftsman may look before quoting
    raise AppError("NOT_A_PARTY")


def request_out(db: Session, user: User, req: ServiceRequest, now: datetime | None = None) -> RequestOut:
    now = now or _now()
    invs = _invitations(db, req.id)
    profile = load_profile(db, user.id, "craftsman")
    role = _role(user, req, invs, profile)
    quotes = _quotes(db, [i.id for i in invs])
    effective = {i.id: _effective(i, quotes[i.id], now) for i in invs}
    status = req.status
    if status == "open":
        status = _closed_status(req, list(effective.values()), now) or "open"
    accepting = req.visibility == "open" and status == "open" and _accepting(db, req, len(invs), now)

    shown = [i for i in invs if role != "craftsman" or i.craftsman_id == profile.id]
    quote_ids = [q.id for i in shown for q in quotes[i.id]]
    lines: dict[int, list[QuoteLine]] = {qid: [] for qid in quote_ids}
    for ln in db.scalars(select(QuoteLine).where(QuoteLine.quote_id.in_(quote_ids or [-1])).order_by(QuoteLine.id)):
        lines[ln.quote_id].append(ln)
    craftsmen = {c.id: c for c in db.scalars(select(CraftsmanProfile).where(
        CraftsmanProfile.id.in_([i.craftsman_id for i in shown] or [-1])))}

    invitations = []
    for inv in shown:
        versions = [_quote_out(q, lines[q.id], now) for q in quotes[inv.id]]
        current = next((v for v in versions if v.status == "active"), versions[0] if versions else None)
        eff = effective[inv.id]
        actions: list[str] = []
        if status == "open" and role == "customer" and eff == "quoted" and current and current.status == "active":
            actions.append("accept")  # POST /quotes/{id}/accept
        if status == "open" and role == "craftsman":
            if eff in LIVE and profile.status == "approved":
                actions.append("quote")
            if eff == "requested":
                actions.append("decline")
        c = craftsmen[inv.craftsman_id]
        invitations.append(InvitationOut(
            id=inv.id, status=eff, expires_at=inv.expires_at, responded_at=inv.responded_at,
            decline_reason=inv.decline_reason, quote=current, versions=versions, actions=actions,
            craftsman=CraftsmanBriefOut(id=c.id, display_name=c.display_name, city=c.city,
                                        rating_avg=float(c.rating_avg) if c.rating_avg is not None else None,
                                        rating_count=c.rating_count)))

    template = db.get(Template, req.template_id) if req.template_id else None
    run = db.get(PlanRun, req.plan_run_id) if req.plan_run_id else None
    customer = db.get(User, req.customer_id)
    job_id = db.scalar(select(Job.id).where(Job.request_id == req.id))
    actions = ["cancel"] if status == "open" and role == "customer" else []
    if role == "craftsman" and not shown and accepting and profile.status == "approved":
        actions = ["quote", "hide"]  # a public job this craftsman has not quoted yet
    return RequestOut(
        id=req.id, request_type=req.request_type, status=status, visibility=req.visibility,
        open_until=req.open_until, quote_count=sum(1 for i in invs if quotes[i.id]),
        accepting_quotes=accepting, title=req.title, description=req.description,
        sizes=req.sizes, material_mode=req.material_mode, budget=req.budget,
        delivery_location=_pin(db, ServiceRequest, req.id, "delivery_location")
        if req.delivery_location is not None else None,
        delivery_address=req.delivery_address,
        template=TemplateBriefOut(id=template.id, slug=template.slug, title=template.title) if template else None,
        plan_id=req.plan_run_id, plan=plans_svc.saved_out(db, run).plan if run else None,
        images=[images.to_out(i) for i in images.images_for(db, OWNER, req.id)],
        customer_name=customer.full_name, my_role=role, invitations=invitations,
        actions=actions,
        job_id=job_id, contact_note=CONTACT_ON_JOB_NOTE if job_id else CONTACT_HIDDEN_NOTE,
        created_at=req.created_at, updated_at=req.updated_at)


def get(db: Session, user: User, request_id: int) -> RequestOut:
    """The customer, an invited craftsman (their own invitation only) or an admin."""
    req = db.get(ServiceRequest, request_id)
    if req is None:
        raise AppError("NOT_FOUND", details={"request_id": request_id})
    db.refresh(req)
    return request_out(db, user, req)


def list_requests(db: Session, user: User, role: str, status: list[str], open_only: bool,
                  page: PageParams) -> tuple[list[RequestOut], int]:
    """customer: requests you sent; crafting: requests you were invited to. Newest first. The
    status filter uses the stored status (an overdue request is stored as expired on its next
    write or by the sweep)."""
    if role == "customer":
        stmt = select(ServiceRequest).where(ServiceRequest.customer_id == user.id)
    else:
        profile = load_profile(db, user.id, "craftsman")
        if profile is None:
            return [], 0
        stmt = (select(ServiceRequest).join(RequestInvitation, RequestInvitation.request_id == ServiceRequest.id)
                .where(RequestInvitation.craftsman_id == profile.id))
    if status:
        stmt = stmt.where(ServiceRequest.status.in_(status))
    if open_only:
        stmt = stmt.where(ServiceRequest.status == "open")
    rows, total = paginate(db, stmt.order_by(ServiceRequest.created_at.desc(), ServiceRequest.id.desc()), page)
    now = _now()
    return [request_out(db, user, r[0], now) for r in rows], total


# ---------- the job board (public jobs) ----------

def _board_craftsman(db: Session, user: User) -> tuple[CraftsmanProfile, Pin]:
    profile = _craftsman(db, user)
    if profile.status != "approved":
        raise AppError("NOT_A_PARTY", details={"reason": "The job board is for approved craftsmen."})
    pin = _pin(db, CraftsmanProfile, profile.id)
    if pin is None:
        raise AppError("NO_WORKSHOP_PIN", details={"craftsman_id": profile.id})
    return profile, pin


def list_open_jobs(db: Session, user: User, page: PageParams) -> tuple[list[OpenJobOut], int]:
    """Public jobs within open_job_radius_km of your workshop that still take quotes, nearest
    first. Leaves out your own jobs, ones you hid and ones you already quoted."""
    profile, _ = _board_craftsman(db, user)
    now = _now()
    radius_m = float(get_setting(db, "open_job_radius_km")) * 1000
    max_quotes = int(get_setting(db, "open_job_max_quotes"))
    work = select(CraftsmanProfile.location).where(CraftsmanProfile.id == profile.id).scalar_subquery()
    distance = func.ST_Distance(ServiceRequest.delivery_location, work)
    quotes = (select(func.count()).select_from(RequestInvitation)
              .where(RequestInvitation.request_id == ServiceRequest.id).correlate(ServiceRequest).scalar_subquery())
    rated = exists().where(CraftsmanTemplateRate.craftsman_id == profile.id,
                           CraftsmanTemplateRate.template_id == ServiceRequest.template_id)
    stmt = (select(ServiceRequest, distance.label("distance_m"), quotes.label("quote_count"), rated.label("rated"))
            .where(ServiceRequest.visibility == "open", ServiceRequest.status == "open",
                   ServiceRequest.open_until > now, ServiceRequest.customer_id != user.id,
                   func.ST_DWithin(ServiceRequest.delivery_location, work, radius_m),
                   quotes < max_quotes,
                   ~exists().where(RequestHide.request_id == ServiceRequest.id,
                                   RequestHide.craftsman_id == profile.id),
                   ~exists().where(RequestInvitation.request_id == ServiceRequest.id,
                                   RequestInvitation.craftsman_id == profile.id))
            .order_by(distance, ServiceRequest.created_at.desc(), ServiceRequest.id.desc()))
    rows, total = paginate(db, stmt, page)
    out = []
    for req, distance_m, count, matches in rows:
        template = db.get(Template, req.template_id) if req.template_id else None
        imgs = images.images_for(db, OWNER, req.id)
        primary = next((i for i in imgs if i.is_primary), imgs[0] if imgs else None)
        out.append(OpenJobOut(
            id=req.id, request_type=req.request_type, title=req.title, description=req.description,
            template=TemplateBriefOut(id=template.id, slug=template.slug, title=template.title) if template else None,
            material_mode=req.material_mode, budget=req.budget, distance_km=round(distance_m / 1000, 1),
            delivery_area=req.delivery_address, customer_name=db.get(User, req.customer_id).full_name,
            image_url=images.to_out(primary).thumb_url if primary else None, quote_count=count,
            open_until=req.open_until, matches_services=bool(matches), created_at=req.created_at))
    return out, total


def hide_open_job(db: Session, user: User, request_id: int) -> None:
    """"Not interested": the public job leaves this craftsman's board. Hiding twice is fine."""
    profile, _ = _board_craftsman(db, user)
    req = db.get(ServiceRequest, request_id)
    if req is None or req.visibility != "open":
        raise AppError("NOT_FOUND", details={"request_id": request_id})
    if db.get(RequestHide, (req.id, profile.id)) is None:
        db.add(RequestHide(request_id=req.id, craftsman_id=profile.id))
        db.commit()
