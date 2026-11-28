"""Can-become links (task 4.6): which published templates a listing can supply.

A listing links to a template when, at the template's default sizes, it may supply at least
one part (category, thickness within tolerance, an allowed type and grade, 3.4) and at least
one of those pieces fits on it. The links are refreshed by a job (scripts/refresh_links.py
or POST /admin/listing-links/refresh) and, for one listing, when it goes live.
GET /listings/{id}/projects reads them and checks again that the template is published.
"""

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.engine.parts import ParameterError, generate_parts
from app.engine.sourcing import Sourcer
from app.models import Listing, ListingTemplateLink, SellerProfile, Template, User
from app.services.plan_inputs import fit_settings, template_definitions
from app.services.planner import candidate_listings
from app.services.search import PUBLIC_STATUSES
from app.services.templates import cards_for


def _links_for(db: Session, template: Template, listing_ids: list[int] | None) -> set[int]:
    try:
        _, parts = generate_parts(*template_definitions(db, template), None, 1)
    except ParameterError:  # defaults are validated on load, so this means a hand-edited row
        return set()
    settings = fit_settings(db)
    candidates = candidate_listings(db, parts, settings, listing_ids=listing_ids, per_group=None)
    src = Sourcer(parts, candidates, (), settings)
    linked: set[int] = set()
    for g in src.groups:
        for c in src.candidates[g.key]:
            if c.listing_id not in linked and src.fit_sequence(g, (c,)) is not None:
                linked.add(c.listing_id)
    return linked


def refresh_links(db: Session, listing_ids: Iterable[int] | None = None, *, commit: bool = True) -> dict[str, int]:
    """Rebuild the links for these listings (all listings when None) against every published
    template. Returns counts for the job log."""
    scope = None if listing_ids is None else sorted(set(listing_ids))
    stmt = delete(ListingTemplateLink)
    if scope is not None:
        stmt = stmt.where(ListingTemplateLink.listing_id.in_(scope))
    db.execute(stmt)
    templates = list(db.scalars(select(Template).where(Template.status == "published").order_by(Template.id)))
    now = datetime.now(UTC)
    links = 0
    for t in templates:
        for listing_id in sorted(_links_for(db, t, scope)):
            db.add(ListingTemplateLink(listing_id=listing_id, template_id=t.id, refreshed_at=now))
            links += 1
    if commit:
        db.commit()
    else:
        db.flush()
    return {"templates": len(templates), "links": links}


def listing_projects(db: Session, user: User | None, listing_id: int) -> list[dict[str, Any]]:
    """Published templates this listing can become. The listing must be one the caller may
    see: public, or their own, or any listing for an admin."""
    row = db.execute(select(Listing, SellerProfile, User)
                     .join(SellerProfile, SellerProfile.id == Listing.seller_id)
                     .join(User, User.id == SellerProfile.user_id)
                     .where(Listing.id == listing_id)).first()
    if row is None:
        raise AppError("NOT_FOUND", details={"listing_id": listing_id})
    listing, seller, owner = row
    public = listing.status in PUBLIC_STATUSES and seller.status == "approved" and owner.is_active
    if not public and not (user is not None and (user.is_admin or user.id == owner.id)):
        raise AppError("NOT_FOUND", details={"listing_id": listing_id})
    ids = list(db.scalars(select(ListingTemplateLink.template_id).where(ListingTemplateLink.listing_id == listing_id)))
    return cards_for(db, ids)
