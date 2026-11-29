from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.geo import lat_lng, pin_or_none, to_point
from app.db.session import get_db
from app.models import BuyerPreferences, User
from app.schemas.auth import UserOut
from app.schemas.preferences import PreferencesIn, PreferencesOut
from app.schemas.profiles import CapabilitiesOut, FeatureOut, ProfileCapOut
from app.schemas.stats import MeStatsOut
from app.services import stats as stats_svc
from app.services.capabilities import capabilities_for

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


@router.get("/capabilities", response_model=CapabilitiesOut)
def capabilities(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> CapabilitiesOut:
    """Drives the client: chips, locked features and their reasons (C22). The server still
    enforces every permission through the shared guards."""
    caps = capabilities_for(db, user)
    return CapabilitiesOut(
        is_admin=caps.is_admin,
        seller=ProfileCapOut(**vars(caps.profiles["seller"]), active=caps.profiles["seller"].active),
        craftsman=ProfileCapOut(**vars(caps.profiles["craftsman"]), active=caps.profiles["craftsman"].active),
        features={k: FeatureOut(allowed=a, reason=r) for k, (a, r) in caps.features.items()},
        activity_chips=caps.activity_chips,
        studio_chips=caps.studio_chips,
    )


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


@router.get("/stats", response_model=MeStatsOut)
def my_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> MeStatsOut:
    """The Studio Stats chip (C31): seller and craftsman numbers, all time. A section is null
    without an approved (or suspended) profile of that kind."""
    return stats_svc.for_user(db, user)
