"""Plan contract (task 3.6): PlanRequest and PlanResult, shared with the frontend.

POST /plans/preview and POST /plans (task 4.4) take PlanRequest and return PlanResult.
PlanResult has no savings fields at all. Only when the setting savings_verified is true does
the response become PlanResultWithSavings (DB9), so an unverified saving can never leak.
Money is whole rupees, sizes are mm, distances are straight-line km estimates (O4).
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.geo import Pin
from app.engine.fit import FitResult
from app.engine.parts import MAX_QUANTITY
from app.engine.plan import PlanOutcome
from app.engine.sourcing import PartGroup, piece_counts
from app.models import Template
from app.models.enums import VERDICTS

Verdict = Literal[VERDICTS]  # type: ignore[valid-type]


class DestinationIn(BaseModel):
    """Where delivery is costed to (C14, task 4.8): a pin, or an approved craftsman's
    workshop. Give at most one; with neither, the buyer's saved pin is used, and without that
    no delivery estimate is made (D6)."""

    model_config = ConfigDict(extra="forbid")

    destination: Pin | None = Field(default=None, description="Ship-to pin; defaults to the buyer's saved pin")
    destination_craftsman_id: int | None = Field(
        default=None, ge=1, description="Cost delivery to this approved craftsman's workshop pin instead")

    @model_validator(mode="after")
    def _one_destination(self):
        if self.destination is not None and self.destination_craftsman_id is not None:
            raise ValueError("Give destination or destination_craftsman_id, not both")
        return self


class PlanRequest(DestinationIn):
    template_slug: str = Field(min_length=1, max_length=80)
    params: dict[str, int] = Field(default_factory=dict, description="Missing keys use the template defaults")
    quantity: int = Field(default=1, ge=1, le=MAX_QUANTITY, description="Quantity multiplier (E6)")
    budget: int | None = Field(default=None, ge=0, description="Rupees; over budget is a flag, not a verdict")


class PlacementOut(BaseModel):
    part_key: str
    x: int
    y: int
    length_mm: int
    width_mm: int
    rotated: bool


class RowOut(BaseModel):
    y: int
    height_mm: int
    placements: list[PlacementOut]


class UnitLayoutOut(BaseModel):
    index: int
    rows: list[RowOut]


class LayoutOut(BaseModel):
    """Row-by-row cutting layout for the explanation (7.2). x runs along the grain."""

    strategy: str
    usable_length_mm: int
    usable_width_mm: int
    utilisation: float
    units: list[UnitLayoutOut]


class PartCountOut(BaseModel):
    key: str
    name: str
    pieces: int


class SourceOut(BaseModel):
    listing_id: int
    seller_id: int
    seller_name: str
    title: str
    material_type: str
    thickness_mm: int
    length_mm: int
    width_mm: int
    grade: str
    unit_price: int
    units: int
    units_available: int
    cost: int
    parts: list[PartCountOut]
    layout: LayoutOut


class NewItemOut(BaseModel):
    """Parts no listing covers, priced new on whole standard units (E9). Bought elsewhere."""

    baseline_key: str
    name: str
    unit: str
    unit_price: int
    units: int
    cost: int
    parts: list[PartCountOut]
    price_is_estimate: bool
    buy_elsewhere: bool = True


class ExtraOut(BaseModel):
    name: str
    baseline_key: str | None
    quantity: float
    unit_price: int | None
    cost: int | None
    price_is_estimate: bool
    notes: str | None = None
    buy_elsewhere: bool = True


class DeliveryOut(BaseModel):
    seller_id: int
    seller_name: str
    method: Literal["seller_delivery", "pickup", "not_estimated"]
    distance_km: float | None
    fee: int
    is_estimate: bool = True


class CostsOut(BaseModel):
    material: int
    missing: int
    extras: int
    delivery: int
    total: int
    per_unit: int


class ThreeSellerNoteOut(BaseModel):
    """A cheaper plan with 3 sellers exists (E2). Shown, never chosen."""

    seller_ids: list[int]
    seller_names: list[str]
    total: int
    saving: int


class DestinationOut(BaseModel):
    """kind: request (pin in the request), saved_pin (the buyer's preferences pin),
    craftsman_workshop (C14) or none (no estimate, D6)."""

    kind: Literal["request", "saved_pin", "craftsman_workshop", "none"]
    pin: Pin | None = None
    craftsman_id: int | None = None
    craftsman_name: str | None = None


NO_DESTINATION = DestinationOut(kind="none")


class PlanResult(BaseModel):
    template_slug: str
    template_title: str
    params: dict[str, int]
    quantity: int
    verdict: Verdict
    over_budget: bool
    budget: int | None
    destination: DestinationOut = NO_DESTINATION
    reasons: list[str]
    problems: list[dict[str, Any]] = Field(default_factory=list, description="Invalid parameters, if any")
    sources: list[SourceOut] = Field(default_factory=list)
    missing: list[NewItemOut] = Field(default_factory=list)
    extras: list[ExtraOut] = Field(default_factory=list)
    deliveries: list[DeliveryOut] = Field(default_factory=list)
    costs: CostsOut
    seller_count: int
    listing_ids: list[int]
    three_seller_note: ThreeSellerNoteOut | None = None
    plans_considered: int
    strategies: list[str]


class SavingsOut(BaseModel):
    new_equivalent_cost: int
    savings_amount: int
    savings_pct: float


class PlanResultWithSavings(PlanResult):
    """Only used once savings_verified is true (DB9)."""

    savings: SavingsOut | None


AnyPlanResult = PlanResultWithSavings | PlanResult  # the subclass first, so savings survive when present


class SavedPlanOut(BaseModel):
    """A saved plan_run (E7). plan is the result as computed when it was saved."""

    id: int
    created_at: datetime
    plan: AnyPlanResult


class PlanRequestBriefOut(BaseModel):
    """The newest quote request made from this plan, if any."""

    id: int
    status: str
    job_id: int | None = None


class SavedPlanCard(BaseModel):
    """One saved plan in GET /plans: what My Projects needs, without the cutting layouts."""

    id: int
    created_at: datetime
    template_slug: str
    template_title: str
    cover_image_url: str | None
    cover_is_illustration: bool
    params: dict[str, int]
    quantity: int
    verdict: Verdict
    over_budget: bool
    total_cost: int
    seller_count: int
    matched_count: int = Field(description="Marketplace listings the plan uses")
    missing_count: int = Field(description="Parts no listing covers, bought new")
    request: PlanRequestBriefOut | None


# ---------- builder ----------

def _parts(group: PartGroup, counts: dict[str, int]) -> list[PartCountOut]:
    return [PartCountOut(key=k, name=group.part(k).name, pieces=n) for k, n in counts.items()]


def _layout(fit: FitResult) -> LayoutOut:
    return LayoutOut(
        strategy=fit.strategy, usable_length_mm=fit.usable_length_mm, usable_width_mm=fit.usable_width_mm,
        utilisation=fit.utilisation(),
        units=[UnitLayoutOut(index=u.index, rows=[
            RowOut(y=r.y, height_mm=r.height, placements=[PlacementOut(
                part_key=p.part_key, x=p.x, y=p.y, length_mm=p.length_mm, width_mm=p.width_mm, rotated=p.rotated)
                for p in r.placements])
            for r in u.rows]) for u in fit.layouts],
    )


def plan_result(template: Template, outcome: PlanOutcome, *, show_savings: bool,
                destination: DestinationOut = NO_DESTINATION) -> PlanResult:
    c = outcome.costs
    sellers = outcome.sellers
    sources: list[SourceOut] = []
    missing: list[NewItemOut] = []
    deliveries: list[DeliveryOut] = []
    if outcome.choice is not None:
        for g in outcome.choice.groups:
            for s in g.sources:
                cand = s.candidate
                sources.append(SourceOut(
                    listing_id=cand.listing_id, seller_id=cand.seller_id, seller_name=sellers[cand.seller_id].name,
                    title=cand.title, material_type=cand.material_type, thickness_mm=cand.thickness_mm,
                    length_mm=cand.length_mm, width_mm=cand.width_mm, grade=cand.grade, unit_price=cand.price,
                    units=s.units, units_available=cand.quantity, cost=s.cost, parts=_parts(g.group, s.placed),
                    layout=_layout(s.fit)))
            for n in g.new_lines:
                missing.append(NewItemOut(
                    baseline_key=n.baseline.key, name=n.baseline.name, unit=n.baseline.unit,
                    unit_price=n.baseline.unit_price, units=n.units, cost=n.cost,
                    parts=_parts(g.group, piece_counts(n.pieces)), price_is_estimate=not n.baseline.verified))
        deliveries = [DeliveryOut(seller_id=d.seller_id, seller_name=sellers[d.seller_id].name, method=d.method,
                                  distance_km=d.distance_km, fee=d.fee) for d in outcome.choice.deliveries]
    note = None
    if outcome.three_seller is not None and outcome.choice is not None:
        three = outcome.three_seller
        note = ThreeSellerNoteOut(seller_ids=three.seller_ids, seller_names=[sellers[i].name for i in three.seller_ids],
                                  total=three.landed_cost, saving=outcome.choice.landed_cost - three.landed_cost)
    data = dict(
        template_slug=template.slug, template_title=template.title, params=outcome.params,
        quantity=outcome.quantity, verdict=outcome.verdict, over_budget=outcome.over_budget, budget=outcome.budget,
        destination=destination, reasons=list(outcome.reasons), problems=list(outcome.problems), sources=sources,
        missing=missing,
        extras=[ExtraOut(name=e.item.name, baseline_key=e.item.baseline_key, quantity=e.quantity,
                         unit_price=e.item.unit_price, cost=e.cost, price_is_estimate=not e.item.verified,
                         notes=e.item.notes) for e in outcome.extras],
        deliveries=deliveries,
        costs=CostsOut(material=c.material, missing=c.missing, extras=c.extras, delivery=c.delivery,
                       total=c.total, per_unit=c.per_unit),
        seller_count=outcome.seller_count, listing_ids=outcome.listing_ids, three_seller_note=note,
        plans_considered=outcome.plans_considered, strategies=list(outcome.strategies),
    )
    if not show_savings:
        return PlanResult(**data)
    s = outcome.savings
    savings = None if s is None else SavingsOut(new_equivalent_cost=s.new_equivalent_cost,
                                                savings_amount=s.savings_amount, savings_pct=s.savings_pct)
    return PlanResultWithSavings(**data, savings=savings)
