from collections.abc import Iterable
from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import BigInteger, CheckConstraint, DateTime, Identity, Index, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Stable constraint names so Alembic migrations are predictable.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    """created_at and updated_at on every table (DB7). A database trigger also keeps
    updated_at current for raw SQL updates (migration 0003)."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class CreatedAtMixin:
    """For append-only tables (history, logs, messages)."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


def pk() -> Mapped[int]:
    return mapped_column(BigInteger, Identity(), primary_key=True)


def point():
    """PostGIS geography(Point, 4326) (DB5). The GiST index is declared explicitly with gist_index()."""
    return Geography(geometry_type="POINT", srid=4326, spatial_index=False)


def gist_index(table: str, column: str) -> Index:
    return Index(f"ix_{table}_{column}_gist", column, postgresql_using="gist")


def one_of(column: str, values: Iterable[str], name: str | None = None, nullable: bool = False) -> CheckConstraint:
    """Text status/enum column limited by CHECK instead of a PostgreSQL enum (DB7)."""
    allowed = ", ".join(f"'{v}'" for v in values)
    expr = f"{column} IN ({allowed})"
    if nullable:
        expr = f"{column} IS NULL OR {expr}"
    return CheckConstraint(expr, name=name or column)


def exactly_one(*columns: str, name: str) -> CheckConstraint:
    return CheckConstraint(f"num_nonnulls({', '.join(columns)}) = 1", name=name)
