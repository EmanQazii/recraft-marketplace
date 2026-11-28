"""Templates read API (task 2.7), admin template publishing and the price-baseline editor."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import BASELINE_UNITS, DIFFICULTY, TEMPLATE_STATUS

Difficulty = Literal[DIFFICULTY]  # type: ignore[valid-type]
TemplateStatus = Literal[TEMPLATE_STATUS]  # type: ignore[valid-type]
BaselineUnit = Literal[BASELINE_UNITS]  # type: ignore[valid-type]

ESTIMATE_NOTE = "Estimated new-purchase price, not yet checked against shop prices."


class TemplateCategoryOut(BaseModel):
    """Project category; also the craftsman skill list (C10)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str


class ProjectParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: str | None = Field(default=None, max_length=100, description="Text in the slug, title, description or tags")
    category: list[str] = Field(default_factory=list, description="Template category slugs")
    difficulty: list[Difficulty] = Field(default_factory=list)
    tag: str | None = Field(default=None, max_length=30)
    max_hours: float | None = Field(default=None, gt=0)
    sort: Literal["title", "newest", "quickest"] = "title"
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class ParameterOut(BaseModel):
    key: str
    label: str
    unit: str = "mm"
    min: int
    default: int
    max: int
    step: int


class ProjectCard(BaseModel):
    id: int
    slug: str
    title: str
    category: TemplateCategoryOut
    difficulty: Difficulty
    est_hours: float | None
    tags: list[str]
    cover_image_url: str | None
    cover_is_illustration: bool = Field(description="Show an 'illustration' label when true")
    part_count: int


class PartOut(BaseModel):
    key: str
    name: str
    material_category: str = Field(description="Material category slug")
    material_category_name: str
    allowed_material_types: list[str] = Field(description="Material type slugs; empty means any type in the category")
    thickness_mm: int
    length_formula: str
    width_formula: str
    quantity: int
    grain_along_length: bool
    min_condition: str
    default_length_mm: int = Field(description="Length at the default parameters")
    default_width_mm: int = Field(description="Width at the default parameters")


class ExtraOut(BaseModel):
    name: str
    quantity: float
    notes: str | None
    unit: str | None
    est_unit_price: int | None = Field(description="From the price baseline; bought elsewhere (E9)")
    price_is_estimate: bool


class ProjectDetail(ProjectCard):
    description: str | None
    safety_note: str
    parameters: list[ParameterOut]
    parts: list[PartOut]
    steps: list[str]
    extras: list[ExtraOut]
    estimate_note: str | None = Field(description="Shown under extras while any price is an estimate")


class AdminTemplateOut(ProjectCard):
    status: TemplateStatus
    source_hash: str | None
    updated_at: datetime


class AdminTemplateDetail(ProjectDetail):
    status: TemplateStatus
    source_hash: str | None
    updated_at: datetime


# ---------- price baseline ----------

class PriceBaselineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    name: str
    material_type_id: int | None
    thickness_mm: int | None
    unit: str
    unit_price: int
    sheet_length_mm: int | None
    sheet_width_mm: int | None
    is_verified: bool
    source: str | None
    verified_at: datetime | None
    updated_at: datetime


class _BaselineFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=3, max_length=120)
    material_type_id: int | None = None
    thickness_mm: int | None = Field(default=None, gt=0, le=200)
    unit: BaselineUnit | None = None
    unit_price: int | None = Field(default=None, ge=0, le=10_000_000)
    sheet_length_mm: int | None = Field(default=None, gt=0, le=10_000)
    sheet_width_mm: int | None = Field(default=None, gt=0, le=10_000)
    source: str | None = Field(default=None, max_length=300, description="Shop name and date, for example")
    is_verified: bool | None = None


class PriceBaselineCreate(_BaselineFields):
    key: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)
    name: str = Field(min_length=3, max_length=120)
    unit: BaselineUnit
    unit_price: int = Field(ge=0, le=10_000_000)

    @model_validator(mode="after")
    def _sheet(self):
        if (self.sheet_length_mm is None) != (self.sheet_width_mm is None):
            raise ValueError("sheet_length_mm and sheet_width_mm go together")
        return self


class PriceBaselineUpdate(_BaselineFields):
    """Only the fields sent are changed. A new unit_price clears is_verified unless the same
    request sets is_verified true, so an edited price is never shown as checked by mistake."""
