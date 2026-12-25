"""GET /admin/overview: queue counts and platform totals for the dashboard home. Plain counts,
one grouped query per table, so it stays cheap enough to load on every visit."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    CraftsmanProfile,
    Dispute,
    Job,
    Listing,
    Order,
    PortfolioItem,
    Product,
    Report,
    SellerProfile,
    ServiceRequest,
    TransportArrangement,
    User,
)
from app.schemas.overview import AdminOverviewOut


def _by_status(db: Session, col, *where) -> dict[str, int]:
    return dict(db.execute(select(col, func.count()).where(*where).group_by(col)).all())


def overview(db: Session) -> AdminOverviewOut:
    now = datetime.now(UTC)
    sellers = _by_status(db, SellerProfile.status)
    craftsmen = _by_status(db, CraftsmanProfile.status)
    listings = _by_status(db, Listing.status)
    products = _by_status(db, Product.status)
    accounts = dict(db.execute(select(User.is_active, func.count()).where(User.is_admin.is_(False))
                               .group_by(User.is_active)).all())
    new = db.scalar(select(func.count()).select_from(User).where(
        User.is_admin.is_(False), User.created_at >= now - timedelta(days=7)))
    return AdminOverviewOut(
        generated_at=now,
        queues=dict(
            seller_approvals=sellers.get("pending", 0), craftsman_approvals=craftsmen.get("pending", 0),
            listings=listings.get("pending_review", 0), products=products.get("pending_review", 0),
            portfolio_items=_by_status(db, PortfolioItem.status).get("pending", 0),
            disputes=_by_status(db, Dispute.status).get("open", 0),
            reports=_by_status(db, Report.status).get("open", 0),
            transport=_by_status(db, TransportArrangement.status).get("pending", 0),
        ),
        users=dict(total=sum(accounts.values()), active=accounts.get(True, 0), deactivated=accounts.get(False, 0),
                   sellers=sellers, craftsmen=craftsmen, new_last_7_days=new),
        orders_by_status=_by_status(db, Order.status),
        jobs_by_status=_by_status(db, Job.status),
        requests_by_status=_by_status(db, ServiceRequest.status),
        public_jobs_open=db.scalar(select(func.count()).select_from(ServiceRequest).where(
            ServiceRequest.visibility == "open", ServiceRequest.status == "open",
            ServiceRequest.open_until > now)) or 0,
        listings_by_status=listings,
        products_by_status=products,
    )
