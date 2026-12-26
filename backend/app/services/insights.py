"""Insights for one seller or one craftsman: their own sales, earnings, what they owe ReCraft and
how buyers rate them, over a period of Pakistan-time days. Same shape as the admin reports, so
the app shows them and the CSV and PDF statements reuse the admin export.

Earnings are what the provider keeps from completed sales:
    seller order     total, less the commission on the items, less a ReCraft transport fee
                     (that fee is ReCraft's; a seller's own delivery fee is the seller's)
    product order    the same, for a craftsman's finished products
    job              the agreed price, less the commission on the labour fee
Commission uses the rate each order or job was made with.
"""

from datetime import date

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.models import (
    CraftsmanProfile,
    Job,
    JobPayment,
    Listing,
    ListingEvent,
    Order,
    OrderItem,
    Quote,
    RequestInvitation,
    Review,
    SellerProfile,
    ServiceRequest,
)
from app.schemas.analytics import AnalyticsReportOut, AnalyticsSeries
from app.services.analytics import (
    JOB_COMMISSION,
    JOB_STATUS_LABELS,
    METHOD_LABELS,
    OPEN_JOB,
    ORDER_COMMISSION,
    ORDER_STATUS_LABELS,
    PKT,
    TRANSPORT_FEE,
    Period,
    Window,
    _bucket,
    _cols,
    _counts_by_bucket,
    _done_jobs,
    _done_orders,
    _in,
    _label,
    _measure,
    _now_measure,
    _num,
    _pct,
    _series,
    _table,
    make_period,
    today_pkt,
)

ORDER_EARNINGS = Order.total - ORDER_COMMISSION - TRANSPORT_FEE
JOB_EARNINGS = Job.agreed_total - JOB_COMMISSION
STATEMENT_ROWS = 500
SHOWN = Review.is_removed.is_(False)

TITLES = {"seller": ("Seller insights", "Your orders, earnings, commission and ratings"),
          "craftsman": ("Craftsman insights", "Your jobs, product sales, earnings, commission and ratings")}

EARNINGS_NOTE = ("Payments happen outside the app. Earnings are what you keep from sales completed in the period: "
                 "the amount the buyer paid, less ReCraft's commission{transport}. Commission is the rate in force "
                 "when each {what} was made, and it is what you owe ReCraft for the period.")


def _report(key: str, name: str, p: Period, metrics, series, tables, notes) -> AnalyticsReportOut:
    title, description = TITLES[key]
    return AnalyticsReportOut(key=key, title=title, description=f"{description}, for {name}.", period=p.out(),
                              generated_at=p.now_at, metrics=metrics, series=series, tables=tables, notes=notes)


def _money_series(db: Session, p: Period, parts) -> AnalyticsSeries:
    """Earnings and commission by bucket, summed over (column, where, earnings, commission, join) parts."""
    earnings: dict[date, float] = {}
    commission: dict[date, float] = {}
    for col, where, earn, comm, join in parts:
        for out, value in ((earnings, earn), (commission, comm)):
            for b, v in _bucket_sum(db, p, col, where, value, join).items():
                out[b] = out.get(b, 0.0) + v
    return _series("money", "Earnings and commission", "rs", p,
                   [("earnings", "Your earnings", earnings), ("commission", "Commission to ReCraft", commission)])


def _bucket_sum(db: Session, p: Period, col, where, value, join) -> dict[date, float]:
    if join is None:
        return _counts_by_bucket(db, p, col, *where, value=func.sum(value))
    b = _bucket(col, p.interval).label("b")
    stmt = select(b, func.sum(value)).select_from(Job).join(*join).where(_in(col, p.window), *where).group_by(b)
    return {r[0]: _num(r[1]) for r in db.execute(stmt).all()}


# ---------- seller ----------

def seller(db: Session, sp: SellerProfile, p: Period) -> AnalyticsReportOut:
    mine = Order.seller_id == sp.id
    w = p.window

    def received(x: Window, *where) -> int:
        return db.scalar(select(func.count()).select_from(Order).where(mine, _in(Order.created_at, x), *where)) or 0

    def done_sum(value):
        return lambda x: db.scalar(select(func.coalesce(func.sum(value), 0)).where(mine, *_done_orders(x)))

    metrics = [
        _measure("received", "Orders received", "count", lambda x: received(x), p),
        _measure("completed", "Orders completed", "count", lambda x: db.scalar(
            select(func.count()).select_from(Order).where(mine, *_done_orders(x))), p),
        _measure("completion_rate", "Completion rate", "percent", lambda x: _pct(
            received(x, Order.status == "completed"), received(x)), p, "Of the orders received in the period"),
        _measure("earnings", "Your earnings", "rs", done_sum(ORDER_EARNINGS), p, "After ReCraft's commission"),
        _measure("commission", "Commission to ReCraft", "rs", done_sum(ORDER_COMMISSION), p,
                 "What you owe for the period"),
        _measure("rating", "Average rating", "rating", lambda x: db.scalar(
            select(func.avg(Review.rating)).where(Review.seller_id == sp.id, SHOWN, _in(Review.created_at, x))), p,
            "From reviews posted in the period"),
        _measure("views", "Listing views", "count", lambda x: db.scalar(
            select(func.count()).select_from(ListingEvent).join(Listing, Listing.id == ListingEvent.listing_id)
            .where(Listing.seller_id == sp.id, ListingEvent.event_type == "view", _in(ListingEvent.created_at, x))),
            p),
        _now_measure("waiting", "Waiting for your answer", "count", db.scalar(
            select(func.count()).select_from(Order).where(mine, Order.status == "placed")),
            "Requests to accept or decline"),
    ]
    series = [
        _series("orders", "Orders received and completed", "count", p, [
            ("received", "Received", _counts_by_bucket(db, p, Order.created_at, mine)),
            ("completed", "Completed", _counts_by_bucket(db, p, Order.completed_at, mine,
                                                         Order.status == "completed"))]),
        _money_series(db, p, [(Order.completed_at, [mine, Order.status == "completed"], ORDER_EARNINGS,
                               ORDER_COMMISSION, None)]),
    ]

    items = (select(OrderItem.order_id, func.string_agg(OrderItem.title, ", ").label("titles"))
             .group_by(OrderItem.order_id).subquery())
    statement = [dict(completed=c.astimezone(PKT).date().isoformat(), order=f"Order #{oid}", items=it or "",
                      delivery=_label(METHOD_LABELS, m), items_total=_num(it_total), delivery_fee=_num(fee),
                      rate=_num(rate), commission=_num(comm), earnings=_num(earn))
                 for oid, c, it, m, it_total, fee, rate, comm, earn in db.execute(
                     select(Order.id, Order.completed_at, items.c.titles, Order.delivery_method, Order.items_total,
                            Order.delivery_fee, Order.commission_percent, ORDER_COMMISSION, ORDER_EARNINGS)
                     .outerjoin(items, items.c.order_id == Order.id).where(mine, *_done_orders(w))
                     .order_by(Order.completed_at, Order.id).limit(STATEMENT_ROWS)).all()]
    best = [dict(title=t, orders=n, pieces=_num(q), value=_num(v)) for t, n, q, v in db.execute(
        select(OrderItem.title, func.count(distinct(Order.id)), func.sum(OrderItem.quantity),
               func.sum(OrderItem.line_total))
        .join(Order, Order.id == OrderItem.order_id).where(mine, *_done_orders(w))
        .group_by(OrderItem.title).order_by(func.sum(OrderItem.line_total).desc()).limit(10)).all()]
    viewed = (select(ListingEvent.listing_id, func.count().label("views"))
              .where(ListingEvent.event_type == "view", _in(ListingEvent.created_at, w))
              .group_by(ListingEvent.listing_id).subquery())
    ordered = (select(OrderItem.listing_id, func.count(distinct(OrderItem.order_id)).label("orders"))
               .join(Order, Order.id == OrderItem.order_id).where(mine, _in(Order.created_at, w))
               .group_by(OrderItem.listing_id).subquery())
    views = [dict(title=t, views=v, orders=o or 0, conversion=_pct(o or 0, v)) for t, v, o in db.execute(
        select(Listing.title, viewed.c.views, ordered.c.orders).join(viewed, viewed.c.listing_id == Listing.id)
        .outerjoin(ordered, ordered.c.listing_id == Listing.id).where(Listing.seller_id == sp.id)
        .order_by(viewed.c.views.desc(), Listing.title).limit(10)).all()]
    status = [dict(status=_label(ORDER_STATUS_LABELS, s), orders=n, value=_num(v)) for s, n, v in db.execute(
        select(Order.status, func.count(), func.sum(Order.total)).where(mine, _in(Order.created_at, w))
        .group_by(Order.status).order_by(func.count().desc())).all()]
    tables = [
        _table("statement", "Completed orders", _cols(
            ("completed", "Completed", "date"), ("order", "Order", "text"), ("items", "Items", "text"),
            ("delivery", "Delivery", "text"), ("items_total", "Items", "rs"), ("delivery_fee", "Delivery fee", "rs"),
            ("rate", "Commission rate", "percent"), ("commission", "Commission", "rs"),
            ("earnings", "Your earnings", "rs")), statement,
            note="Your statement for the period. A ReCraft transport fee is paid to ReCraft, not to you."),
        _table("best", "Best-selling items", _cols(("title", "Item", "text"), ("orders", "Orders", "count"),
                                                   ("pieces", "Pieces", "count"), ("value", "Value", "rs")), best,
               note="From completed orders."),
        _table("viewed", "Most viewed listings", _cols(("title", "Listing", "text"), ("views", "Views", "count"),
                                                       ("orders", "Orders", "count"),
                                                       ("conversion", "Orders per 100 views", "percent")), views),
        _table("status", "Orders received, by where they stand", _cols(
            ("status", "Status now", "text"), ("orders", "Orders", "count"), ("value", "Value", "rs")), status),
    ]
    notes = [EARNINGS_NOTE.format(transport=" and any ReCraft transport fee", what="order")]
    return _report("seller", sp.business_name, p, metrics, series, tables, notes)


# ---------- craftsman ----------

def craftsman(db: Session, cp: CraftsmanProfile, p: Period) -> AnalyticsReportOut:
    jobs_mine = Job.craftsman_id == cp.id
    orders_mine = Order.craftsman_id == cp.id
    inv_mine = RequestInvitation.craftsman_id == cp.id
    w = p.window
    today = today_pkt(p.now_at)
    quote_join = (Quote, Quote.id == Job.quote_id)

    def invitations(x: Window) -> int:
        return db.scalar(select(func.count()).select_from(RequestInvitation)
                         .where(inv_mine, _in(RequestInvitation.created_at, x))) or 0

    def quoted(x: Window) -> int:
        return db.scalar(select(func.count(distinct(Quote.invitation_id)))
                         .join(RequestInvitation, RequestInvitation.id == Quote.invitation_id)
                         .where(inv_mine, _in(Quote.created_at, x))) or 0

    def hired(x: Window) -> int:
        return db.scalar(select(func.count()).select_from(Job).where(jobs_mine, _in(Job.created_at, x))) or 0

    def job_sum(value):
        return lambda x: _num(db.scalar(select(func.sum(value)).select_from(Job).join(*quote_join)
                                        .where(jobs_mine, *_done_jobs(x))))

    def order_sum(value):
        return lambda x: _num(db.scalar(select(func.sum(value)).where(orders_mine, *_done_orders(x))))

    metrics = [
        _measure("requests", "Requests received", "count", invitations, p, "Invites and job-board requests"),
        _measure("quoted", "Requests quoted", "count", quoted, p),
        _measure("won", "Quotes won", "percent", lambda x: _pct(hired(x), quoted(x)), p,
                 "Jobs started for each request you quoted"),
        _measure("jobs_completed", "Jobs completed", "count", lambda x: db.scalar(
            select(func.count()).select_from(Job).where(jobs_mine, *_done_jobs(x))), p),
        _measure("products_sold", "Product orders completed", "count", lambda x: db.scalar(
            select(func.count()).select_from(Order).where(orders_mine, *_done_orders(x))), p),
        _measure("earnings", "Your earnings", "rs",
                 lambda x: job_sum(JOB_EARNINGS)(x) + order_sum(ORDER_EARNINGS)(x), p, "After ReCraft's commission"),
        _measure("commission", "Commission to ReCraft", "rs",
                 lambda x: job_sum(JOB_COMMISSION)(x) + order_sum(ORDER_COMMISSION)(x), p,
                 "What you owe for the period"),
        _measure("rating", "Average rating", "rating", lambda x: db.scalar(
            select(func.avg(Review.rating)).where(Review.craftsman_id == cp.id, SHOWN, _in(Review.created_at, x))),
            p, "From reviews posted in the period"),
        _now_measure("open_jobs", "Open jobs", "count", db.scalar(
            select(func.count()).select_from(Job).where(jobs_mine, Job.status.in_(OPEN_JOB)))),
        _now_measure("overdue", "Overdue right now", "count", db.scalar(
            select(func.count()).select_from(Job).where(jobs_mine, Job.status.in_(OPEN_JOB[:3]),
                                                        Job.agreed_date < today)), "Past the agreed date, not ready"),
    ]
    quotes_by = {}
    qb = _bucket(Quote.created_at, p.interval).label("b")
    for b, n in db.execute(select(qb, func.count(distinct(Quote.invitation_id)))
                           .join(RequestInvitation, RequestInvitation.id == Quote.invitation_id)
                           .where(inv_mine, _in(Quote.created_at, w)).group_by(qb)).all():
        quotes_by[b] = _num(n)
    series = [
        _series("work", "Requests quoted and jobs completed", "count", p, [
            ("quoted", "Quoted", quotes_by),
            ("completed", "Jobs completed", _counts_by_bucket(db, p, Job.completed_at, jobs_mine,
                                                              Job.status == "completed"))]),
        _money_series(db, p, [
            (Job.completed_at, [jobs_mine, Job.status == "completed"], JOB_EARNINGS, JOB_COMMISSION, quote_join),
            (Order.completed_at, [orders_mine, Order.status == "completed"], ORDER_EARNINGS, ORDER_COMMISSION, None)]),
    ]

    statement = []
    for jid, c, title, total, labour, rate, comm, earn in db.execute(
            select(Job.id, Job.completed_at, ServiceRequest.title, Job.agreed_total, Quote.labour_fee,
                   Job.commission_percent, JOB_COMMISSION, JOB_EARNINGS)
            .join(*quote_join).join(ServiceRequest, ServiceRequest.id == Job.request_id)
            .where(jobs_mine, *_done_jobs(w)).limit(STATEMENT_ROWS)).all():
        statement.append(dict(completed=c, sale=f"Job #{jid}", what=title, total=_num(total), base=_num(labour),
                              rate=_num(rate), commission=_num(comm), earnings=_num(earn)))
    items = (select(OrderItem.order_id, func.string_agg(OrderItem.title, ", ").label("titles"))
             .group_by(OrderItem.order_id).subquery())
    for oid, c, it, total, it_total, rate, comm, earn in db.execute(
            select(Order.id, Order.completed_at, items.c.titles, Order.total, Order.items_total,
                   Order.commission_percent, ORDER_COMMISSION, ORDER_EARNINGS)
            .outerjoin(items, items.c.order_id == Order.id).where(orders_mine, *_done_orders(w))
            .limit(STATEMENT_ROWS)).all():
        statement.append(dict(completed=c, sale=f"Order #{oid}", what=it or "", total=_num(total),
                              base=_num(it_total), rate=_num(rate), commission=_num(comm), earnings=_num(earn)))
    statement.sort(key=lambda r: (r["completed"], r["sale"]))
    for r in statement:
        r["completed"] = r["completed"].astimezone(PKT).date().isoformat()

    products = [dict(title=t, orders=n, pieces=_num(q), value=_num(v)) for t, n, q, v in db.execute(
        select(OrderItem.title, func.count(distinct(Order.id)), func.sum(OrderItem.quantity),
               func.sum(OrderItem.line_total))
        .join(Order, Order.id == OrderItem.order_id).where(orders_mine, *_done_orders(w))
        .group_by(OrderItem.title).order_by(func.sum(OrderItem.line_total).desc()).limit(10)).all()]
    status = [dict(status=_label(JOB_STATUS_LABELS, s), jobs=n, value=_num(v)) for s, n, v in db.execute(
        select(Job.status, func.count(), func.sum(Job.agreed_total)).where(jobs_mine, _in(Job.created_at, w))
        .group_by(Job.status).order_by(func.count().desc())).all()]
    paid = (select(JobPayment.job_id, func.sum(JobPayment.amount).label("paid"))
            .group_by(JobPayment.job_id).subquery())
    owed = Job.agreed_total - func.coalesce(paid.c.paid, 0)
    to_collect = [dict(job=f"Job #{jid}", what=title, status=_label(JOB_STATUS_LABELS, s), agreed=_num(a),
                       paid=_num(pd), owed=_num(o))
                  for jid, title, s, a, pd, o in db.execute(
                      select(Job.id, ServiceRequest.title, Job.status, Job.agreed_total,
                             func.coalesce(paid.c.paid, 0), owed)
                      .join(ServiceRequest, ServiceRequest.id == Job.request_id)
                      .outerjoin(paid, paid.c.job_id == Job.id)
                      .where(jobs_mine, Job.status.in_((*OPEN_JOB, "completed")), owed > 0)
                      .order_by(owed.desc()).limit(25)).all()]
    tables = [
        _table("statement", "Completed jobs and product orders", _cols(
            ("completed", "Completed", "date"), ("sale", "Sale", "text"), ("what", "What", "text"),
            ("total", "Buyer paid", "rs"), ("base", "Commission on", "rs"), ("rate", "Commission rate", "percent"),
            ("commission", "Commission", "rs"), ("earnings", "Your earnings", "rs")), statement,
            note="Your statement for the period. Commission is on a job's labour fee and on a product order's "
                 "items."),
        _table("products", "Products sold", _cols(("title", "Product", "text"), ("orders", "Orders", "count"),
                                                  ("pieces", "Pieces", "count"), ("value", "Value", "rs")),
               products, note="From completed product orders."),
        _table("status", "Jobs started in the period", _cols(
            ("status", "Status now", "text"), ("jobs", "Jobs", "count"), ("value", "Value", "rs")), status),
        _table("to_collect", "Money still to collect", _cols(
            ("job", "Job", "text"), ("what", "What", "text"), ("status", "Status", "text"),
            ("agreed", "Agreed price", "rs"), ("paid", "Paid so far", "rs"), ("owed", "Still to collect", "rs")),
            to_collect, note="Right now, from the payments recorded in each job."),
    ]
    notes = [EARNINGS_NOTE.format(transport=" (on a job's labour fee) and any ReCraft transport fee",
                                  what="job or order")]
    return _report("craftsman", cp.display_name, p, metrics, series, tables, notes)


def build_seller(db: Session, sp: SellerProfile, start: date | None, end: date | None) -> AnalyticsReportOut:
    return seller(db, sp, make_period(start, end))


def build_craftsman(db: Session, cp: CraftsmanProfile, start: date | None, end: date | None) -> AnalyticsReportOut:
    return craftsman(db, cp, make_period(start, end))

