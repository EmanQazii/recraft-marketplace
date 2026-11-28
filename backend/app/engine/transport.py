"""Suggested delivery fee for platform-arranged transport (task 5.3, C26, O6).

The transport class is the smallest vehicle that carries the load: the first class, in the
order the admin set them, whose weight and length limits both fit. The fee is

    class base fee + class fee per km x straight-line km
    + loading surcharge for every started 100 kg above the first 100 kg
    + long-distance surcharge (a percent of the trip part) when the distance passes a threshold

rounded to the nearest round_to rupees. Every number comes from system_settings, so the
admin tunes it without a release. The result is always an estimate (O4); the admin sets the
final fee from the transport queue (C43).

Pure functions: no database, so the formula is tested on its own.
"""

import math
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TransportClass:
    name: str
    max_kg: float | None  # None: no weight limit
    max_length_mm: int | None  # None: no length limit
    base_fee: int
    per_km: int

    def fits(self, weight_kg: float, longest_mm: int | None) -> bool:
        if self.max_kg is not None and weight_kg > self.max_kg:
            return False
        return not (self.max_length_mm is not None and longest_mm is not None and longest_mm > self.max_length_mm)


@dataclass(frozen=True)
class TransportRules:
    classes: tuple[TransportClass, ...]
    loading_fee_per_100kg: int = 0
    long_distance_km: float | None = None
    long_distance_percent: int = 0
    round_to: int = 10


@dataclass(frozen=True)
class TransportEstimate:
    transport_class: str | None
    fee: int | None  # None when no estimate can be made; reason says why
    weight_kg: float | None
    distance_km: float | None
    longest_mm: int | None
    reason: str
    breakdown: dict[str, int] = field(default_factory=dict)


class RulesError(ValueError):
    """The transport_classes setting is not a usable list of classes."""


_CLASS_KEYS = {"class", "max_kg", "max_length_mm", "base_fee", "per_km"}


def _non_negative(value: Any, key: str, *, allow_none: bool, whole: bool) -> None:
    if value is None:
        if not allow_none:
            raise RulesError(f"{key} is required")
        return
    kinds = (int,) if whole else (int, float)
    if isinstance(value, bool) or not isinstance(value, kinds) or value < 0:
        raise RulesError(f"{key} must be a non-negative {'whole ' if whole else ''}number or null"
                         if allow_none else f"{key} must be a non-negative whole number")


def parse_classes(raw: Any) -> tuple[TransportClass, ...]:
    """Checks the shape the admin may edit: a non-empty list of objects with exactly the keys
    class, max_kg, max_length_mm, base_fee, per_km; unique names; and a last class with no
    weight limit, so every load has a vehicle."""
    if not isinstance(raw, list) or not raw:
        raise RulesError("transport_classes must be a non-empty list")
    out: list[TransportClass] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict) or set(item) != _CLASS_KEYS:
            raise RulesError(f"class {i} must have exactly the keys {sorted(_CLASS_KEYS)}")
        name = item["class"]
        if not isinstance(name, str) or not name.strip():
            raise RulesError(f"class {i}: class must be a name")
        _non_negative(item["max_kg"], f"{name}.max_kg", allow_none=True, whole=False)
        _non_negative(item["max_length_mm"], f"{name}.max_length_mm", allow_none=True, whole=True)
        _non_negative(item["base_fee"], f"{name}.base_fee", allow_none=False, whole=True)
        _non_negative(item["per_km"], f"{name}.per_km", allow_none=False, whole=True)
        out.append(TransportClass(name.strip(), item["max_kg"], item["max_length_mm"], item["base_fee"],
                                  item["per_km"]))
    if len({c.name for c in out}) != len(out):
        raise RulesError("class names must be unique")
    if out[-1].max_kg is not None or out[-1].max_length_mm is not None:
        raise RulesError("the last class must have max_kg and max_length_mm null, so every load fits")
    return tuple(out)


def classify(rules: TransportRules, weight_kg: float, longest_mm: int | None) -> TransportClass:
    """The first class that fits. The last class has no limits, so there is always one."""
    return next(c for c in rules.classes if c.fits(weight_kg, longest_mm))


def _round(value: float, step: int) -> int:
    step = max(step, 1)
    return int(math.floor(value / step + 0.5)) * step


def estimate(rules: TransportRules, weight_kg: float | None, distance_km: float | None,
             longest_mm: int | None) -> TransportEstimate:
    if weight_kg is None:
        return TransportEstimate(None, None, None, distance_km, longest_mm,
                                 "No estimate: the weight is unknown. The admin prices this transport.")
    cls = classify(rules, weight_kg, longest_mm)
    if distance_km is None:
        return TransportEstimate(cls.name, None, weight_kg, None, longest_mm,
                                 "No estimate: add a location pin to see the delivery fee.")
    km = round(distance_km, 2)
    trip = cls.base_fee + cls.per_km * km
    loading = rules.loading_fee_per_100kg * max(0, math.ceil(weight_kg / 100) - 1)
    long_trip = 0.0
    if rules.long_distance_km is not None and km > rules.long_distance_km:
        long_trip = trip * rules.long_distance_percent / 100
    fee = _round(trip + loading + long_trip, rules.round_to)
    breakdown = {"base_fee": cls.base_fee, "distance_fee": _round(cls.per_km * km, 1),
                 "loading_surcharge": loading, "long_distance_surcharge": _round(long_trip, 1)}
    return TransportEstimate(cls.name, fee, weight_kg, km, longest_mm,
                             f"Estimated Rs {fee:,} by {cls.name} for about {km} km (straight-line). "
                             "The admin confirms the final fee.", breakdown)
