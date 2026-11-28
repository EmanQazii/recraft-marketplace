from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import SystemSetting


def get_setting(db: Session, key: str) -> Any:
    row = db.get(SystemSetting, key)
    if row is None:
        raise AppError("SETTING_NOT_FOUND", details={"key": key})
    return row.value


def all_settings(db: Session) -> dict[str, Any]:
    return {s.key: s.value for s in db.scalars(select(SystemSetting).order_by(SystemSetting.key))}
