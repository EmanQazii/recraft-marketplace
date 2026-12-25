"""Admin read-only views of orders, project requests and commission jobs (admin phase A7).

The lists are compact rows built with a few grouped queries per page; the details reuse
orders.order_out, requests.request_out and jobs.job_out, which already serve the admin role,
so the admin sees exactly what the parties see (plus phones, which admins always see).
"""

from typing import Any

from sqlalchemy import Select, exists, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.core.errors import AppError
from app.models import (
    CraftsmanProfile,
    Dispute,
    Job,
    JobPayment,
    Order,
    OrderItem,
    Quote,
    RequestInvitation,
    SellerProfile,
    ServiceRequest,
    User,
)
from app.schemas.common import PageParams, paginate
from app.services import jobs as jobs_svc
from app.services import orders as orders_svc
from app.services import requests as requests_svc


def _like(q: str | None) -> str | None:
    q = (q or "").strip()
    return f"%{q}%" if q else None


def _names(db: Session, user_ids: set[int]) -> dict[int, str]:
    if not user_ids:
        return {}
    return dict(db.execute(select(User.id, User.full_name).where(User.id.in_(user_ids))).all())


def _disputes(db: Session, col, ids: list[int]) -> dict[int, tuple[int, str]]:
    """The latest dispute per order or job: {id: (dispute_id, status)}."""
    if not ids:
        return {}
    rows = db.execute(select(col, Dispute.id, Dispute.status).where(col.in_(ids)).order_by(Dispute.id))
    return {owner: (did, status) for owner, did, status in rows}


# ---------- orders ----------

def list_orders(db: Session, params: PageParams, status: list[str], order_type: str | None,
                delivery_method: str | None, q: str | None, buyer_id: int | None, seller_id: int | None,
                craftsman_id: int | None, job_id: int | None) -> tuple[list[dict[str, Any]], int]:
    """Newest first."""
    stmt: Select = select(Order).order_by(Order.created_at.desc(), Order.id.desc())
    if status:
        stmt = stmt.where(Order.status.in_(status))
    if order_type:
        stmt = stmt.where(Order.order_type == order_type)
    if delivery_method:
        stmt = stmt.where(Order.delivery_method == delivery_method)
    for col, value in ((Order.buyer_id, buyer_id), (Order.seller_id, seller_id),
                       (Order.craftsman_id, craftsman_id), (Order.job_id, job_id)):
        if value is not None:
            stmt = stmt.where(col == value)
    like = _like(q)
    if like:
        buyer = aliased(User)
        stmt = (stmt.join(buyer, buyer.id == Order.buyer_id)
                .outerjoin(SellerProfile, SellerProfile.id == Order.seller_id)
                .outerjoin(CraftsmanProfile, CraftsmanProfile.id == Order.craftsman_id)
                .where(or_(buyer.full_name.ilike(like), buyer.email.ilike(like),
                           SellerProfile.business_name.ilike(like), CraftsmanProfile.display_name.ilike(like),
                           exists().where(OrderItem.order_id == Order.id, OrderItem.title.ilike(like)))))
    rows, total = paginate(db, stmt, params)
    orders = [r[0] for r in rows]
    ids = [o.id for o in orders]

    items: dict[int, tuple[str, int]] = {}
    for oid, title, count in db.execute(
            select(OrderItem.order_id, func.min(OrderItem.title), func.count())
            .where(OrderItem.order_id.in_(ids or [-1])).group_by(OrderItem.order_id)):
        items[oid] = (title, count)
    sellers = dict(db.execute(select(SellerProfile.id, SellerProfile.business_name).where(
        SellerProfile.id.in_({o.seller_id for o in orders if o.seller_id} or {-1}))).all())
    makers = dict(db.execute(select(CraftsmanProfile.id, CraftsmanProfile.display_name).where(
        CraftsmanProfile.id.in_({o.craftsman_id for o in orders if o.craftsman_id} or {-1}))).all())
    names = _names(db, {o.buyer_id for o in orders})
    disputes = _disputes(db, Dispute.order_id, ids)

    out = []
    for o in orders:
        title, count = items.get(o.id, ("", 0))
        provider = (dict(kind="seller", id=o.seller_id, name=sellers.get(o.seller_id, ""))
                    if o.seller_id else dict(kind="craftsman", id=o.craftsman_id, name=makers.get(o.craftsman_id, "")))
        did, dstatus = disputes.get(o.id, (None, None))
        out.append(dict(
            id=o.id, order_type=o.order_type, status=o.status, delivery_method=o.delivery_method,
            buyer=dict(user_id=o.buyer_id, name=names.get(o.buyer_id, "")), provider=provider,
            title=title, item_count=count, total=o.total, delivery_fee=o.delivery_fee, job_id=o.job_id,
            dispute_id=did, dispute_status=dstatus, created_at=o.created_at, updated_at=o.updated_at))
    return out, total


def order_detail(db: Session, admin: User, order_id: int):
    order = db.get(Order, order_id)
    if order is None:
        raise AppError("NOT_FOUND", details={"order_id": order_id})
    return orders_svc.order_out(db, admin, order)


# ---------- project requests ----------

def list_requests(db: Session, params: PageParams, status: list[str], visibility: str | None,
                  request_type: str | None, q: str | None, customer_id: int | None,
                  craftsman_id: int | None) -> tuple[list[dict[str, Any]], int]:
    """Newest first. craftsman_id: requests that craftsman was invited to or quoted on."""
    stmt: Select = select(ServiceRequest).order_by(ServiceRequest.created_at.desc(), ServiceRequest.id.desc())
    if status:
        stmt = stmt.where(ServiceRequest.status.in_(status))
    if visibility:
        stmt = stmt.where(ServiceRequest.visibility == visibility)
    if request_type:
        stmt = stmt.where(ServiceRequest.request_type == request_type)
    if customer_id is not None:
        stmt = stmt.where(ServiceRequest.customer_id == customer_id)
    if craftsman_id is not None:
        stmt = stmt.where(exists().where(RequestInvitation.request_id == ServiceRequest.id,
                                         RequestInvitation.craftsman_id == craftsman_id))
    like = _like(q)
    if like:
        stmt = stmt.join(User, User.id == ServiceRequest.customer_id).where(
            or_(ServiceRequest.title.ilike(like), User.full_name.ilike(like), User.email.ilike(like)))
    rows, total = paginate(db, stmt, params)
    reqs = [r[0] for r in rows]
    ids = [r.id for r in reqs] or [-1]

    invitations = dict(db.execute(select(RequestInvitation.request_id, func.count())
                                  .where(RequestInvitation.request_id.in_(ids))
                                  .group_by(RequestInvitation.request_id)).all())
    quoted = dict(db.execute(select(RequestInvitation.request_id, func.count(func.distinct(Quote.invitation_id)))
                             .join(Quote, Quote.invitation_id == RequestInvitation.id)
                             .where(RequestInvitation.request_id.in_(ids))
                             .group_by(RequestInvitation.request_id)).all())
    jobs = dict(db.execute(select(Job.request_id, Job.id).where(Job.request_id.in_(ids))).all())
    names = _names(db, {r.customer_id for r in reqs})
    return [dict(
        id=r.id, title=r.title, request_type=r.request_type, visibility=r.visibility, status=r.status,
        customer=dict(user_id=r.customer_id, name=names.get(r.customer_id, "")), material_mode=r.material_mode,
        budget=r.budget, invitation_count=invitations.get(r.id, 0), quote_count=quoted.get(r.id, 0),
        open_until=r.open_until, job_id=jobs.get(r.id), created_at=r.created_at) for r in reqs], total


def request_detail(db: Session, admin: User, request_id: int):
    req = db.get(ServiceRequest, request_id)
    if req is None:
        raise AppError("NOT_FOUND", details={"request_id": request_id})
    return requests_svc.request_out(db, admin, req)


# ---------- commission jobs ----------

def list_jobs(db: Session, params: PageParams, status: list[str], q: str | None, customer_id: int | None,
              craftsman_id: int | None) -> tuple[list[dict[str, Any]], int]:
    """Newest first."""
    stmt: Select = (select(Job, ServiceRequest.title).join(ServiceRequest, ServiceRequest.id == Job.request_id)
                    .order_by(Job.created_at.desc(), Job.id.desc()))
    if status:
        stmt = stmt.where(Job.status.in_(status))
    if customer_id is not None:
        stmt = stmt.where(Job.customer_id == customer_id)
    if craftsman_id is not None:
        stmt = stmt.where(Job.craftsman_id == craftsman_id)
    like = _like(q)
    if like:
        customer = aliased(User)
        stmt = (stmt.join(customer, customer.id == Job.customer_id)
                .join(CraftsmanProfile, CraftsmanProfile.id == Job.craftsman_id)
                .where(or_(ServiceRequest.title.ilike(like), customer.full_name.ilike(like),
                           customer.email.ilike(like), CraftsmanProfile.display_name.ilike(like))))
    rows, total = paginate(db, stmt, params)
    jobs = [(j, title) for j, title in rows]
    ids = [j.id for j, _ in jobs]

    paid = dict(db.execute(select(JobPayment.job_id, func.sum(JobPayment.amount))
                           .where(JobPayment.job_id.in_(ids or [-1])).group_by(JobPayment.job_id)).all())
    makers = {c.id: c for c in db.scalars(select(CraftsmanProfile).where(
        CraftsmanProfile.id.in_({j.craftsman_id for j, _ in jobs} or {-1})))}
    names = _names(db, {j.customer_id for j, _ in jobs})
    disputes = _disputes(db, Dispute.job_id, ids)
    out = []
    for j, title in jobs:
        maker = makers.get(j.craftsman_id)
        did, dstatus = disputes.get(j.id, (None, None))
        out.append(dict(
            id=j.id, title=title, status=j.status,
            customer=dict(user_id=j.customer_id, name=names.get(j.customer_id, "")),
            craftsman=dict(user_id=maker.user_id if maker else 0, name=maker.display_name if maker else ""),
            craftsman_id=j.craftsman_id, request_id=j.request_id, agreed_total=j.agreed_total,
            paid_total=int(paid.get(j.id) or 0), agreed_date=j.agreed_date, dispute_id=did,
            dispute_status=dstatus, created_at=j.created_at, updated_at=j.updated_at))
    return out, total


def job_detail(db: Session, admin: User, job_id: int):
    job = db.get(Job, job_id)
    if job is None:
        raise AppError("NOT_FOUND", details={"job_id": job_id})
    return jobs_svc.job_out(db, admin, job)
