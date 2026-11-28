from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.errors import ERROR_CODES
from app.db.session import get_db

router = APIRouter(tags=["meta"])


class HealthOut(BaseModel):
    status: str
    database: str


class ErrorCodeOut(BaseModel):
    code: str
    status: int
    message: str


@router.get("/health", response_model=HealthOut)
def health(db: Session = Depends(get_db)) -> HealthOut:
    db.execute(text("SELECT 1"))
    return HealthOut(status="ok", database="ok")


@router.get("/meta/error-codes", response_model=list[ErrorCodeOut])
def error_codes() -> list[ErrorCodeOut]:
    return [ErrorCodeOut(code=c.code, status=c.status, message=c.message) for c in ERROR_CODES.values()]
