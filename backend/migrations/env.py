from logging.config import fileConfig

from alembic import context
from geoalchemy2 import alembic_helpers
from sqlalchemy import create_engine, pool, text

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.core.config import get_settings
from app.db.base import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _url() -> str:
    # Tests pass their own URL through config attributes; otherwise use .env.
    return config.attributes.get("database_url") or get_settings().database_url


# PostGIS installs its own tables (spatial_ref_sys, tiger/topology schemas); never diff them.
_POSTGIS_TABLES = {"spatial_ref_sys", "geometry_columns", "geography_columns", "raster_columns",
                   "raster_overviews"}


# The postgis/postgis Docker image (CI, deploy) also installs the tiger geocoder and topology
# extensions. Their tables live in their own schemas but show up through its search_path.
_EXTENSION_SCHEMAS = ("tiger", "tiger_data", "topology")
_extension_tables: set[str] = set()


def _include_object(obj, name, type_, reflected, compare_to):
    if reflected and compare_to is None:
        table = name if type_ == "table" else getattr(getattr(obj, "table", None), "name", None)
        if table in _extension_tables or (type_ == "table" and name in _POSTGIS_TABLES):
            return False
    return alembic_helpers.include_object(obj, name, type_, reflected, compare_to)


_OPTS = dict(
    target_metadata=target_metadata,
    compare_type=True,
    include_object=_include_object,
    render_item=alembic_helpers.render_item,
)


def run_migrations_offline() -> None:
    context.configure(url=_url(), literal_binds=True, **_OPTS)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        _extension_tables.update(connection.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = ANY(:s)"),
            {"s": list(_EXTENSION_SCHEMAS)}).scalars())
        connection.commit()  # end the autobegun read, or alembic would not commit its own work
        context.configure(connection=connection, **_OPTS)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
