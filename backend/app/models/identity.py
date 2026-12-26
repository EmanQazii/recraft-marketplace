"""Identity and capabilities group: addresses, seller and craftsman profiles, skills, admin log.
users and refresh_tokens live in user.py; buyer_preferences in preferences.py."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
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
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.db.base import Base, CreatedAtMixin, TimestampMixin, gist_index, one_of, pk, point
from app.models.enums import PROFILE_STATUS


class Address(TimestampMixin, Base):
    """Saved ship-to addresses. ship_to on an order may differ from the buyer's pin."""

    __tablename__ = "addresses"
    __table_args__ = (
        gist_index("addresses", "location"),
        Index("uq_addresses_one_default", "user_id", unique=True, postgresql_where=text("is_default")),
    )

    id: Mapped[int] = pk()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    label: Mapped[str] = mapped_column(String(50), nullable=False)
    address_line: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str | None] = mapped_column(String(80))
    location: Mapped[Any | None] = mapped_column(point())
    is_default: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)


class ProfileMixin(TimestampMixin):
    """Shared by seller and craftsman profiles: one verification pattern, one admin queue
    and one delivery-settings structure (C2). location is the pickup pin or workshop pin."""

    id: Mapped[int] = pk()
    status: Mapped[str] = mapped_column(String(20), server_default="draft", nullable=False)
    location: Mapped[Any | None] = mapped_column(point())
    address_text: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(80))
    # Delivery settings, as columns (section 2.6)
    offers_delivery: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    delivery_radius_km: Mapped[int | None] = mapped_column(Integer)
    delivery_base_fee: Mapped[int | None] = mapped_column(Integer)
    delivery_fee_per_km: Mapped[int | None] = mapped_column(Integer)
    # Approval
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    suspended_reason: Mapped[str | None] = mapped_column(Text)

    @declared_attr
    def user_id(cls) -> Mapped[int]:
        return mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False)

    @declared_attr
    def reviewed_by(cls) -> Mapped[int | None]:
        return mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    @staticmethod
    def profile_constraints(table: str) -> tuple:
        return (
            one_of("status", PROFILE_STATUS),
            CheckConstraint(
                "delivery_radius_km IS NULL OR delivery_radius_km > 0", name="delivery_radius_positive"
            ),
            CheckConstraint(
                "(delivery_base_fee IS NULL OR delivery_base_fee >= 0) AND "
                "(delivery_fee_per_km IS NULL OR delivery_fee_per_km >= 0)",
                name="delivery_fees_positive",
            ),
            gist_index(table, "location"),
            Index(f"ix_{table}_status", "status"),
        )


class SellerProfile(ProfileMixin, Base):
    __tablename__ = "seller_profiles"
    __table_args__ = (
        *ProfileMixin.profile_constraints("seller_profiles"),
        CheckConstraint("rating_count >= 0", name="rating_count_positive"),
    )

    business_name: Mapped[str] = mapped_column(String(120), nullable=False)
    # Denormalised from reviews of completed material orders; recomputed when a review changes.
    rating_avg: Mapped[float | None] = mapped_column(Numeric(3, 2))
    rating_count: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)


class CraftsmanProfile(ProfileMixin, Base):
    __tablename__ = "craftsman_profiles"
    __table_args__ = (
        *ProfileMixin.profile_constraints("craftsman_profiles"),
        CheckConstraint("rating_count >= 0", name="rating_count_positive"),
    )

    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    bio: Mapped[str | None] = mapped_column(Text)
    years_experience: Mapped[int | None] = mapped_column(Integer)
    is_available: Mapped[bool] = mapped_column(Boolean, server_default="true", nullable=False)
    # Denormalised from reviews for ranking (C10); recomputed when a review changes.
    rating_avg: Mapped[float | None] = mapped_column(Numeric(3, 2))
    rating_count: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)


class CraftsmanSkill(Base):
    """Skills reuse the template category taxonomy (C10)."""

    __tablename__ = "craftsman_skills"

    craftsman_id: Mapped[int] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="CASCADE"), primary_key=True
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("template_categories.id", ondelete="RESTRICT"), primary_key=True, index=True
    )


class AdminLog(CreatedAtMixin, Base):
    """Every admin action is logged (module 15)."""

    __tablename__ = "admin_logs"
    __table_args__ = (Index("ix_admin_logs_entity", "entity_type", "entity_id"),)

    id: Mapped[int] = pk()
    admin_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(BigInteger)
    note: Mapped[str | None] = mapped_column(Text)
    data: Mapped[dict | None] = mapped_column(JSONB)
