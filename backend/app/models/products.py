"""Finished products listed by approved craftsmen (C8, C19, C20)."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, gist_index, one_of, pk, point
from app.models.enums import PRODUCT_STATUS

_PRODUCT_TSV = (
    "setweight(to_tsvector('english', coalesce(title, '')), 'A') || "
    "setweight(to_tsvector('english', coalesce(description, '')), 'B')"
)


class Product(TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        one_of("status", PRODUCT_STATUS),
        CheckConstraint("price >= 0", name="price_non_negative"),
        CheckConstraint("quantity >= 0", name="quantity_non_negative"),
        CheckConstraint("rating_count >= 0", name="rating_count_positive"),
        gist_index("products", "location"),
        Index("ix_products_search_vector", "search_vector", postgresql_using="gin"),
        Index("ix_products_active_category", "category_id", postgresql_where=text("status = 'active'")),
        Index("ix_products_status_submitted", "status", "submitted_at"),  # admin review queue
    )

    id: Mapped[int] = pk()
    craftsman_id: Mapped[int] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("template_categories.id", ondelete="RESTRICT"), nullable=False
    )  # limited to product_category_whitelist (C20)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, server_default="1", nullable=False)
    length_mm: Mapped[int | None] = mapped_column(Integer)
    width_mm: Mapped[int | None] = mapped_column(Integer)
    height_mm: Mapped[int | None] = mapped_column(Integer)
    weight_kg: Mapped[float | None] = mapped_column(Numeric(8, 2))
    delivery_available: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    location: Mapped[Any | None] = mapped_column(point())  # copied from the workshop pin
    status: Mapped[str] = mapped_column(String(20), server_default="draft", nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text)  # reject or admin removal, shown to the craftsman
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # admin queue order
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rating_avg: Mapped[float | None] = mapped_column(Numeric(3, 2))
    rating_count: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    is_seeded: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    search_vector: Mapped[Any] = mapped_column(TSVECTOR, Computed(_PRODUCT_TSV, persisted=True))


class ProductMaterialSource(Base):
    """The "Made from reclaimed material" link (C19). Verified only through a completed order_id."""

    __tablename__ = "product_material_sources"
    __table_args__ = (
        CheckConstraint("num_nonnulls(listing_id, order_id, job_id) >= 1", name="has_source"),
        CheckConstraint("weight_kg IS NULL OR weight_kg > 0", name="weight_positive"),
    )

    id: Mapped[int] = pk()
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False
    )
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id", ondelete="SET NULL"))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"))
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    weight_kg: Mapped[float | None] = mapped_column(Numeric(8, 2))  # kg of material reused
    note: Mapped[str | None] = mapped_column(Text)
