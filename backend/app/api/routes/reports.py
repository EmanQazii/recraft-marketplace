"""Reports (task 5.12): the report form on listings, products, craftsmen, jobs, users and reviews."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page, PageParams
from app.schemas.reports import ReportIn, ReportOut
from app.services import reports as svc

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def create_report(body: ReportIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Never one's own item or account (REPORT_NOT_ALLOWED); a job only by its two parties.
    One open report per item (REPORT_EXISTS). The admin reviews it in the dashboard."""
    return svc.out(db, svc.create(db, user, body))


@router.get("/mine", response_model=Page[ReportOut])
def my_reports(page: PageParams = Depends(), user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Newest first, with the outcome once the admin has handled each one."""
    items, total = svc.list_mine(db, user, page)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)
