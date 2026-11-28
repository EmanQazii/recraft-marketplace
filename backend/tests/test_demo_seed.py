"""Demo seed (task 2.8): counts match, labels are visible, and the script is repeatable."""

from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app.models import (
    CraftsmanProfile,
    CraftsmanSkill,
    CraftsmanTemplateRate,
    Image,
    Listing,
    PortfolioItem,
    Product,
    SellerProfile,
    User,
)
from scripts import seed_demo
from tests.helpers import API

SEEDED = User.email.like(f"%@{seed_demo.DOMAIN}")


def _count(db, stmt) -> int:
    return db.scalar(select(func.count()).select_from(stmt.subquery()))


def _counts(db) -> dict[str, int]:
    users = select(User.id).where(SEEDED)
    sellers = select(SellerProfile.id).where(SellerProfile.user_id.in_(users), SellerProfile.status == "approved")
    crafts = select(CraftsmanProfile.id).where(CraftsmanProfile.user_id.in_(users),
                                               CraftsmanProfile.status == "approved")
    return dict(
        users=_count(db, users), sellers=_count(db, sellers), craftsmen=_count(db, crafts),
        listings=_count(db, select(Listing.id).where(Listing.seller_id.in_(sellers), Listing.status == "active",
                                                     Listing.is_seeded)),
        products=_count(db, select(Product.id).where(Product.craftsman_id.in_(crafts), Product.status == "active",
                                                     Product.is_seeded)),
        portfolio=_count(db, select(PortfolioItem.id).where(PortfolioItem.craftsman_id.in_(crafts),
                                                            PortfolioItem.status == "approved")),
        skills=_count(db, select(CraftsmanSkill.craftsman_id).where(CraftsmanSkill.craftsman_id.in_(crafts))),
        dual=_count(db, select(User.id).where(SEEDED, User.id.in_(select(SellerProfile.user_id)),
                                              User.id.in_(select(CraftsmanProfile.user_id)))),
    )


@pytest.fixture
def cleanup(db):
    yield
    seed_demo.remove_seed(db)


def test_seed_counts_labels_and_repeat(client, db, loaded_templates, cleanup):
    report = seed_demo.seed(db, images=True)
    assert (report.sellers, report.craftsmen, report.listings, report.products) == (8, 6, 100, 10)
    expected = dict(users=13, sellers=8, craftsmen=6, listings=100, products=10, portfolio=12, dual=1)
    counts = _counts(db)
    assert {k: counts[k] for k in expected} == expected and counts["skills"] >= 12
    assert report.labour_rates > 0 and report.images == 122
    assert report.links > 0  # can-become links are built, so What can I build? has templates to try

    # Labelled as seeded
    names = db.scalars(select(SellerProfile.business_name).join(User, User.id == SellerProfile.user_id)
                       .where(SEEDED)).all()
    assert all(n.startswith("[Seeded]") for n in names)
    assert all("Seeded demo data" in (d or "") for d in db.scalars(
        select(Listing.description).where(Listing.is_seeded)))

    # Seeded listings are public and searchable, and a seeded account can log in.
    listing = db.scalar(select(Listing).where(Listing.is_seeded).limit(1))
    assert client.get(f"{API}/listings/{listing.id}").status_code == 200
    r = client.post(f"{API}/auth/login", json={"email": f"dual@{seed_demo.DOMAIN}", "password": "seed-pass-1"})
    assert r.status_code == 200, r.text
    caps = client.get(f"{API}/me/capabilities",
                      headers={"Authorization": f"Bearer {r.json()['tokens']['access_token']}"}).json()
    assert caps["seller"]["active"] and caps["craftsman"]["active"]

    first = sorted(db.execute(select(Listing.title, Listing.price).where(Listing.is_seeded)).all())

    # Repeatable: the second run replaces the first with the same records.
    again = seed_demo.seed(db, images=False)
    assert again.removed_users == 13 and again.listings == 100
    assert {k: _counts(db)[k] for k in expected} == expected
    assert sorted(db.execute(select(Listing.title, Listing.price).where(Listing.is_seeded)).all()) == first
    seeded_listing_images = select(Image.id).join(Listing, Listing.id == Image.listing_id).where(Listing.is_seeded)
    assert _count(db, seeded_listing_images) == 0
    assert _count(db, select(CraftsmanTemplateRate.template_id)) >= again.labour_rates


def test_remove_only_touches_seed_data(db, engine_listings, cleanup):
    seed_demo.seed(db, images=False)
    assert seed_demo.remove_seed(db) == 13
    assert _counts(db)["users"] == 0
    assert db.scalar(select(func.count()).select_from(Listing).where(Listing.id.in_(engine_listings.values()))) == 9


def test_production_needs_a_seed_password(monkeypatch):
    monkeypatch.delenv("SEED_PASSWORD", raising=False)
    monkeypatch.setattr(seed_demo, "get_settings", lambda: SimpleNamespace(app_env="production"))
    with pytest.raises(seed_demo.SeedError, match="SEED_PASSWORD"):
        seed_demo._password()
    monkeypatch.setenv("SEED_PASSWORD", "a-long-demo-password")
    assert seed_demo._password() == "a-long-demo-password"
