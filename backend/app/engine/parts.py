"""Part generation (task 3.2, pipeline step 1 and 2 in section 7.1).

Checks the requested parameters against each parameter's min, max and step, evaluates the
part formulas into integer mm, and multiplies quantities by the quantity multiplier (E6).
Plain data in and out: the service layer turns template rows into the definitions here.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app.engine.formula import Formula, FormulaError, compile_formula

MAX_QUANTITY = 50  # quantity multiplier upper bound for one plan


@dataclass(frozen=True)
class ParameterDef:
    key: str
    label: str
    min: int
    default: int
    max: int
    step: int
    unit: str = "mm"

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "ParameterDef":
        return cls(key=d["key"], label=d.get("label", d["key"]), min=int(d["min"]), default=int(d["default"]),
                   max=int(d["max"]), step=int(d["step"]), unit=d.get("unit", "mm"))

    def allowed_values(self) -> range:
        return range(self.min, self.max + 1, self.step)


@dataclass(frozen=True)
class PartDef:
    key: str
    name: str
    category: str  # material category slug
    kind: str  # material category kind: sheet, lumber, tile or other
    allowed_types: tuple[str, ...]  # material type slugs; empty means any type in the category (E12)
    thickness_mm: int
    length: Formula
    width: Formula
    quantity: int = 1
    grain_along_length: bool = False
    min_condition: str = "C"


@dataclass(frozen=True)
class PartRequirement:
    """One template part at the chosen parameters. quantity already includes the multiplier."""

    key: str
    name: str
    category: str
    kind: str
    allowed_types: tuple[str, ...]
    thickness_mm: int
    length_mm: int
    width_mm: int
    quantity: int
    grain_along_length: bool
    min_condition: str

    @property
    def group_key(self) -> tuple[str, int, tuple[str, ...]]:
        """Parts with the same category, thickness and allowed types share listings (E12)."""
        return (self.category, self.thickness_mm, tuple(sorted(self.allowed_types)))


class ParameterError(ValueError):
    """The requested parameters or quantity are not allowed. problems holds one entry per issue."""

    def __init__(self, problems: list[dict[str, Any]]):
        self.problems = problems
        super().__init__("; ".join(p["message"] for p in problems))


def resolve_params(defs: Sequence[ParameterDef], given: Mapping[str, Any] | None) -> dict[str, int]:
    """Fill missing values with defaults and check each one. Unknown keys are an error."""
    given = dict(given or {})
    problems: list[dict[str, Any]] = []
    known = {d.key for d in defs}
    for key in sorted(set(given) - known):
        problems.append({"key": key, "message": f"{key} is not a parameter of this template"})
    out: dict[str, int] = {}
    for d in defs:
        raw = given.get(d.key, d.default)
        rule = {"key": d.key, "value": raw, "min": d.min, "max": d.max, "step": d.step}
        if isinstance(raw, bool) or not isinstance(raw, int | float) or (isinstance(raw, float)
                                                                         and not raw.is_integer()):
            problems.append({**rule, "message": f"{d.label} ({d.key}) must be a whole number of {d.unit}"})
            continue
        value = int(raw)
        if not d.min <= value <= d.max:
            problems.append({**rule, "message": f"{d.label} ({d.key}) must be between {d.min} and {d.max} "
                                                f"{d.unit}; got {value}"})
        elif (value - d.min) % d.step:
            problems.append({**rule, "message": f"{d.label} ({d.key}) must go up in steps of {d.step} {d.unit} "
                                                f"from {d.min}; got {value}"})
        else:
            out[d.key] = value
    if problems:
        raise ParameterError(problems)
    return out


def check_quantity(quantity: Any) -> int:
    if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= MAX_QUANTITY:
        raise ParameterError([{"key": "quantity", "value": quantity, "min": 1, "max": MAX_QUANTITY,
                               "message": f"Quantity must be a whole number from 1 to {MAX_QUANTITY}"}])
    return quantity


def generate_parts(defs: Sequence[ParameterDef], parts: Sequence[PartDef], given: Mapping[str, Any] | None,
                   quantity: int = 1) -> tuple[dict[str, int], list[PartRequirement]]:
    """Return the checked parameters and every part sized in integer mm."""
    params = resolve_params(defs, given)
    n = check_quantity(quantity)
    out: list[PartRequirement] = []
    problems: list[dict[str, Any]] = []
    for p in parts:
        try:
            length, width = p.length.evaluate_mm(params), p.width.evaluate_mm(params)
        except FormulaError as exc:  # the validator checks the corners, so this is a safety net
            problems.append({"key": p.key, "message": f"Part {p.name}: {exc}"})
            continue
        out.append(PartRequirement(
            key=p.key, name=p.name, category=p.category, kind=p.kind, allowed_types=p.allowed_types,
            thickness_mm=p.thickness_mm, length_mm=length, width_mm=width, quantity=p.quantity * n,
            grain_along_length=p.grain_along_length, min_condition=p.min_condition,
        ))
    if problems:
        raise ParameterError(problems)
    return params, out


def part_def(key: str, name: str, category: str, kind: str, allowed_types: Sequence[str], thickness_mm: int,
             length: str | int, width: str | int, parameter_keys: set[str], quantity: int = 1,
             grain_along_length: bool = False, min_condition: str = "C") -> PartDef:
    """Build a PartDef, compiling both formulas against the template's parameter keys."""
    return PartDef(key=key, name=name, category=category, kind=kind, allowed_types=tuple(allowed_types),
                   thickness_mm=thickness_mm, length=compile_formula(length, parameter_keys),
                   width=compile_formula(width, parameter_keys), quantity=quantity,
                   grain_along_length=grain_along_length, min_condition=min_condition)
