"""Craftsman layer (phase 12): portfolio (3.7), directory and public profile (3.8), services
and labour rates (3.9), and portfolio moderation for the admin dashboard."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import MODERATION_STATUS
from app.schemas.images import ImageOut
from app.schemas.search import OriginSource
from app.schemas.templates import TemplateCategoryOut

ModerationStatus = Literal[MODERATION_STATUS]  # type: ignore[valid-type]
DirectorySort = Literal["best_match", "nearest", "rating"]

RATE_NOTE = "Estimate at the project's default sizes. The craftsman confirms the fee in a quote (C15)."


def _clean(v: str) -> str:
    return " ".join(v.split())


# ---------- portfolio ----------

class PortfolioItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    category_id: int | None = Field(default=None, description="A template category (C10)")

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        v = _clean(v)
        if len(v) < 2:
            raise ValueError("Title is too short")
        return v


class PortfolioItemOut(BaseModel):
    """The owner's view: every status, with the rejection reason."""

    id: int
    title: str
    description: str | None
    category: TemplateCategoryOut | None
    status: ModerationStatus
    rejection_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    images: list[ImageOut]


class PublicPortfolioItem(BaseModel):
    id: int
    title: str
    description: str | None
    category: TemplateCategoryOut | None
    images: list[ImageOut]


# ---------- services and rates ----------

class ServiceOfferIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    category_id: int | None = None
    service_type: Literal["workshop"] = Field(default="workshop",
                                              description="Only workshop-built work is offered for now")
    base_price: int | None = Field(default=None, ge=0, le=10_000_000, description="Starting price, Rs")
    is_active: bool = True

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        return _clean(v)


class ServicesIn(BaseModel):
    """The full list: it replaces what was there before."""

    model_config = ConfigDict(extra="forbid")

    services: list[ServiceOfferIn] = Field(max_length=20)


class ServiceOfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    category_id: int | None
    service_type: str
    base_price: int | None
    is_active: bool


class RateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    template_slug: str = Field(min_length=1, max_length=80)
    labour_fee: int = Field(ge=0, le=10_000_000, description="Rs, at the template's default sizes")
    notes: str | None = Field(default=None, max_length=300)


class RatesIn(BaseModel):
    """The full list: it replaces what was there before. One rate per template (C15)."""

    model_config = ConfigDict(extra="forbid")

    rates: list[RateIn] = Field(max_length=100)

    @field_validator("rates")
    @classmethod
    def _unique(cls, v: list[RateIn]) -> list[RateIn]:
        slugs = [r.template_slug for r in v]
        if len(slugs) != len(set(slugs)):
            raise ValueError("Each template may have only one rate")
        return v


class RateOut(BaseModel):
    template_id: int
    template_slug: str
    template_title: str
    labour_fee: int
    notes: str | None
    note: str = Field(default=RATE_NOTE, description="Rates are estimates until confirmed in a quote")


class RatesOut(BaseModel):
    rates: list[RateOut]


class ServicesOut(BaseModel):
    services: list[ServiceOfferOut]


# ---------- directory and public profile ----------

class DirectoryParams(BaseModel):
    """Query parameters for GET /craftsmen. Only approved, unsuspended craftsmen appear."""

    model_config = ConfigDict(extra="forbid")

    q: str | None = Field(default=None, max_length=100, description="Words in the display name or bio")
    skill: list[str] = Field(default_factory=list, description="Template category slugs; matches any")
    template: str | None = Field(default=None, max_length=80,
                                 description="Rank for this project: its category is the skill to match, "
                                             "and each craftsman's labour rate for it is shown")
    lat: float | None = Field(default=None, ge=-90, le=90,
                              description="Distance origin. Without lat/lng the signed-in user's pin is used")
    lng: float | None = Field(default=None, ge=-180, le=180)
    radius_km: float | None = Field(default=None, gt=0, le=500, description="Needs an origin")
    min_rating: float | None = Field(default=None, ge=0, le=5)
    available: bool | None = Field(default=None, description="true: only craftsmen taking work now")
    sort: DirectorySort = Field(default="best_match",
                                description="best_match: skill match, then distance, then rating, then "
                                            "availability (C10). nearest needs an origin")
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _check(self) -> "DirectoryParams":
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Give both lat and lng, or neither")
        if self.q is not None:
            self.q = _clean(self.q) or None
        return self


class CraftsmanCard(BaseModel):
    id: int
    display_name: str
    city: str | None
    years_experience: int | None
    is_available: bool
    skills: list[TemplateCategoryOut]
    rating_avg: float | None
    rating_count: int
    distance_km: float | None = Field(description="Straight-line estimate, when an origin is known (O4)")
    offers_delivery: bool
    skill_match: int = Field(description="How many of the wanted skills (template category or skill filter) "
                                         "this craftsman has")
    labour_fee: int | None = Field(default=None, description="Their rate for the template, if asked and set")
    cover: ImageOut | None = Field(description="Primary photo of their newest approved portfolio item")


class DirectoryPage(BaseModel):
    items: list[CraftsmanCard]
    total: int
    limit: int
    offset: int
    origin: OriginSource | None = Field(description="Where distances are measured from, if anywhere")
    distance_note: str | None
    template: TemplateCategoryOut | None = Field(default=None, description="The skill the ranking matched")
    rate_note: str = RATE_NOTE


class CraftsmanPublic(CraftsmanCard):
    """GET /craftsmen/{id}. The workshop pin itself is never shown, only the distance."""

    bio: str | None
    delivery_radius_km: int | None
    delivery_base_fee: int | None
    delivery_fee_per_km: int | None
    member_since: datetime
    portfolio: list[PublicPortfolioItem]
    services: list[ServiceOfferOut]
    rates: list[RateOut]


# ---------- admin ----------

class PortfolioCraftsmanBrief(BaseModel):
    id: int
    display_name: str
    status: str
    user_id: int
    user_email: str


class AdminPortfolioOut(BaseModel):
    item: PortfolioItemOut
    craftsman: PortfolioCraftsmanBrief
