"""The shared guards (C23), built once and used by every endpoint.

    require_buyer               any signed-in, non-admin account (buyer side of the table)
    require_admin               an admin account; every /admin route uses it (phase 4)
    require_capability(kind)    an approved seller or craftsman profile, for starting new work
    require_capability(kind, allow_suspended=True)
                                also lets a suspended profile finish or cancel open work (C24)
    require_owner               the record belongs to the user
    require_party               the user is one of the parties to the record
    forbid_self_dealing         nobody buys, requests or reviews their own items or services (C17)

The first two are FastAPI dependencies. The last three are plain functions, called after
the record is loaded, because they need the record's owner or parties.
"""

from collections.abc import Callable

from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models import CraftsmanProfile, SellerProfile, User
from app.services.capabilities import load_profile, locked_reason


def require_buyer(user: User = Depends(get_current_user)) -> User:
    if user.is_admin:
        raise AppError("ADMIN_NOT_ALLOWED")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise AppError("ADMIN_REQUIRED")
    return user


def require_capability(kind: str, *, allow_suspended: bool = False) -> Callable:
    if kind not in ("seller", "craftsman"):
        raise ValueError(kind)

    def dependency(
        user: User = Depends(require_buyer), db: Session = Depends(get_db)
    ) -> SellerProfile | CraftsmanProfile:
        profile = load_profile(db, user.id, kind)
        status = profile.status if profile else None
        if status == "approved" or (allow_suspended and status == "suspended"):
            return profile
        details = {"capability": kind, "status": status, "reason": locked_reason(kind, status)}
        if status == "suspended":
            raise AppError("PROFILE_SUSPENDED", details=details)
        if status == "pending":
            raise AppError("CAPABILITY_PENDING", details=details)
        raise AppError("CAPABILITY_REQUIRED", details=details)

    dependency.__name__ = f"require_{kind}{'_or_suspended' if allow_suspended else ''}"
    return dependency


def require_owner(user: User, owner_user_id: int) -> None:
    if user.id != owner_user_id:
        raise AppError("NOT_OWNER")


def require_party(user: User, *party_user_ids: int | None) -> None:
    """Admins may view any record; their actions go through admin routes."""
    if user.is_admin:
        return
    if user.id not in {p for p in party_user_ids if p is not None}:
        raise AppError("NOT_A_PARTY")


def forbid_self_dealing(user: User, provider_user_id: int, action: str) -> None:
    """action names what was attempted, e.g. 'buy_listing', 'request_service', 'review_job'."""
    if user.id == provider_user_id:
        raise AppError("SELF_DEALING", details={"action": action})
