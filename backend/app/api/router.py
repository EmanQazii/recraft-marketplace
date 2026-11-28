from fastapi import APIRouter

from app.api.routes import admin, auth, me, meta, profiles

api_router = APIRouter()
api_router.include_router(meta.router)
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(profiles.sellers)
api_router.include_router(profiles.craftsmen)
api_router.include_router(admin.router)
