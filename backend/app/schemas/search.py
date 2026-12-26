"""Public marketplace search and listing detail (task 2.3)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import Page
from app.schemas.images import ImageOut
from app.schemas.listings import Grade, MaterialTypeBrief

SearchSort = Literal["best_match", "newest", "price_asc", "price_desc", "nearest"]
OriginSource = Literal["query", "buyer_pin"]

DISTANCE_NOTE = "Straight-line distance; the road distance is longer (O4)."


class SearchParams(BaseModel):
    """Query parameters for GET /listings. Every filter is optional and they combine with AND.
    Repeat a list parameter to match any of its values: ?grade=A&grade=B."""

    model_config = ConfigDict(extra="forbid")

    q: str | None = Field(default=None, max_length=100,
                          description="Words in the title, description, colour, finish or material name; "
                                      "each word also matches as a prefix (ply finds plywood)")
    category: list[str] = Field(default_factory=list, description="Material category slugs")
    material_type_id: list[int] = Field(default_factory=list)
    min_price: int | None = Field(default=None, ge=0, description="Rupees per unit")
    max_price: int | None = Field(default=None, ge=0)
    thickness_mm: int | None = Field(default=None, gt=0, le=500,
                                     description="Matches within the thickness_tolerance_mm setting (D1)")
    min_length_mm: int | None = Field(default=None, gt=0, le=10_000,
                                      description="The piece fits either way round")
    min_width_mm: int | None = Field(default=None, gt=0, le=10_000)
    grade: list[Grade] = Field(default_factory=list, description="Condition: A, B or C (E13)")
    colour: str | None = Field(default=None, max_length=40, description="Contains, any case")
    finish: str | None = Field(default=None, max_length=40, description="Contains, any case")
    delivery_available: bool | None = None
    in_stock: bool = Field(default=True, description="false also shows sold-out listings")
    lat: float | None = Field(default=None, ge=-90, le=90,
                              description="Distance origin. Without lat/lng the signed-in buyer's pin is used")
    lng: float | None = Field(default=None, ge=-180, le=180)
    radius_km: float | None = Field(default=None, gt=0, le=500, description="Needs an origin")
    sort: SearchSort = Field(default="best_match",
                             description="best_match: text rank, then nearest, then newest. nearest needs an origin")
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _check(self) -> "SearchParams":
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Give both lat and lng, or neither")
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("min_price must not exceed max_price")
        if self.q is not None:
            self.q = " ".join(self.q.split()) or None
        return self


class SellerBrief(BaseModel):
    id: int
    business_name: str
    city: str | None


class ListingCard(BaseModel):
    id: int
    title: str
    material_type: MaterialTypeBrief
    length_mm: int
    width_mm: int
    thickness_mm: int
    grade: Grade
    colour: str | None
    finish: str | None
    price: int = Field(description="Rupees per unit")
    quantity: int
    in_stock: bool
    delivery_available: bool
    image: ImageOut | None = Field(description="The primary photo")
    seller: SellerBrief
    distance_km: float | None = Field(description="Straight-line, when an origin is known (O4)")
    published_at: datetime | None


class ListingSearchPage(Page[ListingCard]):
    origin: OriginSource | None = Field(description="Where distances are measured from, if anywhere")
    distance_note: str | None


class SellerCard(SellerBrief):
    offers_delivery: bool
    delivery_radius_km: int | None
    delivery_base_fee: int | None
    delivery_fee_per_km: int | None
    active_listings: int
    member_since: datetime
    rating_avg: float | None = Field(default=None, description="From reviews of completed material orders")
    rating_count: int = 0


class ListingDetail(BaseModel):
    id: int
    title: str
    description: str | None
    material_type: MaterialTypeBrief
    length_mm: int
    width_mm: int
    thickness_mm: int
    grade: Grade
    colour: str | None
    finish: str | None
    price: int
    quantity: int
    in_stock: bool
    status: str
    weight_kg: float | None = Field(description="Per unit (O6)")
    delivery_available: bool
    images: list[ImageOut]
    seller: SellerCard
    distance_km: float | None
    origin: OriginSource | None
    distance_note: str | None
    within_delivery_radius: bool | None = Field(
        description="Seller delivers and the origin is inside the seller's radius; null when unknown")
    is_own: bool
    published_at: datetime | None
