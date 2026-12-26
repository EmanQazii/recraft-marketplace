"""Admin analytics: nine read-only reports over a period of Pakistan-time days.

Each report returns headline measures for the period and the period of the same length just
before it, charts bucketed by day (up to 62 days) or month, and breakdown tables. "Right now"
measures (open disputes, live listings) have no previous value.

Money: payments happen outside the app, so ReCraft's income is what it is owed. A completed
order owes its commission_percent of items_total, a completed job its commission_percent of the
accepted quote's labour fee, and a completed order with ReCraft transport its delivery fee.
"""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone
from typing import Any

from sqlalchemy import Date, and_, case, cast, distinct, exists, extract, func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import ColumnElement

from app.core.errors import AppError
from app.models import (
    AdminLog,
    CraftsmanProfile,
    Dispute,
    Job,
    JobPayment,
    Listing,
    ListingEvent,
    MaterialType,
    Order,
    OrderItem,
    OrderStatusHistory,
    Product,
    Quote,
    Report,
    RequestInvitation,
    Review,
    SellerProfile,
    ServiceRequest,
    TransportArrangement,
    User,
)
from app.schemas.analytics import (
    AnalyticsColumn,
    AnalyticsLine,
    AnalyticsMetric,
    AnalyticsPeriod,
    AnalyticsPoint,
    AnalyticsReportInfo,
    AnalyticsReportOut,
    AnalyticsSeries,
    AnalyticsTable,
)

PKT = timezone(timedelta(hours=5), "PKT")  # Pakistan has kept UTC+5 all year since 2009
DB_ZONE = "Asia/Karachi"
MAX_DAYS = 3 * 366
DAILY_UP_TO = 62

ORDER_STATUS_LABELS = {
    "placed": "Waiting for the seller", "fee_revised": "Waiting for the buyer to accept a fee",
    "confirmed": "Accepted", "ready": "Ready", "out_for_delivery": "Out for delivery", "completed": "Completed",
    "rejected": "Declined", "cancelled": "Cancelled", "expired": "Expired", "disputed": "In dispute",
    "settled": "Settled by ReCraft",
}
JOB_STATUS_LABELS = {
    "accepted": "Quote accepted", "materials_pending": "Waiting for materials", "in_progress": "In progress",
    "ready": "Ready", "completed": "Completed", "cancelled": "Cancelled", "disputed": "In dispute",
    "settled": "Settled by ReCraft",
}
METHOD_LABELS = {"pickup": "Self pickup", "seller_delivery": "Seller delivery",
                 "platform_arranged": "ReCraft transport"}
ACTOR_LABELS = {"buyer": "Buyer", "customer": "Customer", "provider": "Seller or craftsman",
                "craftsman": "Craftsman", "admin": "ReCraft admin", "system": "Automatic (timed out)"}
OUTCOME_LABELS = {"completed": "Completed: the seller or craftsman is paid", "cancelled": "Cancelled",
                  "settled": "Settled: a middle ground"}
PROFILE_STATUS_LABELS = {"draft": "Not submitted", "pending": "Waiting for approval", "approved": "Approved",
                         "rejected": "Rejected", "suspended": "Suspended"}
LISTING_STATUS_LABELS = {"draft": "Draft", "pending_review": "Waiting for review", "active": "Live",
                         "rejected": "Rejected", "sold_out": "Sold out", "archived": "Archived"}
TRANSPORT_STATUS_LABELS = {"pending": "Waiting for ReCraft", "arranged": "Arranged", "in_transit": "On the road",
                           "delivered": "Delivered", "cancelled": "Cancelled"}
REPORT_TARGET_LABELS = {"listing": "Material listing", "product": "Product", "craftsman": "Craftsman profile",
                        "job": "Job", "user": "User", "review": "Review"}
REPORT_REASON_LABELS = {"spam": "Spam", "scam": "Scam or fraud", "inappropriate": "Inappropriate",
                        "wrong_information": "Wrong information", "unsafe": "Unsafe", "harassment": "Harassment",
                        "other": "Other"}
REPORT_STATUS_LABELS = {"open": "Open", "reviewed": "Reviewed, no action", "actioned": "Action taken",
                        "dismissed": "Dismissed"}
VEHICLE_LABELS = {"motorbike": "Motorbike", "loader_rickshaw": "Loader rickshaw", "pickup": "Pickup",
                  "truck": "Truck"}
OPEN_JOB = ("accepted", "materials_pending", "in_progress", "ready")


# ---------- period ----------

@dataclass(frozen=True)
class Window:
    start: datetime  # inclusive
    end: datetime  # exclusive


@dataclass(frozen=True)
class Period:
    start: date
    end: date
    now_at: datetime

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    @property
    def interval(self) -> str:
        return "day" if self.days <= DAILY_UP_TO else "month"

    @property
    def window(self) -> Window:
        return Window(_at(self.start), _at(self.end + timedelta(days=1)))

    @property
    def previous(self) -> Window:
        return Window(_at(self.start - timedelta(days=self.days)), _at(self.start))

    def buckets(self) -> list[date]:
        if self.interval == "day":
            return [self.start + timedelta(days=i) for i in range(self.days)]
        out, d = [], self.start.replace(day=1)
        while d <= self.end:
            out.append(d)
            d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
        return out

    def out(self) -> AnalyticsPeriod:
        prev_end = self.start - timedelta(days=1)
        return AnalyticsPeriod(start=self.start, end=self.end, days=self.days, interval=self.interval,
                               previous_start=prev_end - timedelta(days=self.days - 1), previous_end=prev_end)


def _at(d: date) -> datetime:
    return datetime.combine(d, time.min, tzinfo=PKT)


def today_pkt(now: datetime | None = None) -> date:
    return (now or datetime.now(UTC)).astimezone(PKT).date()


def make_period(start: date | None, end: date | None, now: datetime | None = None) -> Period:
    """Defaults to the last 30 days up to today. The end is inclusive."""
    now = now or datetime.now(UTC)
    end = end or today_pkt(now)
    start = start or end - timedelta(days=29)
    if start > end or (end - start).days + 1 > MAX_DAYS:
        raise AppError("PERIOD_INVALID", details={"start": start.isoformat(), "end": end.isoformat()})
    return Period(start, end, now)


# ---------- small helpers ----------

def _in(col, w: Window) -> ColumnElement[bool]:
    return and_(col >= w.start, col < w.end)


def _bucket(col, interval: str):
    return cast(func.date_trunc(interval, func.timezone(DB_ZONE, col)), Date)


def _num(v: Any) -> float:
    return float(v or 0)


def _hours(seconds: Any) -> float | None:
    return None if seconds is None else round(float(seconds) / 3600, 2)


def _pct(part: float, whole: float) -> float | None:
    return round(part * 100 / whole, 1) if whole else None


def _label(labels: dict[str, str], key: str | None) -> str:
    if key is None:
        return "Not set"
    return labels.get(key, key.replace("_", " ").capitalize())


def _round(v: Any, unit: str) -> float | None:
    """Whole rupees, ratings and hours to 2 places, everything else to 1."""
    if v is None:
        return None
    return float(round(float(v))) if unit == "rs" else round(float(v), 2 if unit in ("rating", "hours") else 1)


def _measure(key: str, label: str, unit: str, fn: Callable[[Window], Any], p: Period,
             hint: str | None = None) -> AnalyticsMetric:
    return AnalyticsMetric(key=key, label=label, unit=unit, hint=hint, value=_round(fn(p.window), unit),
                           previous=_round(fn(p.previous), unit))


def _now_measure(key: str, label: str, unit: str, value: Any, hint: str | None = None) -> AnalyticsMetric:
    return AnalyticsMetric(key=key, label=label, unit=unit, hint=hint, value=_round(value, unit), compared=False)


def _counts_by_bucket(db: Session, p: Period, col, *where, value=None) -> dict[date, float]:
    b = _bucket(col, p.interval).label("b")
    rows = db.execute(select(b, value if value is not None else func.count()).where(_in(col, p.window), *where)
                      .group_by(b)).all()
    return {r[0]: _num(r[1]) for r in rows}


def _series(key: str, title: str, unit: str, p: Period,
            lines: list[tuple[str, str, dict[date, float]]]) -> AnalyticsSeries:
    return AnalyticsSeries(
        key=key, title=title, unit=unit,
        lines=[AnalyticsLine(key=k, label=label) for k, label, _ in lines],
        points=[AnalyticsPoint(bucket=b, values={k: data.get(b, 0.0) for k, _, data in lines})
                for b in p.buckets()],
    )


def _cols(*spec: tuple[str, str, str]) -> list[AnalyticsColumn]:
    return [AnalyticsColumn(key=k, label=label, unit=unit) for k, label, unit in spec]


def _table(key: str, title: str, columns: list[AnalyticsColumn], rows: list[dict[str, Any]],
           note: str | None = None) -> AnalyticsTable:
    return AnalyticsTable(key=key, title=title, columns=columns, rows=rows, note=note)


ORDER_COMMISSION = func.round(Order.items_total * Order.commission_percent / 100)
JOB_COMMISSION = func.round(Quote.labour_fee * Job.commission_percent / 100)
TRANSPORT_FEE = case((Order.delivery_method == "platform_arranged", Order.delivery_fee), else_=0)
PROVIDER_NAME = func.coalesce(SellerProfile.business_name, CraftsmanProfile.display_name)
PROVIDER_CITY = func.coalesce(SellerProfile.city, CraftsmanProfile.city, "Not set")


def _with_provider(stmt):
    return (stmt.outerjoin(SellerProfile, SellerProfile.id == Order.seller_id)
            .outerjoin(CraftsmanProfile, CraftsmanProfile.id == Order.craftsman_id))


def _done_orders(w: Window) -> list[ColumnElement[bool]]:
    return [Order.status == "completed", _in(Order.completed_at, w)]


def _done_jobs(w: Window) -> list[ColumnElement[bool]]:
    return [Job.status == "completed", _in(Job.completed_at, w)]


# ---------- money ----------

@dataclass
class Income:
    orders: int = 0
    order_sales: float = 0
    order_commission: float = 0
    transport: float = 0
    jobs: int = 0
    job_sales: float = 0
    job_commission: float = 0

    @property
    def sales(self) -> float:
        return self.order_sales + self.job_sales

    @property
    def recraft(self) -> float:
        return self.order_commission + self.job_commission + self.transport


def _income(db: Session, w: Window) -> Income:
    o = db.execute(select(func.count(), func.sum(Order.total), func.sum(ORDER_COMMISSION), func.sum(TRANSPORT_FEE))
                   .where(*_done_orders(w))).one()
    j = db.execute(select(func.count(), func.sum(Job.agreed_total), func.sum(JOB_COMMISSION))
                   .join(Quote, Quote.id == Job.quote_id).where(*_done_jobs(w))).one()
    return Income(orders=o[0], order_sales=_num(o[1]), order_commission=_num(o[2]), transport=_num(o[3]),
                  jobs=j[0], job_sales=_num(j[1]), job_commission=_num(j[2]))


def _income_series(db: Session, p: Period) -> AnalyticsSeries:
    commission = defaultdict(float)
    for b, v in _counts_by_bucket(db, p, Order.completed_at, Order.status == "completed",
                                  value=func.sum(ORDER_COMMISSION)).items():
        commission[b] += v
    jb = _bucket(Job.completed_at, p.interval).label("b")
    for b, v in db.execute(select(jb, func.sum(JOB_COMMISSION)).join(Quote, Quote.id == Job.quote_id)
                           .where(*_done_jobs(p.window)).group_by(jb)).all():
        commission[b] += _num(v)
    transport = _counts_by_bucket(db, p, Order.completed_at, Order.status == "completed",
                                  value=func.sum(TRANSPORT_FEE))
    return _series("income", "ReCraft income", "rs", p, [
        ("commission", "Commission", dict(commission)), ("transport", "Transport fees", transport)])


def _sales_series(db: Session, p: Period) -> AnalyticsSeries:
    sales = defaultdict(float)
    for b, v in _counts_by_bucket(db, p, Order.completed_at, Order.status == "completed",
                                  value=func.sum(Order.total)).items():
        sales[b] += v
    for b, v in _counts_by_bucket(db, p, Job.completed_at, Job.status == "completed",
                                  value=func.sum(Job.agreed_total)).items():
        sales[b] += v
    income = _income_series(db, p)
    recraft = {pt.bucket: pt.values["commission"] + pt.values["transport"] for pt in income.points}
    return _series("sales", "Sales and ReCraft income", "rs", p, [
        ("sales", "Sales value", dict(sales)), ("recraft", "ReCraft income", recraft)])


def _income_by_source(db: Session, w: Window) -> AnalyticsTable:
    rows = []
    for order_type, label in (("material", "Material orders"), ("product", "Product orders")):
        n, sales, commission = db.execute(select(func.count(), func.sum(Order.total), func.sum(ORDER_COMMISSION))
                                          .where(*_done_orders(w), Order.order_type == order_type)).one()
        rows.append(dict(source=label, completed=n, sales=_num(sales), recraft=_num(commission)))
    n, sales, commission = db.execute(select(func.count(), func.sum(Job.agreed_total), func.sum(JOB_COMMISSION))
                                      .join(Quote, Quote.id == Job.quote_id).where(*_done_jobs(w))).one()
    rows.append(dict(source="Commission jobs", completed=n, sales=_num(sales), recraft=_num(commission)))
    n, fees = db.execute(select(func.count(), func.sum(Order.delivery_fee))
                         .where(*_done_orders(w), Order.delivery_method == "platform_arranged")).one()
    rows.append(dict(source="ReCraft transport", completed=n, sales=None, recraft=_num(fees)))
    return _table("income_by_source", "Income by source",
                  _cols(("source", "Source", "text"), ("completed", "Completed", "count"),
                        ("sales", "Sales value", "rs"), ("recraft", "ReCraft earns", "rs")), rows,
                  note="Transport is counted once, under ReCraft transport; its fee is also part of the order's "
                       "sales value.")


# ---------- reports ----------

def overview(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window
    metrics = [
        _measure("sales", "Sales value", "rs", lambda x: _income(db, x).sales, p,
                 "Completed orders and jobs"),
        _measure("recraft_income", "ReCraft income", "rs", lambda x: _income(db, x).recraft, p,
                 "Commission and transport fees"),
        _measure("orders_placed", "Orders placed", "count", lambda x: db.scalar(
            select(func.count()).select_from(Order).where(_in(Order.created_at, x))), p),
        _measure("orders_completed", "Orders completed", "count", lambda x: db.scalar(
            select(func.count()).select_from(Order).where(*_done_orders(x))), p),
        _measure("jobs_completed", "Jobs completed", "count", lambda x: db.scalar(
            select(func.count()).select_from(Job).where(*_done_jobs(x))), p),
        _measure("new_users", "New accounts", "count", lambda x: db.scalar(
            select(func.count()).select_from(User).where(User.is_admin.is_(False), _in(User.created_at, x))), p),
        _measure("disputes", "Disputes opened", "count", lambda x: db.scalar(
            select(func.count()).select_from(Dispute).where(_in(Dispute.created_at, x))), p),
        _measure("complaints", "Complaints received", "count", lambda x: db.scalar(
            select(func.count()).select_from(Report).where(_in(Report.created_at, x))), p),
    ]
    orders = _series("orders", "Orders placed and completed", "count", p, [
        ("placed", "Placed", _counts_by_bucket(db, p, Order.created_at)),
        ("completed", "Completed", _counts_by_bucket(db, p, Order.completed_at, Order.status == "completed"))])
    return _report("overview", p, metrics, [_sales_series(db, p), orders], [_income_by_source(db, w)],
                   [SALES_NOTE, INCOME_NOTE])


SALES_NOTE = ("Sales value is what buyers paid for orders and jobs completed in the period, delivery included. "
              "A job's price can include materials that were also bought through ReCraft orders.")
INCOME_NOTE = ("Payments happen outside the app, so ReCraft income is what sellers and craftsmen owe ReCraft: "
               "the commission rate each order or job was made with, on an order's item total and on a job's "
               "labour fee, plus the fee for ReCraft transport. Orders in dispute and settled disputes are left out.")


def _per_sale(i: Income) -> float | None:
    sold = i.orders + i.jobs
    return i.recraft / sold if sold else None


def income(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window
    metrics = [
        _measure("recraft_income", "ReCraft income", "rs", lambda x: _income(db, x).recraft, p),
        _measure("order_commission", "Commission on orders", "rs", lambda x: _income(db, x).order_commission, p),
        _measure("job_commission", "Commission on jobs", "rs", lambda x: _income(db, x).job_commission, p),
        _measure("transport", "Transport fees", "rs", lambda x: _income(db, x).transport, p),
        _measure("sales", "Sales value", "rs", lambda x: _income(db, x).sales, p),
        _measure("per_sale", "Income per completed sale", "rs", lambda x: _per_sale(_income(db, x)), p),
    ]

    owed: dict[tuple[str, int], dict[str, Any]] = {}

    def row(kind: str, pid: int, name: str, city: str | None) -> dict[str, Any]:
        return owed.setdefault((kind, pid), dict(name=name, kind=kind, city=city or "Not set", orders=0, jobs=0,
                                                 sales=0.0, commission=0.0, transport=0.0))

    stmt = _with_provider(select(Order.seller_id, Order.craftsman_id, PROVIDER_NAME, PROVIDER_CITY, func.count(),
                                 func.sum(Order.total), func.sum(ORDER_COMMISSION), func.sum(TRANSPORT_FEE))
                          .where(*_done_orders(w))
                          ).group_by(Order.seller_id, Order.craftsman_id, PROVIDER_NAME, PROVIDER_CITY)
    for seller_id, craftsman_id, name, city, n, sales, commission, transport in db.execute(stmt).all():
        r = row("Seller" if seller_id else "Craftsman", seller_id or craftsman_id, name, city)
        r["orders"] += n
        r["sales"] += _num(sales)
        r["commission"] += _num(commission)
        r["transport"] += _num(transport)
    stmt = (select(Job.craftsman_id, CraftsmanProfile.display_name, CraftsmanProfile.city, func.count(),
                   func.sum(Job.agreed_total), func.sum(JOB_COMMISSION))
            .join(Quote, Quote.id == Job.quote_id).join(CraftsmanProfile, CraftsmanProfile.id == Job.craftsman_id)
            .where(*_done_jobs(w))
            .group_by(Job.craftsman_id, CraftsmanProfile.display_name, CraftsmanProfile.city))
    for cid, name, city, n, sales, commission in db.execute(stmt).all():
        r = row("Craftsman", cid, name, city)
        r["jobs"] += n
        r["sales"] += _num(sales)
        r["commission"] += _num(commission)
    providers = sorted(owed.values(), key=lambda r: (-r["commission"], r["name"]))
    tables = [
        _income_by_source(db, w),
        _table("owed", "Commission owed by seller and craftsman", _cols(
            ("name", "Name", "text"), ("kind", "Type", "text"), ("city", "City", "text"),
            ("orders", "Orders", "count"), ("jobs", "Jobs", "count"), ("sales", "Sales value", "rs"),
            ("commission", "Commission owed", "rs")), providers,
            note="Use this list to bill commission for the period. Transport fees are collected by ReCraft "
                 "directly and are not part of what a provider owes."),
    ]
    return _report("income", p, metrics, [_income_series(db, p)], tables, [INCOME_NOTE,
                   "Transport fees are what buyers paid for ReCraft transport. What the transporter is paid is "
                   "not recorded, so this is before transport costs."])


def orders(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window
    placed_in = _in(Order.created_at, w)

    def placed(x: Window, *where) -> int:
        return db.scalar(select(func.count()).select_from(Order).where(_in(Order.created_at, x), *where)) or 0

    def avg_hours(x: Window):
        return _hours(db.scalar(select(func.avg(extract("epoch", Order.completed_at - Order.created_at)))
                                .where(*_done_orders(x))))

    metrics = [
        _measure("placed", "Orders placed", "count", lambda x: placed(x), p),
        _measure("completed", "Orders completed", "count", lambda x: db.scalar(
            select(func.count()).select_from(Order).where(*_done_orders(x))), p),
        _measure("completion_rate", "Completion rate", "percent", lambda x: _pct(
            placed(x, Order.status == "completed"), placed(x)), p, "Of the orders placed in the period"),
        _measure("lost_rate", "Declined, cancelled or expired", "percent", lambda x: _pct(
            placed(x, Order.status.in_(("rejected", "cancelled", "expired"))), placed(x)), p,
            "Of the orders placed in the period"),
        _measure("average_value", "Average order value", "rs", lambda x: db.scalar(
            select(func.avg(Order.total)).where(_in(Order.created_at, x))), p),
        _measure("hours_to_complete", "Time to complete", "hours", avg_hours, p, "From placing to completion"),
    ]
    series = [_series("orders", "Orders placed and completed", "count", p, [
        ("placed", "Placed", _counts_by_bucket(db, p, Order.created_at)),
        ("completed", "Completed", _counts_by_bucket(db, p, Order.completed_at, Order.status == "completed"))])]

    total = placed(w)
    reached_ready = exists().where(OrderStatusHistory.order_id == Order.id,
                                   OrderStatusHistory.to_status.in_(("ready", "out_for_delivery")))
    stages = [("Placed", placed_in), ("Accepted by the seller", Order.confirmed_at.is_not(None)),
              ("Ready for pickup or delivery", or_(reached_ready, Order.completed_at.is_not(None))),
              ("Completed", Order.completed_at.is_not(None))]
    funnel = []
    for label, cond in stages:
        n = placed(w, cond)
        funnel.append(dict(stage=label, orders=n, share=_pct(n, total)))

    by_status = [dict(status=_label(ORDER_STATUS_LABELS, s), orders=n, value=_num(v)) for s, n, v in db.execute(
        select(Order.status, func.count(), func.sum(Order.total)).where(placed_in).group_by(Order.status)
        .order_by(func.count().desc())).all()]
    by_method = [dict(method=_label(METHOD_LABELS, m), orders=n, value=_num(v), fee=_num(fee))
                 for m, n, v, fee in db.execute(
                     select(Order.delivery_method, func.count(), func.sum(Order.total), func.avg(Order.delivery_fee))
                     .where(placed_in).group_by(Order.delivery_method).order_by(func.count().desc())).all()]
    by_city = [dict(city=c, orders=n, completed=done, value=_num(v)) for c, n, done, v in db.execute(
        _with_provider(select(PROVIDER_CITY, func.count(), func.count().filter(Order.status == "completed"),
                              func.sum(Order.total)))
        .where(placed_in).group_by(PROVIDER_CITY).order_by(func.count().desc())).all()]
    by_material = [dict(material=name, orders=n, pieces=_num(q), value=_num(v)) for name, n, q, v in db.execute(
        select(MaterialType.name, func.count(distinct(Order.id)), func.sum(OrderItem.quantity),
               func.sum(OrderItem.line_total))
        .join(OrderItem, OrderItem.order_id == Order.id).join(Listing, Listing.id == OrderItem.listing_id)
        .join(MaterialType, MaterialType.id == Listing.material_type_id)
        .where(placed_in).group_by(MaterialType.name).order_by(func.sum(OrderItem.line_total).desc())
        .limit(20)).all()]
    ended = [dict(who=_label(ACTOR_LABELS, a), outcome=_label(ORDER_STATUS_LABELS, s), orders=n)
             for a, s, n in db.execute(
                 select(OrderStatusHistory.actor_type, OrderStatusHistory.to_status, func.count())
                 .join(Order, Order.id == OrderStatusHistory.order_id)
                 .where(placed_in, OrderStatusHistory.to_status.in_(("rejected", "cancelled", "expired")))
                 .group_by(OrderStatusHistory.actor_type, OrderStatusHistory.to_status)
                 .order_by(func.count().desc())).all()]
    top = [dict(name=name, kind="Seller" if sid else "Craftsman", orders=n, completed=done, value=_num(v))
           for sid, name, n, done, v in db.execute(
               _with_provider(select(Order.seller_id, PROVIDER_NAME, func.count(),
                                     func.count().filter(Order.status == "completed"), func.sum(Order.total)))
               .where(placed_in).group_by(Order.seller_id, Order.craftsman_id, PROVIDER_NAME)
               .order_by(func.count().desc(), PROVIDER_NAME).limit(10)).all()]
    tables = [
        _table("funnel", "How far orders got", _cols(("stage", "Stage", "text"), ("orders", "Orders", "count"),
                                                     ("share", "Of placed", "percent")), funnel,
               note="Orders placed in the period, by the furthest step they have reached so far."),
        _table("status", "Where orders stand now", _cols(("status", "Status", "text"),
                                                         ("orders", "Orders", "count"), ("value", "Value", "rs")),
               by_status),
        _table("delivery", "Delivery method", _cols(("method", "Method", "text"), ("orders", "Orders", "count"),
                                                     ("value", "Value", "rs"), ("fee", "Average delivery fee", "rs")),
               by_method),
        _table("city", "By city", _cols(("city", "Seller's city", "text"), ("orders", "Orders", "count"),
                                        ("completed", "Completed", "count"), ("value", "Value", "rs")), by_city),
        _table("material", "By material", _cols(("material", "Material", "text"), ("orders", "Orders", "count"),
                                                ("pieces", "Pieces", "count"), ("value", "Items value", "rs")),
               by_material, note="Material orders only."),
        _table("ended", "Who ended orders early", _cols(("who", "Who", "text"), ("outcome", "Outcome", "text"),
                                                        ("orders", "Orders", "count")), ended),
        _table("top", "Busiest sellers and craftsmen", _cols(("name", "Name", "text"), ("kind", "Type", "text"),
                                                             ("orders", "Orders", "count"),
                                                             ("completed", "Completed", "count"),
                                                             ("value", "Value", "rs")), top),
    ]
    return _report("orders", p, metrics, series, tables,
                   ["Orders are counted by the day they were placed; completed orders by the day they completed."])


def jobs(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window
    today = today_pkt(p.now_at)

    def requests(x: Window, *where) -> int:
        return db.scalar(select(func.count()).select_from(ServiceRequest)
                         .where(_in(ServiceRequest.created_at, x), *where)) or 0

    def quoted(x: Window) -> int:
        return db.scalar(select(func.count(distinct(Quote.invitation_id)))
                         .join(RequestInvitation, RequestInvitation.id == Quote.invitation_id)
                         .join(ServiceRequest, ServiceRequest.id == RequestInvitation.request_id)
                         .where(_in(ServiceRequest.created_at, x))) or 0

    def per_request(x: Window) -> float | None:
        n = requests(x)
        return quoted(x) / n if n else None

    def became_jobs(x: Window) -> int:
        return db.scalar(select(func.count()).select_from(Job).join(ServiceRequest, ServiceRequest.id == Job.request_id)
                         .where(_in(ServiceRequest.created_at, x))) or 0

    overdue = db.scalar(select(func.count()).select_from(Job).where(Job.status.in_(OPEN_JOB[:3]),
                                                                     Job.agreed_date < today))
    metrics = [
        _measure("requests", "Requests posted", "count", lambda x: requests(x), p),
        _measure("public", "Posted on the job board", "count",
                 lambda x: requests(x, ServiceRequest.visibility == "open"), p),
        _measure("quotes_per_request", "Quotes per request", "count", per_request, p),
        _measure("hired", "Became a job", "percent", lambda x: _pct(became_jobs(x), requests(x)), p,
                 "Of the requests posted in the period"),
        _measure("completed", "Jobs completed", "count", lambda x: db.scalar(
            select(func.count()).select_from(Job).where(*_done_jobs(x))), p),
        _measure("value", "Value of completed jobs", "rs", lambda x: db.scalar(
            select(func.coalesce(func.sum(Job.agreed_total), 0)).where(*_done_jobs(x))), p),
        _measure("payments", "Payments recorded", "rs", lambda x: db.scalar(
            select(func.coalesce(func.sum(JobPayment.amount), 0)).where(_in(JobPayment.received_at, x))), p,
            "Advance and final payments the parties recorded"),
        _now_measure("overdue", "Overdue right now", "count", overdue, "Past the agreed date and not ready"),
    ]
    series = [_series("jobs", "Requests posted and jobs completed", "count", p, [
        ("requests", "Requests posted", _counts_by_bucket(db, p, ServiceRequest.created_at)),
        ("completed", "Jobs completed", _counts_by_bucket(db, p, Job.completed_at, Job.status == "completed"))])]

    status = [dict(status=_label(JOB_STATUS_LABELS, s), jobs=n, value=_num(v)) for s, n, v in db.execute(
        select(Job.status, func.count(), func.sum(Job.agreed_total)).where(_in(Job.created_at, w))
        .group_by(Job.status).order_by(func.count().desc())).all()]
    kinds = []
    for vis, rtype, n, hired in db.execute(
            select(ServiceRequest.visibility, ServiceRequest.request_type, func.count(),
                   func.count(Job.id)).outerjoin(Job, Job.request_id == ServiceRequest.id)
            .where(_in(ServiceRequest.created_at, w))
            .group_by(ServiceRequest.visibility, ServiceRequest.request_type)).all():
        kinds.append(dict(how="Job board" if vis == "open" else "Invited craftsmen",
                          what="Ready-made design" if rtype == "template" else "Custom piece",
                          requests=n, jobs=hired, share=_pct(hired, n)))
    top = [dict(name=name, city=city or "Not set", jobs=n, value=_num(v),
                rating=float(r) if r is not None else None)
           for name, city, n, v, r in db.execute(
               select(CraftsmanProfile.display_name, CraftsmanProfile.city, func.count(), func.sum(Job.agreed_total),
                      CraftsmanProfile.rating_avg)
               .join(CraftsmanProfile, CraftsmanProfile.id == Job.craftsman_id).where(*_done_jobs(w))
               .group_by(CraftsmanProfile.id).order_by(func.count().desc(), func.sum(Job.agreed_total).desc())
               .limit(10)).all()]
    paid = (select(JobPayment.job_id, func.sum(JobPayment.amount).label("paid"))
            .group_by(JobPayment.job_id).subquery())
    owed_expr = Job.agreed_total - func.coalesce(paid.c.paid, 0)
    owing = [dict(job=f"Job #{jid}", craftsman=name, status=_label(JOB_STATUS_LABELS, s), agreed=_num(a),
                  paid=_num(pd), owed=_num(o))
             for jid, name, s, a, pd, o in db.execute(
                 select(Job.id, CraftsmanProfile.display_name, Job.status, Job.agreed_total,
                        func.coalesce(paid.c.paid, 0), owed_expr)
                 .join(CraftsmanProfile, CraftsmanProfile.id == Job.craftsman_id)
                 .outerjoin(paid, paid.c.job_id == Job.id)
                 .where(Job.status.in_((*OPEN_JOB, "completed", "disputed")), owed_expr > 0)
                 .order_by(owed_expr.desc()).limit(25)).all()]
    tables = [
        _table("status", "Jobs started in the period", _cols(("status", "Status now", "text"),
                                                              ("jobs", "Jobs", "count"), ("value", "Value", "rs")),
               status),
        _table("kinds", "Requests by kind", _cols(("how", "Sent to", "text"), ("what", "What", "text"),
                                                  ("requests", "Requests", "count"), ("jobs", "Became jobs", "count"),
                                                  ("share", "Hire rate", "percent")), kinds),
        _table("top", "Craftsmen with the most completed jobs", _cols(
            ("name", "Craftsman", "text"), ("city", "City", "text"), ("jobs", "Jobs", "count"),
            ("value", "Value", "rs"), ("rating", "Rating", "rating")), top),
        _table("owing", "Jobs with money still to pay", _cols(
            ("job", "Job", "text"), ("craftsman", "Craftsman", "text"), ("status", "Status", "text"),
            ("agreed", "Agreed price", "rs"), ("paid", "Paid so far", "rs"), ("owed", "Still to pay", "rs")), owing,
            note="Right now, from the payments the parties recorded. The 25 largest amounts."),
    ]
    return _report("jobs", p, metrics, series, tables,
                   ["Requests, and whether they became jobs, are counted by the day they were posted."])


def transport(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window
    platform = Order.delivery_method == "platform_arranged"

    def requested(x: Window, *where) -> int:
        return db.scalar(select(func.count()).select_from(Order)
                         .outerjoin(TransportArrangement, TransportArrangement.order_id == Order.id)
                         .where(platform, _in(Order.created_at, x), *where)) or 0

    arranged_at = (select(AdminLog.entity_id.label("order_id"), func.min(AdminLog.created_at).label("at"))
                   .where(AdminLog.action == "transport.update", AdminLog.entity_type == "order",
                          AdminLog.data["status"]["new"].astext == "arranged")
                   .group_by(AdminLog.entity_id).subquery())

    def hours_to_arrange(x: Window):
        return _hours(db.scalar(
            select(func.avg(extract("epoch", arranged_at.c.at - TransportArrangement.created_at)))
            .join(arranged_at, arranged_at.c.order_id == TransportArrangement.order_id)
            .where(_in(arranged_at.c.at, x))))

    metrics = [
        _measure("requests", "Transport requests", "count", lambda x: requested(x), p),
        _measure("arranged", "Arranged", "percent", lambda x: _pct(requested(
            x, TransportArrangement.status.in_(("arranged", "in_transit", "delivered"))), requested(x)), p,
            "Of the requests in the period"),
        _measure("delivered", "Delivered", "count", lambda x: db.scalar(
            select(func.count()).select_from(Order).where(platform, *_done_orders(x))), p,
            "Completed orders with ReCraft transport"),
        _measure("fees", "Transport fees", "rs", lambda x: db.scalar(
            select(func.coalesce(func.sum(Order.delivery_fee), 0)).where(platform, *_done_orders(x))), p),
        _measure("average_fee", "Average fee", "rs", lambda x: db.scalar(
            select(func.avg(Order.delivery_fee)).where(platform, _in(Order.created_at, x),
                                                       Order.delivery_fee > 0)), p),
        _measure("hours_to_arrange", "Time to arrange", "hours", hours_to_arrange, p,
                 "From the request to a transporter being set"),
    ]
    series = [_series("transport", "Transport requests and deliveries", "count", p, [
        ("requests", "Requests", _counts_by_bucket(db, p, Order.created_at, platform)),
        ("delivered", "Delivered", _counts_by_bucket(db, p, Order.completed_at, platform,
                                                     Order.status == "completed"))])]
    cohort = [platform, _in(Order.created_at, w)]
    vehicles = [dict(vehicle=_label(VEHICLE_LABELS, v), requests=n, fee=_num(f), weight=_num(kg), km=_num(km))
                for v, n, f, kg, km in db.execute(
                    select(Order.transport_class, func.count(), func.avg(Order.delivery_fee),
                           func.avg(Order.weight_kg), func.avg(Order.distance_km))
                    .where(*cohort).group_by(Order.transport_class).order_by(func.count().desc())).all()]
    cities = [dict(city=c, requests=n, fees=_num(f)) for c, n, f in db.execute(
        _with_provider(select(PROVIDER_CITY, func.count(), func.sum(Order.delivery_fee)))
        .where(*cohort).group_by(PROVIDER_CITY).order_by(func.count().desc())).all()]
    status = [dict(status=_label(TRANSPORT_STATUS_LABELS, s), requests=n) for s, n in db.execute(
        select(TransportArrangement.status, func.count()).join(Order, Order.id == TransportArrangement.order_id)
        .where(*cohort).group_by(TransportArrangement.status).order_by(func.count().desc())).all()]
    tables = [
        _table("status", "Where requests stand now", _cols(("status", "Status", "text"),
                                                           ("requests", "Requests", "count")), status),
        _table("vehicles", "By vehicle", _cols(("vehicle", "Vehicle", "text"), ("requests", "Requests", "count"),
                                               ("fee", "Average fee", "rs"), ("weight", "Average weight", "kg"),
                                               ("km", "Average distance (km)", "count")), vehicles),
        _table("cities", "By pickup city", _cols(("city", "Seller's city", "text"), ("requests", "Requests", "count"),
                                                 ("fees", "Fees", "rs")), cities),
    ]
    return _report("transport", p, metrics, series, tables,
                   ["Fees count completed orders only. What the transporter is paid is not recorded."])


def disputes(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window

    def resolve_hours(x: Window):
        return _hours(db.scalar(select(func.avg(extract("epoch", Dispute.resolved_at - Dispute.created_at)))
                                .where(_in(Dispute.resolved_at, x))))

    def rate(x: Window):
        done = (db.scalar(select(func.count()).select_from(Order).where(Order.completed_at.is_not(None),
                                                                        _in(Order.completed_at, x))) or 0)
        done += db.scalar(select(func.count()).select_from(Job).where(Job.completed_at.is_not(None),
                                                                       _in(Job.completed_at, x))) or 0
        opened = db.scalar(select(func.count()).select_from(Dispute).where(_in(Dispute.created_at, x))) or 0
        return round(opened * 100 / done, 1) if done else None

    open_now = db.scalar(select(func.count()).select_from(Dispute).where(Dispute.status == "open"))
    metrics = [
        _measure("opened", "Disputes opened", "count", lambda x: db.scalar(
            select(func.count()).select_from(Dispute).where(_in(Dispute.created_at, x))), p),
        _measure("resolved", "Disputes resolved", "count", lambda x: db.scalar(
            select(func.count()).select_from(Dispute).where(_in(Dispute.resolved_at, x))), p),
        _now_measure("open", "Open right now", "count", open_now),
        _measure("hours_to_resolve", "Time to resolve", "hours", resolve_hours, p, "From opening to a decision"),
        _measure("rate", "Disputes per 100 completed", "count", rate, p, "Orders and jobs completed in the period"),
    ]
    series = [_series("disputes", "Disputes opened and resolved", "count", p, [
        ("opened", "Opened", _counts_by_bucket(db, p, Dispute.created_at)),
        ("resolved", "Resolved", _counts_by_bucket(db, p, Dispute.resolved_at))])]

    rows = db.execute(
        _with_provider(select(Dispute.id, Dispute.created_at, Dispute.order_id, Dispute.job_id, Dispute.raised_by,
                              Dispute.reason, Dispute.status, Dispute.outcome, Order.order_type, Order.buyer_id,
                              Order.seller_id, Order.craftsman_id, PROVIDER_NAME, Job.customer_id, Job.craftsman_id)
                       .select_from(Dispute).outerjoin(Order, Order.id == Dispute.order_id))
        .outerjoin(Job, Job.id == Dispute.job_id).where(_in(Dispute.created_at, w))
        .order_by(Dispute.created_at.desc())).all()
    job_names = dict(db.execute(select(CraftsmanProfile.id, CraftsmanProfile.display_name).where(
        CraftsmanProfile.id.in_({r[14] for r in rows if r[14]}))).all()) if rows else {}
    subjects, raisers, providers, listed = defaultdict(int), defaultdict(int), {}, []
    for (_id, at, oid, jid, raised_by, reason, status, outcome, otype, buyer, sid, ocid, oname, customer,
         jcid) in rows:
        if oid:
            subject = "Material order" if otype == "material" else "Product order"
            by_buyer = raised_by == buyer
            key, name, kind = (("Seller", sid) if sid else ("Craftsman", ocid)), oname, "Seller" if sid else "Craftsman"
        else:
            subject, by_buyer = "Commission job", raised_by == customer
            key, name, kind = ("Craftsman", jcid), job_names.get(jcid, "Unknown"), "Craftsman"
        subjects[subject] += 1
        raisers["Buyer or customer" if by_buyer else "Seller or craftsman"] += 1
        prov = providers.setdefault(key, dict(name=name, kind=kind, disputes=0, by_buyer=0))
        prov["disputes"] += 1
        prov["by_buyer"] += 1 if by_buyer else 0
        if len(listed) < 100:
            listed.append(dict(opened=at.astimezone(PKT).date().isoformat(),
                               subject=f"Order RC-{oid}" if oid else f"Job #{jid}", against=name,
                               raised_by="Buyer or customer" if by_buyer else "Seller or craftsman",
                               reason=reason if len(reason) <= 140 else reason[:139] + "…",
                               result=_label(OUTCOME_LABELS, outcome) if status == "resolved" else "Open"))
    outcomes = [dict(outcome=_label(OUTCOME_LABELS, o), disputes=n, hours=_hours(s)) for o, n, s in db.execute(
        select(Dispute.outcome, func.count(), func.avg(extract("epoch", Dispute.resolved_at - Dispute.created_at)))
        .where(_in(Dispute.resolved_at, w)).group_by(Dispute.outcome).order_by(func.count().desc())).all()]
    age = extract("epoch", p.now_at - Dispute.created_at) / 86400
    ages = []
    for label, cond in (("Up to 2 days", age <= 2), ("3 to 7 days", and_(age > 2, age <= 7)),
                        ("More than 7 days", age > 7)):
        ages.append(dict(age=label, disputes=db.scalar(select(func.count()).select_from(Dispute)
                                                       .where(Dispute.status == "open", cond)) or 0))
    tables = [
        _table("outcomes", "Decisions", _cols(("outcome", "Decision", "text"), ("disputes", "Disputes", "count"),
                                              ("hours", "Average time to decide", "hours")), outcomes,
               note="Disputes resolved in the period."),
        _table("subjects", "What was disputed",
               _cols(("subject", "Subject", "text"), ("disputes", "Disputes", "count")),
               [dict(subject=k, disputes=v) for k, v in sorted(subjects.items(), key=lambda kv: -kv[1])]),
        _table("raised_by", "Who opened them",
               _cols(("who", "Opened by", "text"), ("disputes", "Disputes", "count")),
               [dict(who=k, disputes=v) for k, v in sorted(raisers.items(), key=lambda kv: -kv[1])]),
        _table("age", "Open disputes by age", _cols(("age", "Waiting", "text"), ("disputes", "Disputes", "count")),
               ages, note="Right now."),
        _table("providers", "Sellers and craftsmen with the most disputes", _cols(
            ("name", "Name", "text"), ("kind", "Type", "text"), ("disputes", "Disputes", "count"),
            ("by_buyer", "Opened by the buyer", "count")),
            sorted(providers.values(), key=lambda r: (-r["disputes"], r["name"] or ""))[:10]),
        _table("list", "Disputes opened in the period", _cols(
            ("opened", "Opened", "date"), ("subject", "Order or job", "text"),
            ("against", "Seller or craftsman", "text"),
            ("raised_by", "Opened by", "text"), ("reason", "Reason", "text"), ("result", "Result", "text")), listed,
            note="Newest first, up to 100."),
    ]
    return _report("disputes", p, metrics, series, tables, [])


def users(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window
    people = User.is_admin.is_(False)

    def applied(model, x: Window) -> int:
        return db.scalar(select(func.count()).select_from(model).where(_in(model.submitted_at, x))) or 0

    def approved(x: Window) -> int:
        return sum(db.scalar(select(func.count()).select_from(m).where(
            _in(m.reviewed_at, x), m.status.in_(("approved", "suspended")))) or 0
                   for m in (SellerProfile, CraftsmanProfile))

    def wait_hours(x: Window):
        total = n = 0
        for m in (SellerProfile, CraftsmanProfile):
            s, c = db.execute(select(func.sum(extract("epoch", m.reviewed_at - m.submitted_at)), func.count())
                              .where(_in(m.reviewed_at, x), m.submitted_at.is_not(None))).one()
            total, n = total + _num(s), n + c
        return _hours(total / n) if n else None

    metrics = [
        _measure("new_users", "New accounts", "count", lambda x: db.scalar(
            select(func.count()).select_from(User).where(people, _in(User.created_at, x))), p),
        _measure("seller_applications", "Seller applications", "count", lambda x: applied(SellerProfile, x), p),
        _measure("craftsman_applications", "Craftsman applications", "count",
                 lambda x: applied(CraftsmanProfile, x), p),
        _measure("approved", "Profiles approved", "count", approved, p),
        _measure("approval_wait", "Time to approve or reject", "hours", wait_hours, p,
                 "From submitting a profile to the admin's decision"),
        _now_measure("signed_in", "Signed in during the period", "count", db.scalar(
            select(func.count()).select_from(User).where(people, _in(User.last_login_at, w))),
            "Counted from each user's latest sign-in"),
        _now_measure("total", "Accounts right now", "count", db.scalar(
            select(func.count()).select_from(User).where(people, User.is_active.is_(True)))),
    ]
    series = [_series("signups", "New accounts and applications", "count", p, [
        ("accounts", "New accounts", _counts_by_bucket(db, p, User.created_at, people)),
        ("sellers", "Seller applications", _counts_by_bucket(db, p, SellerProfile.submitted_at)),
        ("craftsmen", "Craftsman applications", _counts_by_bucket(db, p, CraftsmanProfile.submitted_at))])]

    def by_status(model) -> list[dict[str, Any]]:
        return [dict(status=_label(PROFILE_STATUS_LABELS, s), profiles=n) for s, n in db.execute(
            select(model.status, func.count()).group_by(model.status).order_by(func.count().desc())).all()]

    cities: dict[str, dict[str, Any]] = {}
    for model, field in ((SellerProfile, "sellers"), (CraftsmanProfile, "craftsmen")):
        for city, n in db.execute(select(func.coalesce(model.city, "Not set"), func.count())
                                  .where(_in(model.submitted_at, w)).group_by(model.city)).all():
            cities.setdefault(city, dict(city=city, sellers=0, craftsmen=0))[field] += n
    waiting = []
    for model, kind, name in ((SellerProfile, "Seller", SellerProfile.business_name),
                              (CraftsmanProfile, "Craftsman", CraftsmanProfile.display_name)):
        for n, city, at in db.execute(select(name, model.city, model.submitted_at)
                                      .where(model.status == "pending").order_by(model.submitted_at).limit(20)).all():
            waiting.append(dict(name=n, kind=kind, city=city or "Not set",
                                submitted=at.astimezone(PKT).date().isoformat() if at else None,
                                days=round((p.now_at - at).total_seconds() / 86400, 1) if at else None))
    waiting.sort(key=lambda r: -(r["days"] or 0))
    tables = [
        _table("sellers", "Seller profiles now", _cols(("status", "Status", "text"), ("profiles", "Profiles", "count")),
               by_status(SellerProfile)),
        _table("craftsmen", "Craftsman profiles now", _cols(("status", "Status", "text"),
                                                            ("profiles", "Profiles", "count")),
               by_status(CraftsmanProfile)),
        _table("cities", "Applications by city", _cols(("city", "City", "text"), ("sellers", "Sellers", "count"),
                                                       ("craftsmen", "Craftsmen", "count")),
               sorted(cities.values(), key=lambda r: -(r["sellers"] + r["craftsmen"]))),
        _table("waiting", "Waiting longest for approval", _cols(
            ("name", "Name", "text"), ("kind", "Type", "text"), ("city", "City", "text"),
            ("submitted", "Submitted", "date"), ("days", "Days waiting", "count")), waiting[:20], note="Right now."),
    ]
    return _report("users", p, metrics, series, tables,
                   ["Only each user's latest sign-in is kept, so sign-ins have no previous-period figure."])


def trust(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window
    shown = Review.is_removed.is_(False)

    def handle_hours(x: Window):
        return _hours(db.scalar(select(func.avg(extract("epoch", Report.handled_at - Report.created_at)))
                                .where(_in(Report.handled_at, x))))

    metrics = [
        _measure("complaints", "Complaints received", "count", lambda x: db.scalar(
            select(func.count()).select_from(Report).where(_in(Report.created_at, x))), p),
        _measure("handled", "Complaints handled", "count", lambda x: db.scalar(
            select(func.count()).select_from(Report).where(_in(Report.handled_at, x))), p),
        _measure("hours_to_handle", "Time to handle", "hours", handle_hours, p),
        _now_measure("open", "Open right now", "count", db.scalar(
            select(func.count()).select_from(Report).where(Report.status == "open"))),
        _measure("reviews", "Reviews posted", "count", lambda x: db.scalar(
            select(func.count()).select_from(Review).where(_in(Review.created_at, x))), p),
        _measure("rating", "Average rating", "rating", lambda x: db.scalar(
            select(func.avg(Review.rating)).where(shown, _in(Review.created_at, x))), p),
        _measure("low", "Low ratings (1 or 2 stars)", "count", lambda x: db.scalar(
            select(func.count()).select_from(Review).where(shown, Review.rating <= 2, _in(Review.created_at, x))), p),
    ]
    series = [_series("trust", "Complaints and reviews", "count", p, [
        ("complaints", "Complaints", _counts_by_bucket(db, p, Report.created_at)),
        ("reviews", "Reviews", _counts_by_bucket(db, p, Review.created_at))])]
    in_period = _in(Report.created_at, w)
    targets = [dict(target=_label(REPORT_TARGET_LABELS, t), complaints=n) for t, n in db.execute(
        select(Report.target_type, func.count()).where(in_period).group_by(Report.target_type)
        .order_by(func.count().desc())).all()]
    reasons = [dict(reason=_label(REPORT_REASON_LABELS, r), complaints=n) for r, n in db.execute(
        select(Report.reason, func.count()).where(in_period).group_by(Report.reason)
        .order_by(func.count().desc())).all()]
    handled = [dict(status=_label(REPORT_STATUS_LABELS, s), complaints=n) for s, n in db.execute(
        select(Report.status, func.count()).where(in_period).group_by(Report.status)
        .order_by(func.count().desc())).all()]
    stars = dict(db.execute(select(Review.rating, func.count()).where(shown, _in(Review.created_at, w))
                            .group_by(Review.rating)).all())
    total = sum(stars.values())
    ratings = [dict(stars=f"{s} star{'s' if s > 1 else ''}", reviews=stars.get(s, 0),
                    share=_pct(stars.get(s, 0), total)) for s in range(5, 0, -1)]
    lowest = []
    for model, kind, name in ((SellerProfile, "Seller", SellerProfile.business_name),
                              (CraftsmanProfile, "Craftsman", CraftsmanProfile.display_name)):
        for n, city, r, c in db.execute(select(name, model.city, model.rating_avg, model.rating_count)
                                        .where(model.rating_count >= 3).order_by(model.rating_avg).limit(10)).all():
            lowest.append(dict(name=n, kind=kind, city=city or "Not set", rating=float(r), reviews=c))
    lowest.sort(key=lambda row: row["rating"])
    hidden = db.scalar(select(func.count()).select_from(Review).where(Review.is_removed.is_(True),
                                                                       _in(Review.created_at, w))) or 0
    tables = [
        _table("targets", "What was reported", _cols(("target", "Reported", "text"),
                                                     ("complaints", "Complaints", "count")), targets),
        _table("reasons", "Reasons", _cols(("reason", "Reason", "text"), ("complaints", "Complaints", "count")),
               reasons),
        _table("handled", "How complaints were handled", _cols(("status", "Result", "text"),
                                                               ("complaints", "Complaints", "count")), handled,
               note="Complaints received in the period."),
        _table("ratings", "Ratings given", _cols(("stars", "Rating", "text"), ("reviews", "Reviews", "count"),
                                                 ("share", "Share", "percent")), ratings,
               note=f"{hidden} review{'s' if hidden != 1 else ''} from the period "
                    f"{'is' if hidden == 1 else 'are'} hidden by an admin and not counted."),
        _table("lowest", "Lowest-rated sellers and craftsmen", _cols(
            ("name", "Name", "text"), ("kind", "Type", "text"), ("city", "City", "text"),
            ("rating", "Rating", "rating"), ("reviews", "Reviews", "count")), lowest[:10],
            note="Right now, with at least 3 reviews."),
    ]
    return _report("trust", p, metrics, series, tables, [])


def marketplace(db: Session, p: Period) -> AnalyticsReportOut:
    w = p.window
    views = ListingEvent.event_type == "view"
    metrics = [
        _measure("submitted", "Listings submitted", "count", lambda x: db.scalar(
            select(func.count()).select_from(Listing).where(_in(Listing.submitted_at, x))), p),
        _measure("published", "Listings published", "count", lambda x: db.scalar(
            select(func.count()).select_from(Listing).where(_in(Listing.published_at, x))), p),
        _measure("products", "Products published", "count", lambda x: db.scalar(
            select(func.count()).select_from(Product).where(_in(Product.published_at, x))), p),
        _measure("views", "Listing views", "count", lambda x: db.scalar(
            select(func.count()).select_from(ListingEvent).where(views, _in(ListingEvent.created_at, x))), p),
        _now_measure("live", "Live listings right now", "count", db.scalar(
            select(func.count()).select_from(Listing).where(Listing.status == "active"))),
        _now_measure("sold_out", "Sold out right now", "count", db.scalar(
            select(func.count()).select_from(Listing).where(Listing.status == "sold_out"))),
    ]
    series = [_series("listings", "Listings published and viewed", "count", p, [
        ("published", "Published", _counts_by_bucket(db, p, Listing.published_at)),
        ("views", "Views", _counts_by_bucket(db, p, ListingEvent.created_at, views))])]
    live = Listing.status == "active"
    materials = [dict(material=name, listings=n, pieces=_num(q), price=_num(pr)) for name, n, q, pr in db.execute(
        select(MaterialType.name, func.count(), func.sum(Listing.quantity), func.avg(Listing.price))
        .join(MaterialType, MaterialType.id == Listing.material_type_id).where(live)
        .group_by(MaterialType.name).order_by(func.count().desc()).limit(20)).all()]
    cities = [dict(city=c, listings=n, sellers=s) for c, n, s in db.execute(
        select(func.coalesce(SellerProfile.city, "Not set"), func.count(), func.count(distinct(Listing.seller_id)))
        .join(SellerProfile, SellerProfile.id == Listing.seller_id).where(live)
        .group_by(SellerProfile.city).order_by(func.count().desc()).limit(20)).all()]
    viewed = (select(ListingEvent.listing_id, func.count().label("views")).where(views, _in(ListingEvent.created_at, w))
              .group_by(ListingEvent.listing_id).subquery())
    ordered = (select(OrderItem.listing_id, func.count(distinct(OrderItem.order_id)).label("orders"))
               .join(Order, Order.id == OrderItem.order_id).where(_in(Order.created_at, w))
               .group_by(OrderItem.listing_id).subquery())
    top = [dict(title=t, seller=s, views=v, orders=o or 0, conversion=_pct(o or 0, v)) for t, s, v, o in db.execute(
        select(Listing.title, SellerProfile.business_name, viewed.c.views, ordered.c.orders)
        .join(viewed, viewed.c.listing_id == Listing.id).join(SellerProfile, SellerProfile.id == Listing.seller_id)
        .outerjoin(ordered, ordered.c.listing_id == Listing.id)
        .order_by(viewed.c.views.desc(), Listing.title).limit(15)).all()]
    listing_status = [dict(status=_label(LISTING_STATUS_LABELS, s), listings=n) for s, n in db.execute(
        select(Listing.status, func.count()).group_by(Listing.status).order_by(func.count().desc())).all()]
    product_status = [dict(status=_label(LISTING_STATUS_LABELS, s), products=n) for s, n in db.execute(
        select(Product.status, func.count()).group_by(Product.status).order_by(func.count().desc())).all()]
    tables = [
        _table("viewed", "Most viewed listings", _cols(("title", "Listing", "text"), ("seller", "Seller", "text"),
                                                       ("views", "Views", "count"), ("orders", "Orders", "count"),
                                                       ("conversion", "Orders per 100 views", "percent")), top),
        _table("materials", "Live listings by material", _cols(
            ("material", "Material", "text"), ("listings", "Listings", "count"), ("pieces", "Pieces in stock", "count"),
            ("price", "Average price", "rs")), materials, note="Right now."),
        _table("cities", "Live listings by city", _cols(("city", "City", "text"), ("listings", "Listings", "count"),
                                                        ("sellers", "Sellers", "count")), cities, note="Right now."),
        _table("listing_status", "All listings by status", _cols(("status", "Status", "text"),
                                                                 ("listings", "Listings", "count")), listing_status,
               note="Right now."),
        _table("product_status", "All products by status", _cols(("status", "Status", "text"),
                                                                 ("products", "Products", "count")), product_status,
               note="Right now."),
    ]
    return _report("marketplace", p, metrics, series, tables, [])


# ---------- registry ----------

REPORTS: dict[str, tuple[str, str, Callable[[Session, Period], AnalyticsReportOut]]] = {
    "overview": ("Overview", "Sales, ReCraft income and the main counts at a glance.", overview),
    "income": ("ReCraft income", "Commission and transport fees, and what each seller and craftsman owes.", income),
    "orders": ("Orders", "Orders placed and completed, how far they get, and where they come from.", orders),
    "jobs": ("Commission jobs", "Requests, quotes, hiring, completed jobs and money still to pay.", jobs),
    "transport": ("ReCraft transport", "Transport requests, how fast they are arranged, and the fees.", transport),
    "disputes": ("Disputes", "Disputes opened and resolved, decisions, and who is involved.", disputes),
    "users": ("Users and approvals", "New accounts, seller and craftsman applications, and approval times.", users),
    "trust": ("Complaints and reviews", "Complaints by reason, handling time, ratings and the lowest rated.", trust),
    "marketplace": ("Listings and products", "What is for sale, what gets viewed, and by material and city.",
                    marketplace),
}


def _report(key: str, p: Period, metrics, series, tables, notes) -> AnalyticsReportOut:
    title, description, _ = REPORTS[key]
    return AnalyticsReportOut(key=key, title=title, description=description, period=p.out(), generated_at=p.now_at,
                              metrics=metrics, series=series, tables=tables, notes=notes)


def report_index() -> list[AnalyticsReportInfo]:
    return [AnalyticsReportInfo(key=k, title=t, description=d) for k, (t, d, _) in REPORTS.items()]


def build(db: Session, key: str, start: date | None, end: date | None) -> AnalyticsReportOut:
    if key not in REPORTS:
        raise AppError("NOT_FOUND", details={"report": key})
    return REPORTS[key][2](db, make_period(start, end))
