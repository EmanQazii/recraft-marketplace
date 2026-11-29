"""Quote acceptance and jobs (tasks 6.3 and 6.4, UC-13, section 9).

POST /quotes/{id}/accept turns the customer's chosen quote into a job: the plan is
recomputed at the craftsman's workshop, a linked order is created for every listing the
quote names (shipped to the workshop, leg 1) and all their stock is reserved in one
transaction.

After that, each action below is one move of the job state machine (job_flow); a move the
table does not allow is 409 ILLEGAL_TRANSITION. Customer: resource, cancel, dispute.
Craftsman: ready, complete, cancel, payments, dispute. Either party: handovers.
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page, PageParams
from app.schemas.jobs import (
    AcceptIn,
    AcceptOut,
    CancelIn,
    CompleteIn,
    HandoverIn,
    JobOut,
    JobRole,
    JobStatus,
    NoteIn,
    PaymentIn,
    ResourceIn,
)
from app.schemas.orders import DisputeIn
from app.services import job_flow as flow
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


# ---------- the job state machine (6.4) ----------

@router.post("/{job_id}/ready", response_model=JobOut)
def mark_ready(job_id: int, body: NoteIn | None = None, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    """The craftsman: in_progress -> ready. Leg 2 starts (the customer collects, or you deliver)."""
    job = flow.mark_ready(db, user, job_id, (body or NoteIn()).note)
    return svc.job_out(db, user, job)


@router.post("/{job_id}/complete", response_model=JobOut)
def complete(job_id: int, body: CompleteIn | None = None, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    """The craftsman: ready -> completed, confirming the final payment (C7). final_amount
    defaults to what is still owed. Payments can never total more than the agreed total
    (409 PAYMENT_EXCEEDS_TOTAL). Completion opens the review (phase 21)."""
    body = body or CompleteIn()
    return svc.job_out(db, user, flow.complete(db, user, job_id, body.final_amount, body.note))


@router.post("/{job_id}/cancel", response_model=JobOut)
def cancel(job_id: int, body: CancelIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """in_progress -> cancelled (either party), or materials_pending -> cancelled (the
    customer, only after a linked order was rejected, cancelled or expired). Records the
    settlement note: material already bought, the refund and who keeps the leftovers (C42).
    Linked orders that have not shipped are cancelled and their stock released."""
    return svc.job_out(db, user, flow.cancel(db, user, job_id, body.reason, body.materials_spent,
                                             body.refund_amount, body.leftover_handling))


@router.post("/{job_id}/resource", response_model=JobOut)
def resource(job_id: int, body: ResourceIn | None = None, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    """The customer, after a linked order failed (T25): new linked orders for the missing
    material at current prices, shipped to the workshop, stock reserved; or no lines when the
    material is covered another way. 409 ITEM_UNAVAILABLE if a listing cannot supply it."""
    return svc.resource(db, user, job_id, body or ResourceIn())


@router.post("/{job_id}/payments", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def record_payment(job_id: int, body: PaymentIn, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    """The craftsman records cash received: the advance or another payment. Nothing is
    processed through the platform (C7). Allowed in materials_pending, in_progress and ready."""
    job = flow.record_payment(db, user, job_id, body.kind, body.amount, body.received_at, body.note)
    return svc.job_out(db, user, job)


@router.post("/{job_id}/handovers", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def record_handover(job_id: int, body: HandoverIn, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    """Either party: material brought to the workshop, the finished piece handed over or
    delivered, or what happened to the leftover material (C18). 409 JOB_RECORD_NOT_ALLOWED
    outside the stages listed in the body schema."""
    job = flow.record_handover(db, user, job_id, body.kind, body.description, body.handed_at, body.note)
    return svc.job_out(db, user, job)


@router.post("/{job_id}/dispute", response_model=JobOut)
def dispute(job_id: int, body: DisputeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """-> disputed, then the admin decides (completed, cancelled or settled, C32). The customer
    from ready at any time, or from in_progress job_overdue_dispute_days past the agreed date;
    the craftsman from ready after job_craftsman_dispute_days (C38); either party within
    dispute_window_days of completion. Too early is 409 DISPUTE_NOT_YET with opens_at; a job
    is disputed at most once (409 DISPUTE_EXISTS)."""
    return svc.job_out(db, user, flow.raise_dispute(db, user, job_id, body.reason))
