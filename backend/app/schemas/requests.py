"""Commission jobs, before acceptance (tasks 6.1 and 6.2, section 9): service requests, the
invitations to up to 3 craftsmen, and versioned quotes.

Money is whole rupees. A quote's total is labour + material estimate + the leg-2 delivery
line (C28). Material is chosen per part (C35):

    customer      the customer supplies it (their own stock, or a listing they pay for)
    craftsman     the craftsman's own stock
    marketplace   a ReCraft listing the craftsman buys and passes on in the quote

Customer-supplied lines are shown for reference but never count toward the quote total.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.geo import Pin
from app.models.enums import (
    INVITATION_STATUS,
    LEG2_METHODS,
    MATERIAL_MODES,
    MATERIAL_SOURCES,
    QUOTE_LINE_TYPES,
    QUOTE_STATUS,
    REQUEST_STATUS,
    REQUEST_TYPES,
    REQUEST_VISIBILITY,
)
from app.schemas.images import ImageOut
from app.schemas.plans import AnyPlanResult

RequestType = Literal[REQUEST_TYPES]  # type: ignore[valid-type]
RequestVisibility = Literal[REQUEST_VISIBILITY]  # type: ignore[valid-type]
RequestStatus = Literal[REQUEST_STATUS]  # type: ignore[valid-type]
InvitationStatus = Literal[INVITATION_STATUS]  # type: ignore[valid-type]
QuoteStatus = Literal[QUOTE_STATUS]  # type: ignore[valid-type]
MaterialMode = Literal[MATERIAL_MODES]  # type: ignore[valid-type]
MaterialSource = Literal[MATERIAL_SOURCES]  # type: ignore[valid-type]
QuoteLineType = Literal[QUOTE_LINE_TYPES]  # type: ignore[valid-type]
Leg2Method = Literal[LEG2_METHODS]  # type: ignore[valid-type]
RequestRole = Literal["customer", "crafting"]

MAX_MONEY = 10_000_000
CONTACT_HIDDEN_NOTE = "Phone numbers are shared once a quote is accepted (C40). Use chat until then."
CONTACT_ON_JOB_NOTE = "A quote was accepted: phone numbers are on the job (GET /jobs/{id})."


def _squash(v: str | None) -> str | None:
    return " ".join(v.split()) or None if v is not None else None


# ---------- requests (6.1) ----------

class RequestIn(BaseModel):
    """template: attach one of your saved plans (plan_id); the project and sizes come from it.
    custom: describe the piece (description, optional sizes); add photos afterwards.

    visibility direct: invite up to 3 craftsmen (craftsman_ids). open: a public job on the job
    board; every approved craftsman within open_job_radius_km of the delivery pin can quote it,
    for open_job_days or until open_job_max_quotes quotes arrive."""

    model_config = ConfigDict(extra="forbid")

    request_type: RequestType
    plan_id: int | None = Field(default=None, description="Template requests: your saved plan")
    title: str | None = Field(default=None, min_length=2, max_length=120,
                              description="Template requests default to the project title")
    description: str | None = Field(default=None, max_length=2000)
    sizes: dict[str, int | float | str] | None = Field(
        default=None, max_length=20, description="Custom requests: free-form sizes, e.g. {\"width_mm\": 900}")
    material_mode: MaterialMode = Field(default="craftsman_sources", description="Who provides the material (C5)")
    budget: int | None = Field(default=None, ge=0, le=MAX_MONEY)
    delivery_location: Pin | None = Field(default=None,
                                          description="Where the finished piece goes (leg 2); defaults to your pin")
    delivery_address: str | None = Field(default=None, max_length=300)
    visibility: RequestVisibility = Field(default="direct", description="direct (invite) or open (public job)")
    craftsman_ids: list[int] = Field(default_factory=list, max_length=3,
                                     description="direct: 1 to 3 approved craftsmen (C13); open: none")

    @field_validator("title", "description", "delivery_address")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        return _squash(v)

    @field_validator("craftsman_ids")
    @classmethod
    def _unique(cls, v: list[int]) -> list[int]:
        if len(set(v)) != len(v):
            raise ValueError("Invite each craftsman once")
        return v

    @model_validator(mode="after")
    def _by_type(self) -> "RequestIn":
        if self.visibility == "direct" and not self.craftsman_ids:
            raise ValueError("Invite at least one craftsman, or post a public job (visibility open)")
        if self.visibility == "open" and self.craftsman_ids:
            raise ValueError("A public job invites nobody: leave craftsman_ids empty")
        if self.request_type == "template":
            if self.plan_id is None:
                raise ValueError("A template request needs plan_id (a saved plan)")
            if self.sizes is not None:
                raise ValueError("A template request takes its sizes from the plan")
        else:
            if self.plan_id is not None:
                raise ValueError("A custom request has no plan_id")
            if self.title is None:
                raise ValueError("A custom request needs a title")
            if self.description is None or len(self.description) < 10:
                raise ValueError("A custom request needs a description of at least 10 characters")
        return self


class TemplateBriefOut(BaseModel):
    id: int
    slug: str
    title: str


class CraftsmanBriefOut(BaseModel):
    id: int
    display_name: str
    city: str | None
    rating_avg: float | None
    rating_count: int


# ---------- quotes (6.2) ----------

class MaterialLineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    part_key: str | None = Field(default=None, max_length=40, description="The template part, if any")
    description: str = Field(min_length=2, max_length=200)
    source: MaterialSource
    listing_id: int | None = Field(default=None, description="Needed for marketplace; optional for customer")
    quantity: float = Field(default=1, gt=0, le=10_000, description="Whole units when a listing is named")
    amount: int = Field(ge=0, le=MAX_MONEY, description="Rs for the whole line; units x price for a listing")

    @field_validator("description")
    @classmethod
    def _text(cls, v: str) -> str:
        return _squash(v) or v

    @model_validator(mode="after")
    def _listing(self) -> "MaterialLineIn":
        if self.source == "marketplace" and self.listing_id is None:
            raise ValueError("A marketplace line needs listing_id")
        if self.source == "craftsman" and self.listing_id is not None:
            raise ValueError("Use source marketplace for a listing; craftsman means your own stock")
        if self.listing_id is not None and self.quantity != int(self.quantity):
            raise ValueError("A listing line is in whole units")
        return self


class ExtraLineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=2, max_length=200, description="Screws, glue, finish, fittings")
    quantity: float = Field(default=1, gt=0, le=10_000)
    amount: int = Field(ge=0, le=MAX_MONEY)


class QuoteIn(BaseModel):
    """A new version each time. labour_fee is usually prefilled from your rate for the
    project (C15; see the quote draft) and adjusted for the sizes."""

    model_config = ConfigDict(extra="forbid")

    labour_fee: int = Field(ge=0, le=MAX_MONEY)
    materials: list[MaterialLineIn] = Field(default_factory=list, max_length=50)
    extras: list[ExtraLineIn] = Field(default_factory=list, max_length=20)
    leg2_method: Leg2Method = Field(default="collect", description="collect, or you deliver the finished piece")
    delivery_fee: int = Field(default=0, ge=0, le=MAX_MONEY, description="Leg 2 line (C28); 0 when collected")
    timeline_days: int = Field(ge=1, le=365, description="Working days from materials in hand")
    notes: str | None = Field(default=None, max_length=1000)
    offcut_relist_consent: bool = Field(default=False, description="May you relist the offcuts? (C18)")

    @model_validator(mode="after")
    def _leg2(self) -> "QuoteIn":
        if self.leg2_method == "collect" and self.delivery_fee:
            raise ValueError("delivery_fee must be 0 when the customer collects")
        return self


class QuoteLineOut(BaseModel):
    id: int
    line_type: QuoteLineType
    part_key: str | None
    description: str
    material_source: MaterialSource | None
    listing_id: int | None
    quantity: float
    amount: int
    in_total: bool = Field(description="False for customer-supplied material")


class QuoteOut(BaseModel):
    id: int
    invitation_id: int
    version: int
    status: QuoteStatus = Field(description="An active quote past valid_until shows as expired")
    labour_fee: int
    material_estimate: int
    delivery_fee: int
    total: int
    timeline_days: int
    valid_until: datetime
    leg2_method: Leg2Method
    offcut_relist_consent: bool
    notes: str | None
    created_at: datetime
    lines: list[QuoteLineOut]


class QuoteDraftOut(BaseModel):
    """A starting point for the quote form; nothing is saved. Template requests are planned
    again with your workshop as the destination (C14), against current stock and prices."""

    labour_fee: int | None = Field(description="Your rate for the project x quantity; None without a rate")
    labour_note: str
    materials: list[MaterialLineIn]
    extras: list[ExtraLineIn]
    leg2_method: Leg2Method
    delivery_fee: int
    delivery_note: str
    valid_hours: int
    plan: AnyPlanResult | None


class DeclineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=500)


# ---------- answers ----------

class InvitationOut(BaseModel):
    id: int
    craftsman: CraftsmanBriefOut
    status: InvitationStatus = Field(description="Past its response window or quote validity shows as expired")
    expires_at: datetime | None = Field(description="Respond by (request_response_hours)")
    responded_at: datetime | None
    decline_reason: str | None
    quote: QuoteOut | None = Field(description="The current version: the active one, else the latest")
    versions: list[QuoteOut] = Field(description="Every version, newest first")
    actions: list[str] = Field(description="What the viewer can do with this invitation now")


class RequestOut(BaseModel):
    id: int
    request_type: RequestType
    visibility: RequestVisibility = "direct"
    open_until: datetime | None = Field(default=None, description="Public jobs: on the job board until then")
    quote_count: int = Field(default=0, description="Craftsmen who have quoted (the customer and admins)")
    accepting_quotes: bool = Field(default=False, description="Public jobs: new craftsmen can still quote")
    status: RequestStatus
    title: str
    description: str | None
    sizes: dict | None
    material_mode: MaterialMode
    budget: int | None
    delivery_location: Pin | None
    delivery_address: str | None
    template: TemplateBriefOut | None
    plan_id: int | None
    plan: AnyPlanResult | None = Field(description="The saved plan as the customer made it")
    images: list[ImageOut]
    customer_name: str
    my_role: Literal["customer", "craftsman", "admin"]
    invitations: list[InvitationOut] = Field(description="A craftsman sees only their own")
    actions: list[str] = Field(description="cancel (customer); quote and hide (a craftsman on a public job)")
    job_id: int | None = Field(default=None, description="Set once a quote is accepted")
    contact_note: str = CONTACT_HIDDEN_NOTE
    created_at: datetime
    updated_at: datetime


class OpenJobOut(BaseModel):
    """A public job on a craftsman's job board (GET /requests/open-jobs)."""

    id: int
    request_type: RequestType
    title: str
    description: str | None
    template: TemplateBriefOut | None
    material_mode: MaterialMode
    budget: int | None
    distance_km: float = Field(description="Straight line from your workshop to the delivery pin (O4)")
    delivery_area: str | None = Field(description="The delivery address as the customer wrote it")
    customer_name: str
    image_url: str | None = Field(description="The primary photo, if any")
    quote_count: int
    open_until: datetime
    matches_services: bool = Field(description="A template job for a project you have a rate for")
    created_at: datetime
