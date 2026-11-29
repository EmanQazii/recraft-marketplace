"""Reports (task 5.12, module 12): users report listings, products, craftsmen, jobs, users and
reviews; the admin resolves or dismisses them from the dashboard."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import REPORT_STATUS, REPORT_TARGETS

ReportTarget = Literal[REPORT_TARGETS]  # type: ignore[valid-type]
ReportStatus = Literal[REPORT_STATUS]  # type: ignore[valid-type]
ReportReason = Literal["spam", "scam", "inappropriate", "wrong_information", "unsafe", "harassment", "other"]
MAX_OPEN_REPORTS = 20


class ReportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_type: ReportTarget = Field(description="craftsman is a craftsman profile id; user is a user id")
    target_id: int = Field(ge=1)
    reason: ReportReason
    details: str | None = Field(default=None, max_length=1000, description="Required when the reason is other")

    @field_validator("details")
    @classmethod
    def _clean(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return " ".join(v.split()) or None

    @model_validator(mode="after")
    def _other_needs_details(self) -> "ReportIn":
        if self.reason == "other" and not self.details:
            raise ValueError("Say what is wrong when the reason is other")
        return self


class ReportOut(BaseModel):
    """The reporter's own view."""

    id: int
    target_type: ReportTarget
    target_id: int
    target_label: str | None = Field(description="Null when the item no longer exists")
    reason: ReportReason
    details: str | None
    status: ReportStatus = Field(description="open, then actioned or dismissed by the admin")
    created_at: datetime
    handled_at: datetime | None


class ReportPartyOut(BaseModel):
    user_id: int
    name: str
    email: str


class AdminReportOut(ReportOut):
    reporter: ReportPartyOut
    target_owner: ReportPartyOut | None = Field(description="Whose item or account is reported, if anyone's")
    open_reports_on_target: int = Field(description="Open reports about the same item, from anyone")
    handled_by: int | None
