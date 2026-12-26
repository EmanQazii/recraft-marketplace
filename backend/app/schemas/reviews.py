"""Reviews (task 6.7, module 12)."""

from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator


def _clean(v: str | None) -> str | None:
    if v is None:
        return None
    v = v.strip()
    return v or None


class ReviewIn(BaseModel):
    """Exactly one of job_id or order_id. A job or product order reviews the craftsman; a material
    order reviews the seller."""

    job_id: int | None = None
    order_id: int | None = None
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)

    _comment = field_validator("comment")(_clean)

    @model_validator(mode="after")
    def _one_subject(self) -> Self:
        if (self.job_id is None) == (self.order_id is None):
            raise ValueError("Give exactly one of job_id or order_id")
        return self


class ReplyIn(BaseModel):
    reply: str = Field(min_length=1, max_length=1000)

    @field_validator("reply")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("The reply cannot be empty")
        return v


class ReviewOut(BaseModel):
    id: int
    rating: int
    comment: str | None
    reviewer_name: str = Field(description="First name only, as shown publicly")
    craftsman_id: int | None = Field(description="Set for job and product-order reviews")
    seller_id: int | None = Field(description="Set for material-order reviews")
    item_title: str | None = Field(default=None, description="Seller reviews: the first item of the order")
    job_id: int | None
    order_id: int | None
    product_id: int | None
    product_title: str | None
    reply: str | None
    replied_at: datetime | None
    created_at: datetime


class AdminReviewOut(ReviewOut):
    reviewer_id: int
    is_removed: bool


class RatingSummary(BaseModel):
    rating_avg: float | None
    rating_count: int


class ReviewPage(BaseModel):
    items: list[ReviewOut]
    total: int
    limit: int
    offset: int
    summary: RatingSummary


class ToReviewOut(BaseModel):
    """A completed job or order the user can still review (the review prompt)."""

    kind: Literal["job", "order"]
    job_id: int | None
    order_id: int | None
    craftsman_id: int | None
    seller_id: int | None = Field(description="Material orders: the seller to review")
    provider_name: str = Field(description="The craftsman's or seller's name")
    title: str
    completed_at: datetime | None
