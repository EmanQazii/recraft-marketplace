"""Fixed engine test fixture (task 1.6): nine development listings at the P1.2 prices.

Kept separate from the demo seed (scripts/seed_demo.py), so engine cases T1 to T16 always
see the same stock and their expected values stay stable. The engine tests pass these
listing ids as the candidate set, so other listings in the test database never affect them.

Prices (P1.2): plywood 1100, blockboard 1400, kikar 300, sheesham 1200, deodar 950. The tile
listing is not in P1.2; its price is a development value for the tile templates.

Stock chosen for the engine cases (section 10): five 18 mm grade B half-sheets at the near
seller give T2 (x6 needs 3 sheets) and T3 (x11 needs all 5 plus the blockboard sheet); the
small 18 mm sheet is grade C, so it can supply the batten but never the grade B shelf board
(T5), and the 12 mm sheet is the thickness mismatch of T6.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.geo import Pin, to_point
from app.core.security import hash_password
from app.models import Listing, MaterialType, SellerProfile, User

EMAIL_DOMAIN = "engine-fixture.example.com"


@dataclass(frozen=True)
class FixtureSeller:
    key: str
    name: str
    lat: float
    lng: float
    offers_delivery: bool
    radius_km: int | None = None
    base_fee: int | None = None
    fee_per_km: int | None = None


@dataclass(frozen=True)
class FixtureListing:
    key: str
    seller: str
    material: str  # material type slug
    thickness_mm: int
    length_mm: int
    width_mm: int
    quantity: int
    grade: str
    price: int
    delivery: bool = False


# About 0, 4 and 12 km north of the reference pin in Multan (tests.actors.PIN).
SELLERS = (
    FixtureSeller("near", "Fixture Timber Near", 30.1575, 71.5249, True, 10, 200, 30),
    FixtureSeller("mid", "Fixture Offcuts Mid", 30.1935, 71.5249, False),
    FixtureSeller("far", "Fixture Yard Far", 30.2655, 71.5249, True, 20, 300, 25),
)

LISTINGS = (
    FixtureListing("ply18_half", "near", "plywood", 18, 1220, 610, 5, "B", 1100, delivery=True),
    FixtureListing("ply18_small", "mid", "plywood", 18, 900, 600, 1, "C", 1100),
    FixtureListing("ply12_half", "far", "plywood", 12, 1220, 610, 1, "B", 1100, delivery=True),
    FixtureListing("block18", "mid", "blockboard", 18, 1220, 800, 1, "B", 1400),
    FixtureListing("kikar25_long", "near", "kikar", 25, 900, 150, 4, "B", 300, delivery=True),
    FixtureListing("kikar25_short", "far", "kikar", 25, 600, 100, 6, "C", 300, delivery=True),
    FixtureListing("sheesham25", "mid", "sheesham", 25, 1200, 200, 1, "A", 1200),
    FixtureListing("deodar18", "far", "deodar", 18, 1000, 250, 2, "B", 950, delivery=True),
    FixtureListing("tile300", "near", "ceramic-tile", 8, 300, 300, 8, "B", 120, delivery=True),
)


def create_engine_listings(db: Session) -> dict[str, int]:
    """Create the fixture sellers and listings once and return {listing key: id}. Idempotent."""
    types = dict(db.execute(select(MaterialType.slug, MaterialType.id)).all())
    seller_ids: dict[str, int] = {}
    for s in SELLERS:
        email = f"seller-{s.key}@{EMAIL_DOMAIN}"
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, password_hash=hash_password("fixture-pass-1"), full_name=s.name,
                        phone="03000000000")
            db.add(user)
            db.flush()
        profile = db.scalar(select(SellerProfile).where(SellerProfile.user_id == user.id))
        if profile is None:
            profile = SellerProfile(
                user_id=user.id, business_name=s.name, status="approved", city="Multan",
                location=to_point(Pin(lat=s.lat, lng=s.lng)), offers_delivery=s.offers_delivery,
                delivery_radius_km=s.radius_km, delivery_base_fee=s.base_fee, delivery_fee_per_km=s.fee_per_km,
                submitted_at=datetime.now(UTC), reviewed_at=datetime.now(UTC),
            )
            db.add(profile)
            db.flush()
        seller_ids[s.key] = profile.id

    pins = {s.key: s for s in SELLERS}
    out: dict[str, int] = {}
    for f in LISTINGS:
        title = f"Engine fixture {f.key}"
        existing = db.scalar(select(Listing).where(Listing.seller_id == seller_ids[f.seller],
                                                   Listing.title == title))
        if existing is not None:  # keep an older copy of the fixture in step with this file
            for attr, value in (("quantity", f.quantity), ("grade", f.grade), ("price", f.price),
                                ("status", "active")):
                if getattr(existing, attr) != value:
                    setattr(existing, attr, value)
            out[f.key] = existing.id
            continue
        s = pins[f.seller]
        row = Listing(
            seller_id=seller_ids[f.seller], material_type_id=types[f.material], title=title,
            description="Fixed engine test fixture (task 1.6).", length_mm=f.length_mm, width_mm=f.width_mm,
            thickness_mm=f.thickness_mm, quantity=f.quantity, grade=f.grade, price=f.price,
            delivery_available=f.delivery, location=to_point(Pin(lat=s.lat, lng=s.lng)), status="active",
            submitted_at=datetime.now(UTC), reviewed_at=datetime.now(UTC), published_at=datetime.now(UTC),
        )
        db.add(row)
        db.flush()
        out[f.key] = row.id
    db.commit()
    return out
