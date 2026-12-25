"""The admin dashboard home: what is waiting, and the size of the platform (GET /admin/overview)."""

from datetime import datetime

from pydantic import BaseModel, Field


class QueueCounts(BaseModel):
    """Items waiting for the admin; each matches the default view of its queue."""

    seller_approvals: int
    craftsman_approvals: int
    listings: int = Field(description="pending_review")
    products: int = Field(description="pending_review")
    portfolio_items: int = Field(description="pending")
    disputes: int = Field(description="open")
    reports: int = Field(description="open")
    transport: int = Field(description="pending: no transporter booked yet")


class UserCounts(BaseModel):
    total: int = Field(description="Every account except admins")
    active: int
    deactivated: int
    sellers: dict[str, int] = Field(description="Seller profiles by status")
    craftsmen: dict[str, int] = Field(description="Craftsman profiles by status")
    new_last_7_days: int


class AdminOverviewOut(BaseModel):
    generated_at: datetime
    queues: QueueCounts
    users: UserCounts
    orders_by_status: dict[str, int]
    jobs_by_status: dict[str, int]
    requests_by_status: dict[str, int]
    public_jobs_open: int = Field(description="Public jobs still on the board (open, before open_until)")
    listings_by_status: dict[str, int]
    products_by_status: dict[str, int]
