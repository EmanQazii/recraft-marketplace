from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr, field_validator, model_validator

from app.core.errors import AppError
from app.core.geo import Pin
from app.schemas.images import ImageOut
from app.services.units import to_mm

Grade = Literal["A", "B", "C"]
ListingStatus = Literal["draft", "pending_review", "active", "rejected", "sold_out", "archived"]
SizeUnit = Literal["mm", "cm", "in", "ft"]
ThicknessUnit = Literal["mm", "in"]

MAX_SIDE_MM = 10_000
MAX_THICKNESS_MM = 500


def _clean(v: str | None) -> str | None:
    if v is None:
        return None
    v = " ".join(v.split())
    return v or None


class ListingIn(BaseModel):
    """Create or replace a listing. Every field is entered by the seller (D2, C29).

    Sizes accept mm, cm, inches or feet through size_unit (thickness: mm or inches), and a
    value may carry its own unit: "8 ft", "3/4 in", "18mm", "4' 6\"". The server converts
    everything to integer mm (task 1.3) and returns only *_mm fields.
    """

    material_type_id: int
    title: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    length: float | str = Field(description="Grain runs along the length (E4)", examples=[2440, "8 ft"])
    width: float | str = Field(examples=[1220, "4 ft"])
    thickness: float | str = Field(examples=[18, "3/4 in"])
    size_unit: SizeUnit = "mm"
    thickness_unit: ThicknessUnit = "mm"
    quantity: int = Field(ge=1, le=10_000)
    grade: Grade = Field(description="A as new, B light marks, C visible wear (E13)")
    colour: str | None = Field(default=None, max_length=40)
    finish: str | None = Field(default=None, max_length=40)
    price: int = Field(ge=0, le=10_000_000, description="Rupees per unit")
    weight_override_kg: float | None = Field(default=None, gt=0, le=10_000)
    delivery_available: bool | None = Field(
        default=None, description="Defaults to the seller profile's offers_delivery")

    _mm: dict[str, int] = PrivateAttr(default_factory=dict)  # filled by _sizes below

    @property
    def length_mm(self) -> int:
        return self._mm["length"]

    @property
    def width_mm(self) -> int:
        return self._mm["width"]

    @property
    def thickness_mm(self) -> int:
        return self._mm["thickness"]

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        v = _clean(v) or ""
        if len(v) < 3:
            raise ValueError("Title is too short")
        return v

    @field_validator("description", "colour", "finish")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return _clean(v)

    @model_validator(mode="after")
    def _sizes(self) -> "ListingIn":
        out = {}
        for name, unit, top in (("length", self.size_unit, MAX_SIDE_MM), ("width", self.size_unit, MAX_SIDE_MM),
                                ("thickness", self.thickness_unit, MAX_THICKNESS_MM)):
            try:
                mm = to_mm(getattr(self, name), unit)
            except AppError as exc:
                raise ValueError(f"{name}: {exc.details['reason']}") from None
            if mm > top:
                raise ValueError(f"{name} is {mm} mm; the most allowed is {top} mm")
            out[name] = mm
        self._mm = out
        return self


class MaterialTypeBrief(BaseModel):
    id: int
    slug: str
    name: str
    category_slug: str
    has_grain: bool


class ListingOut(BaseModel):
    id: int
    seller_id: int
    material_type: MaterialTypeBrief
    title: str
    description: str | None
    length_mm: int
    width_mm: int
    thickness_mm: int
    quantity: int
    grade: Grade
    colour: str | None
    finish: str | None
    price: int
    weight_override_kg: float | None
    weight_kg: float | None = Field(description="Per unit: the seller override, else size x density (O6)")
    delivery_available: bool
    location: Pin | None
    status: ListingStatus
    rejection_reason: str | None
    submitted_at: datetime | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
    images: list[ImageOut]
    missing_for_submit: list[str] = Field(description="What must be added before submit; empty when ready")
    allowed_actions: list[str] = Field(description="Seller actions valid in the current status")


class MaterialCategoryOut(BaseModel):
    id: int
    slug: str
    name: str
    kind: str
    types: list["MaterialTypeOut"]


class MaterialTypeOut(BaseModel):
    id: int
    slug: str
    name: str
    density_kg_m3: int | None
    has_grain: bool
