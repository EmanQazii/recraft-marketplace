"""Reviews (task 6.7, module 12): write, reply, and the public lists on profiles and products."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.guards import require_buyer, require_capability
from app.db.session import get_db
from app.models import User
from app.schemas.common import PageParams
from app.schemas.reviews import ReplyIn, ReviewIn, ReviewOut, ReviewPage, ToReviewOut
from app.services import reviews as svc

router = APIRouter(prefix="/reviews", tags=["reviews"])
public = APIRouter(tags=["reviews"])


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(body: ReviewIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """The customer of a completed job, or the buyer of a completed product order (T29).
    REVIEW_NOT_ALLOWED before completion, REVIEW_EXISTS for a second one, SELF_DEALING for
    one's own work."""
    return svc.one(db, svc.create(db, user, body))


@router.get("/to-write", response_model=list[ToReviewOut])
def to_write(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """The review prompt: completed jobs and product orders with no review yet."""
    return svc.to_write(db, user)


@router.post("/{review_id}/reply", response_model=ReviewOut)
def reply(review_id: int, body: ReplyIn, user: User = Depends(require_buyer),
          _=Depends(require_capability("craftsman", allow_suspended=True)), db: Session = Depends(get_db)):
    """The reviewed craftsman replies once (REPLY_EXISTS after that)."""
    return svc.one(db, svc.reply(db, user, review_id, body.reply))


@public.get("/craftsmen/{craftsman_id}/reviews", response_model=ReviewPage)
def craftsman_reviews(craftsman_id: int, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Visible reviews of an approved craftsman, newest first, with the profile's average."""
    return svc.public_list(db, page, craftsman_id=craftsman_id)


@public.get("/products/{product_id}/reviews", response_model=ReviewPage)
def product_reviews(product_id: int, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Visible reviews from orders of this product, with the product's average."""
    return svc.public_list(db, page, product_id=product_id)
