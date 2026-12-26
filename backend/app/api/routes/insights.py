"""A seller's or craftsman's own insights, and the same as a CSV or PDF statement. Dates are
Pakistan-time days, both ends inclusive; without them the period is the last 30 days. A
suspended profile can still see its numbers."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.guards import require_capability
from app.db.session import get_db
from app.models import CraftsmanProfile, SellerProfile
from app.schemas.analytics import AnalyticsReportOut
from app.services import analytics_export as export
from app.services import insights as svc

sellers = APIRouter(prefix="/sellers/me/insights", tags=["insights"])
craftsmen = APIRouter(prefix="/craftsmen/me/insights", tags=["insights"])

seller_any = require_capability("seller", allow_suspended=True)
craftsman_any = require_capability("craftsman", allow_suspended=True)

START = Query(default=None, description="First day (YYYY-MM-DD, Pakistan time). Default: 29 days before end")
END = Query(default=None, description="Last day, inclusive. Default: today")
FORMAT = Query(default="pdf", description="pdf for reading, csv for a spreadsheet")
DOWNLOAD = {200: {"content": {"text/csv": {}, "application/pdf": {}}}}


def _download(report: AnalyticsReportOut, format: str) -> Response:
    body, media = (export.to_csv(report), "text/csv; charset=utf-8") if format == "csv" else (
        export.to_pdf(report), "application/pdf")
    return Response(body, media_type=media, headers={
        "content-disposition": f'attachment; filename="{export.filename(report, format)}"'})


@sellers.get("", response_model=AnalyticsReportOut)
def seller_insights(start: date | None = START, end: date | None = END,
                    seller: SellerProfile = Depends(seller_any), db: Session = Depends(get_db)):
    """Orders, earnings, commission owed, ratings and listing views against the previous period,
    with the completed orders as a statement table. 422 PERIOD_INVALID for a bad period."""
    return svc.build_seller(db, seller, start, end)


@sellers.get("/statement", response_class=Response, responses=DOWNLOAD)
def seller_statement(format: Literal["csv", "pdf"] = FORMAT, start: date | None = START, end: date | None = END,
                     seller: SellerProfile = Depends(seller_any), db: Session = Depends(get_db)):
    return _download(svc.build_seller(db, seller, start, end), format)


@craftsmen.get("", response_model=AnalyticsReportOut)
def craftsman_insights(start: date | None = START, end: date | None = END,
                       craftsman: CraftsmanProfile = Depends(craftsman_any), db: Session = Depends(get_db)):
    """Requests, quotes won, jobs and product orders, earnings, commission owed and ratings
    against the previous period, with completed sales as a statement table."""
    return svc.build_craftsman(db, craftsman, start, end)


@craftsmen.get("/statement", response_class=Response, responses=DOWNLOAD)
def craftsman_statement(format: Literal["csv", "pdf"] = FORMAT, start: date | None = START, end: date | None = END,
                        craftsman: CraftsmanProfile = Depends(craftsman_any), db: Session = Depends(get_db)):
    return _download(svc.build_craftsman(db, craftsman, start, end), format)
