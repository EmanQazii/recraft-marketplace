"""Commission requests and quotes (tasks 6.1 and 6.2, section 9).

Customer: POST /requests (template or custom; invite up to 3 craftsmen, or post a public job),
photos, cancel. Craftsmen: GET /requests/open-jobs (the job board of public jobs nearby) and
POST /requests/{id}/hide ("Not interested").
Invited craftsman: quote draft (prefilled from your rate and the plan at your workshop),
POST /requests/{id}/quotes (each call is a new version), decline. Acceptance is phase 18.

Phone numbers stay hidden until a quote is accepted (C40).
"""

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.guards import require_buyer, require_capability
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.models import CraftsmanProfile, User
from app.schemas.common import Page, PageParams
from app.schemas.requests import (
    DeclineIn,
    OpenJobOut,
    QuoteDraftOut,
    QuoteIn,
    RequestIn,
    RequestOut,
    RequestRole,
    RequestStatus,
)
from app.services import requests as svc

router = APIRouter(prefix="/requests", tags=["requests"])


@router.post("", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def create_request(body: RequestIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """visibility direct: invite up to 3 approved craftsmen who are taking work (C13).
    visibility open: post a public job with no craftsman_ids; approved craftsmen within
    open_job_radius_km of the delivery pin see it on their job board for open_job_days, until
    open_job_max_quotes have quoted, and the closest are notified. It needs a delivery pin
    (422 LOCATION_REQUIRED). template: attach your saved plan (plan_id). custom: a title, a
    description and optional sizes; add photos next.

    At most max_open_requests open requests (409 REQUEST_LIMIT_REACHED, C36). Inviting
    yourself is 403 SELF_DEALING (C17). Each craftsman has request_response_hours to quote or
    decline. The leg-2 destination defaults to your saved pin."""
    return svc.create(db, user, body)


@router.get("", response_model=Page[RequestOut])
def my_requests(role: RequestRole = "customer", status: list[RequestStatus] = Query(default_factory=list),
                open_only: bool = Query(default=False, alias="open"), page: PageParams = Depends(),
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """customer: requests you sent. crafting: requests you were invited to (your invitation
    only). Newest first."""
    items, total = svc.list_requests(db, user, role, status, open_only, page)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/open-jobs", response_model=Page[OpenJobOut])
def open_jobs(page: PageParams = Depends(), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The job board: public jobs within open_job_radius_km of your workshop that still take
    quotes, nearest first, without your own, the ones you hid and the ones you quoted (those
    are in GET /requests?role=crafting). Approved craftsmen with a workshop pin only."""
    items, total = svc.list_open_jobs(db, user, page)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{request_id}", response_model=RequestOut)
def request_detail(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The customer sees every invitation and every quote version; an invited craftsman sees
    only their own; an admin sees everything. Any approved craftsman can open a public job
    that is still open (actions quote and hide until they quote)."""
    return svc.get(db, user, request_id)


@router.post("/{request_id}/cancel", response_model=RequestOut)
def cancel_request(request_id: int, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """The customer withdraws an open request. Every live invitation and active quote closes."""
    return svc.cancel(db, user, request_id)


@router.post("/{request_id}/images", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def upload_request_image(request_id: int, file: UploadFile = File(description="JPEG, PNG or WebP"),
                         is_primary: bool | None = Form(default=None),
                         user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Photos for the request (mostly custom ones), while it is open."""
    max_mb = get_settings().image_max_upload_mb
    data = file.file.read(max_mb * 1024 * 1024 + 1)
    if len(data) > max_mb * 1024 * 1024:
        raise AppError("IMAGE_TOO_LARGE", details={"max_mb": max_mb})
    return svc.add_request_image(db, user, request_id, data, is_primary)


@router.delete("/{request_id}/images/{image_id}", response_model=RequestOut)
def delete_request_image(request_id: int, image_id: int, user: User = Depends(require_buyer),
                         db: Session = Depends(get_db)):
    return svc.remove_request_image(db, user, request_id, image_id)


# ---------- the invited craftsman ----------

@router.get("/{request_id}/quote-draft", response_model=QuoteDraftOut)
def quote_draft(request_id: int, user: User = Depends(require_buyer),
                profile: CraftsmanProfile = Depends(require_capability("craftsman")), db: Session = Depends(get_db)):
    """A prefilled quote form; nothing is saved. Labour comes from your rate for the project
    (C15), material lines from the plan recomputed to your workshop (C14), the leg-2 line from
    your delivery settings (C28)."""
    return svc.quote_draft(db, user, profile, request_id)


@router.post("/{request_id}/quotes", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_quote(request_id: int, body: QuoteIn, user: User = Depends(require_buyer),
                 profile: CraftsmanProfile = Depends(require_capability("craftsman")),
                 db: Session = Depends(get_db)):
    """Version 1, or a re-quote: the active version is superseded and the new one is valid for
    quote_validity_hours (C4, C37). Material source per line must fit the request's material
    mode (422 MATERIAL_SOURCE_NOT_ALLOWED). After the response window or the quote's validity
    the invitation has expired: 409 INVITATION_EXPIRED. Not while your profile is suspended.
    On a public job your first quote joins it, while it is on the board and under its quote
    limit (409 ILLEGAL_TRANSITION otherwise)."""
    return svc.submit_quote(db, user, profile, request_id, body)


@router.post("/{request_id}/decline", response_model=RequestOut)
def decline_request(request_id: int, body: DeclineIn | None = None, user: User = Depends(require_buyer),
                    db: Session = Depends(get_db)):
    """requested -> declined, with an optional reason. A suspended craftsman can still decline."""
    return svc.decline(db, user, request_id, body.reason if body else None)


@router.post("/{request_id}/hide", status_code=status.HTTP_204_NO_CONTENT)
def hide_open_job(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """"Not interested": the public job leaves your job board. It does not tell the customer."""
    svc.hide_open_job(db, user, request_id)
