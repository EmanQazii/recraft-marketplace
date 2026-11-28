"""Templates and engine group."""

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
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, TimestampMixin, gist_index, one_of, pk, point
from app.models.enums import BASELINE_UNITS, DIFFICULTY, GRADES, TEMPLATE_STATUS, VERDICTS


class TemplateCategory(TimestampMixin, Base):
    """Project categories; also the craftsman skill list (C10)."""

    __tablename__ = "template_categories"

    id: Mapped[int] = pk()
    slug: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)


class Template(TimestampMixin, Base):
    """Loaded from a validated YAML file, upserted by slug (P1.6, task 2.6)."""

    __tablename__ = "templates"
    __table_args__ = (one_of("status", TEMPLATE_STATUS), one_of("difficulty", DIFFICULTY))

    id: Mapped[int] = pk()
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("template_categories.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(String(10), server_default="easy", nullable=False)
    # [{"key": "W", "label": "Width", "unit": "mm", "min": 400, "max": 1200, "step": 50, "default": 800}, ...]
    parameters: Mapped[list] = mapped_column(JSONB, nullable=False)
    steps: Mapped[list] = mapped_column(JSONB, server_default="[]", nullable=False)
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}", nullable=False)
    cover_image_url: Mapped[str | None] = mapped_column(String(255))
    # AI or drawn illustration rather than a photo of a real build; labelled in the app (section 12)
    cover_is_illustration: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    est_hours: Mapped[float | None] = mapped_column(Numeric(4, 1))
    safety_note: Mapped[str] = mapped_column(
        Text, server_default="Not yet reviewed by a professional. Build at your own risk.", nullable=False
    )  # C20
    status: Mapped[str] = mapped_column(String(20), server_default="draft", nullable=False)
    source_hash: Mapped[str | None] = mapped_column(String(64))  # hash of the YAML, to skip unchanged loads


class TemplatePart(Base):
    __tablename__ = "template_parts"
    __table_args__ = (
        UniqueConstraint("template_id", "key", name="uq_template_parts_template_key"),
        one_of("min_condition", GRADES),
        CheckConstraint("quantity > 0 AND thickness_mm > 0", name="positive"),
        CheckConstraint("char_length(length_formula) <= 120 AND char_length(width_formula) <= 120",
                        name="formula_length"),  # E8
    )

    id: Mapped[int] = pk()
    template_id: Mapped[int] = mapped_column(ForeignKey("templates.id", ondelete="CASCADE"), nullable=False)
    key: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    material_category_id: Mapped[int] = mapped_column(
        ForeignKey("material_categories.id", ondelete="RESTRICT"), nullable=False
    )
    allowed_material_types: Mapped[list[str]] = mapped_column(
        ARRAY(Text), server_default="{}", nullable=False
    )  # material_type slugs; empty = any type in the category (E12)
    thickness_mm: Mapped[int] = mapped_column(Integer, nullable=False)
    length_formula: Mapped[str] = mapped_column(String(120), nullable=False)
    width_formula: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, server_default="1", nullable=False)
    grain_along_length: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)  # E4
    min_condition: Mapped[str] = mapped_column(String(1), server_default="C", nullable=False)  # E13
    sort_order: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)


class PriceBaseline(TimestampMixin, Base):
    """New-purchase prices for missing items, extras and the full-sheet new-equivalent (E9, 7.3).
    Admin-editable. is_verified stays false until checked against real shop prices."""

    __tablename__ = "price_baseline"
    __table_args__ = (
        one_of("unit", BASELINE_UNITS),
        CheckConstraint("unit_price >= 0", name="price_non_negative"),
        CheckConstraint(
            "(sheet_length_mm IS NULL) = (sheet_width_mm IS NULL)", name="sheet_dimensions_together"
        ),
    )

    id: Mapped[int] = pk()
    key: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    material_type_id: Mapped[int | None] = mapped_column(
        ForeignKey("material_types.id", ondelete="SET NULL"), index=True
    )
    thickness_mm: Mapped[int | None] = mapped_column(Integer)
    unit: Mapped[str] = mapped_column(String(10), nullable=False)
    unit_price: Mapped[int] = mapped_column(Integer, nullable=False)
    sheet_length_mm: Mapped[int | None] = mapped_column(Integer)  # standard new sheet, e.g. 2440
    sheet_width_mm: Mapped[int | None] = mapped_column(Integer)  # e.g. 1220
    is_verified: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    source: Mapped[str | None] = mapped_column(Text)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TemplateExtra(Base):
    """Supplies priced from the baseline and flagged buy elsewhere (E9)."""

    __tablename__ = "template_extras"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)

    id: Mapped[int] = pk()
    template_id: Mapped[int] = mapped_column(
        ForeignKey("templates.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    baseline_id: Mapped[int | None] = mapped_column(ForeignKey("price_baseline.id", ondelete="RESTRICT"))
    quantity: Mapped[float] = mapped_column(Numeric(8, 2), server_default="1", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class ListingTemplateLink(Base):
    """Which templates a listing can supply ("can become", task 4.6). Refreshed by a job."""

    __tablename__ = "listing_template_links"

    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"), primary_key=True)
    template_id: Mapped[int] = mapped_column(
        ForeignKey("templates.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    refreshed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                   nullable=False)


class PlanRun(CreatedAtMixin, Base):
    """A saved plan (E7). Savings fields are stored but never returned while the setting
    savings_verified is false (DB9)."""

    __tablename__ = "plan_runs"
    __table_args__ = (
        one_of("verdict", VERDICTS),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        gist_index("plan_runs", "destination"),
        Index("ix_plan_runs_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = pk()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    template_id: Mapped[int] = mapped_column(ForeignKey("templates.id", ondelete="RESTRICT"), index=True,
                                             nullable=False)
    params: Mapped[dict] = mapped_column(JSONB, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, server_default="1", nullable=False)
    destination: Mapped[Any | None] = mapped_column(point())  # buyer pin or craftsman workshop (C14)
    destination_craftsman_id: Mapped[int | None] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="SET NULL")
    )
    budget: Mapped[int | None] = mapped_column(Integer)
    result: Mapped[dict] = mapped_column(JSONB, nullable=False)  # full engine output with reasons
    verdict: Mapped[str] = mapped_column(String(25), nullable=False)
    over_budget: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    seller_count: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    material_cost: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    extras_cost: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    delivery_cost: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    total_cost: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    # Hidden placeholders (DB9)
    new_equivalent_cost: Mapped[int | None] = mapped_column(Integer)
    savings_amount: Mapped[int | None] = mapped_column(Integer)
    savings_pct: Mapped[float | None] = mapped_column(Numeric(5, 2))
    listing_ids: Mapped[list[int]] = mapped_column(ARRAY(BigInteger), server_default="{}", nullable=False)
