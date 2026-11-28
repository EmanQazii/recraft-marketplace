"""Single source of truth for what a user may do (C21, C22).

GET /me/capabilities and the server-side guards both call capabilities_for(), so what the
client shows and what the server allows can never drift apart.
"""

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CraftsmanProfile, SellerProfile, User

KINDS = ("seller", "craftsman")

# Features and the capability each needs: None = every non-admin account (buyer side).
FEATURES: dict[str, str | None] = {
    "place_orders": None,
    "request_jobs": None,
    "what_can_i_build": None,  # every user (plan 4.9); craftsmen also get a suggested price
    "list_material": "seller",
    "list_products": "craftsman",
    "manage_craft": "craftsman",  # portfolio, services, labour rates
    "quote_jobs": "craftsman",
}

_PROFILE_MODEL = {"seller": SellerProfile, "craftsman": CraftsmanProfile}

_LABEL = {"seller": "seller", "craftsman": "craftsman"}


def locked_reason(kind: str, status: str | None) -> str | None:
    """One-line reason shown next to a locked feature (catalogue module 2). None = unlocked."""
    label = _LABEL[kind]
    match status:
        case "approved":
            return None
        case None:
            return f"Activate a {label} profile to unlock this."
        case "draft":
            return f"Finish your {label} profile and submit it for approval."
        case "pending":
            return f"Your {label} profile is waiting for admin approval."
        case "rejected":
            return f"Your {label} profile was not approved. Update it and submit again."
        case "suspended":
            return f"Your {label} profile is suspended. You can still finish or cancel open work."
    return f"Your {label} profile is not active."


@dataclass
class ProfileCap:
    profile_id: int | None
    status: str | None

    @property
    def active(self) -> bool:
        """May start new work (create listings, products, quotes)."""
        return self.status == "approved"

    @property
    def has_open_work_access(self) -> bool:
        """May finish or cancel open work: approved, or suspended (C24)."""
        return self.status in ("approved", "suspended")


@dataclass
class Capabilities:
    user_id: int
    is_admin: bool
    profiles: dict[str, ProfileCap]
    features: dict[str, tuple[bool, str | None]] = field(default_factory=dict)
    activity_chips: list[str] = field(default_factory=list)
    studio_chips: list[str] = field(default_factory=list)


def load_profile(db: Session, user_id: int, kind: str, *, for_update: bool = False):
    stmt = select(_PROFILE_MODEL[kind]).where(_PROFILE_MODEL[kind].user_id == user_id)
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def capabilities_for(db: Session, user: User) -> Capabilities:
    profiles = {}
    for kind in KINDS:
        p = load_profile(db, user.id, kind)
        profiles[kind] = ProfileCap(profile_id=p.id if p else None, status=p.status if p else None)

    caps = Capabilities(user_id=user.id, is_admin=user.is_admin, profiles=profiles)

    for name, needs in FEATURES.items():
        if user.is_admin:
            caps.features[name] = (False, "Admin accounts manage the platform from the admin panel.")
        elif needs is None:
            caps.features[name] = (True, None)
        else:
            reason = locked_reason(needs, profiles[needs].status)
            caps.features[name] = (reason is None, reason)

    if not user.is_admin:
        # Chips appear when the matching profile is approved; a suspended profile keeps its
        # Activity chip so open work can be finished (C24, C31).
        caps.activity_chips = ["buying"]
        if profiles["seller"].has_open_work_access:
            caps.activity_chips.append("selling")
        if profiles["craftsman"].has_open_work_access:
            caps.activity_chips.append("crafting")
        if profiles["seller"].active:
            caps.studio_chips.append("sell")
        if profiles["craftsman"].active:
            caps.studio_chips.append("craft")
        if profiles["seller"].active or profiles["craftsman"].active:
            caps.studio_chips.append("stats")
    return caps
