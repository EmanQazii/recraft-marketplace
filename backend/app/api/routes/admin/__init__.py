"""Admin REST API under /api/v1/admin for the web admin dashboard (P1.5).

require_admin is applied once, on this router, so no admin route can forget it. Each
sub-module adds one area; later phases add listings, templates, disputes and more here.
"""

from fastapi import APIRouter, Depends

from app.api.guards import require_admin
from app.api.routes.admin import listings, logs, profiles, settings, users

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])
for module in (profiles, listings, users, logs, settings):
    router.include_router(module.router)
