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


@lru_cache
def get_settings() -> Settings:
    return Settings()
