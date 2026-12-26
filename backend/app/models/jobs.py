"""Commission jobs ("Get it built"): requests, invitations, versioned quotes, jobs (section 9)."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, TimestampMixin, gist_index, one_of, pk, point
from app.models.enums import (
    ACTOR_TYPES,
    HANDOVER_KINDS,
    INVITATION_STATUS,
    JOB_STATUS,
    LEG2_METHODS,
    MATERIAL_MODES,
    MATERIAL_SOURCES,
    PAYMENT_KINDS,
    QUOTE_LINE_TYPES,
    QUOTE_STATUS,
    REQUEST_STATUS,
    REQUEST_TYPES,
    REQUEST_VISIBILITY,
)


class ServiceRequest(TimestampMixin, Base):
    __tablename__ = "service_requests"
    __table_args__ = (
        one_of("request_type", REQUEST_TYPES),
        one_of("material_mode", MATERIAL_MODES),
        one_of("status", REQUEST_STATUS),
        one_of("visibility", REQUEST_VISIBILITY),
        # A public job stays on the job board until open_until.
        CheckConstraint("visibility = 'direct' OR open_until IS NOT NULL", name="open_until"),
        # Template requests attach a saved plan; custom requests carry a description (C3).
        CheckConstraint(
            "(request_type = 'template' AND plan_run_id IS NOT NULL AND template_id IS NOT NULL) OR "
            "(request_type = 'custom' AND description IS NOT NULL)",
            name="type_fields",
        ),
        gist_index("service_requests", "delivery_location"),
        Index("ix_service_requests_customer_status", "customer_id", "status"),
        Index("ix_service_requests_board", "visibility", "status", "open_until"),
    )

    id: Mapped[int] = pk()
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    request_type: Mapped[str] = mapped_column(String(10), nullable=False)
    template_id: Mapped[int | None] = mapped_column(ForeignKey("templates.id", ondelete="RESTRICT"))
    plan_run_id: Mapped[int | None] = mapped_column(ForeignKey("plan_runs.id", ondelete="RESTRICT"))
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sizes: Mapped[dict | None] = mapped_column(JSONB)  # free-form sizes for custom requests
    material_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    budget: Mapped[int | None] = mapped_column(Integer)
    delivery_location: Mapped[Any | None] = mapped_column(point())  # leg 2 destination
    delivery_address: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default="open", nullable=False)
    visibility: Mapped[str] = mapped_column(String(10), server_default="direct", nullable=False)
    open_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # public jobs: off the board after


class RequestHide(CreatedAtMixin, Base):
    """A craftsman chose "Not interested" on a public job, so it leaves their job board."""

    __tablename__ = "request_hides"

    request_id: Mapped[int] = mapped_column(ForeignKey("service_requests.id", ondelete="CASCADE"), primary_key=True)
    craftsman_id: Mapped[int] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="CASCADE"), primary_key=True
    )


class RequestInvitation(TimestampMixin, Base):
    """Each craftsman's own state before acceptance (section 9). Up to 3 per request; on a
    public job, created when a craftsman first quotes it."""

    __tablename__ = "request_invitations"
    __table_args__ = (
        UniqueConstraint("request_id", "craftsman_id", name="uq_request_invitations_request_craftsman"),
        one_of("status", INVITATION_STATUS),
        Index("ix_request_invitations_status_expires", "status", "expires_at"),
    )

    id: Mapped[int] = pk()
    request_id: Mapped[int] = mapped_column(
        ForeignKey("service_requests.id", ondelete="CASCADE"), index=True, nullable=False
    )
    craftsman_id: Mapped[int] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), server_default="requested", nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # response window (48 h)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decline_reason: Mapped[str | None] = mapped_column(Text)


class Quote(CreatedAtMixin, Base):
    """Versioned: a re-quote is a new row with version + 1 and a fresh validity (C4)."""

    __tablename__ = "quotes"
    __table_args__ = (
        UniqueConstraint("invitation_id", "version", name="uq_quotes_invitation_version"),
        one_of("status", QUOTE_STATUS),
        one_of("leg2_method", LEG2_METHODS),
        CheckConstraint("version > 0", name="version_positive"),
        CheckConstraint(
            "labour_fee >= 0 AND material_estimate >= 0 AND delivery_fee >= 0 AND "
            "total = labour_fee + material_estimate + delivery_fee",
            name="amounts",
        ),
        # Only one live version per invitation.
        Index("uq_quotes_one_active", "invitation_id", unique=True, postgresql_where=text("status = 'active'")),
    )

    id: Mapped[int] = pk()
    invitation_id: Mapped[int] = mapped_column(
        ForeignKey("request_invitations.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    labour_fee: Mapped[int] = mapped_column(Integer, nullable=False)
    material_estimate: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    delivery_fee: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)  # leg 2 line (C28)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    timeline_days: Mapped[int] = mapped_column(Integer, nullable=False)
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expiry_reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # 6.6
    leg2_method: Mapped[str] = mapped_column(String(20), server_default="collect", nullable=False)
    offcut_relist_consent: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)  # C18
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default="active", nullable=False)


class QuoteLine(Base):
    """Material source is chosen per part (C35)."""

    __tablename__ = "quote_lines"
    __table_args__ = (
        one_of("line_type", QUOTE_LINE_TYPES),
        one_of("material_source", MATERIAL_SOURCES, nullable=True),
        CheckConstraint("line_type <> 'material' OR material_source IS NOT NULL", name="material_has_source"),
        CheckConstraint(
            "material_source IS DISTINCT FROM 'marketplace' OR listing_id IS NOT NULL", name="marketplace_listing"
        ),
        CheckConstraint("amount >= 0", name="amount_non_negative"),
    )

    id: Mapped[int] = pk()
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id", ondelete="CASCADE"), index=True, nullable=False)
    line_type: Mapped[str] = mapped_column(String(10), nullable=False)
    part_key: Mapped[str | None] = mapped_column(String(40))  # template_parts.key
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    material_source: Mapped[str | None] = mapped_column(String(20))
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id", ondelete="SET NULL"))
    quantity: Mapped[float] = mapped_column(Numeric(8, 2), server_default="1", nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)


class Job(TimestampMixin, Base):
    """From acceptance onwards a job has one state (section 9). Payments are recorded, never
    processed (C7)."""

    __tablename__ = "jobs"
    __table_args__ = (
        one_of("status", JOB_STATUS),
        one_of("leg2_method", LEG2_METHODS),
        CheckConstraint(
            "agreed_total >= 0 AND advance_amount >= 0 AND advance_amount <= agreed_total", name="amounts"
        ),
        Index("ix_jobs_status", "status"),
        CheckConstraint("commission_percent >= 0 AND commission_percent <= 100", name="commission_percent_range"),
        Index("ix_jobs_completed_at", "completed_at"),
    )

    id: Mapped[int] = pk()
    request_id: Mapped[int] = mapped_column(
        ForeignKey("service_requests.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id", ondelete="RESTRICT"), unique=True, nullable=False)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False)
    craftsman_id: Mapped[int] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    plan_run_id: Mapped[int | None] = mapped_column(ForeignKey("plan_runs.id", ondelete="SET NULL"))  # recomputed
    status: Mapped[str] = mapped_column(String(20), server_default="accepted", nullable=False)
    agreed_total: Mapped[int] = mapped_column(Integer, nullable=False)
    # ReCraft's commission on the quote's labour fee, at the rate in force when it was accepted (reports).
    commission_percent: Mapped[float] = mapped_column(Numeric(5, 2), server_default="0", nullable=False)
    advance_amount: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    advance_received: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    final_received: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    leg2_method: Mapped[str] = mapped_column(String(20), server_default="collect", nullable=False)
    agreed_date: Mapped[date | None] = mapped_column(Date)
    offcut_relist_consent: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ready_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ready_reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JobStatusHistory(CreatedAtMixin, Base):
    __tablename__ = "job_status_history"
    __table_args__ = (
        one_of("to_status", JOB_STATUS),
        one_of("actor_type", ACTOR_TYPES),
        Index("ix_job_status_history_job", "job_id", "created_at"),
    )

    id: Mapped[int] = pk()
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    note: Mapped[str | None] = mapped_column(Text)


class JobPayment(CreatedAtMixin, Base):
    __tablename__ = "job_payments"
    __table_args__ = (one_of("kind", PAYMENT_KINDS), CheckConstraint("amount > 0", name="amount_positive"))

    id: Mapped[int] = pk()
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)


class JobSettlement(CreatedAtMixin, Base):
    """Cancellation settlement note covering material already bought (C42)."""

    __tablename__ = "job_settlements"
    __table_args__ = (
        CheckConstraint("materials_spent >= 0 AND refund_amount >= 0", name="amounts_non_negative"),
    )

    id: Mapped[int] = pk()
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), unique=True, nullable=False)
    materials_spent: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    refund_amount: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    leftover_handling: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)


class JobHandover(CreatedAtMixin, Base):
    """A handover either party records (task 6.4): material the customer brings to the
    workshop, the finished piece handed over or delivered (leg 2), or what happened to the
    leftover material, which belongs to whoever paid for it (C18)."""

    __tablename__ = "job_handovers"
    __table_args__ = (one_of("kind", HANDOVER_KINDS), Index("ix_job_handovers_job", "job_id", "handed_at"))

    id: Mapped[int] = pk()
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    recorded_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    handed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
