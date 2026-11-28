"""Templates read API (task 2.7). Public: only published templates are visible."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page
from app.schemas.ranking import ForMePage, ForMeParams
from app.schemas.templates import ProjectCard, ProjectDetail, ProjectParams
from app.services import ranking
from app.services import templates as svc

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=Page[ProjectCard])
def project_feed(p: Annotated[ProjectParams, Query()], db: Session = Depends(get_db)):
    """The Plan tab feed. Filters combine with AND; category and difficulty accept several values."""
    items, total = svc.feed(db, p)
    return Page(items=items, total=total, limit=p.limit, offset=p.offset)


@router.get("/for-me", response_model=ForMePage)
def projects_for_me(p: Annotated[ForMeParams, Query()], user: User = Depends(require_buyer),
                    db: Session = Depends(get_db)):
    """Published projects ranked for you (E11): verdict first (feasible, possible with extras,
    not feasible), then a score from preference fit, availability and distance, with the
    weights from system settings. Each project is planned at its default sizes to your saved
    pin (or lat and lng), never using your own listings."""
    return ranking.for_me(db, user, p)


@router.get("/{slug}", response_model=ProjectDetail)
def project_detail(slug: str, db: Session = Depends(get_db)):
    """Parameters with their ranges, parts with formulas and sizes at the defaults, steps, and
    extras priced from the baseline. Extras are bought elsewhere, not on ReCraft (E9)."""
    return svc.public_detail(db, slug)
