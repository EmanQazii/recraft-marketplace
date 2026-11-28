"""Build users in every role combination for guard tests (T17 to T20). Later phases reuse these.

Admin approval endpoints arrive in phase 4, so profile statuses are set directly here.
"""

from dataclasses import dataclass

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import CraftsmanProfile, SellerProfile, TemplateCategory, User
from tests.helpers import API, auth_header, register

PIN = {"lat": 30.1575, "lng": 71.5249}

ROLES = (
    "buyer", "seller", "craftsman", "seller_craftsman",
    "pending_seller", "pending_craftsman", "suspended_seller", "suspended_craftsman", "admin",
)


@dataclass
class Actor:
    role: str
    user_id: int
    headers: dict
    seller_id: int | None = None
    craftsman_id: int | None = None


def skill_category(db: Session, slug: str = "shelves") -> int:
    cat = db.query(TemplateCategory).filter_by(slug=slug).one_or_none()
    if cat is None:
        cat = TemplateCategory(slug=slug, name=slug.title())
        db.add(cat)
        db.commit()
    return cat.id


def make_seller(client, headers) -> int:
    r = client.post(f"{API}/sellers/me", headers=headers,
                    json={"business_name": "Leftover Ply Co", "location": PIN, "city": "Multan"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def make_craftsman(client, db, headers) -> int:
    r = client.post(f"{API}/craftsmen/me", headers=headers,
                    json={"display_name": "Ustad Workshop", "location": PIN,
                          "skill_category_ids": [skill_category(db)]})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _set_status(db: Session, model, profile_id: int, status: str) -> None:
    db.execute(update(model).where(model.id == profile_id).values(status=status))
    db.commit()


def make_actor(client, db: Session, role: str) -> Actor:
    data = register(client)
    actor = Actor(role=role, user_id=data["user"]["id"], headers=auth_header(data["tokens"]))
    if role == "admin":
        db.execute(update(User).where(User.id == actor.user_id).values(is_admin=True))
        db.commit()
        return actor

    seller_status = {"seller": "approved", "seller_craftsman": "approved", "pending_seller": "pending",
                     "suspended_seller": "suspended"}.get(role)
    craftsman_status = {"craftsman": "approved", "seller_craftsman": "approved", "pending_craftsman": "pending",
                        "suspended_craftsman": "suspended"}.get(role)
    if seller_status:
        actor.seller_id = make_seller(client, actor.headers)
        _set_status(db, SellerProfile, actor.seller_id, seller_status)
    if craftsman_status:
        actor.craftsman_id = make_craftsman(client, db, actor.headers)
        _set_status(db, CraftsmanProfile, actor.craftsman_id, craftsman_status)
    return actor
