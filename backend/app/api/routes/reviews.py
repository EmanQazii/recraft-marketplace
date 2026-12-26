"""Reviews (task 6.7, module 12): write, reply, and the public lists on profiles and products."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.common import PageParams
from app.schemas.reviews import ReplyIn, ReviewIn, ReviewOut, ReviewPage, ToReviewOut
from app.services import reviews as svc

router = APIRouter(prefix="/reviews", tags=["reviews"])
public = APIRouter(tags=["reviews"])


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(body: ReviewIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """The customer of a completed job, or the buyer of a completed order (T29). Jobs and product
    orders review the craftsman, material orders the seller. REVIEW_NOT_ALLOWED before
    completion, REVIEW_EXISTS for a second one, SELF_DEALING for one's own work."""
    return svc.one(db, svc.create(db, user, body))


@router.get("/to-write", response_model=list[ToReviewOut])
def to_write(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """The review prompt: completed jobs and orders with no review yet."""
    return svc.to_write(db, user)


@router.post("/{review_id}/reply", response_model=ReviewOut)
def reply(review_id: int, body: ReplyIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """The reviewed craftsman or seller replies once (NOT_OWNER for anyone else, REPLY_EXISTS
    after that). A suspended provider can still reply."""
    return svc.one(db, svc.reply(db, user, review_id, body.reply))


@public.get("/craftsmen/{craftsman_id}/reviews", response_model=ReviewPage)
def craftsman_reviews(craftsman_id: int, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Visible reviews of an approved craftsman, newest first, with the profile's average."""
    return svc.public_list(db, page, craftsman_id=craftsman_id)


@public.get("/sellers/{seller_id}/reviews", response_model=ReviewPage)
def seller_reviews(seller_id: int, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Visible reviews of an approved seller from completed material orders, with the average."""
    return svc.public_list(db, page, seller_id=seller_id)


@public.get("/products/{product_id}/reviews", response_model=ReviewPage)
def product_reviews(product_id: int, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """Visible reviews from orders of this product, with the product's average."""
    return svc.public_list(db, page, product_id=product_id)
