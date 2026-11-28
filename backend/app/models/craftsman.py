"""Craftsman layer: portfolio, labour rates per template, service offers."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, one_of, pk
from app.models.enums import MODERATION_STATUS, SERVICE_TYPES


class PortfolioItem(TimestampMixin, Base):
    """Approval needs at least one portfolio item with photos (C2). Admin moderates each item:
    a new or edited item is pending, and only approved items are public (UC-04, UC-06)."""

    __tablename__ = "portfolio_items"
    __table_args__ = (
        one_of("status", MODERATION_STATUS),
        Index("ix_portfolio_items_status_updated", "status", "updated_at"),  # admin review queue
    )

    id: Mapped[int] = pk()
    craftsman_id: Mapped[int] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category_id: Mapped[int | None] = mapped_column(ForeignKey("template_categories.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default="pending", nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text)  # shown to the craftsman
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class CraftsmanTemplateRate(TimestampMixin, Base):
    """One fixed labour fee per template at default parameters; prefills the quote (C15)."""

    __tablename__ = "craftsman_template_rates"
    __table_args__ = (CheckConstraint("labour_fee >= 0", name="fee_non_negative"),)

    craftsman_id: Mapped[int] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="CASCADE"), primary_key=True
    )
    template_id: Mapped[int] = mapped_column(
        ForeignKey("templates.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    labour_fee: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class ServiceOffer(TimestampMixin, Base):
    __tablename__ = "service_offers"
    __table_args__ = (
        one_of("service_type", SERVICE_TYPES),
        CheckConstraint("base_price IS NULL OR base_price >= 0", name="price_non_negative"),
    )

    id: Mapped[int] = pk()
    craftsman_id: Mapped[int] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category_id: Mapped[int | None] = mapped_column(ForeignKey("template_categories.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    service_type: Mapped[str] = mapped_column(String(20), server_default="workshop", nullable=False)
    base_price: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true", nullable=False)
