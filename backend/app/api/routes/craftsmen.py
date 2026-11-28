"""Craftsman layer (phase 12): portfolio (3.7), services and labour rates (3.9), and the public
directory and profile (3.8). Profile create, update and submit live in profiles.py.

Portfolio routes work for any craftsman profile that is not suspended, so a draft profile can
add the photo it needs for approval. Services and rates need an approved profile; a suspended
one can still read them (C24).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.api.guards import require_buyer, require_capability
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.models import CraftsmanProfile, User
from app.schemas.craftsmen import (
    CraftsmanPublic,
    DirectoryPage,
    DirectoryParams,
    PortfolioItemIn,
    PortfolioItemOut,
    RatesIn,
    RatesOut,
    ServicesIn,
    ServicesOut,
)
from app.services import craftsmen as svc

me = APIRouter(prefix="/craftsmen/me", tags=["craftsmen"])
public = APIRouter(prefix="/craftsmen", tags=["craftsmen"])

craftsman_active = require_capability("craftsman")
craftsman_any = require_capability("craftsman", allow_suspended=True)


# ---------- portfolio ----------

@me.get("/portfolio", response_model=list[PortfolioItemOut])
def my_portfolio(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Every item with its status, newest first. Rejected items show the reason."""
    return svc.list_portfolio(db, user)


@me.post("/portfolio", response_model=PortfolioItemOut, status_code=status.HTTP_201_CREATED)
def add_portfolio_item(body: PortfolioItemIn, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """A new item is pending until an admin approves it; then it shows on the public profile.
    Add at least one photo: profile approval needs an item with a photo (C2)."""
    return svc.create_item(db, user, body)


@me.put("/portfolio/{item_id}", response_model=PortfolioItemOut)
def edit_portfolio_item(item_id: int, body: PortfolioItemIn, user: User = Depends(require_buyer),
                        db: Session = Depends(get_db)):
    """Any edit sends the item back to review; this is also how a rejected item is resubmitted."""
    return svc.update_item(db, user, item_id, body)


@me.delete("/portfolio/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portfolio_item(item_id: int, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    svc.delete_item(db, user, item_id)


@me.post("/portfolio/{item_id}/images", response_model=PortfolioItemOut, status_code=status.HTTP_201_CREATED)
def upload_portfolio_image(item_id: int, file: UploadFile = File(description="JPEG, PNG or WebP"),
                           is_primary: bool | None = Form(default=None,
                                                          description="Empty: the first photo becomes primary"),
                           user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Stored like listing photos (resized, metadata stripped). A new photo sends the item back to review."""
    max_mb = get_settings().image_max_upload_mb
    data = file.file.read(max_mb * 1024 * 1024 + 1)
    if len(data) > max_mb * 1024 * 1024:
        raise AppError("IMAGE_TOO_LARGE", details={"max_mb": max_mb})
    return svc.add_item_image(db, user, item_id, data, is_primary)


@me.post("/portfolio/{item_id}/images/{image_id}/primary", response_model=PortfolioItemOut)
def make_portfolio_primary(item_id: int, image_id: int, user: User = Depends(require_buyer),
                           db: Session = Depends(get_db)):
    return svc.set_item_primary(db, user, item_id, image_id)


@me.delete("/portfolio/{item_id}/images/{image_id}", response_model=PortfolioItemOut)
def delete_portfolio_image(item_id: int, image_id: int, user: User = Depends(require_buyer),
                           db: Session = Depends(get_db)):
    """If it was the primary photo, the next one becomes primary. Removing the last photo of an
    approved item sends it back to review."""
    return svc.remove_item_image(db, user, item_id, image_id)


# ---------- services and rates ----------

@me.get("/services", response_model=ServicesOut)
def my_services(profile: CraftsmanProfile = Depends(craftsman_any), db: Session = Depends(get_db)):
    return ServicesOut(services=svc.get_services(db, profile))


@me.put("/services", response_model=ServicesOut)
def set_services(body: ServicesIn, profile: CraftsmanProfile = Depends(craftsman_active),
                 db: Session = Depends(get_db)):
    """Replaces the whole list. Only workshop-built work is offered for now."""
    return ServicesOut(services=svc.put_services(db, profile, body))


@me.get("/rates", response_model=RatesOut)
def my_rates(profile: CraftsmanProfile = Depends(craftsman_any), db: Session = Depends(get_db)):
    """Your labour rate per published project; the quote form is prefilled from it (C15)."""
    return RatesOut(rates=svc.get_rates(db, profile.id))


@me.put("/rates", response_model=RatesOut)
def set_rates(body: RatesIn, profile: CraftsmanProfile = Depends(craftsman_active), db: Session = Depends(get_db)):
    """Replaces the whole list: one fixed fee per project at its default sizes (C15). Shown to
    customers as an estimate, and used for the suggested price in "What can I build?"."""
    return RatesOut(rates=svc.put_rates(db, profile, body))


# ---------- public ----------

@public.get("", response_model=DirectoryPage)
def craftsman_directory(p: Annotated[DirectoryParams, Query()], user: User | None = Depends(get_optional_user),
                        db: Session = Depends(get_db)):
    """Approved, unsuspended craftsmen. best_match ranks by skill match (the template's category,
    or the skill filter), then distance, then rating, then availability (C10). Distances are
    straight-line estimates from lat and lng, or the signed-in user's pin."""
    return svc.directory(db, user, p)


@public.get("/{craftsman_id}", response_model=CraftsmanPublic)
def craftsman_profile(craftsman_id: int,
                      lat: float | None = Query(default=None, ge=-90, le=90),
                      lng: float | None = Query(default=None, ge=-180, le=180),
                      user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    """Approved portfolio items, active services and labour rates (estimates). The workshop pin
    is not shown, only a distance when an origin is known."""
    if (lat is None) != (lng is None):
        raise AppError("VALIDATION_ERROR", details={"lat_lng": "Give both lat and lng, or neither"})
    return svc.public_profile(db, user, craftsman_id, lat, lng)
