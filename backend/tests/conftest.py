"""Test setup: a separate database (<name>_test) rebuilt from migrations once per run.

The dev database is never touched. Set TEST_DATABASE_URL to override the test URL.
"""

import os
import tempfile

import psycopg
import pytest
from sqlalchemy.engine import make_url

from app.core.config import get_settings

_base = get_settings()
_dev = make_url(_base.database_url)
TEST_URL = _base.test_database_url or _dev.set(database=f"{_dev.database}_test").render_as_string(
    hide_password=False
)

# Point the app at the test database before app.db.session is imported.
os.environ["DATABASE_URL"] = TEST_URL
os.environ["APP_ENV"] = "test"
# Every test registers from the same address; test_hardening turns the limits back on.
os.environ["RATE_LIMIT_ENABLED"] = "false"
# Uploaded test images go to a throwaway folder, never backend/media.
os.environ["STORAGE_BACKEND"] = "local"
os.environ["MEDIA_ROOT"] = tempfile.mkdtemp(prefix="recraft-media-")
os.environ["MEDIA_BASE_URL"] = "http://testserver/media"
get_settings.cache_clear()


def _recreate_database(url: str) -> None:
    u = make_url(url)
    admin = u.set(drivername="postgresql", database="postgres")
    name = u.database
    conn = psycopg.connect(admin.render_as_string(hide_password=False), autocommit=True)
    try:
        conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        conn.execute(f'CREATE DATABASE "{name}"')
    finally:
        conn.close()


@pytest.fixture(scope="session", autouse=True)
def _database():
    from alembic import command
    from alembic.config import Config

    _recreate_database(TEST_URL)
    cfg = Config("alembic.ini")
    cfg.attributes["database_url"] = TEST_URL
    command.upgrade(cfg, "head")
    yield


@pytest.fixture
def db():
    from app.db.session import SessionLocal

    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def loaded_templates(_database):
    """The YAML templates in backend/templates/ (task 2.6). Function scoped because test_schema
    rebuilds the database; reloading unchanged files is a quick no-op."""
    from app.db.session import SessionLocal
    from app.services.template_loader import load_templates

    with SessionLocal() as session:
        return load_templates(session)


@pytest.fixture
def engine_listings(_database):
    """The fixed engine fixture (task 1.6): {listing key: id} for the nine dev listings.
    Idempotent, so each use finds or recreates the same rows."""
    from app.db.session import SessionLocal
    from tests.engine_fixture import create_engine_listings

    with SessionLocal() as session:
        return create_engine_listings(session)
