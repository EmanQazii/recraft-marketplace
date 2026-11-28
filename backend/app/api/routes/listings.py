"""Seller listing management (tasks 1.4, 1.5, 2.5). Public search and detail arrive in phase 6.

Starting or changing work needs an approved seller profile. A suspended seller may still
archive or mark listings sold out, and see their own listings (C24).
"""

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.guards import require_capability
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.models import SellerProfile, User
from app.schemas.common import Page, PageParams
from app.schemas.listings import ListingIn, ListingOut, ListingStatus
from app.services import listings as svc

router = APIRouter(prefix="/listings", tags=["listings"])
mine = APIRouter(prefix="/sellers/me/listings", tags=["listings"])

seller_active = require_capability("seller")
seller_any = require_capability("seller", allow_suspended=True)


@router.post("", response_model=ListingOut, status_code=status.HTTP_201_CREATED)
def create_listing(body: ListingIn, seller: SellerProfile = Depends(seller_active),
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Starts as draft. Add photos, then submit for review."""
    return svc.to_out(db, svc.create(db, user, seller, body))


@router.put("/{listing_id}", response_model=ListingOut)
def update_listing(listing_id: int, body: ListingIn, seller: SellerProfile = Depends(seller_active),
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Replaces the editable fields. A rejected listing returns to draft. On an active listing,
    changing material type, length, width, thickness or grade sends it back to review."""
    return svc.to_out(db, svc.update(db, user, seller, listing_id, body))


@router.post("/{listing_id}/submit", response_model=ListingOut)
def submit_listing(listing_id: int, seller: SellerProfile = Depends(seller_active),
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """draft -> pending_review. Needs a photo, the seller pickup pin and quantity."""
    return svc.to_out(db, svc.seller_action(db, user, seller, listing_id, "submit"))


@router.post("/{listing_id}/archive", response_model=ListingOut)
def archive_listing(listing_id: int, seller: SellerProfile = Depends(seller_any),
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """active -> archived. Allowed while suspended."""
    return svc.to_out(db, svc.seller_action(db, user, seller, listing_id, "archive"))


@router.post("/{listing_id}/sold-out", response_model=ListingOut)
def mark_sold_out(listing_id: int, seller: SellerProfile = Depends(seller_any),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """active -> sold_out; quantity becomes 0. Allowed while suspended."""
    return svc.to_out(db, svc.seller_action(db, user, seller, listing_id, "mark_sold_out"))


@router.post("/{listing_id}/relist", response_model=ListingOut)
def relist(listing_id: int, seller: SellerProfile = Depends(seller_active),
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """archived -> draft. Edit if needed and submit again for review."""
    return svc.to_out(db, svc.seller_action(db, user, seller, listing_id, "relist"))


@router.post("/{listing_id}/images", response_model=ListingOut, status_code=status.HTTP_201_CREATED)
def upload_image(listing_id: int, file: UploadFile = File(description="JPEG, PNG or WebP"),
                 is_primary: bool | None = Form(default=None, description="Empty: the first photo becomes primary"),
                 seller: SellerProfile = Depends(seller_active), user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    """Stored as a resized JPEG plus a thumbnail. A second primary is rejected; on an active
    listing a new photo sends it back to review."""
    max_mb = get_settings().image_max_upload_mb
    data = file.file.read(max_mb * 1024 * 1024 + 1)
    if len(data) > max_mb * 1024 * 1024:
        raise AppError("IMAGE_TOO_LARGE", details={"max_mb": max_mb})
    return svc.to_out(db, svc.add_image(db, user, seller, listing_id, data, is_primary))


@router.post("/{listing_id}/images/{image_id}/primary", response_model=ListingOut)
def make_primary(listing_id: int, image_id: int, seller: SellerProfile = Depends(seller_active),
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.to_out(db, svc.set_primary_image(db, user, seller, listing_id, image_id))


@router.delete("/{listing_id}/images/{image_id}", response_model=ListingOut)
def delete_image(listing_id: int, image_id: int, seller: SellerProfile = Depends(seller_active),
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """If it was the primary photo, the next one becomes primary."""
    return svc.to_out(db, svc.remove_image(db, user, seller, listing_id, image_id))


@mine.get("", response_model=Page[ListingOut])
def my_listings(status: ListingStatus | None = None, page: PageParams = Depends(),
                seller: SellerProfile = Depends(seller_any), db: Session = Depends(get_db)):
    """Newest change first, every status unless filtered."""
    items, total = svc.list_own(db, seller, page, status)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@mine.get("/{listing_id}", response_model=ListingOut)
def my_listing(listing_id: int, seller: SellerProfile = Depends(seller_any), db: Session = Depends(get_db)):
    return svc.to_out(db, svc.get_own(db, seller, listing_id))
