"""Production settings guard (task 2.9)."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

DB = "postgresql+psycopg://u:p@localhost/x"


@pytest.mark.parametrize("secret", ["change-me", "short", "change-me-" + "x" * 40])
def test_production_rejects_weak_jwt_secret(secret):
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(_env_file=None, app_env="production", database_url=DB, jwt_secret_key=secret)


def test_production_accepts_strong_secret_and_dev_allows_anything():
    Settings(_env_file=None, app_env="production", database_url=DB, jwt_secret_key="k" * 48)
    Settings(_env_file=None, app_env="development", database_url=DB, jwt_secret_key="change-me")
