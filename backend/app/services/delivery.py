"""Delivery fees (task 5.3, C25, C26, O4, O6).

Three methods: buyer pickup (free), seller delivery (the provider's own base fee plus fee per
km inside their radius, which the provider may revise while the order is placed), and
platform arranged (the transport formula in app.engine.transport; the admin sets the final
fee from the transport queue, C43).

estimate_for_item() is what a listing or product page shows before ordering: every method
with its fee or the reason it is not offered. Without a location pin the page is told to add
one. Every figure is a straight-line estimate, never a promised price.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.geo import Pin, haversine_km, lat_lng, pin_or_none
from app.engine.search import Seller, estimate_delivery
from app.engine.transport import RulesError, TransportEstimate, TransportRules, estimate, parse_classes
from app.models import CraftsmanProfile, Listing, MaterialType, Product, SellerProfile, User
from app.services import listings as listing_svc
from app.services.plans import saved_pin
from app.services.settings import get_setting

ESTIMATE_NOTE = "Straight-line estimate (O4). The fee is fixed when the order is confirmed."
NO_PIN_REASON = "Add a location pin to see delivery fees."


def rules(db: Session) -> TransportRules:
    return TransportRules(
        classes=parse_classes(get_setting(db, "transport_classes")),
        loading_fee_per_100kg=int(get_setting(db, "transport_loading_fee_per_100kg")),
        long_distance_km=float(get_setting(db, "transport_long_distance_km")),
        long_distance_percent=int(get_setting(db, "transport_long_distance_percent")),
        round_to=int(get_setting(db, "transport_fee_round_to")),
    )


def validate_transport_classes(value: Any) -> None:
    """Admin settings editor hook: a broken class list would stop every platform estimate."""
    try:
        parse_classes(value)
    except RulesError as err:
        raise AppError("SETTING_VALUE_INVALID", details={"key": "transport_classes", "reason": str(err)}) from err


def platform_estimate(db: Session, weight_kg: float | None, distance_km: float | None,
                      longest_mm: int | None) -> TransportEstimate:
    return estimate(rules(db), weight_kg, distance_km, longest_mm)


def longest_side(*dims: int | None) -> int | None:
    known = [d for d in dims if d is not None]
    return max(known) if known else None


def _pin(db: Session, model, row_id: int) -> Pin | None:
    row = db.execute(select(*lat_lng(model.location)).where(model.id == row_id)).first()
    return pin_or_none(row.lat, row.lng) if row else None


def _seller_option(provider: SellerProfile | CraftsmanProfile, name: str, km: float, items_deliver: bool
                   ) -> dict[str, Any]:
    est = estimate_delivery(Seller(provider.id, name, km, provider.offers_delivery, provider.delivery_radius_km,
                                   provider.delivery_base_fee, provider.delivery_fee_per_km), items_deliver)
    if est.method == "seller_delivery":
        return dict(method="seller_delivery", available=True, fee=est.fee, reason=est.reason)
    return dict(method="seller_delivery", available=False, fee=None, reason=est.reason)


def estimate_for_item(db: Session, user: User | None, *, listing_id: int | None, product_id: int | None,
                      quantity: int, ship_to: Pin | None) -> dict[str, Any]:
    """Every delivery method for one listing or product at this quantity. Only live items
    (active) are priced; anything else is 404, the same as their public pages."""
    if listing_id is not None:
        item = db.get(Listing, listing_id)
        if item is None or item.status != "active":
            raise AppError("NOT_FOUND", details={"listing_id": listing_id})
        provider = db.get(SellerProfile, item.seller_id)
        name = provider.business_name
        density = db.scalar(select(MaterialType.density_kg_m3).where(MaterialType.id == item.material_type_id))
        unit_kg = listing_svc.weight_kg(item, density)
        longest = longest_side(item.length_mm, item.width_mm, item.thickness_mm)
        item_pin = _pin(db, Listing, item.id)
    else:
        item = db.get(Product, product_id)
        if item is None or item.status != "active":
            raise AppError("NOT_FOUND", details={"product_id": product_id})
        provider = db.get(CraftsmanProfile, item.craftsman_id)
        name = provider.display_name
        unit_kg = float(item.weight_kg) if item.weight_kg is not None else None
        longest = longest_side(item.length_mm, item.width_mm, item.height_mm)
        item_pin = _pin(db, Product, item.id)
    pickup_pin = item_pin or _pin(db, type(provider), provider.id)
    ship_to = ship_to or saved_pin(db, user)
    weight = round(unit_kg * quantity, 2) if unit_kg is not None else None
    km = round(haversine_km(pickup_pin, ship_to), 2) if pickup_pin is not None and ship_to is not None else None

    platform = platform_estimate(db, weight, km, longest)
    options: list[dict[str, Any]] = [dict(method="pickup", available=True, fee=0, reason="Free: you collect.")]
    if ship_to is None:
        options += [dict(method="seller_delivery", available=False, fee=None, reason=NO_PIN_REASON),
                    dict(method="platform_arranged", available=False, fee=None, reason=NO_PIN_REASON)]
    elif pickup_pin is None:
        why = f"{name} has no pickup pin, so delivery cannot be costed."
        options += [dict(method="seller_delivery", available=False, fee=None, reason=why),
                    dict(method="platform_arranged", available=False, fee=None, reason=why)]
    else:
        options.append(_seller_option(provider, name, km, item.delivery_available))
        options.append(dict(method="platform_arranged", available=True, fee=platform.fee, reason=platform.reason,
                            breakdown=platform.breakdown or None))
    return dict(listing_id=listing_id, product_id=product_id, quantity=quantity, has_pin=ship_to is not None,
                distance_km=km, weight_kg=weight, longest_mm=longest, transport_class=platform.transport_class,
                options=options, note=ESTIMATE_NOTE)
