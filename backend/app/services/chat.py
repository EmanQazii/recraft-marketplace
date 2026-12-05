"""Chat (task 6.8, module 13, D4, D5, C40).

One inbox per user; each thread is between two people about one item, the context (order,
job, listing, request or product), which gives the thread its header. Opening a thread is
idempotent: the same two people and the same item always get the same conversation. The item
row is locked while the thread is found or created, so two taps at once cannot make two.

Who can talk about what:
    order     the buyer and the provider (seller or craftsman)
    job       the customer and the craftsman
    listing   anyone signed in and the seller; a new thread needs an active listing
    product   anyone signed in and the craftsman; a new thread needs an active product
    request   the customer and one invited craftsman (the customer names craftsman_id)
Admins do not chat; they read threads through /admin/conversations as dispute evidence.

Phone masking (D4, C40): until the two people have a confirmed order between them (either
way round) or an accepted quote (a job), phone numbers in a message are replaced with
[phone hidden] before it is stored, so nobody, not even the admin, can read the number later.
Once the condition holds, new messages are stored as written; earlier ones stay masked.

Polling (D5): the client polls GET /conversations/{id}/messages?after=<last id> every 5 s
with a thread open, and GET /conversations (or /conversations/unread-count) every 30 s.
Messages do not create notifications; the chat unread count is the badge.
"""

import re
from datetime import UTC, datetime

from sqlalchemy import and_, exists, func, or_, select, update
from sqlalchemy.orm import Session, aliased

from app.core.errors import AppError
from app.models import (
    Conversation,
    ConversationParticipant,
    CraftsmanProfile,
    Job,
    Listing,
    Message,
    Order,
    Product,
    RequestInvitation,
    SellerProfile,
    ServiceRequest,
    User,
)
from app.schemas.chat import PHONE_HIDDEN_NOTE, PHONE_MASK, ConversationIn
from app.schemas.common import PageParams, paginate

# A phone number: 10 to 13 digits, optionally starting with +, with spaces, dashes, dots or
# brackets between digits (0300-1234567, +92 300 123 4567, 0300.123.4567, (042) 3512 3456).
_PHONE = re.compile(r"(?<![\w+(])\(?\+?\d(?:[\s\-.()]{0,2}\d){9,12}(?!\d)")


def _now() -> datetime:
    return datetime.now(UTC)


def mask_phones(text: str) -> str:
    return _PHONE.sub(PHONE_MASK, text)


# ---------- who is in a thread ----------

def _craftsman_user(db: Session, craftsman_id: int) -> int:
    return db.scalar(select(CraftsmanProfile.user_id).where(CraftsmanProfile.id == craftsman_id))


def _locked(db: Session, model, row_id: int):
    row = db.scalars(select(model).where(model.id == row_id).with_for_update()).one_or_none()
    if row is None:
        raise AppError("NOT_FOUND")
    return row


def _other_party(db: Session, user: User, data: ConversationIn) -> tuple[int, bool]:
    """(the other person's user id, whether the item lets a new thread start). Locks the item."""
    kind, cid = data.context_type, data.context_id
    if kind == "order":
        o = _locked(db, Order, cid)
        provider = (db.scalar(select(SellerProfile.user_id).where(SellerProfile.id == o.seller_id))
                    if o.seller_id is not None else _craftsman_user(db, o.craftsman_id))
        if user.id == o.buyer_id:
            return provider, True
        if user.id == provider:
            return o.buyer_id, True
        raise AppError("NOT_A_PARTY")
    if kind == "job":
        j = _locked(db, Job, cid)
        crafter = _craftsman_user(db, j.craftsman_id)
        if user.id == j.customer_id:
            return crafter, True
        if user.id == crafter:
            return j.customer_id, True
        raise AppError("NOT_A_PARTY")
    if kind in ("listing", "product"):
        item = _locked(db, Listing if kind == "listing" else Product, cid)
        owner = (db.scalar(select(SellerProfile.user_id).where(SellerProfile.id == item.seller_id))
                 if kind == "listing" else _craftsman_user(db, item.craftsman_id))
        if user.id == owner:
            raise AppError("CHAT_NOT_AVAILABLE", message="Buyers start threads about your own items.",
                           details={"reason": "own_item"})
        return owner, item.status == "active"
    # request
    req = _locked(db, ServiceRequest, cid)
    invited = dict(db.execute(select(CraftsmanProfile.user_id, RequestInvitation.craftsman_id)
                              .join(CraftsmanProfile, CraftsmanProfile.id == RequestInvitation.craftsman_id)
                              .where(RequestInvitation.request_id == req.id)).all())
    if user.id == req.customer_id:
        if data.craftsman_id is None or data.craftsman_id not in invited.values():
            raise AppError("CHAT_NOT_AVAILABLE", message="Name one of the craftsmen invited to this request.",
                           details={"reason": "craftsman_not_invited"})
        return _craftsman_user(db, data.craftsman_id), True
    if user.id in invited:
        return req.customer_id, True
    raise AppError("NOT_A_PARTY")


def _find(db: Session, kind: str, cid: int, a: int, b: int) -> Conversation | None:
    pa, pb = aliased(ConversationParticipant), aliased(ConversationParticipant)
    return db.scalars(
        select(Conversation)
        .join(pa, and_(pa.conversation_id == Conversation.id, pa.user_id == a))
        .join(pb, and_(pb.conversation_id == Conversation.id, pb.user_id == b))
        .where(Conversation.context_type == kind, Conversation.context_id == cid)
        .order_by(Conversation.id).limit(1)
    ).one_or_none()


def open_conversation(db: Session, user: User, data: ConversationIn) -> tuple[Conversation, bool]:
    """(conversation, created)."""
    other, can_start = _other_party(db, user, data)
    conv = _find(db, data.context_type, data.context_id, user.id, other)
    if conv is not None:
        db.commit()  # releases the item lock
        return conv, False
    if not can_start:
        raise AppError("CHAT_NOT_AVAILABLE", message="This item is not available, so a new thread cannot start.",
                       details={"reason": "item_not_active"})
    conv = Conversation(context_type=data.context_type, context_id=data.context_id)
    db.add(conv)
    db.flush()
    db.add_all([ConversationParticipant(conversation_id=conv.id, user_id=user.id),
                ConversationParticipant(conversation_id=conv.id, user_id=other)])
    db.commit()
    db.refresh(conv)
    return conv, True


# ---------- phone reveal (D4) ----------

def phone_visible(db: Session, a: int, b: int) -> bool:
    """A confirmed order between the two (either way round), or a job between them."""
    provider_user = func.coalesce(SellerProfile.user_id, CraftsmanProfile.user_id)
    order = (select(Order.id)
             .outerjoin(SellerProfile, SellerProfile.id == Order.seller_id)
             .outerjoin(CraftsmanProfile, CraftsmanProfile.id == Order.craftsman_id)
             .where(Order.confirmed_at.is_not(None),
                    or_(and_(Order.buyer_id == a, provider_user == b), and_(Order.buyer_id == b, provider_user == a))))
    job = (select(Job.id).join(CraftsmanProfile, CraftsmanProfile.id == Job.craftsman_id)
           .where(or_(and_(Job.customer_id == a, CraftsmanProfile.user_id == b),
                      and_(Job.customer_id == b, CraftsmanProfile.user_id == a))))
    return bool(db.scalar(select(or_(exists(order), exists(job)))))


# ---------- threads ----------

def _participants(db: Session, conv_id: int) -> list[int]:
    return list(db.scalars(select(ConversationParticipant.user_id)
                           .where(ConversationParticipant.conversation_id == conv_id)
                           .order_by(ConversationParticipant.user_id)))


def _member(db: Session, user: User, conv_id: int) -> tuple[Conversation, int]:
    """(conversation, the other participant). 404 for anyone outside the thread."""
    conv = db.get(Conversation, conv_id)
    members = _participants(db, conv_id) if conv else []
    if conv is None or user.id not in members:
        raise AppError("NOT_FOUND")
    others = [m for m in members if m != user.id]
    return conv, others[0] if others else user.id


def label(db: Session, kind: str, cid: int) -> str:
    if kind == "order":
        return f"Order #{cid}"
    if kind == "job":
        title = db.scalar(select(ServiceRequest.title).join(Job, Job.request_id == ServiceRequest.id)
                          .where(Job.id == cid))
        return f"Job #{cid}: {title}" if title else f"Job #{cid}"
    if kind == "request":
        title = db.scalar(select(ServiceRequest.title).where(ServiceRequest.id == cid))
        return f"Request: {title}" if title else f"Request #{cid}"
    model = Listing if kind == "listing" else Product
    return db.scalar(select(model.title).where(model.id == cid)) or f"{kind.title()} #{cid}"


def _provider(db: Session, conv: Conversation) -> tuple[int | None, str | None, str]:
    """The seller or craftsman behind the thread's item, as (user id, name on the item, role)."""
    kind, cid = conv.context_type, conv.context_id
    seller = select(SellerProfile.user_id, SellerProfile.business_name)
    crafter = select(CraftsmanProfile.user_id, CraftsmanProfile.display_name)
    role = "craftsman"
    if kind == "listing":
        role = "seller"
        row = db.execute(seller.join(Listing, Listing.seller_id == SellerProfile.id).where(Listing.id == cid)).first()
    elif kind == "product":
        row = db.execute(crafter.join(Product, Product.craftsman_id == CraftsmanProfile.id)
                         .where(Product.id == cid)).first()
    elif kind == "job":
        row = db.execute(crafter.join(Job, Job.craftsman_id == CraftsmanProfile.id).where(Job.id == cid)).first()
    elif kind == "order":
        o = db.get(Order, cid)
        if o and o.seller_id:
            role = "seller"
        row = (db.execute(seller.where(SellerProfile.id == o.seller_id)).first() if o and o.seller_id else
               db.execute(crafter.where(CraftsmanProfile.id == o.craftsman_id)).first() if o else None)
    else:  # request: the participant who is not the customer
        customer = db.scalar(select(ServiceRequest.customer_id).where(ServiceRequest.id == cid))
        other = next((u for u in _participants(db, conv.id) if u != customer), None)
        row = db.execute(crafter.where(CraftsmanProfile.user_id == other)).first() if other else None
    return (row[0], row[1], role) if row else (None, None, role)


def _party(db: Session, conv: Conversation, user_id: int) -> dict:
    """The provider shows the name on the item (shop or workshop) and their role on it; everyone
    else their own name, as the buyer."""
    provider, provider_name, role = _provider(db, conv)
    if provider == user_id:
        name = provider_name or db.scalar(select(User.full_name).where(User.id == user_id))
        return dict(user_id=user_id, name=name or "Unknown", role=role)
    name = db.scalar(select(User.full_name).where(User.id == user_id)) or "Unknown"
    return dict(user_id=user_id, name=name, role="buyer")


def message_out(m: Message, viewer_id: int | None) -> dict:
    return dict(id=m.id, conversation_id=m.conversation_id, sender_id=m.sender_id, mine=m.sender_id == viewer_id,
                body=m.body, read_at=m.read_at, created_at=m.created_at)


def _unread_q(user_id: int):
    return (select(Message.conversation_id, func.count(Message.id))
            .join(ConversationParticipant, and_(ConversationParticipant.conversation_id == Message.conversation_id,
                                                ConversationParticipant.user_id == user_id))
            .where(Message.sender_id != user_id, Message.read_at.is_(None))
            .group_by(Message.conversation_id))


def conversation_out(db: Session, user: User, conv: Conversation, other: int, unread: int | None = None) -> dict:
    last = db.scalars(select(Message).where(Message.conversation_id == conv.id)
                      .order_by(Message.id.desc()).limit(1)).one_or_none()
    if unread is None:
        unread = db.scalar(select(func.count(Message.id)).where(
            Message.conversation_id == conv.id, Message.sender_id != user.id, Message.read_at.is_(None)))
    visible = phone_visible(db, user.id, other)
    return dict(id=conv.id, context_type=conv.context_type, context_id=conv.context_id,
                context_label=label(db, conv.context_type, conv.context_id),
                other=_party(db, conv, other),
                last_message=message_out(last, user.id) if last else None, last_message_at=conv.last_message_at,
                unread=unread, phone_visible=visible, phone_note=None if visible else PHONE_HIDDEN_NOTE,
                created_at=conv.created_at)


def get_out(db: Session, user: User, conv_id: int) -> dict:
    conv, other = _member(db, user, conv_id)
    return conversation_out(db, user, conv, other)


def list_for(db: Session, user: User, params: PageParams, context_type: str | None,
             context_id: int | None) -> dict:
    """Most recent activity first. context_type and context_id find the thread for one item."""
    mine = aliased(ConversationParticipant)
    stmt = select(Conversation).join(mine, and_(mine.conversation_id == Conversation.id, mine.user_id == user.id))
    if context_type is not None:
        stmt = stmt.where(Conversation.context_type == context_type)
    if context_id is not None:
        stmt = stmt.where(Conversation.context_id == context_id)
    stmt = stmt.order_by(func.coalesce(Conversation.last_message_at, Conversation.created_at).desc(),
                         Conversation.id.desc())
    rows, total = paginate(db, stmt, params)
    convs = [c for (c,) in rows]
    unread = dict(db.execute(_unread_q(user.id).where(Message.conversation_id.in_([c.id for c in convs]))).all()) \
        if convs else {}
    others = dict(db.execute(select(ConversationParticipant.conversation_id, ConversationParticipant.user_id)
                             .where(ConversationParticipant.conversation_id.in_([c.id for c in convs]),
                                    ConversationParticipant.user_id != user.id)).all()) if convs else {}
    items = [conversation_out(db, user, c, others.get(c.id, user.id), unread.get(c.id, 0)) for c in convs]
    return dict(items=items, total=total, limit=params.limit, offset=params.offset)


def unread_count(db: Session, user: User) -> dict:
    rows = db.execute(_unread_q(user.id)).all()
    return dict(total=sum(n for _, n in rows), conversations=len(rows))


# ---------- messages ----------

def _page(db: Session, conv_id: int, after: int | None, before: int | None, limit: int) -> list[Message]:
    """after: everything newer than that id, oldest first (polling). before or neither: the
    newest `limit` older than that id, returned oldest first (opening a thread, scrolling back)."""
    stmt = select(Message).where(Message.conversation_id == conv_id)
    if after is not None:
        return list(db.scalars(stmt.where(Message.id > after).order_by(Message.id).limit(limit)))
    if before is not None:
        stmt = stmt.where(Message.id < before)
    return list(reversed(db.scalars(stmt.order_by(Message.id.desc()).limit(limit)).all()))


def messages(db: Session, user: User, conv_id: int, after: int | None, before: int | None,
             limit: int) -> list[dict]:
    _member(db, user, conv_id)
    return [message_out(m, user.id) for m in _page(db, conv_id, after, before, limit)]


def send(db: Session, user: User, conv_id: int, body: str) -> dict:
    conv, other = _member(db, user, conv_id)
    conv = db.scalars(select(Conversation).where(Conversation.id == conv.id).with_for_update()).one()
    if not phone_visible(db, user.id, other):
        body = mask_phones(body)
    m = Message(conversation_id=conv.id, sender_id=user.id, body=body)
    db.add(m)
    db.flush()
    conv.last_message_at = m.created_at or _now()
    db.commit()
    db.refresh(m)
    return message_out(m, user.id)


def mark_read(db: Session, user: User, conv_id: int) -> int:
    """Marks every message from the other person read; the first read time is kept."""
    conv, _ = _member(db, user, conv_id)
    now = _now()
    n = db.execute(update(Message).where(Message.conversation_id == conv.id, Message.sender_id != user.id,
                                         Message.read_at.is_(None)).values(read_at=now)).rowcount
    db.execute(update(ConversationParticipant).where(ConversationParticipant.conversation_id == conv.id,
                                                     ConversationParticipant.user_id == user.id)
               .values(last_read_at=now))
    db.commit()
    return n


# ---------- admin (dispute evidence) ----------

def admin_list(db: Session, params: PageParams, context_type: str | None, context_id: int | None,
               user_id: int | None) -> tuple[list[dict], int]:
    stmt = select(Conversation)
    if context_type is not None:
        stmt = stmt.where(Conversation.context_type == context_type)
    if context_id is not None:
        stmt = stmt.where(Conversation.context_id == context_id)
    if user_id is not None:
        stmt = stmt.where(exists(select(ConversationParticipant.user_id).where(
            ConversationParticipant.conversation_id == Conversation.id, ConversationParticipant.user_id == user_id)))
    stmt = stmt.order_by(func.coalesce(Conversation.last_message_at, Conversation.created_at).desc(),
                         Conversation.id.desc())
    rows, total = paginate(db, stmt, params)
    return [admin_out(db, c) for (c,) in rows], total


def admin_out(db: Session, conv: Conversation) -> dict:
    return dict(id=conv.id, context_type=conv.context_type, context_id=conv.context_id,
                context_label=label(db, conv.context_type, conv.context_id),
                participants=[_party(db, conv, u) for u in _participants(db, conv.id)],
                message_count=db.scalar(select(func.count(Message.id)).where(Message.conversation_id == conv.id)),
                last_message_at=conv.last_message_at, created_at=conv.created_at)


def admin_get(db: Session, conv_id: int) -> Conversation:
    conv = db.get(Conversation, conv_id)
    if conv is None:
        raise AppError("NOT_FOUND")
    return conv


def admin_messages(db: Session, conv_id: int, after: int | None, before: int | None, limit: int) -> list[dict]:
    admin_get(db, conv_id)
    return [message_out(m, None) for m in _page(db, conv_id, after, before, limit)]
