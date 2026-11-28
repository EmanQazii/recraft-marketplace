"""Profile approval queue and actions (2.4, C2)."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import AdminProfileOut, ApprovalItemOut, NoteIn, ProfileKind, ReasonIn
from app.schemas.common import Page, PageParams
from app.services import admin as svc

router = APIRouter()


@router.get("/approvals", response_model=Page[ApprovalItemOut])
def approvals(
    kind: ProfileKind | None = None,
    status: Literal["pending", "approved", "rejected", "suspended", "draft"] = "pending",
    q: str | None = Query(default=None, max_length=100, description="Name or owner email"),
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
):
    """Seller and craftsman profiles in one queue, oldest submission first."""
    items, total = svc.approval_queue(db, page, kind, status, q)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/profiles/{kind}/{profile_id}", response_model=AdminProfileOut)
def profile_detail(kind: ProfileKind, profile_id: int, db: Session = Depends(get_db)):
    return svc.profile_detail(db, kind, profile_id)


@router.post("/profiles/{kind}/{profile_id}/approve", response_model=AdminProfileOut)
def approve(kind: ProfileKind, profile_id: int, body: NoteIn | None = None,
            admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.act_on_profile(db, admin, kind, profile_id, "approve", body.note if body else None)


@router.post("/profiles/{kind}/{profile_id}/reject", response_model=AdminProfileOut)
def reject(kind: ProfileKind, profile_id: int, body: ReasonIn,
           admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.act_on_profile(db, admin, kind, profile_id, "reject", body.reason)


@router.post("/profiles/{kind}/{profile_id}/suspend", response_model=AdminProfileOut)
def suspend(kind: ProfileKind, profile_id: int, body: ReasonIn,
            admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.act_on_profile(db, admin, kind, profile_id, "suspend", body.reason)


@router.post("/profiles/{kind}/{profile_id}/unsuspend", response_model=AdminProfileOut)
def unsuspend(kind: ProfileKind, profile_id: int, body: NoteIn | None = None,
              admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.act_on_profile(db, admin, kind, profile_id, "unsuspend", body.note if body else None)
