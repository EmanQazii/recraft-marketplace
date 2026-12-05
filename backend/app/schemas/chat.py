"""Chat (task 6.8, module 13, D4, D5, C40)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

ContextType = Literal["order", "job", "listing", "request", "product"]

PHONE_MASK = "[phone hidden]"
PHONE_HIDDEN_NOTE = ("Phone numbers are hidden until an order is confirmed or a quote is accepted "
                     "between you two (D4).")


class ConversationIn(BaseModel):
    """Opens the thread about one item, or returns the existing one (idempotent).

    order and job: the two parties. listing and product: you and the seller or craftsman.
    request: the customer and one invited craftsman; the customer passes craftsman_id."""

    context_type: ContextType
    context_id: int
    craftsman_id: int | None = Field(default=None, description="request context only, when the customer opens it")


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)

    @field_validator("body")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("The message cannot be empty")
        return v


class ChatPartyOut(BaseModel):
    user_id: int
    name: str


class ChatOtherOut(ChatPartyOut):
    role: Literal["buyer", "seller", "craftsman"] = Field(
        description="Their side of the item: the seller or craftsman behind it, or the buyer (customer)")


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    sender_id: int
    mine: bool
    body: str = Field(description=f"Phone numbers are replaced with {PHONE_MASK} until D4 allows them")
    read_at: datetime | None = Field(description="When the other participant read it")
    created_at: datetime


class ConversationOut(BaseModel):
    id: int
    context_type: ContextType
    context_id: int
    context_label: str = Field(description="The header, e.g. 'Order #12' or the listing title")
    other: ChatOtherOut
    last_message: MessageOut | None
    last_message_at: datetime | None
    unread: int
    phone_visible: bool
    phone_note: str | None
    created_at: datetime


class ConversationPage(BaseModel):
    items: list[ConversationOut]
    total: int
    limit: int
    offset: int


class ChatUnreadOut(BaseModel):
    total: int = Field(description="Unread messages across all conversations (the Chat tab badge)")
    conversations: int = Field(description="Conversations with at least one unread message")


class ReadOut(BaseModel):
    updated: int = Field(description="Messages marked read by this call")


class AdminConversationOut(BaseModel):
    id: int
    context_type: ContextType
    context_id: int
    context_label: str
    participants: list[ChatPartyOut]
    message_count: int
    last_message_at: datetime | None
    created_at: datetime
