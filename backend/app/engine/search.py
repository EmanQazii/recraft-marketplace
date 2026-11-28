"""Plan search over at most 2 sellers (task 3.5, E1 and E2) with the delivery estimate (O4).

Every set of 0, 1 or 2 sellers is tried. Within a set each part group picks its best ways
to be covered (see Sourcer.options) and the combinations are compared by:

  1. no part without a baseline price (otherwise not_feasible, E10)
  2. every part covered by listings (feasible before possible_with_extras)
  3. lowest landed cost: listings + parts priced new + delivery (E1)
  4. fewer sellers, then nearest (E1 ties)

Seller sets of 3 are searched only for the note (E2): a cheaper 3-seller plan is reported,
never chosen and never dropped silently.
"""

import itertools
import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.engine.sourcing import GroupPlan, Sourcer, SourceUse

MAX_SELLERS = 2
NOTE_SELLERS = 3
SELLER_CAP = 12  # sellers searched in pairs; the nearest and cheapest are kept
NOTE_SELLER_CAP = 8  # sellers searched in triples for the note


@dataclass(frozen=True)
class Seller:
    seller_id: int
    name: str
    distance_km: float | None = None  # to the destination pin; None when there is no pin (D6)
    offers_delivery: bool = False
    delivery_radius_km: int | None = None  # None: no radius limit
    delivery_base_fee: int | None = None
    delivery_fee_per_km: int | None = None


@dataclass(frozen=True)
class Delivery:
    seller_id: int
    method: str  # seller_delivery, pickup or not_estimated
    distance_km: float | None
    fee: int
    reason: str


def estimate_delivery(seller: Seller, listings_deliver: bool) -> Delivery:
    """Seller delivery fee = base fee + fee per km x straight-line km, inside the seller's
    radius (O4). Otherwise the buyer collects and the fee is 0. Without a destination pin no
    estimate is made and the reason says so (D6)."""
    d = seller.distance_km
    if d is None:
        return Delivery(seller.seller_id, "not_estimated", None, 0,
                        f"No delivery estimate for {seller.name}: no destination pin was given.")
    km = round(d, 1)
    if not seller.offers_delivery:
        why = "does not offer delivery"
    elif not listings_deliver:
        why = "has marked this stock as pickup only"
    elif seller.delivery_radius_km is not None and d > seller.delivery_radius_km:
        why = f"delivers only within {seller.delivery_radius_km} km"
    else:
        fee = (seller.delivery_base_fee or 0) + math.floor((seller.delivery_fee_per_km or 0) * d + 0.5)
        return Delivery(seller.seller_id, "seller_delivery", km, fee,
                        f"{seller.name} delivers: Rs {fee:,} for about {km} km (straight-line estimate).")
    return Delivery(seller.seller_id, "pickup", km, 0,
                    f"{seller.name} {why}; pickup about {km} km away (straight-line estimate).")


@dataclass(frozen=True)
class PlanChoice:
    groups: tuple[GroupPlan, ...]
    deliveries: tuple[Delivery, ...]

    @property
    def sources(self) -> list[SourceUse]:
        return [s for g in self.groups for s in g.sources]

    @property
    def seller_ids(self) -> list[int]:
        return sorted({s.candidate.seller_id for s in self.sources})

    @property
    def material_cost(self) -> int:
        return sum(g.stock_cost for g in self.groups)

    @property
    def missing_cost(self) -> int:
        return sum(g.new_cost for g in self.groups)

    @property
    def delivery_cost(self) -> int:
        return sum(d.fee for d in self.deliveries)

    @property
    def landed_cost(self) -> int:
        """Listings + new purchases + delivery: what E1 minimises."""
        return self.material_cost + self.missing_cost + self.delivery_cost

    @property
    def uncovered(self) -> int:
        return sum(g.uncovered for g in self.groups)

    @property
    def unpriced(self) -> int:
        return sum(len(g.unpriced) for g in self.groups)

    @property
    def distance_km(self) -> float:
        return sum(d.distance_km or 0 for d in self.deliveries)

    def rank(self) -> tuple:
        ids = tuple(s.candidate.listing_id for s in self.sources)
        return (self.unpriced > 0, self.uncovered > 0, self.landed_cost, len(self.seller_ids),
                round(self.distance_km, 3), ids)


@dataclass(frozen=True)
class SearchResult:
    best: PlanChoice
    plans_considered: int
    three_seller: PlanChoice | None  # set only when it beats best (E2)


def _choice(combo: Sequence[GroupPlan], sellers: Mapping[int, Seller]) -> PlanChoice | None:
    """Combine group plans; None if two groups would use more units of a listing than exist."""
    used: Counter[int] = Counter()
    by_seller: dict[int, list[SourceUse]] = {}
    for g in combo:
        for s in g.sources:
            used[s.candidate.listing_id] += s.units
            if used[s.candidate.listing_id] > s.candidate.quantity:
                return None
            by_seller.setdefault(s.candidate.seller_id, []).append(s)
    deliveries = tuple(
        estimate_delivery(sellers[sid], all(u.candidate.delivery_available for u in uses))
        for sid, uses in sorted(by_seller.items()))
    return PlanChoice(tuple(combo), deliveries)


def _ordered_sellers(sourcer: Sourcer, sellers: Mapping[int, Seller]) -> list[int]:
    """Sellers with at least one candidate, nearest first, then by their cheapest listing."""
    cheapest: dict[int, int] = {}
    for cands in sourcer.candidates.values():
        for c in cands:
            cheapest[c.seller_id] = min(cheapest.get(c.seller_id, c.price), c.price)
    return sorted(cheapest, key=lambda sid: (sellers[sid].distance_km or 0, cheapest[sid], sid))


def _best_over(sourcer: Sourcer, sellers: Mapping[int, Seller], seller_sets,
              top_k: int) -> tuple[PlanChoice | None, int]:
    best: PlanChoice | None = None
    considered = 0
    for sset in seller_sets:
        allowed = frozenset(sset)
        per_group = [sourcer.options(g, allowed, top_k) for g in sourcer.groups]
        for combo in itertools.product(*per_group):
            choice = _choice(combo, sellers)
            # A plan that leaves one of the set's sellers unused is found with the smaller set.
            if choice is None or len(choice.seller_ids) != len(allowed):
                continue
            considered += 1
            if best is None or choice.rank() < best.rank():
                best = choice
    return best, considered


def search(sourcer: Sourcer, sellers: Mapping[int, Seller], *, max_sellers: int = MAX_SELLERS,
           top_k: int = 4) -> SearchResult:
    order = _ordered_sellers(sourcer, sellers)
    pool = order[:SELLER_CAP]
    sets = [s for n in range(max_sellers + 1) for s in itertools.combinations(pool, n)]
    best, considered = _best_over(sourcer, sellers, sets, top_k)
    assert best is not None  # the empty seller set always yields the all-new plan

    note: PlanChoice | None = None
    if max_sellers < NOTE_SELLERS <= len(order):
        triples = itertools.combinations(order[:NOTE_SELLER_CAP], NOTE_SELLERS)
        three, _ = _best_over(sourcer, sellers, triples, top_k)
        # Cheaper, and no worse on coverage (E2).
        if three is not None and three.rank()[:2] <= best.rank()[:2] and three.landed_cost < best.landed_cost:
            note = three
    return SearchResult(best, considered, note)
