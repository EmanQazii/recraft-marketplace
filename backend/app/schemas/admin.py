from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.profiles import CraftsmanProfileOut, SellerProfileOut

ProfileKind = Literal["seller", "craftsman"]


class ReasonIn(BaseModel):
    """Body for reject, suspend and deactivate. The reason is shown to the user and logged."""

    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 3:
            raise ValueError("Reason is too short")
        return v


class NoteIn(BaseModel):
    """Optional note for approve, unsuspend and activate."""

    note: str | None = Field(default=None, max_length=500)


class OwnerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    phone: str
    is_active: bool


class ApprovalItemOut(BaseModel):
    kind: ProfileKind
    profile_id: int
    name: str = Field(description="Business name (seller) or display name (craftsman)")
    status: str
    city: str | None = None
    submitted_at: datetime | None = None
    user_id: int
    user_email: str
    user_full_name: str


class AdminProfileOut(BaseModel):
    kind: ProfileKind
    owner: OwnerOut
    profile: SellerProfileOut | CraftsmanProfileOut
    portfolio_item_count: int = Field(default=0, description="Craftsman only")


class AdminLogOut(BaseModel):
    id: int
    admin_id: int
    admin_email: str
    action: str
    entity_type: str
    entity_id: int | None
    note: str | None
    data: dict | None
    created_at: datetime


class AdminUserOut(BaseModel):
    id: int
    email: str
    full_name: str
    phone: str
    is_admin: bool
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None
    seller_status: str | None
    craftsman_status: str | None


class SettingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    value: Any
    description: str | None
    updated_at: datetime


class SettingIn(BaseModel):
    value: Any = Field(description="Must have the same JSON type as the current value")
