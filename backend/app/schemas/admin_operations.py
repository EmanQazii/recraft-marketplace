"""Admin read-only lists of orders, project requests (direct and public jobs) and commission
jobs (admin phase A7). Rows are compact; the detail routes return the same OrderOut,
RequestOut and JobOut the parties see, built for the admin role."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.jobs import JobStatus
from app.schemas.orders import DeliveryMethod, OrderStatus, OrderType
from app.schemas.requests import MaterialMode, RequestStatus, RequestType


class PersonOut(BaseModel):
    user_id: int
    name: str


class OrderProviderOut(BaseModel):
    kind: Literal["seller", "craftsman"]
    id: int
    name: str


class AdminOrderRow(BaseModel):
    id: int
    order_type: OrderType
    status: OrderStatus
    delivery_method: DeliveryMethod
    buyer: PersonOut
    provider: OrderProviderOut
    title: str = Field(description="The first item's title")
    item_count: int
    total: int
    delivery_fee: int
    job_id: int | None
    dispute_id: int | None
    dispute_status: Literal["open", "resolved"] | None
    created_at: datetime
    updated_at: datetime


class AdminRequestRow(BaseModel):
    id: int
    title: str
    request_type: RequestType
    visibility: Literal["direct", "open"] = Field(description="direct: invited craftsmen; open: a public job")
    status: RequestStatus
    customer: PersonOut
    material_mode: MaterialMode
    budget: int | None
    invitation_count: int
    quote_count: int = Field(description="Craftsmen who sent at least one quote")
    open_until: datetime | None = Field(description="Public jobs: off the board after this")
    job_id: int | None
    created_at: datetime


class AdminJobRow(BaseModel):
    id: int
    title: str
    status: JobStatus
    customer: PersonOut
    craftsman: PersonOut
    craftsman_id: int
    request_id: int
    agreed_total: int
    paid_total: int
    agreed_date: date | None
    dispute_id: int | None
    dispute_status: Literal["open", "resolved"] | None
    created_at: datetime
    updated_at: datetime
