"""Unit conversion service (task 1.3, D1, D2). Sellers type sizes by hand; this turns them
into integer millimetres. No AI is involved (C29).

    to_mm("3/4", "in")          -> 19        (19.05 rounded to the nearest mm, D1)
    to_mm("8 ft")               -> 2438
    to_mm("4' 6\\"")             -> 1372      (feet and inches add up)
    parse_size("8x4 ft, 18mm")  -> Size(2438, 1219, 18)

Rounding is half-up on exact fractions, so 0.5 mm always rounds up.
"""

import re
from dataclasses import dataclass
from fractions import Fraction
from math import floor
from typing import Literal

from app.core.errors import AppError

Unit = Literal["mm", "cm", "m", "in", "ft"]

MM_PER: dict[str, Fraction] = {
    "mm": Fraction(1), "cm": Fraction(10), "m": Fraction(1000),
    "in": Fraction(254, 10), "ft": Fraction(3048, 10),
}

_ALIASES = {
    "mm": "mm", "millimeter": "mm", "millimeters": "mm", "millimetre": "mm", "millimetres": "mm",
    "cm": "cm", "centimeter": "cm", "centimeters": "cm", "centimetre": "cm", "centimetres": "cm",
    "m": "m", "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "in": "in", "inch": "in", "inches": "in", '"': "in", "″": "in", "''": "in",
    "ft": "ft", "foot": "ft", "feet": "ft", "'": "ft", "′": "ft",
}

# A number: "1 1/2", "3/4", "2.5", "18"
_NUM = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?|\.\d+)"
_UNIT = r"(?:millimet(?:er|re)s?|centimet(?:er|re)s?|met(?:er|re)s?|inch(?:es)?|feet|foot|mm|cm|ft|in|m|''|[\"″'′])"
_TERM = re.compile(rf"\s*({_NUM})\s*({_UNIT})?(?![a-z])", re.IGNORECASE)
_SEP = re.compile(r"\s*(?:x|×|\*|by)\s*", re.IGNORECASE)


@dataclass(frozen=True)
class Size:
    length_mm: int | None
    width_mm: int | None
    thickness_mm: int | None


def _bad(text: str, why: str) -> AppError:
    return AppError("UNIT_PARSE_ERROR", details={"input": text, "reason": why})


def _number(s: str) -> Fraction:
    parts = s.split()
    if len(parts) == 2:  # mixed fraction "1 1/2"
        return Fraction(parts[0]) + Fraction(parts[1])
    return Fraction(s)


def round_mm(value: Fraction) -> int:
    return floor(value + Fraction(1, 2))


def _terms(text: str) -> tuple[list[tuple[Fraction, str | None]], bool]:
    """Splits '4 ft 6 in' into [(4, 'ft'), (6, 'in')]. Returns (terms, consumed_all)."""
    out, pos = [], 0
    while pos < len(text):
        m = _TERM.match(text, pos)
        if not m or m.end() == pos:
            break
        unit = _ALIASES[m.group(2).lower()] if m.group(2) else None
        try:
            out.append((_number(m.group(1)), unit))
        except ZeroDivisionError:
            return out, False
        pos = m.end()
    return out, text[pos:].strip() == ""


def _value_mm(text: str, default_unit: str | None) -> tuple[Fraction, bool]:
    """One dimension in mm, and whether it carried its own unit."""
    terms, ok = _terms(text)
    if not terms or not ok:
        raise _bad(text, "Not a size. Use a number with an optional unit, e.g. 18mm, 3/4 in or 8 ft.")
    if len(terms) > 1 and any(u is None for _, u in terms):
        raise _bad(text, "Give a unit for every part, e.g. 4 ft 6 in.")
    has_unit = terms[0][1] is not None
    total = Fraction(0)
    for value, unit in terms:
        unit = unit or default_unit
        if unit is None:
            raise _bad(text, "Missing unit.")
        total += value * MM_PER[unit]
    return total, has_unit


def to_mm(value: str | float | int, default_unit: Unit = "mm") -> int:
    """One dimension to integer mm. A unit inside the text wins over default_unit."""
    text = str(value).strip()
    if default_unit not in MM_PER:
        raise _bad(text, f"Unknown unit {default_unit!r}.")
    mm, _ = _value_mm(text, default_unit)
    result = round_mm(mm)
    if result <= 0:
        raise _bad(text, "Size must be at least 1 mm.")
    return result


def parse_size(text: str, default_unit: Unit | None = None) -> Size:
    """Free text such as '8x4 ft, 18mm', '2440 x 1220 x 18 mm' or '8\\' x 4\\' x 3/4"'.

    A unit written after the last dimension of a group applies to the whole group. Two
    numbers in a group are length and width; three also include thickness (the smallest).
    A single number on its own is the thickness. Length is always the longer side.
    """
    raw = text
    text = text.strip()
    if not text or len(text) > 100:
        raise _bad(raw, "Enter a size such as 8x4 ft, 18mm.")
    flat: list[int] = []
    thickness: int | None = None
    for group in re.split(r"[,;]|\band\b", text):
        group = group.strip()
        if not group:
            continue
        dims = _SEP.split(group)
        trailing = _terms(dims[-1])[0]
        group_unit = trailing[-1][1] if trailing else None
        values = [round_mm(_value_mm(d, group_unit or default_unit)[0]) for d in dims]
        if any(v <= 0 for v in values):
            raise _bad(raw, "Every size must be at least 1 mm.")
        if len(values) == 1:
            if thickness is not None:
                raise _bad(raw, "More than one thickness given.")
            thickness = values[0]
        elif len(values) == 2:
            flat.extend(values)
        elif len(values) == 3:
            values.sort(reverse=True)
            flat.extend(values[:2])
            if thickness is not None:
                raise _bad(raw, "More than one thickness given.")
            thickness = values[2]
        else:
            raise _bad(raw, "Too many dimensions in one group.")
    if len(flat) > 2:
        raise _bad(raw, "More than one length and width given.")
    if flat:
        flat.sort(reverse=True)
        return Size(flat[0], flat[1], thickness)
    return Size(None, None, thickness)
