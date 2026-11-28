from pydantic import BaseModel, Field
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


class Page[T](BaseModel):
    """Shared shape for every paginated list (admin lists from phase 4, public lists later)."""

    items: list[T]
    total: int = Field(description="Rows matching the filters, ignoring limit and offset")
    limit: int
    offset: int


class PageParams(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


def paginate(db: Session, stmt: Select, params: PageParams) -> tuple[list, int]:
    """Runs stmt with limit and offset and returns (rows, total). stmt must already be ordered."""
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = list(db.execute(stmt.limit(params.limit).offset(params.offset)))
    return rows, total
