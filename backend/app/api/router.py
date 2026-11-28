from fastapi import APIRouter

from app.api.routes import auth, me, meta

api_router = APIRouter()
api_router.include_router(meta.router)
api_router.include_router(auth.router)
api_router.include_router(me.router)
