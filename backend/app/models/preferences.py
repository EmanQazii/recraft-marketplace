from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, gist_index, point

SKILL_LEVELS = ("beginner", "intermediate", "advanced")


class BuyerPreferences(TimestampMixin, Base):
    """Onboarding preferences, all optional (catalogue module 2). location is the nullable
    buyer pin (D6, DB5); distance features skip with a reason when it is missing."""

    __tablename__ = "buyer_preferences"
    __table_args__ = (
        CheckConstraint(
            "skill_level IS NULL OR skill_level IN ('beginner','intermediate','advanced')",
            name="skill_level",
        ),
        CheckConstraint(
            "budget_min IS NULL OR budget_max IS NULL OR budget_min <= budget_max", name="budget_range"
        ),
        CheckConstraint("budget_min IS NULL OR budget_min >= 0", name="budget_min_positive"),
        gist_index("buyer_preferences", "location"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    spaces: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}", nullable=False)
    styles: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}", nullable=False)
    colours: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}", nullable=False)
    categories: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}", nullable=False)
    budget_min: Mapped[int | None] = mapped_column(Integer)  # integer rupees (DB7)
    budget_max: Mapped[int | None] = mapped_column(Integer)
    skill_level: Mapped[str | None] = mapped_column(String(20))
    location: Mapped[Any | None] = mapped_column(point())
