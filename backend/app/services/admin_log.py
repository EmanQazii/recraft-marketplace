"""One helper for every admin action (module 15). Later phases (listings, templates,
disputes, transport, reviews, reports) call the same function.

The row is added to the caller's session and is committed with the change it records, so a
change and its log entry either both happen or neither does.
"""

from typing import Any

from sqlalchemy.orm import Session

from app.models import AdminLog, User


def log_admin_action(
    db: Session,
    admin: User,
    action: str,
    target_type: str,
    target_id: int | None,
    reason: str | None = None,
    data: dict[str, Any] | None = None,
) -> AdminLog:
    """action is '<target>.<verb>', e.g. 'seller_profile.approve' or 'setting.update'."""
    row = AdminLog(admin_id=admin.id, action=action, entity_type=target_type, entity_id=target_id,
                   note=reason, data=data)
    db.add(row)
    return row
