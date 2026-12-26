"""Orders and delivery group. Material and product orders share one state machine (section 8)."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, TimestampMixin, exactly_one, one_of, pk, point
from app.models.enums import ACTOR_TYPES, DELIVERY_METHODS, GRADES, ORDER_STATUS, ORDER_TYPES, TRANSPORT_STATUS

# Statuses an order can still move out of; the expiry sweep and the limits use these.
OPEN_ORDER_STATUS = ("placed", "fee_revised", "confirmed", "ready", "out_for_delivery", "disputed")


class OrderGroup(CreatedAtMixin, Base):
    """One placement split into independent orders per provider (O2)."""

    __tablename__ = "order_groups"

    id: Mapped[int] = pk()
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False)
    plan_run_id: Mapped[int | None] = mapped_column(ForeignKey("plan_runs.id", ondelete="SET NULL"))


class Order(TimestampMixin, Base):
    __tablename__ = "orders"
    __table_args__ = (
        one_of("order_type", ORDER_TYPES),
        one_of("status", ORDER_STATUS),
        one_of("delivery_method", DELIVERY_METHODS),
        # Provider is a seller for material orders and a craftsman for product orders (C33).
        CheckConstraint(
            "(order_type = 'material' AND seller_id IS NOT NULL AND craftsman_id IS NULL) OR "
            "(order_type = 'product' AND craftsman_id IS NOT NULL AND seller_id IS NULL)",
            name="provider_matches_type",
        ),
        CheckConstraint("delivery_method <> 'pickup' OR delivery_fee = 0", name="pickup_is_free"),
        CheckConstraint(
            "items_total >= 0 AND delivery_fee >= 0 AND total = items_total + delivery_fee", name="totals"
        ),
        Index("ix_orders_status_expires", "status", "expires_at", postgresql_where=text("expires_at IS NOT NULL")),
        Index("ix_orders_buyer_status", "buyer_id", "status"),
        CheckConstraint("commission_percent >= 0 AND commission_percent <= 100", name="commission_percent_range"),
        Index("ix_orders_created_at", "created_at"),
        Index("ix_orders_completed_at", "completed_at"),
    )

    id: Mapped[int] = pk()
    group_id: Mapped[int | None] = mapped_column(ForeignKey("order_groups.id", ondelete="SET NULL"), index=True)
    order_type: Mapped[str] = mapped_column(String(10), nullable=False)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    payer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    seller_id: Mapped[int | None] = mapped_column(
        ForeignKey("seller_profiles.id", ondelete="RESTRICT"), index=True
    )
    craftsman_id: Mapped[int | None] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="RESTRICT"), index=True
    )
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="RESTRICT"), index=True)
    status: Mapped[str] = mapped_column(String(20), server_default="placed", nullable=False)
    # Delivery (module 8). Delivery status is derived from status, never stored.
    delivery_method: Mapped[str] = mapped_column(String(20), nullable=False)
    suggested_fee: Mapped[int | None] = mapped_column(Integer)
    delivery_fee: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    previous_fee: Mapped[int | None] = mapped_column(Integer)  # before a fee revision (O3)
    is_arranged: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    ship_to_location: Mapped[Any | None] = mapped_column(point())
    ship_to_address: Mapped[str | None] = mapped_column(Text)
    ship_to_address_id: Mapped[int | None] = mapped_column(ForeignKey("addresses.id", ondelete="SET NULL"))
    distance_km: Mapped[float | None] = mapped_column(Numeric(7, 2))  # straight-line estimate (O4)
    weight_kg: Mapped[float | None] = mapped_column(Numeric(9, 2))
    transport_class: Mapped[str | None] = mapped_column(String(20))
    # Money (integer rupees)
    items_total: Mapped[int] = mapped_column(Integer, nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    # ReCraft's commission on items_total, at the rate in force when the order was placed (reports).
    commission_percent: Mapped[float] = mapped_column(Numeric(5, 2), server_default="0", nullable=False)
    # Timeline
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # next automatic expiry
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # cash received
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # A failed linked material order the customer has re-sourced or written off (job_flow).
    resourced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_reason: Mapped[str | None] = mapped_column(Text)
    buyer_note: Mapped[str | None] = mapped_column(Text)


class OrderItem(Base):
    """Price and dimensions are snapshotted at placement (DB10)."""

    __tablename__ = "order_items"
    __table_args__ = (
        exactly_one("listing_id", "product_id", name="exactly_one_item"),
        one_of("grade", GRADES, nullable=True),
        CheckConstraint("quantity > 0 AND unit_price >= 0 AND line_total = quantity * unit_price", name="amounts"),
    )

    id: Mapped[int] = pk()
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False)
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id", ondelete="RESTRICT"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[int] = mapped_column(Integer, nullable=False)
    line_total: Mapped[int] = mapped_column(Integer, nullable=False)
    length_mm: Mapped[int | None] = mapped_column(Integer)
    width_mm: Mapped[int | None] = mapped_column(Integer)
    thickness_mm: Mapped[int | None] = mapped_column(Integer)
    grade: Mapped[str | None] = mapped_column(String(1))


class OrderStatusHistory(CreatedAtMixin, Base):
    __tablename__ = "order_status_history"
    __table_args__ = (
        one_of("to_status", ORDER_STATUS),
        one_of("actor_type", ACTOR_TYPES),
        Index("ix_order_status_history_order", "order_id", "created_at"),
    )

    id: Mapped[int] = pk()
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(20))  # NULL for placement
    to_status: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))  # NULL = system
    note: Mapped[str | None] = mapped_column(Text)


class TransportArrangement(TimestampMixin, Base):
    """Admin transport queue for platform-arranged orders (5.11, C43)."""

    __tablename__ = "transport_arrangements"
    __table_args__ = (
        one_of("status", TRANSPORT_STATUS),
        CheckConstraint("final_fee IS NULL OR final_fee >= 0", name="fee_non_negative"),
    )

    id: Mapped[int] = pk()
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), server_default="pending", nullable=False)
    transporter_name: Mapped[str | None] = mapped_column(String(120))
    transporter_phone: Mapped[str | None] = mapped_column(String(20))
    final_fee: Mapped[int | None] = mapped_column(Integer)
    admin_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    notes: Mapped[str | None] = mapped_column(Text)
