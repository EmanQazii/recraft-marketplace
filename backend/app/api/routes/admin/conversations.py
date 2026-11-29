"""Read-only chat access for the admin, as dispute evidence (section 9: decisions use the chat
and the status history). The admin cannot post."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.chat import AdminConversationOut, ContextType, MessageOut
from app.schemas.common import Page, PageParams
from app.services import chat as svc

router = APIRouter(prefix="/conversations")


@router.get("", response_model=Page[AdminConversationOut])
def conversation_list(context_type: ContextType | None = None, context_id: int | None = None,
                      user_id: int | None = None, page: PageParams = Depends(), db: Session = Depends(get_db)):
    """E.g. context_type=order&context_id=12 for the threads behind a dispute."""
    items, total = svc.admin_list(db, page, context_type, context_id, user_id)
    return Page(items=items, total=total, limit=page.limit, offset=page.offset)


@router.get("/{conversation_id}", response_model=AdminConversationOut)
def conversation_detail(conversation_id: int, db: Session = Depends(get_db)):
    return svc.admin_out(db, svc.admin_get(db, conversation_id))


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
def conversation_messages(conversation_id: int, after: int | None = Query(default=None, ge=0),
                          before: int | None = Query(default=None, ge=1), limit: int = Query(default=100, ge=1, le=100),
                          db: Session = Depends(get_db)):
    return svc.admin_messages(db, conversation_id, after, before, limit)
