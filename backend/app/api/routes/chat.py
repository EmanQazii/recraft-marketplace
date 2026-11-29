"""Chat (task 6.8, module 13): one inbox per user, threads labelled by their item (D5)."""

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.guards import require_buyer
from app.db.session import get_db
from app.models import User
from app.schemas.chat import (
    ChatUnreadOut,
    ContextType,
    ConversationIn,
    ConversationOut,
    ConversationPage,
    MessageIn,
    MessageOut,
    ReadOut,
)
from app.schemas.common import PageParams
from app.services import chat as svc

router = APIRouter(prefix="/conversations", tags=["chat"])


@router.post("", response_model=ConversationOut, responses={200: {"description": "The thread already existed"}},
             status_code=status.HTTP_201_CREATED)
def open_conversation(body: ConversationIn, response: Response, user: User = Depends(require_buyer),
                      db: Session = Depends(get_db)):
    """Opens the thread with the other party about one item: 201 when new, 200 when it existed."""
    conv, created = svc.open_conversation(db, user, body)
    if not created:
        response.status_code = status.HTTP_200_OK
    return svc.get_out(db, user, conv.id)


@router.get("", response_model=ConversationPage)
def list_conversations(context_type: ContextType | None = None, context_id: int | None = None,
                       page: PageParams = Depends(), user: User = Depends(require_buyer),
                       db: Session = Depends(get_db)):
    """The Chat tab, most recent activity first. Poll every 30 s (D5)."""
    return svc.list_for(db, user, page, context_type, context_id)


@router.get("/unread-count", response_model=ChatUnreadOut)
def unread_count(user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """The Chat tab badge."""
    return svc.unread_count(db, user)


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: int, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """The thread header. Anyone outside the thread gets 404."""
    return svc.get_out(db, user, conversation_id)


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(conversation_id: int,
                  after: int | None = Query(default=None, ge=0, description="Poll: messages newer than this id"),
                  before: int | None = Query(default=None, ge=1, description="Scroll back: older than this id"),
                  limit: int = Query(default=50, ge=1, le=100),
                  user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    """Oldest first. With a thread open, poll with after=<last id> every 5 s (D5)."""
    return svc.messages(db, user, conversation_id, after, before, limit)


@router.post("/{conversation_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def send_message(conversation_id: int, body: MessageIn, user: User = Depends(require_buyer),
                 db: Session = Depends(get_db)):
    """Phone numbers are masked before storage until an order is confirmed or a quote is accepted (D4, C40)."""
    return svc.send(db, user, conversation_id, body.body)


@router.post("/{conversation_id}/read", response_model=ReadOut)
def mark_read(conversation_id: int, user: User = Depends(require_buyer), db: Session = Depends(get_db)):
    return ReadOut(updated=svc.mark_read(db, user, conversation_id))
