from functools import lru_cache

from pydantic import model_validator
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

    # Hardening (task 7.3). Each limit is attempts per window, counted per client IP; login is
    # also counted per email so one account cannot be guessed at from many addresses.
    rate_limit_enabled: bool = True
    login_limit: int = 10
    login_window_seconds: int = 300
    register_limit: int = 5
    register_window_seconds: int = 3600
    refresh_limit: int = 30
    refresh_window_seconds: int = 300
    # Request bodies: JSON and other bodies up to this size; multipart uploads may be one image
    # (image_max_upload_mb) plus this much for the other form fields.
    max_body_kb: int = 256

    # Background jobs (task 5.7): the order expiry sweep. Off in tests.
    scheduler_enabled: bool = True
    expiry_sweep_minutes: int = 5

    @model_validator(mode="after")
    def _production_safety(self) -> "Settings":
        """Production refuses to start with a placeholder or short JWT secret (task 2.9)."""
        if self.app_env == "production" and (
            len(self.jwt_secret_key) < 32 or self.jwt_secret_key.startswith("change-me")
        ):
            raise ValueError("JWT_SECRET_KEY must be a random value of at least 32 characters in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
