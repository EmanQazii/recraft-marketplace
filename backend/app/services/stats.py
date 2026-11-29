"""Seller and craftsman statistics (task 7.1, C31), all time, read straight from the records.

Seller
  sales               completed material orders where this seller is the provider; the total is
                      the items only (delivery fees go to whoever delivered)
  response rate       new orders the seller answered (confirmed, revised the fee or rejected)
                      against those left to expire while still placed. An overdue placed order
                      the sweep has not reached yet already counts as missed.
  listing projects    how many published projects each live listing can supply (task 4.6 links)

Craftsman
  jobs                by status; earnings are the agreed totals of completed jobs
  quote acceptance    accepted / decided, where decided leaves out quotes still valid and waiting
  response rate       invitations quoted or declined against those whose response window passed
                      with no answer (expiry is lazy, so an overdue invitation counts too)
  rating              the profile average from visible reviews (phase 21)
  product sales       completed product orders where this craftsman is the provider
"""

from datetime import UTC, datetime

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    CraftsmanProfile,
    Job,
    Listing,
    ListingEvent,
    ListingTemplateLink,
    Order,
    OrderItem,
    OrderStatusHistory,
    Product,
    Quote,
    RequestInvitation,
    SellerProfile,
    Template,
    User,
)
from app.schemas.stats import CraftsmanStatsOut, MeStatsOut, SellerStatsOut
from app.services.capabilities import load_profile

SHOWN = ("approved", "suspended")  # profiles that have had a Stats chip
ACTIVE_JOBS = ("accepted", "materials_pending", "in_progress", "ready")
TOP_LISTINGS = 10


def _now() -> datetime:
    return datetime.now(UTC)


def _rate(answered: int, missed: int) -> dict:
    total = answered + missed
    return dict(rate=round(answered / total, 4) if total else None, answered=answered, missed=missed)


def _by_status(db: Session, col, where) -> dict[str, int]:
    return dict(db.execute(select(col, func.count()).where(where).group_by(col)).all())


# ---------- seller ----------

def seller_stats(db: Session, seller: SellerProfile) -> SellerStatsOut:
    now = _now()
    mine = and_(Order.seller_id == seller.id, Order.order_type == "material")
    completed = and_(mine, Order.status == "completed")
    sales_count, sales_total = db.execute(select(func.count(), func.coalesce(func.sum(Order.items_total), 0))
                                          .where(completed)).one()
    units = db.scalar(select(func.coalesce(func.sum(OrderItem.quantity), 0))
                      .join(Order, Order.id == OrderItem.order_id).where(completed))

    left_placed = select(OrderStatusHistory.order_id).where(OrderStatusHistory.from_status == "placed")
    answered = db.scalar(select(func.count()).select_from(Order).where(mine, Order.id.in_(
        left_placed.where(OrderStatusHistory.actor_type == "provider"))))
    missed = db.scalar(select(func.count()).select_from(Order).where(mine, or_(
        Order.id.in_(left_placed.where(OrderStatusHistory.to_status == "expired")),
        and_(Order.status == "placed", Order.expires_at <= now))))

    projects = (select(func.count()).select_from(ListingTemplateLink)
                .join(Template, Template.id == ListingTemplateLink.template_id)
                .where(ListingTemplateLink.listing_id == Listing.id, Template.status == "published")
                .scalar_subquery())
    views = (select(func.count()).select_from(ListingEvent)
             .where(ListingEvent.listing_id == Listing.id, ListingEvent.event_type == "view").scalar_subquery())
    top = db.execute(select(Listing.id, Listing.title, Listing.status, projects.label("p"), views.label("v"))
                     .where(Listing.seller_id == seller.id, Listing.status.in_(("active", "sold_out")))
                     .order_by(projects.desc(), views.desc(), Listing.id.desc()).limit(TOP_LISTINGS))
    return SellerStatsOut(
        profile_status=seller.status,
        listings_by_status=_by_status(db, Listing.status, Listing.seller_id == seller.id),
        orders_by_status=_by_status(db, Order.status, mine),
        sales_count=sales_count, sales_total=int(sales_total), units_sold=int(units),
        response_rate=_rate(answered, missed),
        top_listings=[dict(listing_id=i, title=t, status=s, project_count=p, views=v) for i, t, s, p, v in top],
    )


# ---------- craftsman ----------

def craftsman_stats(db: Session, craftsman: CraftsmanProfile) -> CraftsmanStatsOut:
    now = _now()
    jobs = _by_status(db, Job.status, Job.craftsman_id == craftsman.id)
    earnings = db.scalar(select(func.coalesce(func.sum(Job.agreed_total), 0))
                         .where(Job.craftsman_id == craftsman.id, Job.status == "completed"))

    inv = RequestInvitation
    mine = inv.craftsman_id == craftsman.id
    has_quote = exists().where(Quote.invitation_id == inv.id)
    live_quote = exists().where(Quote.invitation_id == inv.id, Quote.status == "active", Quote.valid_until > now)
    count = lambda *w: db.scalar(select(func.count()).select_from(inv).where(mine, *w))  # noqa: E731
    invitations, quoted = count(), count(has_quote)
    accepted = count(inv.status == "accepted")
    waiting = count(inv.status == "quoted", live_quote)
    decided = quoted - waiting
    answered = count(inv.responded_at.is_not(None))
    missed = count(inv.responded_at.is_(None), or_(
        inv.status == "expired", and_(inv.status == "requested", inv.expires_at <= now)))

    product_orders = and_(Order.craftsman_id == craftsman.id, Order.order_type == "product",
                          Order.status == "completed")
    p_count, p_total = db.execute(select(func.count(), func.coalesce(func.sum(Order.items_total), 0))
                                  .where(product_orders)).one()
    return CraftsmanStatsOut(
        profile_status=craftsman.status, jobs_by_status=jobs, jobs_completed=jobs.get("completed", 0),
        jobs_active=sum(jobs.get(s, 0) for s in ACTIVE_JOBS), job_earnings=int(earnings),
        quotes=dict(invitations=invitations, quoted=quoted, accepted=accepted, waiting=waiting,
                    acceptance_ratio=round(accepted / decided, 4) if decided else None),
        response_rate=_rate(answered, missed),
        rating_avg=float(craftsman.rating_avg) if craftsman.rating_avg is not None else None,
        rating_count=craftsman.rating_count,
        products_by_status=_by_status(db, Product.status, Product.craftsman_id == craftsman.id),
        product_sales_count=p_count, product_sales_total=int(p_total),
    )


def for_user(db: Session, user: User) -> MeStatsOut:
    seller = load_profile(db, user.id, "seller")
    craftsman = load_profile(db, user.id, "craftsman")
    return MeStatsOut(
        seller=seller_stats(db, seller) if seller is not None and seller.status in SHOWN else None,
        craftsman=craftsman_stats(db, craftsman) if craftsman is not None and craftsman.status in SHOWN else None,
    )
