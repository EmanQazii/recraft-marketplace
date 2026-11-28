"""The fixed engine fixture (task 1.6) is stable: same nine listings at the P1.2 prices."""

from sqlalchemy import select

from app.models import Listing, MaterialType
from tests.engine_fixture import LISTINGS, create_engine_listings
from tests.helpers import API

P12 = {"plywood": 1100, "blockboard": 1400, "kikar": 300, "sheesham": 1200, "deodar": 950}


def test_nine_listings_at_p12_prices(db, engine_listings):
    assert len(engine_listings) == 9 == len(LISTINGS)
    rows = db.execute(select(Listing, MaterialType.slug).join(MaterialType)
                      .where(Listing.id.in_(engine_listings.values()))).all()
    assert len(rows) == 9
    for listing, slug in rows:
        assert listing.status == "active" and not listing.is_seeded
        if slug in P12:
            assert listing.price == P12[slug], (slug, listing.price)


def test_fixture_is_idempotent(db, engine_listings):
    assert create_engine_listings(db) == engine_listings


def test_fixture_listings_are_public(client, engine_listings):
    r = client.get(f"{API}/listings/{engine_listings['block18']}")
    assert r.status_code == 200, r.text
    assert r.json()["price"] == 1400
