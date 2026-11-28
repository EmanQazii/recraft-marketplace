from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment configuration. Values come from backend/.env or the process env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "ReCraft API"
    app_env: str = "development"  # development | test | production
    api_prefix: str = "/api/v1"

    database_url: str
    test_database_url: str | None = None

    # 3000: Next.js public pages; 3001: the web admin dashboard
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001"]

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 30

    # Image storage (P1.3, D3, DB3): "local" writes under media_root and serves it at
    # media_url_path; "s3" uses any S3-compatible store (Cloudflare R2 in production).
    storage_backend: str = "local"  # local | s3
    media_root: str = "media"
    media_url_path: str = "/media"
    media_base_url: str = "http://localhost:8000/media"  # public URL prefix for local files
    s3_bucket: str | None = None
    s3_endpoint_url: str | None = None  # R2: https://<account>.r2.cloudflarestorage.com
    s3_region: str = "auto"
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_public_base_url: str | None = None  # public bucket domain, e.g. https://media.example.com

    # Image upload limits (task 1.5)
    image_max_upload_mb: int = 8
    image_max_px: int = 1600  # longest side of the stored main image
    image_thumb_px: int = 400  # longest side of the thumbnail
    image_max_per_item: int = 8


@lru_cache
def get_settings() -> Settings:
    return Settings()
