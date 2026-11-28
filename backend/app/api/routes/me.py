from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.geo import lat_lng, pin_or_none, to_point
from app.db.session import get_db
from app.models import BuyerPreferences, User
from app.schemas.auth import UserOut
from app.schemas.preferences import PreferencesIn, PreferencesOut

router = APIRouter(prefix="/me", tags=["me"])


def _load(db: Session, user_id: int) -> PreferencesOut:
    row = db.execute(
        select(BuyerPreferences, *lat_lng(BuyerPreferences.location)).where(BuyerPreferences.user_id == user_id)
    ).one_or_none()
    if row is None:
        return PreferencesOut()
    prefs, lat, lng = row
    return PreferencesOut(
        spaces=prefs.spaces, styles=prefs.styles, colours=prefs.colours, categories=prefs.categories,
        budget_min=prefs.budget_min, budget_max=prefs.budget_max, skill_level=prefs.skill_level,
        location=pin_or_none(lat, lng),
    )


@router.get("", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/preferences", response_model=PreferencesOut)
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PreferencesOut:
    return _load(db, user.id)


@router.put("/preferences", response_model=PreferencesOut)
def put_preferences(
    body: PreferencesIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> PreferencesOut:
    prefs = db.get(BuyerPreferences, user.id)
    if prefs is None:
        prefs = BuyerPreferences(user_id=user.id)
        db.add(prefs)
    for field, value in body.model_dump(exclude={"location"}).items():
        setattr(prefs, field, value)
    prefs.location = to_point(body.location)
    db.commit()
    return _load(db, user.id)
