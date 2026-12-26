"""Admin analytics reports. Every report has one shape (headline measures against the previous
period, charts over time and breakdown tables) so the dashboard, the CSV and the PDF show
any report the same way."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

Unit = Literal["count", "rs", "percent", "hours", "rating", "kg"]
ColumnUnit = Literal["text", "count", "rs", "percent", "hours", "rating", "kg", "date"]
ReportKey = Literal["overview", "income", "orders", "jobs", "transport", "disputes", "users", "trust", "marketplace"]
InsightsKey = Literal["seller", "craftsman"]  # a provider's own insights, same shape as a report


class AnalyticsPeriod(BaseModel):
    start: date = Field(description="First day, Pakistan time")
    end: date = Field(description="Last day, inclusive")
    days: int
    previous_start: date
    previous_end: date
    interval: Literal["day", "month"] = Field(description="Chart bucket: days up to 62 days, months after")


class AnalyticsMetric(BaseModel):
    key: str
    label: str
    value: float | None
    previous: float | None = Field(default=None, description="Same measure for the previous period; null "
                                                             "when it has no data or the measure is right now")
    compared: bool = Field(default=True, description="False for a right-now count with no previous period")
    unit: Unit
    hint: str | None = None


class AnalyticsLine(BaseModel):
    key: str
    label: str


class AnalyticsPoint(BaseModel):
    bucket: date
    values: dict[str, float]


class AnalyticsSeries(BaseModel):
    key: str
    title: str
    unit: Unit
    lines: list[AnalyticsLine]
    points: list[AnalyticsPoint]


class AnalyticsColumn(BaseModel):
    key: str
    label: str
    unit: ColumnUnit = "text"


class AnalyticsTable(BaseModel):
    key: str
    title: str
    note: str | None = None
    columns: list[AnalyticsColumn]
    rows: list[dict[str, Any]]


class AnalyticsReportOut(BaseModel):
    key: ReportKey | InsightsKey
    title: str
    description: str
    period: AnalyticsPeriod
    generated_at: datetime
    metrics: list[AnalyticsMetric]
    series: list[AnalyticsSeries]
    tables: list[AnalyticsTable]
    notes: list[str] = Field(default_factory=list, description="How the numbers are counted")


class AnalyticsReportInfo(BaseModel):
    key: ReportKey
    title: str
    description: str
