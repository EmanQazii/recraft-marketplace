"""The "Made from reclaimed material" tag on products (task 7.2, C19).

A craftsman links a product to up to MAX_SOURCES sources:
  listing  a material listing it came from (one that went live, or one they bought)
  order    a material order they bought or paid for, or one linked to a job of theirs, that
           was not rejected, cancelled or expired
  job      one of their completed jobs, for its offcuts

A source is verified only through a completed order (C19), checked every time it is read:
  order    the order is completed
  listing  the craftsman has a completed order containing this listing
  job      the job has a completed material order linked to it

Kilograms reused come from the weight formula, stored when the link is made: the order's
weight; one unit of the listing (density x size, or the seller's override). A job link has no
weight: its offcuts are an unknown part of what the job used. reused_kg adds up the verified
sources with a weight.

Changing sources does not send an active product back to review: the tag says plainly what
is verified, and the admin sees the sources on the product detail.
"""

from collections import defaultdict
from typing import Any

from sqlalchemy import delete, exists, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import (
    CraftsmanProfile,
    Job,
    Listing,
    MaterialType,
    Order,
    OrderItem,
    Product,
    ProductMaterialSource,
    ServiceRequest,
)
from app.schemas.products import (
    ReclaimedOut,
    ReclaimedPublicOut,
    SourceOptionsOut,
    SourceOut,
    SourcePublicOut,
    SourcesIn,
)
from app.services.listings import weight_kg as listing_weight

DEAD_ORDER = ("rejected", "cancelled", "expired")
EDITABLE = ("draft", "pending_review", "rejected", "active", "sold_out")


def _kg(v) -> float | None:
    return round(float(v), 2) if v is not None else None


def has_tag():
    """For search filters: the product has at least one source."""
    return exists().where(ProductMaterialSource.product_id == Product.id)


# ---------- linking ----------

def _own_order_filter(user_id: int, craftsman_id: int):
    """Orders the craftsman bought, paid for, or that belong to one of their jobs."""
    own_jobs = select(Job.id).where(Job.craftsman_id == craftsman_id)
    return or_(Order.buyer_id == user_id, Order.payer_id == user_id, Order.job_id.in_(own_jobs))


def _resolve(db: Session, craftsman: CraftsmanProfile, kind: str, ref: int) -> float | None:
    """Checks one source and returns its weight. SOURCE_NOT_ALLOWED says why not."""
    if kind == "order":
        order = db.scalar(select(Order).where(Order.id == ref, _own_order_filter(craftsman.user_id, craftsman.id)))
        if order is None:
            raise AppError("SOURCE_NOT_ALLOWED", details={"order_id": ref, "reason": "not_your_order"})
        if order.order_type != "material":
            raise AppError("SOURCE_NOT_ALLOWED", details={"order_id": ref, "reason": "not_a_material_order"})
        if order.status in DEAD_ORDER:
            raise AppError("SOURCE_NOT_ALLOWED", details={"order_id": ref, "reason": "order_status",
                                                          "status": order.status})
        return _kg(order.weight_kg)
    if kind == "job":
        job = db.get(Job, ref)
        if job is None or job.craftsman_id != craftsman.id:
            raise AppError("SOURCE_NOT_ALLOWED", details={"job_id": ref, "reason": "not_your_job"})
        if job.status != "completed":
            raise AppError("SOURCE_NOT_ALLOWED", details={"job_id": ref, "reason": "job_not_completed",
                                                          "status": job.status})
        return None
    listing = db.get(Listing, ref)
    bought = db.scalar(select(OrderItem.id).join(Order, Order.id == OrderItem.order_id).where(
        OrderItem.listing_id == ref, _own_order_filter(craftsman.user_id, craftsman.id)).limit(1))
    if listing is None or (listing.published_at is None and bought is None):
        raise AppError("SOURCE_NOT_ALLOWED", details={"listing_id": ref, "reason": "listing_not_found"})
    density = db.scalar(select(MaterialType.density_kg_m3).where(MaterialType.id == listing.material_type_id))
    return _kg(listing_weight(listing, density))


def set_sources(db: Session, craftsman: CraftsmanProfile, product_id: int, body: SourcesIn) -> Product:
    from app.services.products import get_own  # products imports this module

    product = get_own(db, craftsman, product_id, for_update=True)
    if product.status not in EDITABLE:
        raise AppError("PRODUCT_NOT_EDITABLE", details={"status": product.status})
    rows = []
    for s in body.sources:
        kind, ref = s.key()
        weight = _resolve(db, craftsman, kind, ref)
        rows.append(ProductMaterialSource(product_id=product.id, listing_id=s.listing_id, order_id=s.order_id,
                                          job_id=s.job_id, weight_kg=weight, note=s.note))
    db.execute(delete(ProductMaterialSource).where(ProductMaterialSource.product_id == product.id))
    db.add_all(rows)
    db.commit()
    return product


def source_options(db: Session, craftsman: CraftsmanProfile) -> SourceOptionsOut:
    orders = list(db.scalars(select(Order).where(
        _own_order_filter(craftsman.user_id, craftsman.id), Order.order_type == "material",
        Order.status.not_in(DEAD_ORDER)).order_by(Order.created_at.desc(), Order.id.desc()).limit(100)))
    first_items: dict[int, list[str]] = defaultdict(list)
    if orders:
        for oid, title in db.execute(select(OrderItem.order_id, OrderItem.title)
                                     .where(OrderItem.order_id.in_([o.id for o in orders])).order_by(OrderItem.id)):
            first_items[oid].append(title)
    jobs = db.execute(select(Job, ServiceRequest.title).join(ServiceRequest, ServiceRequest.id == Job.request_id)
                      .where(Job.craftsman_id == craftsman.id, Job.status == "completed")
                      .order_by(Job.updated_at.desc(), Job.id.desc()).limit(100))
    return SourceOptionsOut(
        orders=[dict(order_id=o.id, title=_order_title(o.id, first_items[o.id]), status=o.status,
                     weight_kg=_kg(o.weight_kg), job_id=o.job_id, created_at=o.created_at) for o in orders],
        jobs=[dict(job_id=j.id, title=f"Job #{j.id}: {title}", completed_at=j.completed_at) for j, title in jobs])


def _order_title(order_id: int, items: list[str]) -> str:
    if not items:
        return f"Order #{order_id}"
    more = f" and {len(items) - 1} more" if len(items) > 1 else ""
    return f"Order #{order_id}: {items[0]}{more}"


# ---------- reading, batched ----------

def tags_for(db: Session, products: list[Product]) -> dict[int, ReclaimedOut]:
    """Product id -> tag, for products that have sources. A fixed number of queries."""
    ids = [p.id for p in products]
    if not ids:
        return {}
    sources = list(db.scalars(select(ProductMaterialSource).where(ProductMaterialSource.product_id.in_(ids))
                              .order_by(ProductMaterialSource.product_id, ProductMaterialSource.id)))
    if not sources:
        return {}
    owner = {pid: (uid, cid) for pid, uid, cid in db.execute(
        select(Product.id, CraftsmanProfile.user_id, CraftsmanProfile.id)
        .join(CraftsmanProfile, CraftsmanProfile.id == Product.craftsman_id).where(Product.id.in_(ids)))}
    order_ids = {s.order_id for s in sources if s.order_id}
    listing_ids = {s.listing_id for s in sources if s.listing_id}
    job_ids = {s.job_id for s in sources if s.job_id}

    orders: dict[int, tuple[str, list[str]]] = {}
    if order_ids:
        status = dict(db.execute(select(Order.id, Order.status).where(Order.id.in_(order_ids))).all())
        titles: dict[int, list[str]] = defaultdict(list)
        for oid, title in db.execute(select(OrderItem.order_id, OrderItem.title)
                                     .where(OrderItem.order_id.in_(order_ids)).order_by(OrderItem.id)):
            titles[oid].append(title)
        orders = {oid: (st, titles[oid]) for oid, st in status.items()}
    listings = dict(db.execute(select(Listing.id, Listing.title).where(Listing.id.in_(listing_ids))).all()) \
        if listing_ids else {}
    # (user id, listing id) pairs bought in a completed order, and jobs with a completed material order.
    bought: set[tuple[int, int]] = set()
    if listing_ids:
        users = {u for u, _ in owner.values()}
        for buyer, payer, lid in db.execute(
                select(Order.buyer_id, Order.payer_id, OrderItem.listing_id)
                .join(OrderItem, OrderItem.order_id == Order.id)
                .where(Order.status == "completed", OrderItem.listing_id.in_(listing_ids),
                       or_(Order.buyer_id.in_(users), Order.payer_id.in_(users)))):
            bought.update({(buyer, lid), (payer, lid)})
    jobs: dict[int, str] = {}
    done_jobs: set[int] = set()
    if job_ids:
        jobs = {j: f"Job #{j}: {t}" for j, t in db.execute(
            select(Job.id, ServiceRequest.title).join(ServiceRequest, ServiceRequest.id == Job.request_id)
            .where(Job.id.in_(job_ids)))}
        done_jobs = set(db.scalars(select(Order.job_id).where(Order.job_id.in_(job_ids), Order.status == "completed",
                                                              Order.order_type == "material")))

    out: dict[int, list[SourceOut]] = defaultdict(list)
    for s in sources:
        user_id, _ = owner[s.product_id]
        if s.order_id:
            st, items = orders.get(s.order_id, (None, []))
            kind, title, verified = "order", _order_title(s.order_id, items) if st else None, st == "completed"
        elif s.job_id:
            kind, title, verified = "job", jobs.get(s.job_id), s.job_id in done_jobs
        else:
            kind, title, verified = "listing", listings.get(s.listing_id), (user_id, s.listing_id) in bought
        out[s.product_id].append(SourceOut(id=s.id, kind=kind, title=title, listing_id=s.listing_id,
                                           order_id=s.order_id, job_id=s.job_id, verified=verified,
                                           weight_kg=_kg(s.weight_kg), note=s.note))
    tags = {}
    for pid, srcs in out.items():
        kg = [x.weight_kg for x in srcs if x.verified and x.weight_kg is not None]
        tags[pid] = ReclaimedOut(verified=any(x.verified for x in srcs), reused_kg=round(sum(kg), 2) if kg else None,
                                 sources=srcs)
    return tags


def public(tag: ReclaimedOut | None) -> ReclaimedPublicOut | None:
    """Without order and job ids: those belong to the craftsman and their customers."""
    if tag is None:
        return None
    return ReclaimedPublicOut(verified=tag.verified, reused_kg=tag.reused_kg, sources=[
        SourcePublicOut(**s.model_dump(include=set(SourcePublicOut.model_fields))) for s in tag.sources])


def card_flags(db: Session, products: list[Any]) -> dict[int, tuple[bool, bool]]:
    """Product id -> (has tag, verified) for search cards."""
    return {pid: (True, t.verified) for pid, t in tags_for(db, products).items()}
