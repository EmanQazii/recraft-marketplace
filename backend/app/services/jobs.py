"""Quote acceptance (task 6.3, UC-13, section 9), re-sourcing linked orders and reading jobs.

Accepting a quote runs in one transaction:

1. Lock the request row, then its invitations and quote versions in id order (the same
   order as every request write), and apply lazy expiry. The quote must be the active,
   unexpired version of a quoted invitation on an open request (T24).
2. Lock every listing the quote names, in ascending id order (SELECT ... FOR UPDATE), the
   same lock order as order placement, so acceptances and placements never deadlock and the
   last unit cannot be sold twice (T23).
3. For a template request, recompute the plan with the craftsman's workshop as the
   destination, against current stock and prices (C14).
4. Check every listing line: still active from an approved seller, enough units, the same
   unit price as in the quote. If anything changed, nothing is written and the answer is
   409 STALE_PLAN with the changes and the recomputed plan; the quote stays quoted (T22).
5. Create the job, one linked order per seller and payer under one order group, all
   shipped to the workshop pin (leg 1, T26), and take the stock (C11, C34). The payer is
   the craftsman for marketplace lines and the customer for customer lines (C33). The
   customer is the buyer of every linked order. Linked orders do not count toward the
   open-order limits (C36).
6. The quote and its invitation become accepted, the request accepted, and every other
   live invitation and active quote closed. The job enters materials_pending when it has
   linked orders, else in_progress. Phones are shown from here on (C40).

The rest of the job state machine (6.4) and the job sweep (6.5) are in job_flow. When a
linked order fails, the customer can re-source it here: new linked orders for the missing
material, made the same way as at acceptance but at the listings' current prices (T25).
"""

from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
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
    OrderGroup,
    PlanRun,
    Quote,
    QuoteLine,
    RequestInvitation,
    SellerProfile,
    ServiceRequest,
    Template,
    User,
)
from app.schemas.common import PageParams, paginate
from app.schemas.jobs import (
    AcceptIn,
    AcceptOut,
    JobDisputeOut,
    JobHandoverOut,
    JobHistoryOut,
    JobOut,
    JobPartyOut,
    JobPaymentOut,
    JobSettlementOut,
    ResourceIn,
    WorkshopOut,
)
from app.schemas.plans import plan_result
from app.services import job_flow, notifications
from app.services import listings as listing_svc
from app.services import orders as orders_svc
from app.services import plans as plans_svc
from app.services import requests as requests_svc
from app.services.capabilities import load_profile
from app.services.planner import compute_plan, savings_visible
from app.services.settings import get_setting

LIVE = requests_svc.LIVE


def _now() -> datetime:
    return datetime.now(UTC)


# ---------- acceptance (6.3) ----------

def _listing_lines(lines: list[QuoteLine]) -> list[QuoteLine]:
    return [ln for ln in lines if ln.line_type == "material" and ln.material_source in ("marketplace", "customer")
            and (ln.listing_id is not None or ln.material_source == "marketplace")]


def _needs(lines: list[QuoteLine], req: ServiceRequest, craftsman_user_id: int) -> dict[tuple[int, int], dict]:
    """(listing id, payer user id) -> units and the unit price the quote was made at."""
    out: dict[tuple[int, int], dict] = {}
    for ln in lines:
        payer = req.customer_id if ln.material_source == "customer" else craftsman_user_id
        units = int(ln.quantity)
        need = out.setdefault((ln.listing_id, payer), {"units": 0, "unit_price": ln.amount // units if units else 0,
                                                        "lines": []})
        need["units"] += units
        need["lines"].append(ln.id)
    return out


def _changes(db: Session, needs: dict[tuple[int, int], dict], listings: dict[int, Listing],
             removed: list[QuoteLine]) -> list[dict[str, Any]]:
    """Everything that stops the quoted listings from being reserved as quoted."""
    changes: list[dict[str, Any]] = [{"line_id": ln.id, "listing_id": None, "reason": "listing_removed"}
                                     for ln in removed]
    per_listing: dict[int, int] = defaultdict(int)
    for (lid, _), need in needs.items():
        per_listing[lid] += need["units"]
    sellers = orders_svc.sellers_of(db, {lst.seller_id for lst in listings.values()})
    for lid in sorted(per_listing):
        listing = listings.get(lid)
        quoted = next(n for (x, _), n in needs.items() if x == lid)
        base = {"listing_id": lid, "quoted": {"units": per_listing[lid], "unit_price": quoted["unit_price"]}}
        seller, owner = sellers.get(listing.seller_id, (None, None)) if listing else (None, None)
        if listing is None or seller is None or listing.status != "active" or seller.status != "approved" \
                or not owner.is_active:
            changes.append({**base, "reason": "unavailable", "status": listing.status if listing else None})
        elif listing.quantity < per_listing[lid]:
            changes.append({**base, "reason": "not_enough_stock", "available": listing.quantity})
        elif any(n["unit_price"] != listing.price for (x, _), n in needs.items() if x == lid):
            changes.append({**base, "reason": "price_changed", "unit_price": listing.price})
    return changes


def accept(db: Session, user: User, quote_id: int, body: AcceptIn) -> AcceptOut:
    now = _now()
    try:
        found = db.get(Quote, quote_id)
        if found is None:
            raise AppError("NOT_FOUND", details={"quote_id": quote_id})
        request_id = db.scalar(select(RequestInvitation.request_id).where(RequestInvitation.id == found.invitation_id))
        req, invs, quotes = requests_svc.lock_all(db, request_id, now)
        if req.customer_id != user.id:
            raise AppError("NOT_OWNER")
        inv = next(i for i in invs if i.id == found.invitation_id)
        quote = next(q for q in quotes[inv.id] if q.id == quote_id)
        requests_svc.check_acceptable(req, inv, quote, now)

        craftsman = db.get(CraftsmanProfile, inv.craftsman_id)
        craftsman_user = db.get(User, craftsman.user_id)
        if craftsman.status != "approved" or not craftsman_user.is_active:
            raise AppError("CRAFTSMAN_UNAVAILABLE", details={"craftsman_id": craftsman.id, "status": craftsman.status})

        lines = list(db.scalars(select(QuoteLine).where(QuoteLine.quote_id == quote.id).order_by(QuoteLine.id)))
        listed = _listing_lines(lines)
        removed = [ln for ln in listed if ln.listing_id is None]  # the listing row was deleted
        needs = _needs([ln for ln in listed if ln.listing_id is not None], req, craftsman_user.id)
        listings = orders_svc.lock_rows(db, Listing, [lid for lid, _ in needs])

        template = run = outcome = dest = None
        if req.request_type == "template":
            run = db.get(PlanRun, req.plan_run_id)
            template = db.get(Template, req.template_id)
            dest = plans_svc.workshop(db, craftsman.id)
            outcome = compute_plan(db, template, dict(run.params), run.quantity, destination=dest.pin,
                                   budget=run.budget, user_id=req.customer_id)

        changes = _changes(db, needs, listings, removed)
        if changes:
            plan = None
            if outcome is not None:
                plan = plan_result(template, outcome, show_savings=savings_visible(db),
                                   destination=dest.out).model_dump(mode="json")
            raise AppError("STALE_PLAN", details={"quote_id": quote.id, "changes": changes, "plan": plan})

        new_run = plans_svc.store_run(db, req.customer_id, template, outcome, dest, run.budget) if outcome else None
        job = Job(request_id=req.id, quote_id=quote.id, customer_id=req.customer_id, craftsman_id=craftsman.id,
                  plan_run_id=new_run.id if new_run else None, status="accepted", agreed_total=quote.total,
                  leg2_method=quote.leg2_method, offcut_relist_consent=quote.offcut_relist_consent,
                  commission_percent=get_setting(db, "commission_percent"))
        db.add(job)
        db.flush()
        db.add(JobStatusHistory(job_id=job.id, from_status=None, to_status="accepted", actor_type="customer",
                                actor_id=user.id, note=f"Quote version {quote.version} accepted"))
        orders = _linked_orders(db, user, job, craftsman, needs, listings, body, new_run)

        quote.status, inv.status, req.status = "accepted", "accepted", "accepted"
        for other in invs:
            if other.id != inv.id:
                if other.status in LIVE:
                    other.status = "closed"
                    notifications.request_closed(db, req, other.craftsman_id)
                for q in quotes[other.id]:
                    if q.status == "active":
                        q.status = "closed"
        job_flow.move(db, job, "materials_pending" if orders else "in_progress", job_flow.SYSTEM, None,
                      note=f"{len(orders)} linked material order(s)" if orders else "No linked material orders",
                      now=now)
        notifications.quote_accepted(db, req, job)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return AcceptOut(job=job_out(db, user, db.get(Job, job.id)), request=requests_svc.get(db, user, req.id))


def _linked_orders(db: Session, customer: User, job: Job, craftsman: CraftsmanProfile,
                   needs: dict[tuple[int, int], dict], listings: dict[int, Listing], body: AcceptIn,
                   run: PlanRun | None) -> list[Order]:
    """One order per (seller, payer), shipped to the workshop pin (leg 1)."""
    if not needs:
        return []
    workshop = orders_svc.pin_of(db, CraftsmanProfile, craftsman.id)
    sellers = orders_svc.sellers_of(db, {listings[lid].seller_id for lid, _ in needs})
    groups: dict[tuple[int, int], list[int]] = defaultdict(list)
    for lid, payer in sorted(needs):
        groups[(listings[lid].seller_id, payer)].append(lid)
    address = ", ".join(x for x in (f"Workshop of {craftsman.display_name}", craftsman.address_text, craftsman.city)
                        if x)

    planned = []
    for (seller_id, payer), lids in sorted(groups.items()):
        seller: SellerProfile = sellers[seller_id][0]
        method = body.delivery_by_seller.get(seller_id, body.delivery_method)
        weight: float | None = 0.0
        for lid in lids:
            w = orders_svc.listing_weight(db, listings[lid], needs[(lid, payer)]["units"])
            weight = None if weight is None or w is None else weight + w
        delivery = orders_svc.delivery_for(
            db, method, seller, orders_svc.pin_of(db, SellerProfile, seller_id), workshop,
            all(listings[lid].delivery_available for lid in lids), seller.business_name, weight,
            orders_svc.longest([listings[lid] for lid in lids]))
        planned.append((seller, payer, method, delivery, lids, weight))

    group = OrderGroup(buyer_id=customer.id, plan_run_id=run.id if run else None)
    db.add(group)
    db.flush()
    out = []
    for seller, payer, method, delivery, lids, weight in planned:
        items = []
        for lid in lids:
            qty = needs[(lid, payer)]["units"]
            items.append(orders_svc.listing_item(listings[lid], qty))
            listing_svc.take_stock(db, listings[lid], qty, customer.id)
        out.append(orders_svc.new_order(
            db, customer.id, group, order_type="material", provider=seller, delivery=delivery, method=method,
            items=items, weight=weight, ship_to=workshop, ship_to_address=address, buyer_note=body.note,
            payer_id=payer, job_id=job.id, actor_type="customer"))
    return out


# ---------- re-sourcing (6.4, T25) ----------

def resource(db: Session, user: User, job_id: int, body: ResourceIn) -> JobOut:
    """materials_pending -> materials_pending: the customer replaces every failed linked order
    with new linked orders (or none, when the material is covered another way). The failed
    orders stop holding the job; once every remaining linked order is confirmed the job moves
    to in_progress."""
    now = _now()
    try:
        job = job_flow.lock_job(db, job_id)
        actor = job_flow.party(db, user, job)
        if actor != job_flow.CUSTOMER or job.status != "materials_pending":
            raise AppError("ILLEGAL_TRANSITION", details={"from": job.status, "to": "materials_pending",
                                                          "actor": actor})
        failed = job_flow.failed_orders(job_flow.linked(db, job, lock=True))
        if not failed:
            raise AppError("ILLEGAL_TRANSITION", details={
                "from": job.status, "to": "materials_pending", "actor": actor,
                "reason": "No linked order was rejected, cancelled or expired."})
        craftsman = db.get(CraftsmanProfile, job.craftsman_id)
        payers = {"customer": job.customer_id, "craftsman": craftsman.user_id}
        needs: dict[tuple[int, int], dict] = {}
        for ln in body.lines:
            need = needs.setdefault((ln.listing_id, payers[ln.payer]), {"units": 0})
            need["units"] += ln.quantity
        listings = orders_svc.lock_rows(db, Listing, sorted({lid for lid, _ in needs}))
        _check_new_lines(db, needs, listings, set(payers.values()))
        orders = _linked_orders(db, user, job, craftsman, needs, listings, body, None)
        for o in failed:
            o.resourced_at = now
        job_flow.move(db, job, "materials_pending", job_flow.CUSTOMER, user.id, now=now,
                      note=f"Re-sourced {len(failed)} failed order(s) with {len(orders)} new order(s)")
        job_flow.advance_if_ready(db, job, now)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return job_out(db, user, db.get(Job, job_id))


def _check_new_lines(db: Session, needs: dict[tuple[int, int], dict], listings: dict[int, Listing],
                     parties: set[int]) -> None:
    per_listing: dict[int, int] = defaultdict(int)
    for (lid, _), need in needs.items():
        per_listing[lid] += need["units"]
    sellers = orders_svc.sellers_of(db, {lst.seller_id for lst in listings.values()})
    for lid in sorted(per_listing):
        listing = listings.get(lid)
        seller, owner = sellers.get(listing.seller_id, (None, None)) if listing else (None, None)
        if listing is None or seller is None or listing.status != "active" or seller.status != "approved" \
                or not owner.is_active:
            raise AppError("ITEM_UNAVAILABLE", details={"listing_id": lid,
                                                        "status": listing.status if listing else None})
        if owner.id in parties:
            raise AppError("SELF_DEALING", details={"action": "buy_listing", "listing_id": lid})
        if listing.quantity < per_listing[lid]:
            raise AppError("ITEM_UNAVAILABLE", details={"listing_id": lid, "available": listing.quantity,
                                                        "requested": per_listing[lid]})


# ---------- reading ----------

def _role(user: User, job: Job, craftsman: CraftsmanProfile) -> str:
    if user.is_admin:
        return "admin"
    if user.id == job.customer_id:
        return "customer"
    if user.id == craftsman.user_id:
        return "craftsman"
    raise AppError("NOT_A_PARTY")


def job_out(db: Session, viewer: User, job: Job) -> JobOut:
    db.refresh(job)
    craftsman = db.get(CraftsmanProfile, job.craftsman_id)
    role = _role(viewer, job, craftsman)
    customer, craftsman_user = db.get(User, job.customer_id), db.get(User, craftsman.user_id)
    quote = db.get(Quote, job.quote_id)
    req = db.get(ServiceRequest, job.request_id)
    run = db.get(PlanRun, job.plan_run_id) if job.plan_run_id else None
    orders = job_flow.linked(db, job)
    history = db.scalars(select(JobStatusHistory).where(JobStatusHistory.job_id == job.id)
                         .order_by(JobStatusHistory.created_at, JobStatusHistory.id))
    payments = list(db.scalars(select(JobPayment).where(JobPayment.job_id == job.id)
                               .order_by(JobPayment.received_at, JobPayment.id)))
    settlement = db.scalars(select(JobSettlement).where(JobSettlement.job_id == job.id)).first()
    handovers = db.scalars(select(JobHandover).where(JobHandover.job_id == job.id)
                           .order_by(JobHandover.handed_at, JobHandover.id))
    dispute = db.scalars(select(Dispute).where(Dispute.job_id == job.id).order_by(Dispute.id.desc())).first()
    return JobOut(
        id=job.id, request_id=job.request_id, quote_id=job.quote_id, title=req.title, status=job.status,
        my_role=role, agreed_total=job.agreed_total, labour_fee=quote.labour_fee,
        material_estimate=quote.material_estimate, delivery_fee=quote.delivery_fee,
        timeline_days=quote.timeline_days, leg2_method=job.leg2_method,
        offcut_relist_consent=job.offcut_relist_consent, advance_amount=job.advance_amount,
        advance_received=job.advance_received, final_received=job.final_received, plan_id=job.plan_run_id,
        plan=plans_svc.saved_out(db, run).plan if run else None,
        customer=JobPartyOut(user_id=customer.id, name=customer.full_name, phone=customer.phone),
        craftsman=WorkshopOut(user_id=craftsman_user.id, name=craftsman.display_name, phone=craftsman_user.phone,
                              craftsman_id=craftsman.id, location=orders_svc.pin_of(db, CraftsmanProfile, craftsman.id),
                              address=craftsman.address_text, city=craftsman.city),
        orders=[orders_svc.order_out(db, viewer, o) for o in orders],
        failed_order_ids=[o.id for o in job_flow.failed_orders(orders)],
        paid_total=sum(pay.amount for pay in payments),
        payments=[JobPaymentOut.model_validate(pay) for pay in payments],
        settlement=JobSettlementOut.model_validate(settlement) if settlement else None,
        handovers=[JobHandoverOut.model_validate(h) for h in handovers],
        dispute=JobDisputeOut.model_validate(dispute) if dispute else None,
        agreed_date=job.agreed_date, started_at=job.started_at, ready_at=job.ready_at,
        completed_at=job.completed_at, closed_at=job.closed_at,
        actions=job_flow.available_actions(db, viewer, job),
        history=[JobHistoryOut.model_validate(h) for h in history],
        created_at=job.created_at, updated_at=job.updated_at)


def get(db: Session, user: User, job_id: int) -> JobOut:
    """The customer, the craftsman or an admin."""
    job = db.get(Job, job_id)
    if job is None:
        raise AppError("NOT_FOUND", details={"job_id": job_id})
    return job_out(db, user, job)


def list_jobs(db: Session, user: User, role: str, status: list[str],
              page: PageParams) -> tuple[list[JobOut], int]:
    """customer: jobs you commissioned; crafting: jobs for your craftsman profile. Newest first."""
    if role == "customer":
        stmt = select(Job).where(Job.customer_id == user.id)
    else:
        profile = load_profile(db, user.id, "craftsman")
        if profile is None:
            return [], 0
        stmt = select(Job).where(Job.craftsman_id == profile.id)
    if status:
        stmt = stmt.where(Job.status.in_(status))
    rows, total = paginate(db, stmt.order_by(Job.created_at.desc(), Job.id.desc()), page)
    return [job_out(db, user, r[0]) for r in rows], total
