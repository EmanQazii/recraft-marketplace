"""Quote acceptance and jobs (task 6.3, UC-13, section 9).

POST /quotes/{id}/accept turns the customer's chosen quote into a job: the plan is
recomputed at the craftsman's workshop, a linked order is created for every listing the
quote names (shipped to the workshop, leg 1) and all their stock is reserved in one
transaction. The job state machine after acceptance is phase 19.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page, PageParams
from app.schemas.jobs import AcceptIn, AcceptOut, JobOut, JobRole, JobStatus
from app.services import jobs as svc

quotes_router = APIRouter(prefix="/quotes", tags=["requests"])
router = APIRouter(prefix="/jobs", tags=["jobs"])


@quotes_router.post("/{quote_id}/accept", response_model=AcceptOut)
def accept_quote(quote_id: int, body: AcceptIn | None = None, user: User = Depends(require_buyer),
                 db: Session = Depends(get_db)):
    """The customer accepts the current version of one craftsman's quote (C11, C14, C34).

    Every listing the quote names must still be active with enough units at the quoted unit
    price, else 409 STALE_PLAN with the changes and the plan recomputed at the workshop; the
    quote stays quoted (T22). Then the job is created, one linked order per seller and payer
    is placed to the workshop pin, all stock is reserved, the other invitations close and
    phone numbers are shown (C40). The payer is the craftsman for marketplace lines and you
    for customer lines (C33). Linked orders do not count toward your open-order limit (C36).

    An expired version is 409 QUOTE_EXPIRED; a superseded one is 409 ILLEGAL_TRANSITION."""
    return svc.accept(db, user, quote_id, body or AcceptIn())


@router.get("", response_model=Page[JobOut])
def my_jobs(role: JobRole = "customer", status: list[JobStatus] = Query(default_factory=list),
            page: PageParams = Depends(), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """customer: jobs you commissioned. crafting: jobs for your craftsman profile. Newest first."""
    items, total = svc.list_jobs(db, user, role, status, page)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{job_id}", response_model=JobOut)
def job_detail(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The customer, the craftsman or an admin: the agreed amounts, both phone numbers, the
    workshop pin, the linked orders and the timeline."""
    return svc.get(db, user, job_id)
