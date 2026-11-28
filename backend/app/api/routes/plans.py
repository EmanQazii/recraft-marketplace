"""Plan endpoints (tasks 4.4 and 4.8).

POST /plans/preview is stateless and writes nothing (E7); the client debounces sliders at
300 ms. POST /plans stores one plan_run. Responses carry no savings figure while
savings_verified is false (DB9).
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.api.guards import require_buyer, require_party
from app.db.session import get_db
from app.models import User
from app.schemas.plans import AnyPlanResult, DestinationIn, PlanRequest, SavedPlanOut
from app.services import plans as svc

router = APIRouter(prefix="/plans", tags=["plans"])


@router.post("/preview", response_model=AnyPlanResult)
def preview_plan(body: PlanRequest, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    """Plan a template at the given sizes and quantity. Works without signing in; a signed-in
    buyer's own listings are never used (C17) and their saved pin is the default destination.
    Sizes outside the allowed range give verdict not_feasible with the problems listed."""
    return svc.preview(db, user, body)


@router.post("", response_model=SavedPlanOut, status_code=status.HTTP_201_CREATED)
def save_plan(body: PlanRequest, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Compute and store the plan (one plan_runs row). Invalid sizes are refused with 422."""
    return svc.save(db, user, body)


@router.get("/{plan_id}", response_model=SavedPlanOut)
def get_plan(plan_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """A saved plan as it was computed. Only its owner (or an admin) can open it."""
    return svc.get(db, user, plan_id, require_party)


@router.post("/{plan_id}/recost", response_model=AnyPlanResult)
def recost_plan(plan_id: int, body: DestinationIn, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    """Cost a saved plan again to another pin or a craftsman's workshop (C14), against
    current stock and prices. Writes nothing; save again to keep the result."""
    return svc.recost(db, user, plan_id, body, require_party)
