"""Delivery fee estimates before ordering (task 5.3, C26)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.errors import AppError
from app.core.geo import Pin
from app.db.session import get_db
from app.models import User
from app.schemas.orders import DeliveryEstimateOut
from app.services import delivery as svc

router = APIRouter(prefix="/delivery", tags=["orders"])


@router.get("/estimate", response_model=DeliveryEstimateOut)
def estimate(
    listing_id: int | None = Query(default=None, ge=1),
    product_id: int | None = Query(default=None, ge=1),
    quantity: int = Query(default=1, ge=1, le=1_000),
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Exactly one of listing_id or product_id. The ship-to pin is lat and lng, else your
    saved pin. Each method comes with its fee or the reason it is not offered: pickup is free,
    seller delivery is the provider's base fee plus fee per km inside their radius, and
    platform arranged is the transport formula (class by weight and length, plus loading and
    long-distance surcharges). Without a pin has_pin is false and the page should ask for one."""
    if (listing_id is None) == (product_id is None):
        raise AppError("VALIDATION_ERROR", details={"errors": [
            {"loc": ["query"], "msg": "Give exactly one of listing_id or product_id"}]})
    if (lat is None) != (lng is None):
        raise AppError("VALIDATION_ERROR", details={"errors": [{"loc": ["query"], "msg": "Give both lat and lng"}]})
    pin = Pin(lat=lat, lng=lng) if lat is not None else None
    return svc.estimate_for_item(db, user, listing_id=listing_id, product_id=product_id, quantity=quantity,
                                 ship_to=pin)
