"""What can I build? (task 4.9, section 7.5, C16, C39).

1. The pin: lat and lng in the request, else an approved craftsman's workshop pin, else the
   saved preferences pin. With none, the answer is empty with a reason asking for a location (D6).
2. Active listings within what_can_i_build_radius_km, never the user's own (C17).
3. listing_template_links (task 4.6) skip templates that no nearby listing can supply.
4. Each remaining published template is planned at its default sizes, quantity 1, using only
   those nearby listings, and kept when feasible or possible with extras and at least one
   piece comes from a listing.
5. Ranked with the E11 weights (verdict first). An approved craftsman with a labour rate on
   the template also gets a suggested selling price: plan total plus labour fee, an estimate.
"""

from collections.abc import Iterable
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.geo import Pin, lat_lng
from app.engine.ranking import RankWeights, TemplateFacts
from app.models import (
    CraftsmanProfile,
    CraftsmanTemplateRate,
    Listing,
    ListingTemplateLink,
    SellerProfile,
    Template,
    User,
)
from app.schemas.plans import DestinationOut
from app.schemas.ranking import WhatCanIBuildParams
from app.services.planner import compute_plan, savings_visible
from app.services.plans import saved_pin
from app.services.ranking import preferences_of, score_plan
from app.services.settings import all_settings
from app.services.templates import cards_for

KEPT_VERDICTS = ("feasible", "possible_with_extras")
PRICE_NOTE = "Suggested price: plan total plus your labour fee. An estimate; adjust it in your quote."
NO_PIN = "Add a location pin in your preferences (or your workshop pin) to see what you can build nearby."


def approved_workshop(db: Session, user: User) -> tuple[CraftsmanProfile | None, Pin | None]:
    row = db.execute(select(CraftsmanProfile, *lat_lng(CraftsmanProfile.location)).where(
        CraftsmanProfile.user_id == user.id, CraftsmanProfile.status == "approved")).first()
    if row is None:
        return None, None
    profile, lat, lng = row
    return profile, (None if lat is None or lng is None else Pin(lat=lat, lng=lng))


def nearby_listing_ids(db: Session, user: User, pin: Pin, radius_km: float,
                       listing_ids: Iterable[int] | None = None) -> list[int]:
    """Active, in stock, from an approved seller, within the radius, not the user's own.
    listing_ids narrows the pool (T30 runs on the fixed engine fixture)."""
    origin = func.ST_GeogFromText(f"SRID=4326;POINT({float(pin.lng)} {float(pin.lat)})")
    stmt = (select(Listing.id)
            .join(SellerProfile, SellerProfile.id == Listing.seller_id)
            .join(User, User.id == SellerProfile.user_id)
            .where(Listing.status == "active", Listing.quantity > 0, SellerProfile.status == "approved",
                   User.is_active.is_(True), SellerProfile.user_id != user.id,
                   func.ST_DWithin(Listing.location, origin, radius_km * 1000))
            .order_by(Listing.id))
    if listing_ids is not None:
        stmt = stmt.where(Listing.id.in_(list(listing_ids)))
    return list(db.scalars(stmt))


def linked_templates(db: Session, listing_ids: list[int]) -> list[int]:
    if not listing_ids:
        return []
    return list(db.scalars(select(ListingTemplateLink.template_id).distinct()
                           .join(Template, Template.id == ListingTemplateLink.template_id)
                           .where(ListingTemplateLink.listing_id.in_(listing_ids), Template.status == "published")))


def _destination(db: Session, user: User, p: WhatCanIBuildParams,
                 workshop: CraftsmanProfile | None, workshop_pin: Pin | None) -> DestinationOut:
    if p.lat is not None and p.lng is not None:
        return DestinationOut(kind="request", pin=Pin(lat=p.lat, lng=p.lng))
    if workshop is not None and workshop_pin is not None:
        return DestinationOut(kind="craftsman_workshop", pin=workshop_pin, craftsman_id=workshop.id,
                              craftsman_name=workshop.display_name)
    pin = saved_pin(db, user)
    return DestinationOut(kind="saved_pin", pin=pin) if pin else DestinationOut(kind="none")


def what_can_i_build(db: Session, user: User, p: WhatCanIBuildParams, *,
                     listing_ids: Iterable[int] | None = None) -> dict[str, Any]:
    values = all_settings(db)
    weights = RankWeights.from_settings(values)
    radius = float(values["what_can_i_build_radius_km"])
    workshop, workshop_pin = approved_workshop(db, user)
    dest = _destination(db, user, p, workshop, workshop_pin)

    page: dict[str, Any] = dict(total=0, limit=p.limit, offset=p.offset, destination=dest, radius_km=radius,
                                nearby_listings=0, reasons=[],
                                weights=dict(savings=weights.savings, preference=weights.preference,
                                             availability=weights.availability, distance=weights.distance))
    if dest.pin is None:
        return dict(page, items=[], reasons=[NO_PIN])

    nearby = nearby_listing_ids(db, user, dest.pin, radius, listing_ids)
    page["nearby_listings"] = len(nearby)
    if not nearby:
        return dict(page, items=[], reasons=[f"No active listings within {radius:g} km of this pin."])

    cards = [c for c in cards_for(db, linked_templates(db, nearby))
             if not p.category or c["category"]["slug"] in p.category]
    templates = {t.id: t for t in db.scalars(select(Template).where(Template.id.in_([c["id"] for c in cards])))}
    rates: dict[int, int] = {}
    if workshop is not None:
        rates = dict(db.execute(select(CraftsmanTemplateRate.template_id, CraftsmanTemplateRate.labour_fee)
                                .where(CraftsmanTemplateRate.craftsman_id == workshop.id)).all())

    show_savings = savings_visible(db)
    prefs = preferences_of(db, user)
    ranked: list[tuple[tuple, dict[str, Any]]] = []
    for card in cards:
        t = templates[card["id"]]
        outcome = compute_plan(db, t, None, 1, destination=dest.pin, user_id=user.id, listing_ids=nearby)
        if outcome.verdict not in KEPT_VERDICTS or not outcome.listing_ids:
            continue
        facts = TemplateFacts(card["category"]["slug"], t.difficulty, tuple(t.tags))
        s, reasons = score_plan(outcome, facts, prefs, weights, radius, show_savings)
        total = outcome.costs.total
        price = None
        if t.id in rates:
            price = dict(labour_fee=rates[t.id], plan_total=total, price=total + rates[t.id], note=PRICE_NOTE)
        item = dict(**card, verdict=outcome.verdict, over_budget=outcome.over_budget, total_cost=total,
                    seller_count=outcome.seller_count, listing_ids=list(outcome.listing_ids),
                    rank=dict(score=s.score, preference=s.preference, availability=s.availability or 0.0,
                              distance=s.distance),
                    rank_reasons=reasons, suggested_price=price)
        ranked.append((s.sort_key(t.title, t.id), item))
    ranked.sort(key=lambda x: x[0])
    items = [item for _, item in ranked]
    reasons = [] if items else ["Nearby listings cannot supply any published project at its default sizes."]
    return dict(page, items=items[p.offset:p.offset + p.limit], total=len(items), reasons=reasons)
