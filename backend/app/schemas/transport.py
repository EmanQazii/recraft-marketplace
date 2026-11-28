"""Admin transport queue for platform-arranged orders (task 5.11, C43)."""

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.geo import Pin
from app.schemas.orders import OrderOut

TransportStatus = Literal["pending", "arranged", "in_transit", "delivered", "cancelled"]
_PHONE = re.compile(r"^\+?\d{10,15}$")


class TransportPartyOut(BaseModel):
    name: str
    phone: str


class TransportOut(BaseModel):
    order_id: int
    order_type: str
    order_status: str
    order_expires_at: datetime | None
    status: TransportStatus
    is_arranged: bool
    provider: TransportPartyOut
    buyer: TransportPartyOut
    pickup_location: Pin | None = Field(description="The item's pin, else the provider's pin")
    dropoff_location: Pin | None
    dropoff_address: str | None
    distance_km: float | None
    weight_kg: float | None
    transport_class: str | None
    suggested_fee: int | None = Field(description="The formula estimate stored at placement (5.3)")
    delivery_fee: int = Field(description="The fee on the order now")
    final_fee: int | None
    transporter_name: str | None
    transporter_phone: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class TransportEstimateOut(BaseModel):
    transport_class: str | None
    fee: int | None
    reason: str
    breakdown: dict[str, int]


class TransportDetailOut(TransportOut):
    estimate_now: TransportEstimateOut = Field(description="The formula under today's settings")
    order: OrderOut


class TransportUpdateIn(BaseModel):
    """Every field is optional; send what changed.

    final_fee: only while the order is placed. A fee different from the order's current fee
    moves it to fee_revised and the buyer has fee_revision_hold_hours to accept (C43, O3).
    status: pending -> arranged (needs the transporter's name and phone, and a confirmed
    order) -> in_transit -> delivered. arranged can go back to pending while the order is
    still confirmed. cancelled is set automatically when the order closes.
    """

    model_config = ConfigDict(extra="forbid")

    final_fee: int | None = Field(default=None, ge=0, le=1_000_000)
    status: Literal["pending", "arranged", "in_transit", "delivered"] | None = None
    transporter_name: str | None = Field(default=None, max_length=120)
    transporter_phone: str | None = None
    notes: str | None = Field(default=None, max_length=1000)
    note: str | None = Field(default=None, max_length=500, description="Shown to the buyer with a new fee")

    @field_validator("transporter_name", "notes", "note")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return " ".join(v.split()) or None if v is not None else None

    @field_validator("transporter_phone")
    @classmethod
    def _phone(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = re.sub(r"[\s-]", "", v)
        if not _PHONE.match(v):
            raise ValueError("Phone must be 10 to 15 digits, optionally starting with +")
        return v

    @model_validator(mode="after")
    def _something(self) -> "TransportUpdateIn":
        if not self.model_fields_set - {"note"}:
            raise ValueError("Send at least one of final_fee, status, transporter_name, transporter_phone or notes")
        return self
