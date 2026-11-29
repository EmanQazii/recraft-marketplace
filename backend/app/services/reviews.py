"""Reviews (task 6.7, module 12, C9, C10, C17, C41).

Who can review: the customer of a completed job, or the buyer of a completed product order.
Material orders are not reviewed (ratings for sellers are future work). One review per job or
order (unique columns), never one's own work (C17), never by an admin.

"Completed" means the status is completed right now. A job or order that went on to a
dispute cannot be reviewed while the dispute is open; once the admin settles or completes it,
the outcome decides: completed allows a review, settled does not (the work was not delivered
as agreed, and the dispute record already says why).

Ratings: craftsman_profiles.rating_avg and rating_count, and the same on products, are
recomputed from the visible reviews whenever a review is added, hidden or shown again. The
craftsman row is locked first, so two reviews landing together cannot both write a stale
average. Ranking already reads these columns (craftsmen.best_match, products sort=rating).

The craftsman can reply once. The admin can hide a review (C41) and show it again; a hidden
review is left out of public lists and averages but kept for the record.
"""

from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import CraftsmanProfile, Job, Order, OrderItem, Product, Review, ServiceRequest, User
from app.schemas.common import PageParams, paginate
from app.schemas.reviews import ReviewIn
from app.services import notifications as notes
from app.services.admin_log import log_admin_action


def _now() -> datetime:
    return datetime.now(UTC)


def _first_name(full_name: str) -> str:
    return (full_name or "").split()[0] if full_name and full_name.split() else "Customer"


# ---------- writing ----------

def _subject(db: Session, user: User, data: ReviewIn) -> dict:
    """The craftsman and product a review is about, after the eligibility checks (T29)."""
    if data.job_id is not None:
        job = db.get(Job, data.job_id)
        if job is None:
            raise AppError("NOT_FOUND")
        craftsman = db.get(CraftsmanProfile, job.craftsman_id)
        if user.id == craftsman.user_id:
            raise AppError("SELF_DEALING", details={"action": "review_job"})
        if user.id != job.customer_id:
            raise AppError("NOT_A_PARTY")
        if job.status != "completed":
            raise AppError("REVIEW_NOT_ALLOWED", details={"status": job.status})
        return dict(craftsman=craftsman, job_id=job.id, order_id=None, product_id=None)

    order = db.get(Order, data.order_id)
    if order is None:
        raise AppError("NOT_FOUND")
    if order.order_type != "product":
        raise AppError("REVIEW_NOT_ALLOWED", message="Material orders are not reviewed; only products and jobs are.",
                       details={"order_type": order.order_type})
    craftsman = db.get(CraftsmanProfile, order.craftsman_id)
    if user.id == craftsman.user_id:
        raise AppError("SELF_DEALING", details={"action": "review_order"})
    if user.id != order.buyer_id:
        raise AppError("NOT_A_PARTY")
    if order.status != "completed":
        raise AppError("REVIEW_NOT_ALLOWED", details={"status": order.status})
    product_id = db.scalar(select(OrderItem.product_id).where(OrderItem.order_id == order.id)
                           .order_by(OrderItem.id).limit(1))
    return dict(craftsman=craftsman, job_id=None, order_id=order.id, product_id=product_id)


def _recompute(db: Session, craftsman_id: int, product_id: int | None) -> None:
    """Averages from the visible reviews. The caller holds the craftsman row lock."""
    visible = Review.is_removed.is_(False)
    avg, count = db.execute(select(func.avg(Review.rating), func.count(Review.id))
                            .where(Review.craftsman_id == craftsman_id, visible)).one()
    db.execute(update(CraftsmanProfile).where(CraftsmanProfile.id == craftsman_id)
               .values(rating_avg=round(float(avg), 2) if avg is not None else None, rating_count=count))
    if product_id is not None:
        avg, count = db.execute(select(func.avg(Review.rating), func.count(Review.id))
                                .where(Review.product_id == product_id, visible)).one()
        db.execute(update(Product).where(Product.id == product_id)
                   .values(rating_avg=round(float(avg), 2) if avg is not None else None, rating_count=count))


def _lock_craftsman(db: Session, craftsman_id: int) -> CraftsmanProfile:
    return db.scalars(select(CraftsmanProfile).where(CraftsmanProfile.id == craftsman_id).with_for_update()).one()


def create(db: Session, user: User, data: ReviewIn) -> Review:
    s = _subject(db, user, data)
    craftsman = _lock_craftsman(db, s["craftsman"].id)
    taken = Review.job_id == s["job_id"] if s["job_id"] is not None else Review.order_id == s["order_id"]
    if db.scalar(select(Review.id).where(taken)) is not None:
        raise AppError("REVIEW_EXISTS")
    review = Review(reviewer_id=user.id, craftsman_id=craftsman.id, job_id=s["job_id"], order_id=s["order_id"],
                    product_id=s["product_id"], rating=data.rating, comment=data.comment)
    db.add(review)
    try:
        db.flush()
    except IntegrityError:  # a parallel request won the unique job_id or order_id
        db.rollback()
        raise AppError("REVIEW_EXISTS") from None
    _recompute(db, craftsman.id, review.product_id)
    notes.review_received(db, review, craftsman.user_id)
    db.commit()
    db.refresh(review)
    return review


def reply(db: Session, user: User, review_id: int, text: str) -> Review:
    review = db.scalars(select(Review).where(Review.id == review_id).with_for_update()).one_or_none()
    if review is None or review.is_removed:
        raise AppError("NOT_FOUND")
    craftsman = db.get(CraftsmanProfile, review.craftsman_id)
    if user.id != craftsman.user_id:
        raise AppError("NOT_OWNER")
    if review.reply is not None:
        raise AppError("REPLY_EXISTS")
    review.reply, review.replied_at = text, _now()
    notes.review_replied(db, review, craftsman.display_name)
    db.commit()
    db.refresh(review)
    return review


def moderate(db: Session, admin: User, review_id: int, action: str, reason: str | None) -> Review:
    """hide or unhide (C41). Hiding needs a reason; both are logged and both recompute the averages."""
    review = db.scalars(select(Review).where(Review.id == review_id).with_for_update()).one_or_none()
    if review is None:
        raise AppError("NOT_FOUND")
    want = action == "hide"
    if review.is_removed == want:
        raise AppError("ILLEGAL_TRANSITION", details={"is_removed": review.is_removed, "action": action})
    _lock_craftsman(db, review.craftsman_id)
    review.is_removed = want
    db.flush()
    _recompute(db, review.craftsman_id, review.product_id)
    log_admin_action(db, admin, f"review.{action}", "review", review.id, reason,
                     {"craftsman_id": review.craftsman_id, "rating": review.rating})
    notes.review_moderated(db, review, action, reason)
    db.commit()
    db.refresh(review)
    return review


# ---------- reading ----------

def _out(db: Session, reviews: list[Review], admin: bool = False) -> list[dict]:
    names = dict(db.execute(select(User.id, User.full_name)
                            .where(User.id.in_({r.reviewer_id for r in reviews}))).all()) if reviews else {}
    pids = {r.product_id for r in reviews if r.product_id}
    titles = dict(db.execute(select(Product.id, Product.title).where(Product.id.in_(pids))).all()) if pids else {}
    out = []
    for r in reviews:
        row = dict(id=r.id, rating=r.rating, comment=r.comment, reviewer_name=_first_name(names.get(r.reviewer_id)),
                   craftsman_id=r.craftsman_id, job_id=r.job_id, order_id=r.order_id, product_id=r.product_id,
                   product_title=titles.get(r.product_id), reply=r.reply, replied_at=r.replied_at,
                   created_at=r.created_at)
        if admin:
            row.update(reviewer_id=r.reviewer_id, is_removed=r.is_removed)
        out.append(row)
    return out


def one(db: Session, review: Review) -> dict:
    return _out(db, [review])[0]


def public_list(db: Session, params: PageParams, *, craftsman_id: int | None = None,
                product_id: int | None = None) -> dict:
    """Visible reviews, newest first, with the average shown on the profile or product."""
    if craftsman_id is not None:
        owner = db.get(CraftsmanProfile, craftsman_id)
        if owner is None or owner.status != "approved":
            raise AppError("NOT_FOUND")
        where = Review.craftsman_id == craftsman_id
    else:
        owner = db.get(Product, product_id)
        if owner is None:
            raise AppError("NOT_FOUND")
        where = Review.product_id == product_id
    stmt = select(Review).where(where, Review.is_removed.is_(False)).order_by(Review.created_at.desc(),
                                                                                Review.id.desc())
    rows, total = paginate(db, stmt, params)
    return dict(items=_out(db, [r for (r,) in rows]), total=total, limit=params.limit, offset=params.offset,
                summary=dict(rating_avg=float(owner.rating_avg) if owner.rating_avg is not None else None,
                             rating_count=owner.rating_count))


def admin_list(db: Session, params: PageParams, hidden: bool | None, craftsman_id: int | None,
               max_rating: int | None) -> tuple[list[dict], int]:
    """Newest first. max_rating=2 finds the low ratings worth a look."""
    stmt = select(Review)
    if hidden is not None:
        stmt = stmt.where(Review.is_removed.is_(hidden))
    if craftsman_id is not None:
        stmt = stmt.where(Review.craftsman_id == craftsman_id)
    if max_rating is not None:
        stmt = stmt.where(Review.rating <= max_rating)
    rows, total = paginate(db, stmt.order_by(Review.created_at.desc(), Review.id.desc()), params)
    return _out(db, [r for (r,) in rows], admin=True), total


def admin_one(db: Session, review: Review) -> dict:
    return _out(db, [review], admin=True)[0]


def to_write(db: Session, user: User) -> list[dict]:
    """Completed jobs and product orders of this user with no review yet, newest first."""
    jobs = db.execute(
        select(Job.id, Job.craftsman_id, CraftsmanProfile.display_name, ServiceRequest.title, Job.completed_at)
        .join(CraftsmanProfile, CraftsmanProfile.id == Job.craftsman_id)
        .join(ServiceRequest, ServiceRequest.id == Job.request_id)
        .outerjoin(Review, Review.job_id == Job.id)
        .where(Job.customer_id == user.id, Job.status == "completed", Review.id.is_(None))
    ).all()
    first_item = (select(OrderItem.title).where(OrderItem.order_id == Order.id).order_by(OrderItem.id).limit(1)
                  .correlate(Order).scalar_subquery())
    orders = db.execute(
        select(Order.id, Order.craftsman_id, CraftsmanProfile.display_name, first_item, Order.completed_at)
        .join(CraftsmanProfile, CraftsmanProfile.id == Order.craftsman_id)
        .outerjoin(Review, Review.order_id == Order.id)
        .where(Order.buyer_id == user.id, Order.order_type == "product", Order.status == "completed",
               Review.id.is_(None))
    ).all()
    out = [dict(kind="job", job_id=j, order_id=None, craftsman_id=c, craftsman_name=n, title=t, completed_at=at)
           for j, c, n, t, at in jobs]
    out += [dict(kind="order", job_id=None, order_id=o, craftsman_id=c, craftsman_name=n, title=t or f"Order #{o}",
                 completed_at=at) for o, c, n, t, at in orders]
    far_past = datetime.min.replace(tzinfo=UTC)
    return sorted(out, key=lambda x: x["completed_at"] or far_past, reverse=True)


def get(db: Session, review_id: int) -> Review:
    review = db.get(Review, review_id)
    if review is None:
        raise AppError("NOT_FOUND")
    return review
