"""Commission jobs from acceptance onwards (task 6.3, section 9).

Accepting a quote turns it into a job with one state. The job keeps the agreed total, the
leg-2 method and the offcut consent from the quote; payments are recorded, never processed
(C7). Contact numbers and the workshop pin are shown to both sides from acceptance (C40).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.geo import Pin
from app.models.enums import JOB_STATUS
from app.schemas.orders import DeliveryMethod, OrderOut
from app.schemas.plans import AnyPlanResult
from app.schemas.requests import Leg2Method, RequestOut

JobStatus = Literal[JOB_STATUS]  # type: ignore[valid-type]
JobRole = Literal["customer", "crafting"]


class AcceptIn(BaseModel):
    """How the linked material orders travel to the workshop (leg 1). Pickup means the
    craftsman collects from the seller."""

    model_config = ConfigDict(extra="forbid")

    delivery_method: DeliveryMethod = "pickup"
    delivery_by_seller: dict[int, DeliveryMethod] = Field(
        default_factory=dict, description="A different leg-1 method for some sellers, by seller id")
    note: str | None = Field(default=None, max_length=500, description="Copied to each linked order")


class JobPartyOut(BaseModel):
    user_id: int
    name: str
    phone: str | None = Field(description="Shown from acceptance (C40)")


class WorkshopOut(JobPartyOut):
    craftsman_id: int
    location: Pin | None
    address: str | None
    city: str | None


class JobHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status: str | None
    to_status: str
    actor_type: str
    note: str | None
    created_at: datetime


class JobOut(BaseModel):
    id: int
    request_id: int
    quote_id: int
    title: str
    status: JobStatus
    my_role: Literal["customer", "craftsman", "admin"]
    agreed_total: int = Field(description="The accepted quote's total: labour + material estimate + leg 2")
    labour_fee: int
    material_estimate: int
    delivery_fee: int = Field(description="Leg 2 line (C28)")
    timeline_days: int
    leg2_method: Leg2Method
    offcut_relist_consent: bool
    advance_amount: int
    advance_received: bool
    final_received: bool
    plan_id: int | None = Field(description="The plan recomputed at the workshop on acceptance (C14)")
    plan: AnyPlanResult | None
    customer: JobPartyOut
    craftsman: WorkshopOut
    orders: list[OrderOut] = Field(description="Linked material orders to the workshop (leg 1)")
    history: list[JobHistoryOut]
    created_at: datetime
    updated_at: datetime


class AcceptOut(BaseModel):
    job: JobOut
    request: RequestOut
