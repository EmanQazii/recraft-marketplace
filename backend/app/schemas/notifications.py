"""Notifications (task 6.6, module 14)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

NotificationChip = Literal["buying", "selling", "crafting", "general"]


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: str = Field(description="What happened, e.g. order.confirmed, quote.received, job.ready")
    chip: NotificationChip = Field(description="The Activity chip the badge belongs to")
    title: str
    body: str | None
    payload: dict[str, Any] | None = Field(description="Ids to open, e.g. order_id, job_id, request_id")
    read_at: datetime | None
    created_at: datetime


class UnreadCountsOut(BaseModel):
    total: int
    chips: dict[NotificationChip, int] = Field(description="Unread per chip; every chip is present")


class ReadAllOut(BaseModel):
    updated: int = Field(description="Notifications marked read by this call")
