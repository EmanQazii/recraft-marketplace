"""The dashboard home (phase 23)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.overview import AdminOverviewOut
from app.services.overview import overview

router = APIRouter(prefix="/overview")


@router.get("", response_model=AdminOverviewOut)
def admin_overview(db: Session = Depends(get_db)):
    """Counts for every queue (each matches that queue's default view) and platform totals."""
    return overview(db)
