"""Admin REST API under /api/v1/admin for the web admin dashboard (P1.5).

require_admin is applied once, on this router, so no admin route can forget it. Each
sub-module adds one area; later phases add listings, templates, disputes and more here.
"""

from fastapi import APIRouter, Depends

from app.api.guards import require_admin
from app.api.routes.admin import (
    analytics,
    conversations,
    disputes,
    listing_links,
    listings,
    logs,
    operations,
    overview,
    portfolio,
    price_baselines,
    products,
    profiles,
    reports,
    reviews,
    settings,
    templates,
    transport,
    users,
)

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])
for module in (profiles, portfolio, listings, products, listing_links, templates, price_baselines, users, logs,
               settings, disputes, transport, reviews, conversations, reports, overview, operations,
               analytics):
    router.include_router(module.router)
