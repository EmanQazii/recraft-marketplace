"""User list and account-level deactivation."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import AdminUserOut, NoteIn, ReasonIn
from app.schemas.common import Page, PageParams
from app.services import admin as svc

router = APIRouter(prefix="/users")


@router.get("", response_model=Page[AdminUserOut])
def list_users(
    q: str | None = Query(default=None, max_length=100, description="Email, name or phone"),
    is_admin: bool | None = None,
    is_active: bool | None = None,
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
):
    items, total = svc.list_users(db, page, q, is_admin, is_active)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{user_id}", response_model=AdminUserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    return svc.get_user(db, user_id)


@router.post("/{user_id}/deactivate", response_model=AdminUserOut)
def deactivate(user_id: int, body: ReasonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.set_user_active(db, admin, user_id, False, body.reason)


@router.post("/{user_id}/activate", response_model=AdminUserOut)
def activate(user_id: int, body: NoteIn | None = None,
             admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.set_user_active(db, admin, user_id, True, body.note if body else None)
