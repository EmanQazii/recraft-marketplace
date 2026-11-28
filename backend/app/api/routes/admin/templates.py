"""Template publishing (phase 7). Templates come from YAML through the loader; the admin
decides which ones the public feed shows."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.schemas.admin import NoteIn, ReasonIn
from app.schemas.common import Page, PageParams
from app.schemas.templates import AdminTemplateDetail, AdminTemplateOut, TemplateStatus
from app.services import templates as svc

router = APIRouter(prefix="/templates")


@router.get("", response_model=Page[AdminTemplateOut])
def list_templates(
    status: TemplateStatus | None = None,
    q: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=60, description="Template category slug"),
    page: PageParams = Depends(),
    db: Session = Depends(get_db),
):
    items, total = svc.admin_list(db, page, status, q, category)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{template_id}", response_model=AdminTemplateDetail)
def template_detail(template_id: int, db: Session = Depends(get_db)):
    return svc.admin_detail(db, template_id)


@router.post("/{template_id}/publish", response_model=AdminTemplateDetail)
def publish(template_id: int, body: NoteIn | None = None, admin: User = Depends(require_admin),
            db: Session = Depends(get_db)):
    """draft or archived -> published."""
    return svc.admin_action(db, admin, template_id, "publish", body.note if body else None)


@router.post("/{template_id}/unpublish", response_model=AdminTemplateDetail)
def unpublish(template_id: int, body: ReasonIn, admin: User = Depends(require_admin),
              db: Session = Depends(get_db)):
    """published -> draft. Hidden from the feed; saved plans that use it keep working."""
    return svc.admin_action(db, admin, template_id, "unpublish", body.reason)
