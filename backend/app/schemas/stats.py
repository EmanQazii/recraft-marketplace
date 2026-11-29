"""Seller and craftsman statistics for the Studio Stats chip (task 7.1, module 16, C31)."""

from pydantic import BaseModel, Field


class RateOut(BaseModel):
    """A share of answered requests. rate is null until something has been answered or missed."""

    rate: float | None = Field(description="answered / (answered + missed), 0 to 1")
    answered: int
    missed: int = Field(description="Left without an answer until the deadline passed")


class ListingStat(BaseModel):
    listing_id: int
    title: str
    status: str
    project_count: int = Field(description="Published projects this listing can supply (GET /listings/{id}/projects)")
    views: int


class SellerStatsOut(BaseModel):
    profile_status: str
    listings_by_status: dict[str, int]
    orders_by_status: dict[str, int]
    sales_count: int = Field(description="Completed material orders")
    sales_total: int = Field(description="Rupees for the items in completed orders, without delivery fees")
    units_sold: int
    response_rate: RateOut = Field(description="New orders confirmed, fee-revised or rejected before they expired")
    top_listings: list[ListingStat] = Field(description="Live listings, most projects first, up to 10")


class QuoteStats(BaseModel):
    invitations: int
    quoted: int = Field(description="Invitations answered with at least one quote")
    accepted: int
    waiting: int = Field(description="Quoted and still valid, so not decided yet")
    acceptance_ratio: float | None = Field(description="accepted / (quoted - waiting), 0 to 1")


class CraftsmanStatsOut(BaseModel):
    profile_status: str
    jobs_by_status: dict[str, int]
    jobs_completed: int
    jobs_active: int
    job_earnings: int = Field(description="Agreed totals of completed jobs, in rupees")
    quotes: QuoteStats
    response_rate: RateOut = Field(description="Invitations quoted or declined before the response window closed")
    rating_avg: float | None
    rating_count: int
    products_by_status: dict[str, int]
    product_sales_count: int = Field(description="Completed product orders")
    product_sales_total: int


class MeStatsOut(BaseModel):
    """A section is null when the user has no approved or suspended profile of that kind."""

    seller: SellerStatsOut | None
    craftsman: CraftsmanStatsOut | None
