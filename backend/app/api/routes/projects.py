"""Templates read API (task 2.7). Public: only published templates are visible."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.common import Page
from app.schemas.templates import ProjectCard, ProjectDetail, ProjectParams
from app.services import templates as svc

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=Page[ProjectCard])
def project_feed(p: Annotated[ProjectParams, Query()], db: Session = Depends(get_db)):
    """The Plan tab feed. Filters combine with AND; category and difficulty accept several values."""
    items, total = svc.feed(db, p)
    return Page(items=items, total=total, limit=p.limit, offset=p.offset)


@router.get("/{slug}", response_model=ProjectDetail)
def project_detail(slug: str, db: Session = Depends(get_db)):
    """Parameters with their ranges, parts with formulas and sizes at the defaults, steps, and
    extras priced from the baseline. Extras are bought elsewhere, not on ReCraft (E9)."""
    return svc.public_detail(db, slug)
