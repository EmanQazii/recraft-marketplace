"""Price-baseline editor (E9, section 12). New-purchase prices for missing items, extras and
the full-sheet new-equivalent. Rows stay estimates until is_verified is set from a real shop
price; the key is fixed because template extras refer to it."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page, PageParams
from app.schemas.templates import PriceBaselineCreate, PriceBaselineOut, PriceBaselineUpdate
from app.services import templates as svc

router = APIRouter(prefix="/price-baselines")


@router.get("", response_model=Page[PriceBaselineOut])
def list_baselines(
    q: str | None = Query(default=None, max_length=100, description="Key or name"),
    is_verified: bool | None = None,
    material_type_id: int | None = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
):
    items, total = svc.baseline_list(db, page, q, is_verified, material_type_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.post("", response_model=PriceBaselineOut, status_code=201)
def create_baseline(body: PriceBaselineCreate, admin: User = Depends(require_admin),
                    db: Session = Depends(get_db)):
    return svc.baseline_create(db, admin, body)


@router.put("/{baseline_id}", response_model=PriceBaselineOut)
def update_baseline(baseline_id: int, body: PriceBaselineUpdate, admin: User = Depends(require_admin),
                    db: Session = Depends(get_db)):
    """Send only the fields to change. A new unit_price clears is_verified unless the same
    request sets is_verified true."""
    return svc.baseline_update(db, admin, baseline_id, body)
