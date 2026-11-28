"""Naive area baseline, used only in the evaluation (T2, T5, T6; test report 7.8).

It compares total part area with listing area and ignores kerf, edge allowance, grain,
grade, thickness and material type. The engine is judged against it: the naive check says
2 sheets where 3 are needed (T2), and calls grade C or 12 mm stock feasible (T5, T6).
"""

import math
from collections.abc import Iterable, Sequence
from typing import Protocol

from app.engine.parts import PartRequirement


class Sized(Protocol):
    """Anything with a size and a quantity: a Candidate or a Listing row."""

    length_mm: int
    width_mm: int
    quantity: int


def part_area(parts: Iterable[PartRequirement]) -> int:
    return sum(p.length_mm * p.width_mm * p.quantity for p in parts)


def naive_units(parts: Sequence[PartRequirement], length_mm: int, width_mm: int) -> int:
    """Units of one listing size the area check says are needed."""
    return math.ceil(part_area(parts) / (length_mm * width_mm))


def naive_feasible(parts: Sequence[PartRequirement], listings: Iterable[Sized]) -> bool:
    """True when the listed area is at least the part area."""
    return part_area(parts) <= sum(c.length_mm * c.width_mm * c.quantity for c in listings)
