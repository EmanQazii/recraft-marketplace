"""Read-only admin log (module 15)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.admin import AdminLogOut
from app.schemas.common import Page, PageParams
from app.services import admin as svc

router = APIRouter(prefix="/logs")


@router.get("", response_model=Page[AdminLogOut])
def list_logs(
    entity_type: str | None = Query(default=None, max_length=40),
    entity_id: int | None = None,
    admin_id: int | None = None,
    action: str | None = Query(default=None, max_length=60),
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
):
    items, total = svc.list_logs(db, page, entity_type, entity_id, admin_id, action)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)
