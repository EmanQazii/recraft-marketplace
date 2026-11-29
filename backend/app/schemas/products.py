"""Finished products (phase 13, UC-11, C8, C20): the craftsman's form and view, public search
and detail, and product moderation for the admin dashboard."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.geo import Pin
from app.models.enums import PRODUCT_STATUS
from app.schemas.common import Page
from app.schemas.craftsmen import PortfolioCraftsmanBrief
from app.schemas.images import ImageOut
from app.schemas.search import OriginSource
from app.schemas.templates import TemplateCategoryOut

ProductStatus = Literal[PRODUCT_STATUS]  # type: ignore[valid-type]
ProductSort = Literal["best_match", "newest", "price_asc", "price_desc", "nearest", "rating"]

SAFETY_NOTE = ("Handmade item for light household use. Check it before use and do not overload it. "
               "ReCraft does not certify the strength or safety of finished products.")
MAX_SIDE_MM = 3_000


def _clean(v: str | None) -> str | None:
    if v is None:
        return None
    v = " ".join(v.split())
    return v or None


class ProductIn(BaseModel):
    """Create or replace a product. Sizes are whole mm. Made-to-order work is a commission
    job, not a product (UC-11)."""

    model_config = ConfigDict(extra="forbid")

    category_id: int = Field(description="A template category on the product_category_whitelist setting (C20)")
    title: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    price: int = Field(ge=0, le=10_000_000, description="Rupees per item")
    quantity: int = Field(ge=1, le=1_000, description="Items ready to sell")
    length_mm: int | None = Field(default=None, gt=0, le=MAX_SIDE_MM)
    width_mm: int | None = Field(default=None, gt=0, le=MAX_SIDE_MM)
    height_mm: int | None = Field(default=None, gt=0, le=MAX_SIDE_MM)
    weight_kg: float | None = Field(default=None, gt=0, le=500)
    delivery_available: bool | None = Field(
        default=None, description="Defaults to the craftsman profile's offers_delivery")

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        v = _clean(v) or ""
        if len(v) < 3:
            raise ValueError("Title is too short")
        return v

    @field_validator("description")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return _clean(v)


class RestockIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: int = Field(ge=1, le=1_000, description="The new number of items ready to sell")


# ---------- reclaimed-material tag (task 7.2, C19) ----------

MAX_SOURCES = 5
SourceKind = Literal["listing", "order", "job"]
RECLAIMED_NOTE = ("Verified sources were bought through ReCraft in a completed order. Kilograms are estimated "
                  "from the material's size and density.")


class SourceIn(BaseModel):
    """Exactly one of listing_id (the material it came from), order_id (a material order you
    bought) or job_id (a completed job of yours, for its offcuts)."""

    model_config = ConfigDict(extra="forbid")

    listing_id: int | None = Field(default=None, ge=1)
    order_id: int | None = Field(default=None, ge=1)
    job_id: int | None = Field(default=None, ge=1)
    note: str | None = Field(default=None, max_length=200)

    @field_validator("note")
    @classmethod
    def _note(cls, v: str | None) -> str | None:
        return _clean(v)

    @model_validator(mode="after")
    def _one(self) -> "SourceIn":
        if sum(x is not None for x in (self.listing_id, self.order_id, self.job_id)) != 1:
            raise ValueError("Give exactly one of listing_id, order_id or job_id")
        return self

    def key(self) -> tuple[str, int]:
        kind = "listing" if self.listing_id else "order" if self.order_id else "job"
        return kind, self.listing_id or self.order_id or self.job_id  # type: ignore[return-value]


class SourcesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sources: list[SourceIn] = Field(max_length=MAX_SOURCES, description="Replaces every source; empty removes the tag")

    @model_validator(mode="after")
    def _unique(self) -> "SourcesIn":
        keys = [s.key() for s in self.sources]
        if len(keys) != len(set(keys)):
            raise ValueError("Each source can be linked once")
        return self


class SourcePublicOut(BaseModel):
    kind: SourceKind
    title: str | None = Field(description="Null when the source no longer exists")
    listing_id: int | None
    verified: bool = Field(description="Bought through ReCraft in a completed order")
    weight_kg: float | None = Field(description="Material reused, from the weight formula")
    note: str | None


class SourceOut(SourcePublicOut):
    id: int
    order_id: int | None
    job_id: int | None


class ReclaimedPublicOut(BaseModel):
    """The "Made from reclaimed material" tag (C19)."""

    verified: bool = Field(description="At least one source is verified")
    reused_kg: float | None = Field(description="Sum over verified sources with a known weight")
    sources: list[SourcePublicOut]
    note: str = RECLAIMED_NOTE


class ReclaimedOut(ReclaimedPublicOut):
    sources: list[SourceOut]  # type: ignore[assignment]


class SourceOrderOption(BaseModel):
    order_id: int
    title: str
    status: str
    weight_kg: float | None
    job_id: int | None
    created_at: datetime


class SourceJobOption(BaseModel):
    job_id: int
    title: str
    completed_at: datetime | None


class SourceOptionsOut(BaseModel):
    """What the craftsman can link: their material orders (completed ones verify the tag) and
    their completed jobs. Listings are picked from search."""

    orders: list[SourceOrderOption]
    jobs: list[SourceJobOption]


class ProductOut(BaseModel):
    """The craftsman's own view (and the admin's): every status, the pin, the rejection reason."""

    id: int
    craftsman_id: int
    category: TemplateCategoryOut
    title: str
    description: str | None
    price: int
    quantity: int
    length_mm: int | None
    width_mm: int | None
    height_mm: int | None
    weight_kg: float | None
    delivery_available: bool
    location: Pin | None = Field(description="Copied from the workshop pin; never shown publicly")
    status: ProductStatus
    rejection_reason: str | None
    submitted_at: datetime | None
    reviewed_at: datetime | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
    images: list[ImageOut]
    missing_for_submit: list[str] = Field(description="What must be fixed before submit; empty when ready")
    allowed_actions: list[str] = Field(description="Craftsman actions valid in the current status")
    reclaimed: ReclaimedOut | None = Field(description="The reclaimed-material tag; null without sources")


# ---------- public ----------

class ProductSearchParams(BaseModel):
    """Query parameters for GET /products. Every filter is optional and they combine with AND."""

    model_config = ConfigDict(extra="forbid")

    q: str | None = Field(default=None, max_length=100,
                          description="Words in the title, description or category; each also matches as a prefix")
    category: list[str] = Field(default_factory=list, description="Template category slugs; matches any")
    craftsman_id: int | None = None
    min_price: int | None = Field(default=None, ge=0)
    max_price: int | None = Field(default=None, ge=0)
    delivery_available: bool | None = None
    in_stock: bool = Field(default=True, description="false also shows sold-out products")
    reclaimed: bool | None = Field(default=None, description="true: only products with the reclaimed tag")
    lat: float | None = Field(default=None, ge=-90, le=90,
                              description="Distance origin. Without lat/lng the signed-in user's pin is used")
    lng: float | None = Field(default=None, ge=-180, le=180)
    radius_km: float | None = Field(default=None, gt=0, le=500, description="Needs an origin")
    sort: ProductSort = Field(default="best_match",
                              description="best_match: text rank, then nearest, then newest. nearest needs an origin")
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _check(self) -> "ProductSearchParams":
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Give both lat and lng, or neither")
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("min_price must not exceed max_price")
        if self.q is not None:
            self.q = _clean(self.q)
        return self


class ProductCraftsmanBrief(BaseModel):
    id: int
    display_name: str
    city: str | None
    rating_avg: float | None
    rating_count: int


class ProductCard(BaseModel):
    id: int
    title: str
    category: TemplateCategoryOut
    price: int = Field(description="Rupees per item")
    quantity: int
    in_stock: bool
    length_mm: int | None
    width_mm: int | None
    height_mm: int | None
    delivery_available: bool
    rating_avg: float | None
    rating_count: int
    image: ImageOut | None = Field(description="The primary photo")
    craftsman: ProductCraftsmanBrief
    distance_km: float | None = Field(description="Straight-line, when an origin is known (O4)")
    published_at: datetime | None
    reclaimed: bool = Field(description="Shows the reclaimed-material tag")
    reclaimed_verified: bool


class ProductSearchPage(Page[ProductCard]):
    origin: OriginSource | None = Field(description="Where distances are measured from, if anywhere")
    distance_note: str | None
    safety_note: str = SAFETY_NOTE


class ProductCraftsmanCard(ProductCraftsmanBrief):
    offers_delivery: bool
    delivery_radius_km: int | None
    delivery_base_fee: int | None
    delivery_fee_per_km: int | None
    active_products: int
    member_since: datetime


class ProductDetail(BaseModel):
    id: int
    title: str
    description: str | None
    category: TemplateCategoryOut
    price: int
    quantity: int
    in_stock: bool
    status: ProductStatus
    length_mm: int | None
    width_mm: int | None
    height_mm: int | None
    weight_kg: float | None
    delivery_available: bool
    rating_avg: float | None
    rating_count: int
    images: list[ImageOut]
    craftsman: ProductCraftsmanCard
    distance_km: float | None
    origin: OriginSource | None
    distance_note: str | None
    within_delivery_radius: bool | None = Field(
        description="The craftsman delivers and the origin is inside their radius; null when unknown")
    is_own: bool
    reclaimed: ReclaimedPublicOut | None
    safety_note: str = SAFETY_NOTE
    published_at: datetime | None


# ---------- admin ----------

class AdminProductOut(BaseModel):
    product: ProductOut
    craftsman: PortfolioCraftsmanBrief
