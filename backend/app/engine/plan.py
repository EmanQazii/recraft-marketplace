"""Plan outcome: costs, extras, verdict, reasons and the hidden savings (tasks 4.1 to 4.3).

evaluate() runs the whole engine pipeline of section 7.1 on plain inputs:
group parts -> fit candidates -> search over at most 2 sellers -> price the rest new ->
extras -> delivery -> verdict, over_budget, cost per unit, new-equivalent and reasons.

Labour is never added here; it comes from a craftsman's quote (C15). Savings are always
computed and stored, but the plan service drops them from responses while savings_verified
is false (DB9).
"""

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.engine.fit import FitSettings
from app.engine.parts import PartRequirement
from app.engine.search import PlanChoice, SearchResult, Seller, search
from app.engine.sourcing import Candidate, GroupPlan, NewStock, PartGroup, Sourcer, piece_counts, serves

FEASIBLE = "feasible"
WITH_EXTRAS = "possible_with_extras"
NOT_FEASIBLE = "not_feasible"
VERDICT_ORDER = (FEASIBLE, WITH_EXTRAS, NOT_FEASIBLE)  # ranking uses this order first (E11)


def round_rs(amount: float) -> int:
    """Money is whole rupees (DB7); halves round up."""
    return math.floor(amount + 0.5)


def rs(amount: int) -> str:
    return f"Rs {amount:,}"


@dataclass(frozen=True)
class ExtraItem:
    """A template extra with its baseline price, per unit built (E9)."""

    name: str
    quantity: float
    baseline_key: str | None = None
    baseline_name: str | None = None
    unit_price: int | None = None
    verified: bool = False
    notes: str | None = None


@dataclass(frozen=True)
class ExtraLine:
    item: ExtraItem
    quantity: float  # times the quantity multiplier
    cost: int | None  # None when the baseline has no price

    buy_elsewhere = True  # extras are never sold on the platform (E9)


def price_extras(items: Iterable[ExtraItem], multiplier: int) -> tuple[ExtraLine, ...]:
    lines = []
    for item in items:
        qty = round(item.quantity * multiplier, 2)
        cost = None if item.unit_price is None else round_rs(qty * item.unit_price)
        lines.append(ExtraLine(item, qty, cost))
    return tuple(lines)


@dataclass(frozen=True)
class Costs:
    material: int  # listings on the platform
    missing: int  # parts priced new from the baseline, bought elsewhere
    extras: int
    delivery: int
    quantity: int

    @property
    def goods(self) -> int:
        """Everything except delivery, as in the worked example (7.4)."""
        return self.material + self.missing + self.extras

    @property
    def total(self) -> int:
        return self.goods + self.delivery

    @property
    def per_unit(self) -> int:
        """Total divided by the multiplier after packing (E6)."""
        return round_rs(self.total / self.quantity)


@dataclass(frozen=True)
class Savings:
    """Against buying everything new on whole standard sheets (7.3). Hidden while
    savings_verified is false (DB9)."""

    new_equivalent_cost: int
    savings_amount: int
    savings_pct: float


@dataclass(frozen=True)
class PlanOutcome:
    verdict: str
    over_budget: bool
    budget: int | None
    quantity: int
    params: dict[str, int]
    reasons: tuple[str, ...]
    costs: Costs
    choice: PlanChoice | None = None
    extras: tuple[ExtraLine, ...] = ()
    savings: Savings | None = None
    three_seller: PlanChoice | None = None
    plans_considered: int = 0
    sellers: Mapping[int, Seller] = field(default_factory=dict)
    problems: tuple[dict[str, Any], ...] = ()
    strategies: tuple[str, ...] = ()

    @property
    def listing_ids(self) -> list[int]:
        return [] if self.choice is None else [s.candidate.listing_id for s in self.choice.sources]

    @property
    def seller_count(self) -> int:
        return 0 if self.choice is None else len(self.choice.seller_ids)


def invalid_parameters(params: Mapping[str, Any] | None, quantity: Any, problems: Sequence[dict[str, Any]],
                       budget: int | None = None) -> PlanOutcome:
    """not_feasible because the parameters are invalid (E10)."""
    reasons = ("Not feasible: the project sizes are not valid.", *(p["message"] for p in problems))
    qty = quantity if isinstance(quantity, int) and not isinstance(quantity, bool) and quantity > 0 else 1
    return PlanOutcome(NOT_FEASIBLE, False, budget, qty, dict(params or {}), reasons,
                       Costs(0, 0, 0, 0, qty), problems=tuple(problems))


def verdict_for(choice: PlanChoice) -> str:
    """E10: feasible when listings cover every part; possible_with_extras when some parts are
    priced new; not_feasible when a part has no baseline price either."""
    if choice.unpriced:
        return NOT_FEASIBLE
    return WITH_EXTRAS if choice.uncovered else FEASIBLE


# ---------- reasons ----------

def _parts_text(group: PartGroup, counts: Mapping[str, int]) -> str:
    return ", ".join(f"{group.part(k).name} x{n}" for k, n in counts.items())


def _requirement_text(part: PartRequirement, tolerance: int) -> str:
    types = " or ".join(part.allowed_types) if part.allowed_types else part.category
    return f"{part.thickness_mm} mm (±{tolerance}) {types}, grade {part.min_condition} or better"


def _group_reasons(g: GroupPlan, sellers: Mapping[int, Seller], pool: Sequence[Candidate],
                   tolerance: int) -> list[str]:
    out = []
    for s in g.sources:
        c = s.candidate
        seller = sellers[c.seller_id].name
        out.append(f"{_parts_text(g.group, s.placed)}: cut from {s.units} of {c.quantity} unit(s) of "
                   f"\"{c.title}\" ({c.thickness_mm} mm {c.material_type}, grade {c.grade}, "
                   f"{c.length_mm} x {c.width_mm} mm) by {seller} at {rs(c.price)} each = {rs(s.cost)}.")
    for n in g.new_lines:
        label = "" if n.baseline.verified else ", estimate"
        out.append(f"{_parts_text(g.group, piece_counts(n.pieces))}: priced new as {n.units} x {n.baseline.name} "
                   f"at {rs(n.baseline.unit_price)} each = {rs(n.cost)} (buy elsewhere{label}).")
    missing = piece_counts([p for n in g.new_lines for p in n.pieces] + list(g.unpriced))
    for key in missing:
        part = g.group.part(key)
        if not any(serves(part, c, tolerance) for c in pool):
            out.append(f"{part.name}: no active listing in stock matches {_requirement_text(part, tolerance)}.")
        else:
            out.append(f"{part.name}: matching listings do not have enough stock within the 2-seller limit.")
    if g.unpriced:
        out.append(f"{_parts_text(g.group, piece_counts(g.unpriced))}: no listing and no baseline price, "
                   "so this plan is not feasible.")
    return out


def _reasons(verdict: str, result: SearchResult, extras: Sequence[ExtraLine], costs: Costs,
             budget: int | None, sellers: Mapping[int, Seller], sourcer: Sourcer) -> tuple[str, ...]:
    choice = result.best
    tol = sourcer.settings.thickness_tolerance_mm
    out = [{
        FEASIBLE: "Feasible: every part is cut from listed stock.",
        WITH_EXTRAS: "Possible with extras: some parts are not covered by listings and are priced new; "
                     "buy them elsewhere.",
        NOT_FEASIBLE: "Not feasible: a part has no matching listing and no baseline price.",
    }[verdict]]
    for g in choice.groups:
        out.extend(_group_reasons(g, sellers, sourcer.candidates[g.group.key], tol))
        if g.group.kind == "tile" and sourcer.settings.breakage_percent:
            out.append(f"Tile pieces include the {sourcer.settings.breakage_percent:g}% breakage allowance.")
    out.extend(d.reason for d in choice.deliveries)
    if choice.sources:
        out.append(f"Chosen for the lowest landed cost (material plus delivery) of {result.plans_considered} "
                   "plan(s) using at most 2 sellers.")
    if costs.quantity > 1:
        out.append(f"Parts for {costs.quantity} units were packed together, so boards are shared across units; "
                   f"cost per unit {rs(costs.per_unit)}.")
    if extras:
        out.append(f"Extras ({rs(costs.extras)}) are priced from the price baseline and bought elsewhere.")
        out.extend(f"{e.item.name}: no baseline price, not included in the total." for e in extras if e.cost is None)
    unverified = any(not e.item.verified for e in extras) or any(
        not n.baseline.verified for g in choice.groups for n in g.new_lines)
    if unverified:
        out.append("Prices marked estimate are not yet checked against shop prices.")
    if budget is not None:
        if costs.total > budget:
            out.append(f"Total {rs(costs.total)} is over your budget of {rs(budget)} by {rs(costs.total - budget)}.")
        else:
            out.append(f"Total {rs(costs.total)} is within your budget of {rs(budget)}.")
    if result.three_seller is not None:
        three = result.three_seller
        names = ", ".join(sellers[sid].name for sid in three.seller_ids)
        out.append(f"Note: a 3-seller plan ({names}) would cost {rs(three.landed_cost)}, "
                   f"{rs(choice.landed_cost - three.landed_cost)} less. Plans here use at most 2 sellers.")
    return tuple(out)


# ---------- pipeline ----------

def evaluate(parts: Sequence[PartRequirement], *, params: Mapping[str, int], quantity: int,
             candidates: Iterable[Candidate], sellers: Mapping[int, Seller], baselines: Iterable[NewStock],
             extras: Iterable[ExtraItem], settings: FitSettings, budget: int | None = None) -> PlanOutcome:
    """Run section 7.1 steps 3 to 7 on sized parts (steps 1 and 2 are parts.generate_parts)."""
    sourcer = Sourcer(parts, candidates, baselines, settings)
    result = search(sourcer, sellers)
    choice = result.best
    extra_lines = price_extras(extras, quantity)
    costs = Costs(choice.material_cost, choice.missing_cost, sum(e.cost or 0 for e in extra_lines),
                  choice.delivery_cost, quantity)
    verdict = verdict_for(choice)
    over_budget = budget is not None and costs.total > budget

    savings = None
    new_eq = sourcer.new_equivalent()
    if new_eq is not None:
        new_cost = new_eq[0] + costs.extras
        amount = new_cost - costs.goods
        pct = round(amount * 100 / new_cost, 2) if new_cost else 0.0
        savings = Savings(new_cost, amount, pct)

    strategies = tuple(sorted({sourcer.strategy(g).name for g in sourcer.groups}))
    return PlanOutcome(
        verdict=verdict, over_budget=over_budget, budget=budget, quantity=quantity, params=dict(params),
        reasons=_reasons(verdict, result, extra_lines, costs, budget, sellers, sourcer), costs=costs,
        choice=choice, extras=extra_lines, savings=savings, three_seller=result.three_seller,
        plans_considered=result.plans_considered, sellers=dict(sellers), strategies=strategies,
    )
