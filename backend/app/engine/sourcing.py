"""Sourcing: which listing cuts which parts, and what is priced new (tasks 3.4, 3.5 and 4.1).

Parts are grouped by material category and thickness, so one board can supply several parts
(E3). Inside a group each part keeps its own rules: the listing's material type must be one
the part allows (E12) and its grade must be at or above the part's min_condition (E13). A
group is cut from one listing, or from a second listing for what the first cannot hold.
Whatever stock cannot cover is priced new on whole standard sheets or planks from the price
baseline (E9, 7.3) and flagged buy elsewhere.

Pure functions over plain data: the plan service loads candidates and baselines and passes
them in.
"""

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from app.engine.fit import FitResult, FitSettings, FitStrategy, Piece, Stock, pieces_for
from app.engine.parts import PartRequirement

GRADE_RANK = {"A": 0, "B": 1, "C": 2}  # A is best (E13)


def grade_ok(grade: str, min_condition: str) -> bool:
    """A listing of this grade may supply a part that needs min_condition or better."""
    return GRADE_RANK[grade] <= GRADE_RANK[min_condition]


@dataclass(frozen=True)
class Candidate:
    """An active listing with stock, as the engine sees it (task 3.4)."""

    listing_id: int
    seller_id: int
    title: str
    category: str  # material category slug
    material_type: str  # material type slug
    thickness_mm: int
    length_mm: int
    width_mm: int
    grade: str
    quantity: int
    price: int  # rupees per unit
    delivery_available: bool = False

    def stock(self) -> Stock:
        return Stock(self.length_mm, self.width_mm, self.grade, units=self.quantity)


@dataclass(frozen=True)
class NewStock:
    """A price_baseline row for a material: one standard new sheet, plank or tile (7.3)."""

    key: str
    name: str
    category: str
    material_type: str
    thickness_mm: int
    length_mm: int
    width_mm: int
    unit_price: int
    unit: str = "sheet"
    verified: bool = False

    def stock(self) -> Stock:
        return Stock(self.length_mm, self.width_mm, "A", units=None)  # new, full size, as many as needed


def accepts(part: PartRequirement, category: str, material_type: str, thickness_mm: int, tolerance_mm: int) -> bool:
    """Category, thickness within tolerance (D1) and an allowed material type (E12)."""
    return (category == part.category
            and abs(thickness_mm - part.thickness_mm) <= tolerance_mm
            and (not part.allowed_types or material_type in part.allowed_types))


def serves(part: PartRequirement, c: Candidate, tolerance_mm: int) -> bool:
    """The listing may supply this part: accepts() plus the grade rule (E13)."""
    return accepts(part, c.category, c.material_type, c.thickness_mm, tolerance_mm) and grade_ok(
        c.grade, part.min_condition)


@dataclass(frozen=True)
class PartGroup:
    """Parts cut from the same stock: same material category and thickness."""

    category: str
    kind: str
    thickness_mm: int
    parts: tuple[PartRequirement, ...]

    @property
    def key(self) -> str:
        return f"{self.category}/{self.thickness_mm}"

    def part(self, key: str) -> PartRequirement:
        return next(p for p in self.parts if p.key == key)


def group_parts(parts: Iterable[PartRequirement]) -> list[PartGroup]:
    """Group in template order."""
    groups: dict[tuple[str, int], list[PartRequirement]] = {}
    for p in parts:
        groups.setdefault((p.category, p.thickness_mm), []).append(p)
    return [PartGroup(cat, members[0].kind, thick, tuple(members)) for (cat, thick), members in groups.items()]


def piece_counts(pieces: Iterable[Piece]) -> dict[str, int]:
    """{part key: pieces}, in first-seen order."""
    return dict(Counter(p.part_key for p in pieces))


@dataclass(frozen=True)
class SourceUse:
    """Units of one listing used for a group, with the layout for the explanation."""

    candidate: Candidate
    units: int
    fit: FitResult

    @property
    def cost(self) -> int:
        return self.units * self.candidate.price

    @property
    def placed(self) -> dict[str, int]:
        return piece_counts(p for u in self.fit.layouts for p in u.placements)


@dataclass(frozen=True)
class NewLine:
    """Pieces priced new from one baseline item, on whole standard units (E9, 7.3)."""

    baseline: NewStock
    units: int
    pieces: tuple[Piece, ...]
    fit: FitResult

    @property
    def cost(self) -> int:
        return self.units * self.baseline.unit_price


@dataclass(frozen=True)
class GroupPlan:
    """How one part group is covered: listings first, then new purchases, then anything that
    has no baseline price at all (which makes the plan not_feasible, E10)."""

    group: PartGroup
    sources: tuple[SourceUse, ...]
    new_lines: tuple[NewLine, ...]
    unpriced: tuple[Piece, ...]

    @property
    def stock_cost(self) -> int:
        return sum(s.cost for s in self.sources)

    @property
    def new_cost(self) -> int:
        return sum(n.cost for n in self.new_lines)

    @property
    def uncovered(self) -> int:
        """Pieces stock does not cover (priced new or unpriced)."""
        return sum(len(n.pieces) for n in self.new_lines) + len(self.unpriced)

    def rank(self) -> tuple:
        ids = tuple(s.candidate.listing_id for s in self.sources)
        return (bool(self.unpriced), self.uncovered > 0, self.stock_cost + self.new_cost, len(ids), ids)


class Sourcer:
    """Fits part groups onto candidate listings and prices the rest new. Results are cached,
    because the plan search asks for the same fits many times."""

    def __init__(self, parts: Sequence[PartRequirement], candidates: Iterable[Candidate],
                 baselines: Iterable[NewStock], settings: FitSettings):
        self.settings = settings
        self.groups = group_parts(parts)
        self.baselines = sorted(baselines, key=lambda b: (b.unit_price, b.key))
        self._prepared: dict[str, tuple[FitStrategy, list[Piece]]] = {
            g.key: settings.sourcing(g.kind, pieces_for(g.parts)) for g in self.groups}
        pool = list(candidates)
        tol = settings.thickness_tolerance_mm
        self.candidates: dict[str, list[Candidate]] = {
            g.key: sorted((c for c in pool if any(serves(p, c, tol) for p in g.parts)),
                          key=lambda c: (c.price, c.listing_id))
            for g in self.groups}
        self._fits: dict[tuple, GroupPlan | None] = {}
        self._new: dict[tuple, tuple[tuple[NewLine, ...], tuple[Piece, ...]]] = {}

    # ---------- pieces ----------

    def pieces(self, group: PartGroup) -> list[Piece]:
        """Pieces to cut for the group; tiles already include the breakage allowance."""
        return self._prepared[group.key][1]

    def strategy(self, group: PartGroup) -> FitStrategy:
        return self._prepared[group.key][0]

    # ---------- new purchases (E9, 7.3) ----------

    def _fit_new(self, group: PartGroup, pieces: Sequence[Piece], b: NewStock) -> NewLine | None:
        r = self.strategy(group).fit(pieces, b.stock())
        return None if r.unplaced else NewLine(b, r.units_used, tuple(pieces), r)

    def _cheapest_new(self, group: PartGroup, pieces: Sequence[Piece]) -> NewLine | None:
        tol = self.settings.thickness_tolerance_mm
        keys = {p.part_key for p in pieces}
        best: NewLine | None = None
        for b in self.baselines:
            if all(accepts(group.part(k), b.category, b.material_type, b.thickness_mm, tol) for k in keys):
                line = self._fit_new(group, pieces, b)
                if line and (best is None or (line.cost, line.baseline.key) < (best.cost, best.baseline.key)):
                    best = line
        return best

    def price_new(self, group: PartGroup, pieces: Sequence[Piece]) -> tuple[tuple[NewLine, ...], tuple[Piece, ...]]:
        """Price pieces on whole new units. One baseline item for all of them if one fits every
        part; otherwise per E12 group (same allowed types). Pieces no baseline can supply come
        back unpriced."""
        if not pieces:
            return (), ()
        cache_key = (group.key, tuple(sorted(Counter(pieces).items(), key=lambda kv: repr(kv[0]))))
        if cache_key in self._new:
            return self._new[cache_key]
        whole = self._cheapest_new(group, pieces)
        if whole is not None:
            out: tuple[tuple[NewLine, ...], tuple[Piece, ...]] = ((whole,), ())
        else:
            subsets: dict[tuple, list[Piece]] = {}
            for p in pieces:
                subsets.setdefault(group.part(p.part_key).group_key, []).append(p)
            lines: list[NewLine] = []
            unpriced: list[Piece] = []
            for subset in subsets.values():
                line = self._cheapest_new(group, subset)
                if line is None:
                    unpriced.extend(subset)
                else:
                    lines.append(line)
            out = (tuple(lines), tuple(unpriced))
        self._new[cache_key] = out
        return out

    def new_equivalent(self) -> tuple[int, list[NewLine]] | None:
        """Every part bought new on whole standard units (7.3). None if any part has no
        baseline price."""
        lines: list[NewLine] = []
        for g in self.groups:
            g_lines, unpriced = self.price_new(g, self.pieces(g))
            if unpriced:
                return None
            lines.extend(g_lines)
        return sum(n.cost for n in lines), lines

    # ---------- listings ----------

    def fit_sequence(self, group: PartGroup, sequence: Sequence[Candidate]) -> GroupPlan | None:
        """Cut the group from the listings in order, each taking what it can of the pieces it
        may supply; price the rest new. None if a listing in the sequence adds nothing."""
        cache_key = (group.key, tuple(c.listing_id for c in sequence))
        if cache_key in self._fits:
            return self._fits[cache_key]
        if len(set(cache_key[1])) != len(sequence):  # a listing's stock is used once
            return None
        tol = self.settings.thickness_tolerance_mm
        remaining = list(self.pieces(group))
        uses: list[SourceUse] = []
        plan: GroupPlan | None = None
        for c in sequence:
            allowed = {p.key for p in group.parts if serves(p, c, tol)}
            mine = [x for x in remaining if x.part_key in allowed]
            r = self.strategy(group).fit(mine, c.stock()) if mine else None
            if r is None or r.units_used == 0:
                break
            uses.append(SourceUse(c, r.units_used, r))
            remaining = [x for x in remaining if x.part_key not in allowed] + list(r.unplaced)
        else:
            new_lines, unpriced = self.price_new(group, remaining)
            plan = GroupPlan(group, tuple(uses), new_lines, unpriced)
        self._fits[cache_key] = plan
        return plan

    def options(self, group: PartGroup, seller_ids: frozenset[int], top_k: int = 4) -> list[GroupPlan]:
        """The best ways to cover the group with listings from these sellers: nothing (all
        new), one listing, or one listing plus a second for the rest."""
        pool = [c for c in self.candidates[group.key] if c.seller_id in seller_ids]
        found = [self.fit_sequence(group, ())]
        for first in pool:
            single = self.fit_sequence(group, (first,))
            if single is None:
                continue
            found.append(single)
            if single.uncovered:
                found.extend(self.fit_sequence(group, (first, second)) for second in pool if second is not first)
        ranked = sorted((f for f in found if f is not None), key=GroupPlan.rank)
        return ranked[:top_k]
