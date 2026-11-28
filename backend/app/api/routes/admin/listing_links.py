"""Can-become links job (task 4.6), run on demand from the admin dashboard."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import User
from app.services.admin_log import log_admin_action
from app.services.listing_links import refresh_links

router = APIRouter(prefix="/listing-links")


class RefreshOut(BaseModel):
    templates: int
    links: int


@router.post("/refresh", response_model=RefreshOut)
def refresh(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Rebuild every listing's links against every published template."""
    counts = refresh_links(db, commit=False)
    log_admin_action(db, admin, "listing_links.refresh", "listing_template_links", None, data=counts)
    db.commit()
    return counts
