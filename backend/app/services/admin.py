"""Admin actions for phase 4: the profile approval queue, users and system settings.

Profile moves, extending the activation pattern in services/profiles.py (C2, C17):
    pending   -> approved   approve    (the profile must still be complete)
    pending   -> rejected   reject     (reason required, shown to the owner)
    approved  -> suspended  suspend    (reason required; open work can still finish, C24)
    suspended -> approved   unsuspend
Any other move returns ILLEGAL_TRANSITION. Every action writes an admin_logs row in the
same transaction.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import String, func, literal, or_, select, union_all
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import AdminLog, CraftsmanProfile, PortfolioItem, SellerProfile, SystemSetting, User
from app.schemas.admin import AdminProfileOut, ApprovalItemOut, OwnerOut
from app.schemas.common import PageParams, paginate
from app.services import delivery, notifications, profiles
from app.services.admin_log import log_admin_action
from app.services.auth import revoke_all_tokens

KINDS = ("seller", "craftsman")
ENTITY = {"seller": "seller_profile", "craftsman": "craftsman_profile"}
PROFILE_ACTIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "approve": (("pending",), "approved"),
    "reject": (("pending",), "rejected"),
    "suspend": (("approved",), "suspended"),
    "unsuspend": (("suspended",), "approved"),
}


def _now() -> datetime:
    return datetime.now(UTC)


def _like(q: str) -> str:
    escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _name_col(kind: str):
    return SellerProfile.business_name if kind == "seller" else CraftsmanProfile.display_name


# ---------- approval queue ----------

def _queue_select(kind: str, status: str, q: str | None):
    model = profiles.MODELS[kind]
    name = _name_col(kind)
    stmt = (
        select(
            literal(kind, String).label("kind"), model.id.label("profile_id"), name.label("name"),
            model.status.label("status"), model.city.label("city"), model.submitted_at.label("submitted_at"),
            User.id.label("user_id"), User.email.label("user_email"), User.full_name.label("user_full_name"),
        )
        .join(User, User.id == model.user_id)
        .where(model.status == status)
    )
    if q:
        stmt = stmt.where(or_(name.ilike(_like(q), escape="\\"), User.email.ilike(_like(q), escape="\\")))
    return stmt


def approval_queue(
    db: Session, params: PageParams, kind: str | None, status: str, q: str | None
) -> tuple[list[ApprovalItemOut], int]:
    """Oldest submission first, so nobody waits longest by accident."""
    sub = union_all(*(_queue_select(k, status, q) for k in ([kind] if kind else KINDS))).subquery()
    stmt = select(sub).order_by(sub.c.submitted_at.asc().nulls_last(), sub.c.kind, sub.c.profile_id)
    rows, total = paginate(db, stmt, params)
    return [ApprovalItemOut(**r._mapping) for r in rows], total


# ---------- profile detail and actions ----------

def _load(db: Session, kind: str, profile_id: int, *, for_update: bool = False):
    profile = db.get(profiles.MODELS[kind], profile_id, with_for_update=for_update)
    if profile is None:
        raise AppError("NOT_FOUND", details={"profile": kind, "id": profile_id})
    return profile


def profile_detail(db: Session, kind: str, profile_id: int, profile=None) -> AdminProfileOut:
    profile = profile or _load(db, kind, profile_id)
    owner = db.get(User, profile.user_id)
    portfolio = 0
    if kind == "craftsman":
        portfolio = db.scalar(
            select(func.count()).select_from(PortfolioItem).where(PortfolioItem.craftsman_id == profile.id)
        )
    return AdminProfileOut(kind=kind, owner=OwnerOut.model_validate(owner),
                           profile=profiles.to_out(db, kind, profile), portfolio_item_count=portfolio)


def act_on_profile(
    db: Session, admin: User, kind: str, profile_id: int, action: str, reason: str | None = None
) -> AdminProfileOut:
    allowed_from, to = PROFILE_ACTIONS[action]
    profile = _load(db, kind, profile_id, for_update=True)
    if profile.status not in allowed_from:
        raise AppError("ILLEGAL_TRANSITION", details={"from": profile.status, "to": to})
    if action == "approve":
        # The owner may edit a pending profile, so check completeness again (C2).
        missing = profiles.missing_for_approval(db, kind, profile)
        if missing:
            raise AppError("PROFILE_INCOMPLETE", details={"missing": missing})

    before = profile.status
    profile.status = to
    if action in ("approve", "reject"):
        profile.reviewed_at = _now()
        profile.reviewed_by = admin.id
        profile.rejection_reason = reason if action == "reject" else None
    elif action == "suspend":
        profile.suspended_reason = reason
    else:  # unsuspend
        profile.suspended_reason = None

    log_admin_action(db, admin, f"{ENTITY[kind]}.{action}", ENTITY[kind], profile.id, reason,
                     {"from": before, "to": to, "user_id": profile.user_id})
    notifications.profile_moderated(db, kind, profile.id, profile.user_id, action, reason)
    db.commit()
    return profile_detail(db, kind, profile.id, profile)


# ---------- users ----------

def list_users(
    db: Session, params: PageParams, q: str | None, is_admin: bool | None, is_active: bool | None
) -> tuple[list[dict[str, Any]], int]:
    stmt = (
        select(User, SellerProfile.status.label("seller_status"), CraftsmanProfile.status.label("craftsman_status"))
        .outerjoin(SellerProfile, SellerProfile.user_id == User.id)
        .outerjoin(CraftsmanProfile, CraftsmanProfile.user_id == User.id)
        .order_by(User.created_at.desc(), User.id.desc())
    )
    if q:
        stmt = stmt.where(or_(User.email.ilike(_like(q), escape="\\"), User.full_name.ilike(_like(q), escape="\\"),
                              User.phone.ilike(_like(q), escape="\\")))
    if is_admin is not None:
        stmt = stmt.where(User.is_admin.is_(is_admin))
    if is_active is not None:
        stmt = stmt.where(User.is_active.is_(is_active))
    rows, total = paginate(db, stmt, params)
    return [_user_row(u, s, c) for u, s, c in rows], total


def _user_row(u: User, seller_status: str | None, craftsman_status: str | None) -> dict[str, Any]:
    return dict(id=u.id, email=u.email, full_name=u.full_name, phone=u.phone, is_admin=u.is_admin,
                is_active=u.is_active, created_at=u.created_at, last_login_at=u.last_login_at,
                seller_status=seller_status, craftsman_status=craftsman_status)


def get_user(db: Session, user_id: int) -> dict[str, Any]:
    u = db.get(User, user_id)
    if u is None:
        raise AppError("NOT_FOUND", details={"user_id": user_id})
    s = db.scalar(select(SellerProfile.status).where(SellerProfile.user_id == u.id))
    c = db.scalar(select(CraftsmanProfile.status).where(CraftsmanProfile.user_id == u.id))
    return _user_row(u, s, c)


def set_user_active(db: Session, admin: User, user_id: int, active: bool, reason: str | None) -> dict[str, Any]:
    """Account-level suspension. Signing out happens at once: every request checks is_active,
    and all refresh tokens are revoked on deactivate."""
    if user_id == admin.id:
        raise AppError("CANNOT_TARGET_SELF")
    user = db.get(User, user_id, with_for_update=True)
    if user is None:
        raise AppError("NOT_FOUND", details={"user_id": user_id})
    state = lambda flag: "active" if flag else "inactive"  # noqa: E731
    if user.is_active == active:
        raise AppError("ILLEGAL_TRANSITION", details={"from": state(user.is_active), "to": state(active)})
    user.is_active = active
    if not active:
        revoke_all_tokens(db, user.id)
    log_admin_action(db, admin, f"user.{'activate' if active else 'deactivate'}", "user", user.id, reason,
                     {"from": state(not active), "to": state(active)})
    db.commit()
    return get_user(db, user.id)


# ---------- system settings ----------

def _json_type(v: Any) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):  # before int: bool is a subclass of int
        return "boolean"
    if isinstance(v, int):
        return "integer"
    if isinstance(v, float):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "array"
    return "object"


def _check_value(current: Any, new: Any) -> None:
    expected, got = _json_type(current), _json_type(new)
    # A whole number is fine where a decimal is stored; the reverse would silently change meaning.
    if not (expected == got or (expected == "number" and got == "integer")):
        raise AppError("SETTING_VALUE_INVALID", details={"expected": expected, "got": got})
    if got in ("integer", "number") and new < 0:
        raise AppError("SETTING_VALUE_INVALID", details={"expected": f"non-negative {expected}", "got": new})


# Settings with structure beyond their JSON type get a deeper check.
def _percent(value: Any) -> None:
    if value > 100:
        raise AppError("SETTING_VALUE_INVALID", details={"expected": "a percent from 0 to 100", "got": value})


SETTING_VALIDATORS = {"transport_classes": delivery.validate_transport_classes, "commission_percent": _percent}


def get_setting_row(db: Session, key: str) -> SystemSetting:
    row = db.get(SystemSetting, key)
    if row is None:
        raise AppError("SETTING_NOT_FOUND", details={"key": key})
    return row


def update_setting(db: Session, admin: User, key: str, value: Any) -> SystemSetting:
    row = db.get(SystemSetting, key, with_for_update=True)
    if row is None:
        raise AppError("SETTING_NOT_FOUND", details={"key": key})
    _check_value(row.value, value)
    if key in SETTING_VALIDATORS:
        SETTING_VALIDATORS[key](value)
    old = row.value
    row.value = value
    log_admin_action(db, admin, "setting.update", "system_setting", None, None,
                     {"key": key, "old": old, "new": value})
    db.commit()
    db.refresh(row)
    return row


# ---------- admin log ----------

def list_logs(
    db: Session, params: PageParams, entity_type: str | None, entity_id: int | None,
    admin_id: int | None, action: str | None,
) -> tuple[list[dict[str, Any]], int]:
    """Newest first."""
    stmt = (
        select(AdminLog, User.email)
        .join(User, User.id == AdminLog.admin_id)
        .order_by(AdminLog.created_at.desc(), AdminLog.id.desc())
    )
    if entity_type:
        stmt = stmt.where(AdminLog.entity_type == entity_type)
    if entity_id is not None:
        stmt = stmt.where(AdminLog.entity_id == entity_id)
    if admin_id is not None:
        stmt = stmt.where(AdminLog.admin_id == admin_id)
    if action:
        stmt = stmt.where(AdminLog.action == action)
    rows, total = paginate(db, stmt, params)
    items = [dict(id=log.id, admin_id=log.admin_id, admin_email=email, action=log.action,
                  entity_type=log.entity_type, entity_id=log.entity_id, note=log.note, data=log.data,
                  created_at=log.created_at) for log, email in rows]
    return items, total
