"""Report queue (task 5.12). Act with the existing tools (remove, hide, suspend, deactivate),
then resolve with a note on what was done; or dismiss."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import NoteIn, ReasonIn
from app.schemas.common import Page, PageParams
from app.schemas.reports import AdminReportOut, ReportStatus, ReportTarget
from app.services import reports as svc

router = APIRouter(prefix="/reports")


@router.get("", response_model=Page[AdminReportOut])
def report_list(status: ReportStatus | Literal["all"] = Query(default="open", description="all for every status"),
                target_type: ReportTarget | None = None, target_id: int | None = None,
                reporter_id: int | None = None, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Open reports oldest first; handled ones most recently handled first."""
    items, total = svc.admin_list(db, page, None if status == "all" else status, target_type, target_id, reporter_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{report_id}", response_model=AdminReportOut)
def report_detail(report_id: int, db: Session = Depends(get_db)):
    return svc.admin_one(db, svc.get(db, report_id))


@router.post("/{report_id}/resolve", response_model=AdminReportOut)
def resolve(report_id: int, body: ReasonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """open -> actioned. The reason says what was done; it goes to the log, not the reporter."""
    return svc.admin_one(db, svc.decide(db, admin, report_id, "resolve", body.reason))


@router.post("/{report_id}/dismiss", response_model=AdminReportOut)
def dismiss(report_id: int, body: NoteIn | None = None, admin: User = Depends(require_admin),
            db: Session = Depends(get_db)):
    """open -> dismissed: nothing breaks the rules."""
    return svc.admin_one(db, svc.decide(db, admin, report_id, "dismiss", body.note if body else None))
