"""Notifications (task 6.6, module 14): one in-app list per user, with unread counts per
Activity chip. Created by the services that change state; this router only reads them and
marks them read."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.common import Page, PageParams
from app.schemas.notifications import NotificationChip, NotificationOut, ReadAllOut, UnreadCountsOut
from app.services import notifications as svc

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=Page[NotificationOut])
def list_notifications(chip: NotificationChip | None = None, unread: bool = False, page: PageParams = Depends(),
                       user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Newest first. chip narrows to one Activity chip; unread=true leaves out read ones."""
    items, total = svc.list_for(db, user, page, chip, unread)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/unread-counts", response_model=UnreadCountsOut)
def unread_counts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The badges: unread per chip and in total. Cheap enough to poll with the chat list."""
    return svc.unread_counts(db, user)


@router.post("/read-all", response_model=ReadAllOut)
def read_all(chip: NotificationChip | None = None, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    """Marks every unread notification read, or only one chip's."""
    return ReadAllOut(updated=svc.mark_all_read(db, user, chip))


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Idempotent; the first read time is kept. Another user's notification is 404."""
    return svc.mark_read(db, user, notification_id)
