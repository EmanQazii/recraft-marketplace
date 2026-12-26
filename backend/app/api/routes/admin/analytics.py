"""Admin analytics reports and their CSV and PDF downloads. Dates are Pakistan-time days and
both ends are inclusive; without them a report covers the last 30 days."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.analytics import AnalyticsReportInfo, AnalyticsReportOut, ReportKey
from app.services import analytics as svc
from app.services import analytics_export as export

router = APIRouter(prefix="/analytics")

START = Query(default=None, description="First day (YYYY-MM-DD, Pakistan time). Default: 29 days before end")
END = Query(default=None, description="Last day, inclusive. Default: today")


@router.get("", response_model=list[AnalyticsReportInfo])
def list_reports():
    return svc.report_index()


@router.get("/{key}", response_model=AnalyticsReportOut)
def get_report(key: ReportKey, start: date | None = START, end: date | None = END, db: Session = Depends(get_db)):
    """Measures against the previous period of the same length, charts by day (up to 62 days)
    or month, and breakdown tables. 422 PERIOD_INVALID for an end before the start or more than
    three years."""
    return svc.build(db, key, start, end)


@router.get("/{key}/export", response_class=Response,
            responses={200: {"content": {"text/csv": {}, "application/pdf": {}}}})
def export_report(key: ReportKey, format: Literal["csv", "pdf"] = Query(default="csv"),
                  start: date | None = START, end: date | None = END, db: Session = Depends(get_db)):
    """The same report as a download: CSV with raw numbers for spreadsheets, or an A4 PDF."""
    report = svc.build(db, key, start, end)
    body, media = (export.to_csv(report), "text/csv; charset=utf-8") if format == "csv" else (
        export.to_pdf(report), "application/pdf")
    return Response(body, media_type=media, headers={
        "content-disposition": f'attachment; filename="{export.filename(report, format)}"'})
