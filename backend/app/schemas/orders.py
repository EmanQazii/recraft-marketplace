"""Order contract (task 5.1) and placement (5.2, UC-09). Material and product orders share one
shape: the provider is a seller for material orders and a craftsman for product orders, and
the payer is stored (C33). Money is whole rupees; distances are straight-line estimates (O4)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.geo import Pin
from app.models.enums import DELIVERY_METHODS, GRADES, ORDER_STATUS, ORDER_TYPES
from app.schemas.images import ImageOut

OrderStatus = Literal[ORDER_STATUS]  # type: ignore[valid-type]
OrderType = Literal[ORDER_TYPES]  # type: ignore[valid-type]
DeliveryMethod = Literal[DELIVERY_METHODS]  # type: ignore[valid-type]
Grade = Literal[GRADES]  # type: ignore[valid-type]
DeliveryStatus = Literal["pending", "confirmed", "out_for_delivery", "delivered", "on_hold", "cancelled"]
OrderRole = Literal["buying", "selling", "crafting"]

# Section 8: the delivery status is derived from the order status, never stored.
DELIVERY_STATUS: dict[str, str] = {
    "placed": "pending", "fee_revised": "pending", "confirmed": "confirmed", "ready": "confirmed",
    "out_for_delivery": "out_for_delivery", "completed": "delivered", "settled": "delivered",
    "disputed": "on_hold", "rejected": "cancelled", "cancelled": "cancelled", "expired": "cancelled",
}
PHONE_HIDDEN_NOTE = "Phone numbers are shared once the order is confirmed (D4). Use chat until then."


class ShipToIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    location: Pin | None = Field(default=None, description="Defaults to the plan's destination, then your saved pin")
    address: str | None = Field(default=None, max_length=300, description="Street, area and landmarks")

    @field_validator("address")
    @classmethod
    def _address(cls, v: str | None) -> str | None:
        return " ".join(v.split()) or None if v is not None else None


class PlaceOrderIn(BaseModel):
    """Exactly one of plan_id, listing_id or product_id.

    plan_id: a saved plan (POST /plans). It is recomputed against current stock and prices;
    if anything changed the answer is 409 STALE_PLAN with the updated plan (E5). One order is
    made per seller, all under one group.
    listing_id or product_id: one item, with quantity. Send expected_unit_price (the price you
    were shown) to be told if it changed.
    """

    model_config = ConfigDict(extra="forbid")

    plan_id: int | None = Field(default=None, ge=1)
    listing_id: int | None = Field(default=None, ge=1)
    product_id: int | None = Field(default=None, ge=1)
    quantity: int = Field(default=1, ge=1, le=1_000, description="Listing or product orders only")
    expected_unit_price: int | None = Field(default=None, ge=0)
    delivery_method: DeliveryMethod = "pickup"
    delivery_by_seller: dict[int, DeliveryMethod] = Field(
        default_factory=dict, description="Plan orders: a different method for some sellers, by seller id")
    ship_to: ShipToIn = Field(default_factory=ShipToIn)
    buyer_note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _one_source(self) -> "PlaceOrderIn":
        given = [k for k in ("plan_id", "listing_id", "product_id") if getattr(self, k) is not None]
        if len(given) != 1:
            raise ValueError("Give exactly one of plan_id, listing_id or product_id")
        if self.plan_id is not None and (self.quantity != 1 or self.expected_unit_price is not None):
            raise ValueError("quantity and expected_unit_price are for listing or product orders; "
                             "a plan carries its own quantities")
        if self.plan_id is None and self.delivery_by_seller:
            raise ValueError("delivery_by_seller is for plan orders")
        return self


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    listing_id: int | None
    product_id: int | None
    title: str
    quantity: int
    unit_price: int
    line_total: int
    length_mm: int | None
    width_mm: int | None
    thickness_mm: int | None
    grade: Grade | None
    photo: ImageOut | None = Field(default=None, description="The listing's or product's cover photo, if it has one")


class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status: OrderStatus | None
    to_status: OrderStatus
    actor_type: str
    note: str | None
    created_at: datetime


class ProviderOut(BaseModel):
    kind: Literal["seller", "craftsman"]
    id: int
    name: str
    city: str | None


class ContactOut(BaseModel):
    """The other party. phone is null until the order is confirmed (D4)."""

    name: str
    phone: str | None
    phone_visible: bool
    note: str | None


class DisputeBriefOut(BaseModel):
    """The order's dispute, if it has one (an order is disputed at most once, C32)."""

    id: int
    status: Literal["open", "resolved"]
    raised_by: Literal["buyer", "provider"]
    reason: str
    outcome: Literal["completed", "cancelled", "settled"] | None
    resolution_note: str | None
    restore_stock: bool
    created_at: datetime
    resolved_at: datetime | None


class OrderTransportOut(BaseModel):
    """Platform-arranged orders only (5.11). The transporter's phone is shown once the
    transport is arranged and the order is confirmed (D4)."""

    status: Literal["pending", "arranged", "in_transit", "delivered", "cancelled"]
    final_fee: int | None = Field(description="Set by the admin; null while the fee is pending")
    transporter_name: str | None
    transporter_phone: str | None


class OrderOut(BaseModel):
    id: int
    group_id: int | None
    order_type: OrderType
    status: OrderStatus
    delivery_status: DeliveryStatus = Field(description="Derived from status (section 8)")
    my_role: Literal["buyer", "provider", "workshop", "admin"] = Field(
        description="workshop: the craftsman of the job this order is linked to (read only)")
    provider: ProviderOut
    buyer_id: int
    payer_id: int
    job_id: int | None
    delivery_method: DeliveryMethod
    suggested_fee: int | None = Field(description="The estimate shown at placement; null when none was made")
    delivery_fee: int
    is_arranged: bool = Field(description="Platform-arranged transport is booked, not just estimated")
    transport_class: str | None = Field(description="Vehicle class from the weight and length rules (O6)")
    transport: OrderTransportOut | None = Field(description="Platform-arranged orders only")
    ship_to_location: Pin | None
    ship_to_address: str | None
    distance_km: float | None = Field(description="Straight-line, provider pin to ship-to pin (O4)")
    weight_kg: float | None
    items_total: int
    total: int
    expires_at: datetime | None = Field(description="When the order expires if nobody acts")
    confirmed_at: datetime | None
    completed_at: datetime | None
    closed_at: datetime | None
    cancel_reason: str | None
    buyer_note: str | None
    dispute_until: datetime | None = Field(description="Completed orders: the dispute window closes then (C32)")
    dispute: DisputeBriefOut | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemOut]
    history: list[HistoryOut]
    contact: ContactOut
    actions: list[str] = Field(description="What you can do next on this order; the server still checks each one")


class OrderActionIn(BaseModel):
    """reason is required to reject, and to cancel once an order is confirmed (logged in the
    history and shown to the other party)."""

    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=500)


class ReviseFeeIn(BaseModel):
    """O3: a new delivery fee for a placed order. The buyer has fee_revision_hold_hours to
    accept or decline; then the order expires and the stock is released."""

    model_config = ConfigDict(extra="forbid")

    fee: int = Field(ge=0, le=1_000_000, description="Whole rupees")
    reason: str | None = Field(default=None, max_length=500)


class DisputeIn(BaseModel):
    """What went wrong. Shown to the other party and the admin, and kept in the history."""

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=3, max_length=1000)


class DeliveryOptionOut(BaseModel):
    method: DeliveryMethod
    available: bool
    fee: int | None = Field(description="Whole rupees; null when it cannot be estimated (reason says why)")
    reason: str
    breakdown: dict[str, int] | None = Field(default=None, description="Platform arranged: how the fee adds up")


class DeliveryEstimateOut(BaseModel):
    """C26: delivery fees shown before ordering. Every figure is a straight-line estimate."""

    listing_id: int | None
    product_id: int | None
    quantity: int
    has_pin: bool = Field(description="False: ask the buyer to add a location pin")
    distance_km: float | None
    weight_kg: float | None
    longest_mm: int | None
    transport_class: str | None
    options: list[DeliveryOptionOut]
    note: str


class PlacementOut(BaseModel):
    """One placement: a group of independent orders, one per provider (O2)."""

    group_id: int
    plan_id: int | None
    orders: list[OrderOut]
    total: int = Field(description="Sum of the orders' totals")
