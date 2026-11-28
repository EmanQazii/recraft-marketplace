"""System settings editor. Keys are created by migrations only; the admin edits values."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.guards import require_admin
from app.db.session import get_db
from app.models import SystemSetting, User
from app.schemas.admin import SettingIn, SettingOut
from app.services import admin as svc

router = APIRouter(prefix="/settings")


@router.get("", response_model=list[SettingOut])
def list_settings(db: Session = Depends(get_db)):
    return list(db.scalars(select(SystemSetting).order_by(SystemSetting.key)))


@router.get("/{key}", response_model=SettingOut)
def get_setting(key: str, db: Session = Depends(get_db)):
    return svc.get_setting_row(db, key)


@router.put("/{key}", response_model=SettingOut)
def put_setting(key: str, body: SettingIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return svc.update_setting(db, admin, key, body.value)
