"""Admin read-only views of orders, project requests (direct and public jobs) and commission
jobs (admin phase A7). Nothing here changes state: disputes and transport have their own
routes, and every other move belongs to the parties."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin_operations import AdminJobRow, AdminOrderRow, AdminRequestRow
from app.schemas.common import Page, PageParams
from app.schemas.jobs import JobOut, JobStatus
from app.schemas.orders import DeliveryMethod, OrderOut, OrderStatus, OrderType
from app.schemas.requests import RequestOut, RequestStatus, RequestType
from app.services import admin_operations as svc

router = APIRouter()


@router.get("/orders", response_model=Page[AdminOrderRow])
def order_list(status: list[OrderStatus] = Query(default_factory=list, description="Repeat for several"),
               order_type: OrderType | None = None, delivery_method: DeliveryMethod | None = None,
               q: str | None = Query(default=None, max_length=100,
                                     description="Buyer name or email, seller or craftsman name, item title"),
               buyer_id: int | None = None, seller_id: int | None = None, craftsman_id: int | None = None,
               job_id: int | None = None, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Every order, newest first."""
    items, total = svc.list_orders(db, page, status, order_type, delivery_method, q, buyer_id, seller_id,
                                   craftsman_id, job_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/orders/{order_id}", response_model=OrderOut)
def order_detail(order_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.order_detail(db, admin, order_id)


@router.get("/requests", response_model=Page[AdminRequestRow])
def request_list(status: list[RequestStatus] = Query(default_factory=list, description="Repeat for several"),
                 visibility: Literal["direct", "open"] | None = Query(
                     default=None, description="direct: invited craftsmen; open: public jobs"),
                 type: RequestType | None = None,
                 q: str | None = Query(default=None, max_length=100, description="Title or customer"),
                 customer_id: int | None = None, craftsman_id: int | None = None,
                 page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Every project request, newest first."""
    items, total = svc.list_requests(db, page, status, visibility, type, q, customer_id, craftsman_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/requests/{request_id}", response_model=RequestOut)
def request_detail(request_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.request_detail(db, admin, request_id)


@router.get("/jobs", response_model=Page[AdminJobRow])
def job_list(status: list[JobStatus] = Query(default_factory=list, description="Repeat for several"),
             q: str | None = Query(default=None, max_length=100, description="Title, customer or craftsman"),
             customer_id: int | None = None, craftsman_id: int | None = None,
             page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Every commission job, newest first."""
    items, total = svc.list_jobs(db, page, status, q, customer_id, craftsman_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/jobs/{job_id}", response_model=JobOut)
def job_detail(job_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.job_detail(db, admin, job_id)
