from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)
    if settings.storage_backend == "local":
        # Development only: uploaded images served from disk. Production uses R2 URLs (DB3).
        media = Path(settings.media_root)
        media.mkdir(parents=True, exist_ok=True)
        app.mount(settings.media_url_path, StaticFiles(directory=media), name="media")
    return app


app = create_app()
