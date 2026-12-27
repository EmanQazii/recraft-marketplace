"""Template YAML format and validation (P1.6, section 12).

One YAML file per template in backend/templates/. Example:

    slug: wall-shelf
    name: Floating wall shelf
    category: shelves                 # template category slug (also a craftsman skill, C10)
    skill: easy                       # easy | medium | hard
    hours: 2
    tags: [shelf, wall]
    description: ...
    safety_note: ...                  # optional; defaults to the "not yet reviewed" note (C20)
    cover_image: templates/x.jpg      # optional: a media key (served from /media) or a full URL
    cover_is_illustration: true       # AI or drawn illustration, labelled in the app
    parameters:
      - {key: W, label: Width, min: 400, default: 800, max: 1200, step: 50}
    parts:
      - key: board
        name: Shelf board
        material: sheet-boards        # material category slug
        allowed_types: [plywood, blockboard]   # empty or missing = any type in the category (E12)
        thickness_mm: 18
        length: W                     # formula (E8)
        width: D
        quantity: 1
        grain_along_length: true      # E4
        min_condition: B              # E13
    steps: [Cut the board to size, ...]
    extras:
      - {name: Wood screws, baseline: screws-pack, quantity: 1}

validate_spec checks the structure, that every formula parses and uses only parameters of
the template, that parameter ranges are consistent, and that every part has positive
dimensions at the default and at every corner of the parameter range. Reference checks
(category, material and baseline slugs) run when a Reference is given, which the loader
builds from the database.
"""

import itertools
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from app.engine.formula import FormulaError, compile_formula
from app.models.enums import DIFFICULTY, GRADES

DEFAULT_SAFETY_NOTE = "Not yet reviewed by a professional. Build at your own risk."
TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
MAX_CORNER_PARAMS = 10  # 2^10 corners at most

_SLUG = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
_KEY = r"^[A-Za-z_][A-Za-z0-9_]*$"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ParameterSpec(_Strict):
    key: str = Field(pattern=_KEY, max_length=20)
    label: str = Field(min_length=1, max_length=60)
    unit: Literal["mm"] = "mm"
    min: int = Field(gt=0)
    default: int = Field(gt=0)
    max: int = Field(gt=0)
    step: int = Field(gt=0)

    @model_validator(mode="after")
    def _range(self):
        if not self.min <= self.default <= self.max:
            raise ValueError(f"{self.key}: needs min <= default <= max")
        for name, v in (("default", self.default), ("max", self.max)):
            if (v - self.min) % self.step:
                raise ValueError(f"{self.key}: {name} {v} is not min plus a whole number of steps")
        return self


class PartSpec(_Strict):
    key: str = Field(pattern=_KEY, max_length=40)
    name: str = Field(min_length=1, max_length=80)
    material: str = Field(pattern=_SLUG)
    allowed_types: list[str] = Field(default_factory=list)
    thickness_mm: int = Field(gt=0, le=200)
    length: str | int
    width: str | int
    quantity: int = Field(default=1, gt=0, le=100)
    grain_along_length: bool = False
    min_condition: Literal[GRADES] = "C"  # type: ignore[valid-type]

    @field_validator("length", "width")
    @classmethod
    def _as_text(cls, v: str | int) -> str:
        return str(v).strip()

    @field_validator("allowed_types")
    @classmethod
    def _types(cls, v: list[str]) -> list[str]:
        for t in v:
            if not re.match(_SLUG, t):
                raise ValueError(f"{t!r} is not a material type slug")
        if len(set(v)) != len(v):
            raise ValueError("allowed_types has duplicates")
        return v


class ExtraSpec(_Strict):
    name: str = Field(min_length=1, max_length=120)
    baseline: str | None = Field(default=None, max_length=80, description="price_baseline key")
    quantity: float = Field(default=1, gt=0, le=1000)
    notes: str | None = Field(default=None, max_length=300)


class TemplateSpec(_Strict):
    slug: str = Field(pattern=_SLUG, max_length=80)
    name: str = Field(min_length=3, max_length=120)
    category: str = Field(pattern=_SLUG, max_length=60)
    skill: Literal[DIFFICULTY] = "easy"  # type: ignore[valid-type]
    hours: float | None = Field(default=None, gt=0, le=999)
    tags: list[str] = Field(default_factory=list, max_length=12)
    description: str | None = Field(default=None, max_length=2000)
    safety_note: str = Field(default=DEFAULT_SAFETY_NOTE, min_length=10, max_length=1000)
    cover_image: str | None = Field(default=None, max_length=255)
    cover_is_illustration: bool = False
    parameters: list[ParameterSpec] = Field(min_length=1, max_length=MAX_CORNER_PARAMS)
    parts: list[PartSpec] = Field(min_length=1, max_length=40)
    steps: list[str] = Field(min_length=1, max_length=40)
    extras: list[ExtraSpec] = Field(default_factory=list, max_length=20)

    @field_validator("tags")
    @classmethod
    def _tags(cls, v: list[str]) -> list[str]:
        out = []
        for t in v:
            t = " ".join(str(t).lower().split())
            if not t or len(t) > 30:
                raise ValueError("each tag needs 1 to 30 characters")
            if t not in out:
                out.append(t)
        return out

    @field_validator("steps")
    @classmethod
    def _steps(cls, v: list[str]) -> list[str]:
        if any(not s.strip() for s in v):
            raise ValueError("steps cannot be empty")
        return [s.strip() for s in v]

    @property
    def defaults(self) -> dict[str, int]:
        return {p.key: p.default for p in self.parameters}


@dataclass
class Reference:
    """Slugs that exist in the database. The loader builds this; the offline validator skips it."""

    categories: set[str]
    materials: dict[str, set[str]]  # material category slug -> material type slugs
    baselines: set[str]


@dataclass
class CheckResult:
    path: Path | None
    slug: str | None = None
    spec: TemplateSpec | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def corner_points(spec: TemplateSpec) -> list[dict[str, int]]:
    """The default plus every min/max combination of the parameters."""
    keys = [p.key for p in spec.parameters]
    corners = [dict(zip(keys, combo, strict=True))
               for combo in itertools.product(*[(p.min, p.max) for p in spec.parameters])]
    return [spec.defaults, *corners]


def validate_spec(spec: TemplateSpec, ref: Reference | None = None) -> list[str]:
    errors: list[str] = []
    param_keys = {p.key for p in spec.parameters}
    if len(param_keys) != len(spec.parameters):
        errors.append("parameter keys must be unique")
    if len({p.key for p in spec.parts}) != len(spec.parts):
        errors.append("part keys must be unique")

    compiled = []
    for part in spec.parts:
        for dim in ("length", "width"):
            try:
                compiled.append((part, dim, compile_formula(getattr(part, dim), param_keys)))
            except FormulaError as exc:
                errors.append(f"part {part.key} {dim}: {exc}")

    if not errors:
        for point in corner_points(spec):
            for part, dim, f in compiled:
                try:
                    f.evaluate_mm(point)
                except FormulaError as exc:
                    errors.append(f"part {part.key} {dim} at {point}: {exc}")
        errors = list(dict.fromkeys(errors))  # one line per distinct problem

    if ref is not None:
        if spec.category not in ref.categories:
            errors.append(f"category {spec.category!r} does not exist")
        for part in spec.parts:
            types = ref.materials.get(part.material)
            if types is None:
                errors.append(f"part {part.key}: material category {part.material!r} does not exist")
                continue
            for t in part.allowed_types:
                if t not in types:
                    errors.append(f"part {part.key}: material type {t!r} is not in {part.material!r}")
        for extra in spec.extras:
            if extra.baseline and extra.baseline not in ref.baselines:
                errors.append(f"extra {extra.name!r}: price baseline {extra.baseline!r} does not exist")
    return errors


def _format_validation(exc: ValidationError) -> list[str]:
    out = []
    for e in exc.errors():
        loc = ".".join(str(x) for x in e["loc"])
        out.append(f"{loc}: {e['msg']}" if loc else e["msg"])
    return out


def check_data(data: Any, path: Path | None = None, ref: Reference | None = None) -> CheckResult:
    res = CheckResult(path=path)
    if not isinstance(data, dict):
        res.errors.append("the file must contain one YAML mapping")
        return res
    res.slug = data.get("slug") if isinstance(data.get("slug"), str) else None
    try:
        spec = TemplateSpec.model_validate(data)
    except ValidationError as exc:
        res.errors.extend(_format_validation(exc))
        return res
    res.spec = spec
    res.errors.extend(validate_spec(spec, ref))
    if path is not None and path.stem != spec.slug:
        res.errors.append(f"file name {path.name!r} must be {spec.slug}.yaml")
    return res


def check_file(path: Path, ref: Reference | None = None) -> CheckResult:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return CheckResult(path=path, errors=[f"cannot read YAML: {exc}"])
    return check_data(data, path, ref)


def template_files(directory: Path = TEMPLATES_DIR) -> list[Path]:
    return sorted(p for p in directory.glob("*.yaml") if not p.name.startswith("_"))


def check_directory(directory: Path = TEMPLATES_DIR, ref: Reference | None = None) -> list[CheckResult]:
    results = [check_file(p, ref) for p in template_files(directory)]
    seen: dict[str, Path] = {}
    for r in results:
        if r.slug and r.slug in seen:
            r.errors.append(f"slug {r.slug!r} is also used by {seen[r.slug].name}")
        elif r.slug:
            seen[r.slug] = r.path
    return results


__all__ = ["CheckResult", "Reference", "TemplateSpec", "check_data", "check_directory", "check_file",
           "corner_points", "template_files", "validate_spec"]
