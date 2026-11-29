"""Commission jobs from acceptance onwards (tasks 6.3 and 6.4, section 9).

Accepting a quote turns it into a job with one state. The job keeps the agreed total, the
leg-2 method and the offcut consent from the quote; payments are recorded, never processed
(C7). Contact numbers and the workshop pin are shown to both sides from acceptance (C40).
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.geo import Pin
from app.models.enums import HANDOVER_KINDS, JOB_STATUS
from app.schemas.orders import DeliveryMethod, OrderOut
from app.schemas.plans import AnyPlanResult
from app.schemas.requests import Leg2Method, RequestOut

JobStatus = Literal[JOB_STATUS]  # type: ignore[valid-type]
JobRole = Literal["customer", "crafting"]
HandoverKind = Literal[HANDOVER_KINDS]  # type: ignore[valid-type]
MAX_MONEY = 10_000_000


def _squash(v: str | None) -> str | None:
    return " ".join(v.split()) or None if v is not None else None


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


class JobPaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: Literal["advance", "final", "other"]
    amount: int
    recorded_by: int
    received_at: datetime
    note: str | None


class JobSettlementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    materials_spent: int
    refund_amount: int
    leftover_handling: str | None
    note: str
    recorded_by: int
    created_at: datetime


class JobHandoverOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: HandoverKind
    description: str
    note: str | None
    recorded_by: int
    handed_at: datetime


class JobDisputeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: Literal["open", "resolved"]
    reason: str
    raised_by: int
    outcome: Literal["completed", "cancelled", "settled"] | None
    resolution_note: str | None
    created_at: datetime
    resolved_at: datetime | None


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
    failed_order_ids: list[int] = Field(
        description="Linked orders that were rejected, cancelled or expired and wait for the customer to "
                    "re-source or cancel (T25)")
    paid_total: int = Field(description="Every payment recorded so far")
    payments: list[JobPaymentOut]
    settlement: JobSettlementOut | None = Field(description="Recorded when the job is cancelled (C42)")
    handovers: list[JobHandoverOut]
    dispute: JobDisputeOut | None = Field(description="The job's dispute, if it has one")
    agreed_date: date | None = Field(description="Started + timeline_days; set when work starts")
    started_at: datetime | None
    ready_at: datetime | None
    completed_at: datetime | None
    closed_at: datetime | None
    actions: list[str] = Field(description="What the viewer can do now; the server still checks each one")
    history: list[JobHistoryOut]
    created_at: datetime
    updated_at: datetime


class AcceptOut(BaseModel):
    job: JobOut
    request: RequestOut


# ---------- job actions (6.4) ----------

class NoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str | None = Field(default=None, max_length=500)

    @field_validator("note")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return _squash(v)


class CompleteIn(NoteIn):
    """The craftsman confirms the final payment. final_amount defaults to what is still
    owed (agreed total minus the payments recorded); 0 records no payment row."""

    final_amount: int | None = Field(default=None, ge=0, le=MAX_MONEY)


class CancelIn(BaseModel):
    """A cancellation settlement note covering material already bought (C42). No money moves
    through the platform; this records what the parties agreed."""

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=3, max_length=1000, description="Kept as the settlement note")
    materials_spent: int = Field(default=0, ge=0, le=MAX_MONEY, description="Rs already spent on material")
    refund_amount: int = Field(default=0, ge=0, le=MAX_MONEY,
                               description="Rs the craftsman gives back; at most what was paid")
    leftover_handling: str | None = Field(default=None, max_length=500,
                                          description="Who keeps the material bought so far (C18)")

    @field_validator("reason", "leftover_handling")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return _squash(v)

    @model_validator(mode="after")
    def _reason(self) -> "CancelIn":
        if self.reason is None or len(self.reason) < 3:
            raise ValueError("Give a reason of at least 3 characters")
        return self


class PaymentIn(BaseModel):
    """The craftsman records cash received (C7). The final payment is recorded by complete."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["advance", "other"]
    amount: int = Field(gt=0, le=MAX_MONEY)
    received_at: datetime | None = Field(default=None, description="Defaults to now; cannot be in the future")
    note: str | None = Field(default=None, max_length=500)


class HandoverIn(BaseModel):
    """material: the customer's own material reached the workshop (materials_pending or
    in_progress). piece: the finished piece was handed over or delivered (ready or completed).
    leftover: what happened to the offcuts (ready, completed, cancelled or settled)."""

    model_config = ConfigDict(extra="forbid")

    kind: HandoverKind
    description: str = Field(min_length=2, max_length=200)
    handed_at: datetime | None = Field(default=None, description="Defaults to now; cannot be in the future")
    note: str | None = Field(default=None, max_length=500)

    @field_validator("description")
    @classmethod
    def _text(cls, v: str) -> str:
        return _squash(v) or v


class ResourceLineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    listing_id: int
    quantity: int = Field(ge=1, le=10_000, description="Whole units")
    payer: Literal["craftsman", "customer"] = Field(
        default="craftsman", description="craftsman: as a marketplace line; customer: you pay (C33)")


class ResourceIn(AcceptIn):
    """Replaces the failed linked orders (T25). New listings are ordered at their current
    price and shipped to the workshop; with no lines, the material is covered another way
    (the craftsman's own stock or the customer's)."""

    lines: list[ResourceLineIn] = Field(default_factory=list, max_length=50)
