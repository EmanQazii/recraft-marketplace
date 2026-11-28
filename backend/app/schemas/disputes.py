"""Admin dispute queue (task 5.10, C32). One shared table for orders and jobs; job disputes
arrive with the job lifecycle (phase 19) and use the same queue."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.orders import OrderOut

DisputeStatus = Literal["open", "resolved"]
DisputeOutcome = Literal["completed", "cancelled", "settled"]
DisputeSubject = Literal["order", "job"]


class PartyOut(BaseModel):
    user_id: int
    name: str
    phone: str
    role: Literal["buyer", "provider", "customer", "craftsman"]


class DisputeOrderSummaryOut(BaseModel):
    id: int
    order_type: str
    status: str
    delivery_method: str
    total: int
    provider_name: str
    buyer_name: str
    completed_at: datetime | None


class DisputeOut(BaseModel):
    id: int
    subject: DisputeSubject
    order_id: int | None
    job_id: int | None
    status: DisputeStatus
    reason: str
    raised_by: PartyOut
    other_party: PartyOut
    outcome: DisputeOutcome | None
    resolution_note: str | None
    restore_stock: bool
    resolved_by: int | None
    created_at: datetime
    resolved_at: datetime | None
    order: DisputeOrderSummaryOut | None


class DisputeDetailOut(DisputeOut):
    """The order with its full status history, the evidence the admin decides from."""

    order_detail: OrderOut | None


class DisputeResolveIn(BaseModel):
    """completed: the work stands. cancelled: the order is called off; set restore_stock to put
    the items back on sale. settled: the parties agreed something else, described in note.
    No money moves through the platform (C7)."""

    model_config = ConfigDict(extra="forbid")

    outcome: DisputeOutcome
    note: str = Field(min_length=3, max_length=1000, description="Shown to both parties and logged")
    restore_stock: bool = Field(default=False, description="cancelled only")

    @field_validator("note")
    @classmethod
    def _note(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 3:
            raise ValueError("Note is too short")
        return v

    @model_validator(mode="after")
    def _restore_only_on_cancel(self) -> "DisputeResolveIn":
        if self.restore_stock and self.outcome != "cancelled":
            raise ValueError("restore_stock is only for the cancelled outcome")
        return self
