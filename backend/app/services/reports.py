"""Reports (task 5.12, module 12): users report something that breaks the rules; the admin
looks at it in the dashboard and resolves it (took action) or dismisses it.

What can be reported, and by whom:
  listing, product, craftsman  anything public; never one's own (REPORT_NOT_ALLOWED, own)
  review                       a visible review; never one's own
  user                         any active, non-admin account other than one's own
  job                          only by its customer or its craftsman (NOT_A_PARTY otherwise)

Anything the reporter could not open is 404, the same as its page. One open report per
reporter and item (REPORT_EXISTS); a new one is allowed after the admin handles it. At most
MAX_OPEN_REPORTS open reports per user. The reporter's row is locked while checking, so two
identical reports sent together cannot both be stored.

Handling a report records the decision only. The admin acts through the existing tools
(remove a listing or product, hide a review, suspend a profile, deactivate a user), then
resolves the report with a note on what was done. Both moves write admin_logs and tell the
reporter the outcome, without the admin's note.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import CraftsmanProfile, Job, Listing, Product, Report, Review, SellerProfile, ServiceRequest, User
from app.schemas.common import PageParams, paginate
from app.schemas.reports import MAX_OPEN_REPORTS, AdminReportOut, ReportIn, ReportOut
from app.services import notifications as notes
from app.services.admin_log import log_admin_action
from app.services.products import PUBLIC_STATUSES as PRODUCT_PUBLIC
from app.services.search import PUBLIC_STATUSES as LISTING_PUBLIC

OPEN = ("open", "reviewed")
DECISIONS = {"resolve": "actioned", "dismiss": "dismissed"}


def _now() -> datetime:
    return datetime.now(UTC)


# ---------- targets, one query per type ----------
# Each entry: label, owners (user ids whose item or account it is), public (may be reported).

def _listings(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(Listing, SellerProfile, User).join(SellerProfile, SellerProfile.id == Listing.seller_id)
                      .join(User, User.id == SellerProfile.user_id).where(Listing.id.in_(ids)))
    return {x.id: dict(label=x.title, owners=[u.id],
                       public=x.status in LISTING_PUBLIC and s.status == "approved" and u.is_active)
            for x, s, u in rows}


def _products(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(Product, CraftsmanProfile, User)
                      .join(CraftsmanProfile, CraftsmanProfile.id == Product.craftsman_id)
                      .join(User, User.id == CraftsmanProfile.user_id).where(Product.id.in_(ids)))
    return {x.id: dict(label=x.title, owners=[u.id],
                       public=x.status in PRODUCT_PUBLIC and c.status == "approved" and u.is_active)
            for x, c, u in rows}


def _craftsmen(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(CraftsmanProfile, User).join(User, User.id == CraftsmanProfile.user_id)
                      .where(CraftsmanProfile.id.in_(ids)))
    return {c.id: dict(label=c.display_name, owners=[u.id], public=c.status == "approved" and u.is_active)
            for c, u in rows}


def _jobs(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(Job, ServiceRequest.title, CraftsmanProfile.user_id)
                      .join(ServiceRequest, ServiceRequest.id == Job.request_id)
                      .join(CraftsmanProfile, CraftsmanProfile.id == Job.craftsman_id).where(Job.id.in_(ids)))
    return {j.id: dict(label=f"Job #{j.id}: {title}", owners=[j.customer_id, cu], public=True)
            for j, title, cu in rows}


def _users(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.scalars(select(User).where(User.id.in_(ids)))
    return {u.id: dict(label=u.full_name, owners=[u.id], public=u.is_active and not u.is_admin) for u in rows}


def _reviews(db: Session, ids: list[int]) -> dict[int, dict[str, Any]]:
    rows = db.execute(select(Review, CraftsmanProfile.display_name)
                      .join(CraftsmanProfile, CraftsmanProfile.id == Review.craftsman_id).where(Review.id.in_(ids)))
    return {r.id: dict(label=f"Review of {name} ({r.rating}/5)", owners=[r.reviewer_id], public=not r.is_removed)
            for r, name in rows}


_TARGETS = {"listing": _listings, "product": _products, "craftsman": _craftsmen, "job": _jobs, "user": _users,
            "review": _reviews}


def _targets(db: Session, pairs: list[tuple[str, int]]) -> dict[tuple[str, int], dict[str, Any]]:
    out: dict[tuple[str, int], dict[str, Any]] = {}
    for kind, build in _TARGETS.items():
        ids = sorted({i for t, i in pairs if t == kind})
        if ids:
            out.update({(kind, i): v for i, v in build(db, ids).items()})
    return out


# ---------- reporting ----------

def create(db: Session, user: User, data: ReportIn) -> Report:
    db.get(User, user.id, with_for_update=True)  # one report check at a time per reporter
    target = _targets(db, [(data.target_type, data.target_id)]).get((data.target_type, data.target_id))
    is_party = target is not None and user.id in target["owners"]
    if target is None or (data.target_type == "job" and not is_party):
        if target is not None:
            raise AppError("NOT_A_PARTY")
        raise AppError("NOT_FOUND", details={"target_type": data.target_type, "target_id": data.target_id})
    if data.target_type != "job" and is_party:
        raise AppError("REPORT_NOT_ALLOWED", details={"reason": "own"})
    if not target["public"]:
        raise AppError("NOT_FOUND", details={"target_type": data.target_type, "target_id": data.target_id})

    mine_open = select(Report).where(Report.reporter_id == user.id, Report.status.in_(OPEN))
    if db.scalar(mine_open.where(Report.target_type == data.target_type, Report.target_id == data.target_id)
                 .limit(1)) is not None:
        raise AppError("REPORT_EXISTS")
    if db.scalar(select(func.count()).select_from(mine_open.subquery())) >= MAX_OPEN_REPORTS:
        raise AppError("REPORT_NOT_ALLOWED", details={"reason": "too_many_open", "max": MAX_OPEN_REPORTS})

    report = Report(reporter_id=user.id, target_type=data.target_type, target_id=data.target_id,
                    reason=data.reason, details=data.details)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def _base(r: Report, target: dict[str, Any] | None) -> dict[str, Any]:
    return dict(id=r.id, target_type=r.target_type, target_id=r.target_id,
                target_label=target["label"] if target else None, reason=r.reason, details=r.details,
                status=r.status, created_at=r.created_at, handled_at=r.handled_at)


def out(db: Session, report: Report) -> ReportOut:
    target = _targets(db, [(report.target_type, report.target_id)]).get((report.target_type, report.target_id))
    return ReportOut(**_base(report, target))


def list_mine(db: Session, user: User, params: PageParams) -> tuple[list[ReportOut], int]:
    stmt = select(Report).where(Report.reporter_id == user.id).order_by(Report.created_at.desc(), Report.id.desc())
    rows, total = paginate(db, stmt, params)
    reports = [r[0] for r in rows]
    targets = _targets(db, [(r.target_type, r.target_id) for r in reports])
    return [ReportOut(**_base(r, targets.get((r.target_type, r.target_id)))) for r in reports], total


# ---------- admin ----------

def _party(u: User | None) -> dict[str, Any] | None:
    return dict(user_id=u.id, name=u.full_name, email=u.email) if u is not None else None


def admin_out_many(db: Session, reports: list[Report]) -> list[AdminReportOut]:
    if not reports:
        return []
    pairs = [(r.target_type, r.target_id) for r in reports]
    targets = _targets(db, pairs)
    # The owner shown is the reported party: for a job, the party who did not report it.
    owner_of = {}
    for r in reports:
        t = targets.get((r.target_type, r.target_id))
        others = [o for o in (t["owners"] if t else []) if o != r.reporter_id]
        owner_of[r.id] = others[0] if others else None
    users = {u.id: u for u in db.scalars(select(User).where(
        User.id.in_({r.reporter_id for r in reports} | {o for o in owner_of.values() if o is not None})))}
    counts = dict(((t, i), n) for t, i, n in db.execute(
        select(Report.target_type, Report.target_id, func.count())
        .where(Report.status.in_(OPEN), tuple_(Report.target_type, Report.target_id).in_(sorted(set(pairs))))
        .group_by(Report.target_type, Report.target_id)))
    return [AdminReportOut(**_base(r, targets.get((r.target_type, r.target_id))),
                           reporter=_party(users.get(r.reporter_id)),
                           target_owner=_party(users.get(owner_of[r.id])) if owner_of[r.id] else None,
                           open_reports_on_target=counts.get((r.target_type, r.target_id), 0),
                           handled_by=r.handled_by) for r in reports]


def admin_list(db: Session, params: PageParams, status: str | None, target_type: str | None,
               target_id: int | None, reporter_id: int | None) -> tuple[list[AdminReportOut], int]:
    """Open reports oldest first (the queue); handled ones most recently handled first."""
    stmt = select(Report)
    if status is not None:
        stmt = stmt.where(Report.status == status)
    if target_type is not None:
        stmt = stmt.where(Report.target_type == target_type)
    if target_id is not None:
        stmt = stmt.where(Report.target_id == target_id)
    if reporter_id is not None:
        stmt = stmt.where(Report.reporter_id == reporter_id)
    if status in OPEN:
        stmt = stmt.order_by(Report.created_at.asc(), Report.id.asc())
    else:
        stmt = stmt.order_by(Report.handled_at.desc().nulls_first(), Report.created_at.desc(), Report.id.desc())
    rows, total = paginate(db, stmt, params)
    return admin_out_many(db, [r[0] for r in rows]), total


def get(db: Session, report_id: int, *, for_update: bool = False) -> Report:
    report = db.get(Report, report_id, with_for_update=for_update)
    if report is None:
        raise AppError("NOT_FOUND", details={"report_id": report_id})
    return report


def admin_one(db: Session, report: Report) -> AdminReportOut:
    return admin_out_many(db, [report])[0]


def decide(db: Session, admin: User, report_id: int, action: str, note: str | None) -> Report:
    """resolve (action taken) or dismiss, from open. Anything else is ILLEGAL_TRANSITION."""
    report = get(db, report_id, for_update=True)
    to = DECISIONS[action]
    if report.status not in OPEN:
        raise AppError("ILLEGAL_TRANSITION", details={"from": report.status, "to": to})
    before = report.status
    report.status = to
    report.handled_by = admin.id
    report.handled_at = _now()
    log_admin_action(db, admin, f"report.{action}", "report", report.id, note,
                     {"from": before, "to": to, "target_type": report.target_type, "target_id": report.target_id})
    notes.report_handled(db, report)
    db.commit()
    db.refresh(report)
    return report
