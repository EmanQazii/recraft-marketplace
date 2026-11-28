from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.core.geo import Pin


class DeliverySettings(BaseModel):
    """One delivery-settings structure for sellers and craftsmen (C2)."""

    offers_delivery: bool = False
    delivery_radius_km: int | None = Field(default=None, gt=0, le=500)
    delivery_base_fee: int | None = Field(default=None, ge=0)
    delivery_fee_per_km: int | None = Field(default=None, ge=0)


class _ProfileIn(DeliverySettings):
    location: Pin | None = Field(default=None, description="Pickup pin (seller) or workshop pin (craftsman)")
    address_text: str | None = Field(default=None, max_length=300)
    city: str | None = Field(default=None, max_length=80)


class SellerProfileIn(_ProfileIn):
    business_name: str = Field(min_length=2, max_length=120)

    @field_validator("business_name")
    @classmethod
    def _strip(cls, v: str) -> str:
        return " ".join(v.split())


class CraftsmanProfileIn(_ProfileIn):
    display_name: str = Field(min_length=2, max_length=120)
    bio: str | None = Field(default=None, max_length=1000)
    years_experience: int | None = Field(default=None, ge=0, le=80)
    is_available: bool = True
    skill_category_ids: list[int] = Field(default_factory=list, max_length=20,
                                          description="Template category ids (C10)")

    @field_validator("display_name")
    @classmethod
    def _strip(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("skill_category_ids")
    @classmethod
    def _unique(cls, v: list[int]) -> list[int]:
        return sorted(set(v))


class _ProfileOut(DeliverySettings):
    id: int
    status: str
    location: Pin | None = None
    address_text: str | None = None
    city: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
    rejection_reason: str | None = None
    suspended_reason: str | None = None
    missing_for_approval: list[str] = Field(
        default_factory=list, description="What still blocks submission; empty when ready"
    )


class SellerProfileOut(_ProfileOut):
    business_name: str


class CraftsmanProfileOut(_ProfileOut):
    display_name: str
    bio: str | None = None
    years_experience: int | None = None
    is_available: bool
    skill_category_ids: list[int] = []
    rating_avg: float | None = None
    rating_count: int = 0


class FeatureOut(BaseModel):
    allowed: bool
    reason: str | None = Field(default=None, description="One-line reason when the feature is locked")


class ProfileCapOut(BaseModel):
    profile_id: int | None
    status: str | None = Field(description="null, draft, pending, approved, rejected or suspended")
    active: bool = Field(description="May start new work")


class CapabilitiesOut(BaseModel):
    is_admin: bool
    seller: ProfileCapOut
    craftsman: ProfileCapOut
    features: dict[str, FeatureOut]
    activity_chips: list[str]
    studio_chips: list[str]
