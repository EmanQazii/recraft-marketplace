"""Trust and communication group: disputes, reviews, reports, chat, notifications, saved items."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, TimestampMixin, exactly_one, one_of, pk
from app.models.enums import (
    CONVERSATION_CONTEXTS,
    DISPUTE_OUTCOMES,
    DISPUTE_STATUS,
    NOTIFICATION_CHIPS,
    REPORT_STATUS,
    REPORT_TARGETS,
    SAVED_ITEM_TYPES,
)


class Dispute(TimestampMixin, Base):
    """One shared table for order and job disputes (DB10, C32)."""

    __tablename__ = "disputes"
    __table_args__ = (
        exactly_one("order_id", "job_id", name="exactly_one_subject"),
        one_of("status", DISPUTE_STATUS),
        one_of("outcome", DISPUTE_OUTCOMES, nullable=True),
        CheckConstraint("(status = 'resolved') = (outcome IS NOT NULL)", name="resolved_has_outcome"),
        Index("uq_disputes_open_order", "order_id", unique=True,
              postgresql_where=text("status = 'open' AND order_id IS NOT NULL")),
        Index("uq_disputes_open_job", "job_id", unique=True,
              postgresql_where=text("status = 'open' AND job_id IS NOT NULL")),
        Index("ix_disputes_status_created", "status", "created_at"),  # admin queue (5.10)
    )

    id: Mapped[int] = pk()
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id", ondelete="RESTRICT"), index=True)
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="RESTRICT"), index=True)
    raised_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(10), server_default="open", nullable=False)
    outcome: Mapped[str | None] = mapped_column(String(10))
    resolution_note: Mapped[str | None] = mapped_column(Text)
    restore_stock: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Review(TimestampMixin, Base):
    """One review per completed job or order (C9, DB10), about one craftsman (jobs, product
    orders) or one seller (material orders). The reviewee's reply is a column."""

    __tablename__ = "reviews"
    __table_args__ = (
        exactly_one("job_id", "order_id", name="exactly_one_subject"),
        exactly_one("craftsman_id", "seller_id", name="exactly_one_reviewee"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
        CheckConstraint("order_id IS NULL OR product_id IS NOT NULL OR seller_id IS NOT NULL",
                        name="order_review_has_product"),
    )

    id: Mapped[int] = pk()
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False)
    craftsman_id: Mapped[int | None] = mapped_column(
        ForeignKey("craftsman_profiles.id", ondelete="RESTRICT"), index=True
    )
    seller_id: Mapped[int | None] = mapped_column(ForeignKey("seller_profiles.id", ondelete="RESTRICT"), index=True)
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="RESTRICT"), unique=True)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id", ondelete="RESTRICT"), unique=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    reply: Mapped[str | None] = mapped_column(Text)
    replied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_removed: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)  # admin (C41)


class Report(TimestampMixin, Base):
    __tablename__ = "reports"
    __table_args__ = (
        one_of("target_type", REPORT_TARGETS),
        one_of("status", REPORT_STATUS),
        Index("ix_reports_target", "target_type", "target_id"),
        Index("ix_reports_open", "created_at", postgresql_where=text("status = 'open'")),
    )

    id: Mapped[int] = pk()
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)
    target_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(String(60), nullable=False)
    details: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default="open", nullable=False)
    handled_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    handled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Conversation(CreatedAtMixin, Base):
    """Each thread carries a context label (D5)."""

    __tablename__ = "conversations"
    __table_args__ = (
        one_of("context_type", CONVERSATION_CONTEXTS),
        Index("ix_conversations_context", "context_type", "context_id"),
    )

    id: Mapped[int] = pk()
    context_type: Mapped[str] = mapped_column(String(20), nullable=False)
    context_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ConversationParticipant(Base):
    __tablename__ = "conversation_participants"

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    last_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Message(CreatedAtMixin, Base):
    """Phone numbers are masked before storage until D4 allows them (C40)."""

    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("char_length(body) BETWEEN 1 AND 2000", name="body_length"),
        Index("ix_messages_conversation_id", "conversation_id", "id"),
    )

    id: Mapped[int] = pk()
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Notification(CreatedAtMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        one_of("chip", NOTIFICATION_CHIPS),
        Index("ix_notifications_user_unread", "user_id", "created_at", postgresql_where=text("read_at IS NULL")),
        Index("ix_notifications_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = pk()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type: Mapped[str] = mapped_column(String(60), nullable=False)  # e.g. order.confirmed
    chip: Mapped[str] = mapped_column(String(10), server_default="general", nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    payload: Mapped[dict | None] = mapped_column(JSONB)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SavedItem(CreatedAtMixin, Base):
    __tablename__ = "saved_items"
    __table_args__ = (
        one_of("item_type", SAVED_ITEM_TYPES),
        UniqueConstraint("user_id", "item_type", "item_id", name="uq_saved_items_user_item"),
    )

    id: Mapped[int] = pk()
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    item_type: Mapped[str] = mapped_column(String(20), nullable=False)
    item_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
