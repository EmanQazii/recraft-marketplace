"""Material marketplace group: categories, types (density), listings, listing events."""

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
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, TimestampMixin, gist_index, one_of, pk, point
from app.models.enums import GRADES, LISTING_EVENT_TYPES, LISTING_STATUS, MATERIAL_KINDS


class MaterialCategory(TimestampMixin, Base):
    __tablename__ = "material_categories"
    __table_args__ = (one_of("kind", MATERIAL_KINDS),)

    id: Mapped[int] = pk()
    slug: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # drives the fit strategy (sheet vs tile)
    sort_order: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)


class MaterialType(TimestampMixin, Base):
    __tablename__ = "material_types"
    __table_args__ = (CheckConstraint("density_kg_m3 IS NULL OR density_kg_m3 > 0", name="density_positive"),)

    id: Mapped[int] = pk()
    category_id: Mapped[int] = mapped_column(
        ForeignKey("material_categories.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    slug: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    density_kg_m3: Mapped[int | None] = mapped_column(Integer)  # O6 weight formula
    has_grain: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)


# Full-text search over the listing's own text fields (DB6). A generated column stays
# current on every insert and update, so no trigger can be forgotten.
_LISTING_TSV = (
    "setweight(to_tsvector('english', coalesce(title, '')), 'A') || "
    "setweight(to_tsvector('english', coalesce(description, '')), 'B') || "
    "setweight(to_tsvector('english', coalesce(colour, '') || ' ' || coalesce(finish, '')), 'C')"
)


class Listing(TimestampMixin, Base):
    __tablename__ = "listings"
    __table_args__ = (
        one_of("status", LISTING_STATUS),
        one_of("grade", GRADES),
        CheckConstraint("length_mm > 0 AND width_mm > 0 AND thickness_mm > 0", name="dimensions_positive"),
        CheckConstraint("quantity >= 0", name="quantity_non_negative"),
        CheckConstraint("price >= 0", name="price_non_negative"),
        CheckConstraint("weight_override_kg IS NULL OR weight_override_kg > 0", name="weight_positive"),
        gist_index("listings", "location"),
        Index("ix_listings_search_vector", "search_vector", postgresql_using="gin"),
        Index("ix_listings_status_submitted", "status", "submitted_at"),  # admin review queue
        # Engine candidate lookup and public search touch active listings only.
        Index(
            "ix_listings_active_type_thickness", "material_type_id", "thickness_mm",
            postgresql_where=text("status = 'active'"),
        ),
    )

    id: Mapped[int] = pk()
    seller_id: Mapped[int] = mapped_column(
        ForeignKey("seller_profiles.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    material_type_id: Mapped[int] = mapped_column(
        ForeignKey("material_types.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    length_mm: Mapped[int] = mapped_column(Integer, nullable=False)  # grain runs along length (E4)
    width_mm: Mapped[int] = mapped_column(Integer, nullable=False)
    thickness_mm: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    grade: Mapped[str] = mapped_column(String(1), nullable=False)
    colour: Mapped[str | None] = mapped_column(String(40))
    finish: Mapped[str | None] = mapped_column(String(40))
    price: Mapped[int] = mapped_column(Integer, nullable=False)  # rupees per unit
    weight_override_kg: Mapped[float | None] = mapped_column(Numeric(8, 2))
    delivery_available: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    location: Mapped[Any | None] = mapped_column(point())  # copied from the seller pickup pin
    status: Mapped[str] = mapped_column(String(20), server_default="draft", nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text)  # reject or admin removal, shown to the seller
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # admin queue order
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_seeded: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    search_vector: Mapped[Any] = mapped_column(TSVECTOR, Computed(_LISTING_TSV, persisted=True))


class ListingEvent(CreatedAtMixin, Base):
    """Views, status changes and edits (task 2.3, stats in 7.1)."""

    __tablename__ = "listing_events"
    __table_args__ = (
        one_of("event_type", LISTING_EVENT_TYPES),
        Index("ix_listing_events_listing_created", "listing_id", "created_at"),
    )

    id: Mapped[int] = pk()
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str | None] = mapped_column(String(20))
    data: Mapped[dict | None] = mapped_column(JSONB)
