"""Plan endpoints (tasks 4.4 and 4.8): preview, save, read and recost.

Preview is stateless and writes nothing (E7). Saving stores one plan_runs row with the
result and the hidden savings columns (DB9). A saved plan can be costed again to another
pin or to a craftsman's workshop (C14); that recost writes nothing either.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import Pin, lat_lng, to_point
from app.engine.plan import PlanOutcome
from app.models import BuyerPreferences, CraftsmanProfile, Job, PlanRun, ServiceRequest, Template, User
from app.schemas.common import PageParams, paginate
from app.schemas.plans import (
    AnyPlanResult,
    DestinationIn,
    DestinationOut,
    PlanRequest,
    PlanRequestBriefOut,
    PlanResult,
    PlanResultWithSavings,
    SavedPlanCard,
    SavedPlanOut,
    SavingsOut,
    plan_result,
)
from app.services.plan_inputs import published_template
from app.services.planner import compute_plan, savings_visible


@dataclass(frozen=True)
class Destination:
    out: DestinationOut
    craftsman_id: int | None = None

    @property
    def pin(self) -> Pin | None:
        return self.out.pin


def saved_pin(db: Session, user: User | None) -> Pin | None:
    if user is None:
        return None
    row = db.execute(select(*lat_lng(BuyerPreferences.location)).where(
        BuyerPreferences.user_id == user.id, BuyerPreferences.location.is_not(None))).first()
    return None if row is None else Pin(lat=row.lat, lng=row.lng)


def workshop(db: Session, craftsman_id: int) -> Destination:
    """An approved craftsman's workshop pin (C14). Only public profiles can be a destination."""
    row = db.execute(select(CraftsmanProfile, *lat_lng(CraftsmanProfile.location)).where(
        CraftsmanProfile.id == craftsman_id, CraftsmanProfile.status == "approved")).first()
    if row is None:
        raise AppError("NOT_FOUND", details={"craftsman_id": craftsman_id})
    profile, lat, lng = row
    if lat is None or lng is None:
        raise AppError("NO_WORKSHOP_PIN", details={"craftsman_id": craftsman_id})
    out = DestinationOut(kind="craftsman_workshop", pin=Pin(lat=lat, lng=lng), craftsman_id=profile.id,
                         craftsman_name=profile.display_name)
    return Destination(out, profile.id)


def resolve_destination(db: Session, user: User | None, body: DestinationIn) -> Destination:
    """Request pin, else the craftsman's workshop, else the buyer's saved pin, else none (D6)."""
    if body.destination_craftsman_id is not None:
        return workshop(db, body.destination_craftsman_id)
    if body.destination is not None:
        return Destination(DestinationOut(kind="request", pin=body.destination))
    pin = saved_pin(db, user)
    if pin is not None:
        return Destination(DestinationOut(kind="saved_pin", pin=pin))
    return Destination(DestinationOut(kind="none"))


def _run(db: Session, user: User | None, template: Template, params: dict[str, Any], quantity: int,
         budget: int | None, dest: Destination) -> PlanOutcome:
    return compute_plan(db, template, params, quantity, destination=dest.pin, budget=budget,
                        user_id=user.id if user else None)


def _result(db: Session, template: Template, outcome: PlanOutcome, dest: Destination) -> PlanResult:
    return plan_result(template, outcome, show_savings=savings_visible(db), destination=dest.out)


def preview(db: Session, user: User | None, body: PlanRequest) -> PlanResult:
    """E7: nothing is written. Invalid sizes come back as not_feasible with the problems."""
    template = published_template(db, body.template_slug)
    dest = resolve_destination(db, user, body)
    outcome = _run(db, user, template, body.params, body.quantity, body.budget, dest)
    return _result(db, template, outcome, dest)


def save(db: Session, user: User, body: PlanRequest) -> SavedPlanOut:
    """Stores one plan_runs row. Plans with invalid sizes are refused, not saved."""
    template = published_template(db, body.template_slug)
    dest = resolve_destination(db, user, body)
    outcome = _run(db, user, template, body.params, body.quantity, body.budget, dest)
    if outcome.problems:
        raise AppError("INVALID_PARAMETERS", details={"problems": list(outcome.problems)})
    run = store_run(db, user.id, template, outcome, dest, body.budget)
    db.commit()
    db.refresh(run)
    return saved_out(db, run)


def store_run(db: Session, user_id: int, template: Template, outcome: PlanOutcome, dest: Destination,
              budget: int | None) -> PlanRun:
    """Adds one plan_runs row (flushed, not committed). Quote acceptance stores the plan it
    recomputed at the workshop the same way (C14)."""
    stored = plan_result(template, outcome, show_savings=False, destination=dest.out)  # savings live in columns
    c, s = outcome.costs, outcome.savings
    run = PlanRun(
        user_id=user_id, template_id=template.id, params=outcome.params, quantity=outcome.quantity,
        destination=to_point(dest.pin), destination_craftsman_id=dest.craftsman_id, budget=budget,
        result=stored.model_dump(mode="json"), verdict=outcome.verdict, over_budget=outcome.over_budget,
        seller_count=outcome.seller_count,
        material_cost=c.material + c.missing,  # listings plus parts bought new; the split is in result
        extras_cost=c.extras, delivery_cost=c.delivery, total_cost=c.total,
        new_equivalent_cost=s.new_equivalent_cost if s else None,
        savings_amount=s.savings_amount if s else None, savings_pct=s.savings_pct if s else None,
        listing_ids=outcome.listing_ids,
    )
    db.add(run)
    db.flush()
    return run


def saved_out(db: Session, run: PlanRun) -> SavedPlanOut:
    plan: AnyPlanResult = PlanResult(**run.result)
    if savings_visible(db):
        savings = None
        if run.new_equivalent_cost is not None and run.savings_amount is not None and run.savings_pct is not None:
            savings = SavingsOut(new_equivalent_cost=run.new_equivalent_cost, savings_amount=run.savings_amount,
                                 savings_pct=float(run.savings_pct))
        plan = PlanResultWithSavings(**run.result, savings=savings)
    return SavedPlanOut(id=run.id, created_at=run.created_at, plan=plan)


def _own_run(db: Session, user: User, plan_id: int, check: Callable[[User, int], None]) -> PlanRun:
    run = db.get(PlanRun, plan_id)
    if run is None:
        raise AppError("NOT_FOUND", details={"plan_id": plan_id})
    check(user, run.user_id)
    return run


def get(db: Session, user: User, plan_id: int, check: Callable[[User, int], None]) -> SavedPlanOut:
    return saved_out(db, _own_run(db, user, plan_id, check))


def recost(db: Session, user: User, plan_id: int, body: DestinationIn,
           check: Callable[[User, int], None]) -> PlanResult:
    """The saved plan's template, sizes, quantity and budget, costed again to another
    destination against current stock and prices (C14). Writes nothing."""
    run = _own_run(db, user, plan_id, check)
    template = db.get(Template, run.template_id)
    if template is None or template.status != "published":
        raise AppError("NOT_FOUND", details={"plan_id": plan_id, "reason": "template no longer published"})
    dest = resolve_destination(db, user, body)
    owner = db.get(User, run.user_id)  # the plan owner's own listings stay excluded (C17)
    outcome = _run(db, owner, template, dict(run.params), run.quantity, run.budget, dest)
    return _result(db, template, outcome, dest)


def mine(db: Session, user: User, params: PageParams) -> tuple[list[SavedPlanCard], int]:
    """The user's saved plans, newest first, each with the newest quote request made from it.
    Copies a job stored when its quote was accepted (recosted to the workshop) are left out."""
    job_copies = select(Job.plan_run_id).where(Job.plan_run_id.is_not(None))
    stmt = (select(PlanRun, Template).join(Template, Template.id == PlanRun.template_id)
            .where(PlanRun.user_id == user.id, PlanRun.id.not_in(job_copies))
            .order_by(PlanRun.created_at.desc(), PlanRun.id.desc()))
    rows, total = paginate(db, stmt, params)
    run_ids = [run.id for run, _ in rows]
    requests: dict[int, PlanRequestBriefOut] = {}
    if run_ids:
        found = db.execute(
            select(ServiceRequest.plan_run_id, ServiceRequest.id, ServiceRequest.status, Job.id)
            .outerjoin(Job, Job.request_id == ServiceRequest.id)
            .where(ServiceRequest.plan_run_id.in_(run_ids), ServiceRequest.customer_id == user.id)
            .order_by(ServiceRequest.created_at.asc(), ServiceRequest.id.asc()))
        for run_id, request_id, status, job_id in found:  # later rows win: newest request per plan
            requests[run_id] = PlanRequestBriefOut(id=request_id, status=status, job_id=job_id)
    cards = [SavedPlanCard(
        id=run.id, created_at=run.created_at, template_slug=t.slug, template_title=t.title,
        cover_image_url=t.cover_image_url, cover_is_illustration=t.cover_is_illustration,
        params=dict(run.params), quantity=run.quantity, verdict=run.verdict, over_budget=run.over_budget,
        total_cost=run.total_cost, seller_count=run.seller_count,
        matched_count=len(run.listing_ids or []), missing_count=len(run.result.get("missing", [])),
        request=requests.get(run.id)) for run, t in rows]
    return cards, total
