"""Demo seed (task 2.8): about 100 listings across 8 sellers, 6 approved craftsmen with skills,
portfolios and labour rates, and 10 finished products. One account holds both a seller and a
craftsman profile.

Run from backend/ after alembic upgrade head and python -m scripts.load_templates:
    python -m scripts.seed_demo                  replace earlier seed data with a fresh copy
    python -m scripts.seed_demo --remove         only remove the seed data
    python -m scripts.seed_demo --no-images      skip the generated placeholder photos

Repeatable: every run first removes the previous seed data, and the random choices use a
fixed seed, so each run gives the same records. Everything is labelled as seeded: accounts
use the @seed.example.com domain, names start with "[Seeded]", listings and products have
is_seeded set, and every description says "Seeded demo data".

Accounts log in with the SEED_PASSWORD environment variable, or "seed-pass-1" outside
production. In production SEED_PASSWORD must be set, so no development password is used.
"""

import argparse
import io
import os
import random
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime

from PIL import Image as PILImage
from PIL import ImageDraw
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.geo import Pin, to_point
from app.core.security import hash_password
from app.models import (
    CraftsmanProfile,
    CraftsmanSkill,
    CraftsmanTemplateRate,
    Image,
    Listing,
    MaterialCategory,
    MaterialType,
    PortfolioItem,
    Product,
    SellerProfile,
    Template,
    TemplateCategory,
    User,
)
from app.services.images import add_image, discard_files
from app.services.listing_links import refresh_links

DOMAIN = "seed.example.com"
TAG = "[Seeded]"
NOTE = "Seeded demo data for the ReCraft demo, not a real offer."
DEV_PASSWORD = "seed-pass-1"
RANDOM_SEED = 2026
LISTINGS_PER_SELLER = (13, 13, 13, 13, 12, 12, 12, 12)  # 100 in all

# Areas of Multan, as (name, lat, lng)
AREAS = [
    ("Gulgasht", 30.2205, 71.4740), ("Cantt", 30.1890, 71.4440), ("Bosan Road", 30.2310, 71.4630),
    ("Shah Rukn-e-Alam", 30.1720, 71.5050), ("Mumtazabad", 30.1830, 71.4900), ("Vehari Road", 30.1700, 71.5370),
    ("Shujabad Road", 30.1450, 71.5100), ("Chowk Kumharan", 30.1960, 71.4710),
]

SELLERS = [
    "Bismillah Timber Offcuts", "Al-Noor Ply House", "Madina Wood Yard", "Ghani Tiles and Stone",
    "Shah Plywood Centre", "Multan Furniture Leftovers", "Faisal Wood Works Surplus", "Rehman Builders Surplus",
]
CRAFTSMEN = [
    ("Ustad Akram Carpentry", ["shelves", "tables", "storage"], 18),
    ("Saima Home Crafts", ["frames", "trays", "tile-crafts"], 6),
    ("Bilal Woodshop", ["tables", "seating", "plant-stands"], 11),
    ("Nadia Tile Studio", ["tile-crafts", "trays"], 4),
    ("Javed Furniture Repairs", ["storage", "shelves", "seating"], 22),
]
DUAL = ("Rehman Builders Surplus", "Rehman Custom Joinery", ["shelves", "plant-stands", "frames"], 9)

# material type slug -> (thicknesses, (min, max) length, (min, max) width, Rs per m2 of grade A or per tile)
MATERIALS = {
    "plywood": ([6, 12, 18], (600, 2440), (300, 1220), 2600),
    "blockboard": ([18], (600, 2440), (300, 1220), 2900),
    "mdf": ([6, 18], (500, 2440), (300, 1220), 2200),
    "particle-board": ([18], (600, 2440), (400, 1220), 1500),
    "hardboard": ([3], (500, 2440), (300, 1220), 600),
    "kikar": ([25, 38], (500, 2400), (75, 200), 5200),
    "sheesham": ([25], (500, 2000), (75, 250), 12000),
    "deodar": ([18, 25], (500, 2400), (75, 250), 8500),
    "pine": ([18], (500, 2400), (75, 200), 4200),
    "ceramic-tile": ([8], (300, 600), (300, 600), 0),
    "porcelain-tile": ([10], (600, 600), (600, 600), 0),
    "marble-tile": ([18], (300, 600), (300, 600), 0),
}
TILE_PRICE = {"ceramic-tile": 110, "porcelain-tile": 450, "marble-tile": 600}
MATERIAL_WEIGHTS = {"plywood": 24, "blockboard": 10, "mdf": 9, "particle-board": 5, "hardboard": 4, "kikar": 12,
                    "sheesham": 6, "deodar": 9, "pine": 7, "ceramic-tile": 8, "porcelain-tile": 3, "marble-tile": 3}
GRADE_FACTOR = {"A": 1.0, "B": 0.8, "C": 0.55}
COLOURS = {"plywood": (196, 160, 110), "blockboard": (180, 140, 95), "mdf": (165, 130, 95),
           "particle-board": (190, 170, 130), "hardboard": (120, 85, 55), "kikar": (150, 100, 60),
           "sheesham": (110, 60, 35), "deodar": (200, 150, 100),
           "pine": (225, 190, 140), "ceramic-tile": (210, 210, 205), "porcelain-tile": (230, 228, 220),
           "marble-tile": (235, 235, 240)}
PRODUCTS = [
    ("Floating shelf, sheesham edge", "shelves", 4500, (900, 220, 40)),
    ("Kikar side table", "tables", 9500, (600, 500, 450)),
    ("Square plant stand", "plant-stands", 3800, (300, 300, 450)),
    ("Serving tray with handles", "trays", 2200, (450, 300, 60)),
    ("Deodar picture frame, A4", "frames", 1800, (310, 400, 20)),
    ("Plywood toy box", "storage", 5200, (500, 350, 300)),
    ("Tile coaster set of four", "tile-crafts", 1200, (100, 100, 10)),
    ("Tile-top tea tray", "tile-crafts", 3500, (460, 310, 50)),
    ("Low wooden stool", "seating", 4200, (350, 300, 400)),
    ("Wall-mounted spice rack", "shelves", 2800, (500, 120, 400)),
]


@dataclass
class SeedReport:
    sellers: int = 0
    craftsmen: int = 0
    listings: int = 0
    products: int = 0
    portfolio_items: int = 0
    labour_rates: int = 0
    images: int = 0
    removed_users: int = 0
    links: int = 0
    notes: list[str] = field(default_factory=list)


class SeedError(Exception):
    pass


def _photo(label: str, colour: tuple[int, int, int]) -> bytes:
    img = PILImage.new("RGB", (640, 480), colour)
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 400, 640, 480), fill=(30, 30, 30))
    draw.text((20, 420), f"SEEDED DEMO PHOTO  {label}"[:70], fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    return buf.getvalue()


def _password() -> str:
    pw = os.environ.get("SEED_PASSWORD")
    if pw:
        return pw
    if get_settings().app_env == "production":
        raise SeedError("Set SEED_PASSWORD: the development seed password is not allowed in production.")
    return DEV_PASSWORD


def _user(db: Session, local: str, name: str, password_hash: str) -> User:
    u = User(email=f"{local}@{DOMAIN}", password_hash=password_hash, full_name=f"{TAG} {name}", phone="03000000000")
    db.add(u)
    db.flush()
    return u


def _pin(rng: random.Random, area: tuple[str, float, float]) -> Pin:
    return Pin(lat=round(area[1] + rng.uniform(-0.01, 0.01), 6), lng=round(area[2] + rng.uniform(-0.01, 0.01), 6))


def _round50(x: float) -> int:
    return max(50, int(round(x / 50.0)) * 50)


def remove_seed(db: Session) -> int:
    """Delete every seeded account and what it owns. Fails if orders or jobs refer to them."""
    users = list(db.scalars(select(User.id).where(User.email.like(f"%@{DOMAIN}"))))
    if not users:
        return 0
    seller_ids = list(db.scalars(select(SellerProfile.id).where(SellerProfile.user_id.in_(users))))
    craftsman_ids = list(db.scalars(select(CraftsmanProfile.id).where(CraftsmanProfile.user_id.in_(users))))
    listing_ids = select(Listing.id).where(Listing.seller_id.in_(seller_ids))
    product_ids = select(Product.id).where(Product.craftsman_id.in_(craftsman_ids))
    portfolio_ids = select(PortfolioItem.id).where(PortfolioItem.craftsman_id.in_(craftsman_ids))
    images = list(db.scalars(select(Image).where(
        Image.listing_id.in_(listing_ids) | Image.product_id.in_(product_ids)
        | Image.portfolio_item_id.in_(portfolio_ids))))
    try:
        db.execute(delete(Product).where(Product.craftsman_id.in_(craftsman_ids)))
        db.execute(delete(Listing).where(Listing.seller_id.in_(seller_ids)))
        db.execute(delete(CraftsmanProfile).where(CraftsmanProfile.id.in_(craftsman_ids)))
        db.execute(delete(SellerProfile).where(SellerProfile.id.in_(seller_ids)))
        db.execute(delete(User).where(User.id.in_(users)))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise SeedError("Seed data is used by orders, jobs or reviews, so it cannot be removed. "
                        "Use a fresh database for a clean demo.") from exc
    for img in images:  # files go only after the rows are gone
        discard_files(img)
    return len(users)


def _listings(db: Session, rng: random.Random, user: User, seller: SellerProfile, pin: Pin, count: int,
              types: dict[str, MaterialType], kinds: dict[int, str], images: bool, report: SeedReport) -> None:
    slugs = list(MATERIAL_WEIGHTS)
    weights = [MATERIAL_WEIGHTS[s] for s in slugs]
    for _ in range(count):
        slug = rng.choices(slugs, weights)[0]
        mt = types[slug]
        is_sheet = kinds[mt.category_id] == "sheet"
        thicknesses, (lmin, lmax), (wmin, wmax), rate = MATERIALS[slug]
        thickness = rng.choice(thicknesses)
        grade = rng.choices(["A", "B", "C"], [3, 5, 2])[0]
        if slug in TILE_PRICE:
            length = width = rng.choice(sorted({lmin, lmax}))
            quantity = rng.randint(6, 40)
            price = _round50(TILE_PRICE[slug] * GRADE_FACTOR[grade])
            title = f"{mt.name} {length} x {width}, {quantity} pieces"
        else:
            length = rng.randrange(lmin, lmax + 1, 10)
            width = min(rng.randrange(wmin, wmax + 1, 10), length)
            quantity = rng.choices([1, 2, 3, 4, 6], [10, 4, 2, 2, 1])[0]
            area = length * width / 1_000_000
            price = _round50(rate * area * (thickness / 18 if is_sheet else 1) * GRADE_FACTOR[grade])
            title = f"{mt.name} {thickness} mm, {length} x {width}"
        row = Listing(
            seller_id=seller.id, material_type_id=mt.id, title=title[:120],
            description=f"{NOTE} Grade {grade} leftover from a {rng.choice(['workshop', 'site', 'shop'])} job.",
            length_mm=length, width_mm=width, thickness_mm=thickness, quantity=quantity, grade=grade,
            colour=rng.choice([None, None, "natural", "white", "teak"]) if is_sheet else None,
            finish=rng.choice([None, None, "laminated", "raw"]) if is_sheet else None,
            price=price, delivery_available=seller.offers_delivery and rng.random() < 0.7,
            location=to_point(pin), status="active", is_seeded=True,
            submitted_at=datetime.now(UTC), reviewed_at=datetime.now(UTC), published_at=datetime.now(UTC),
        )
        db.add(row)
        db.flush()
        if images:
            add_image(db, user, "listing_id", row.id, _photo(title, COLOURS[slug]), True)
            report.images += 1
        report.listings += 1


def _craftsman(db: Session, rng: random.Random, user: User, name: str, skills: list[str], years: int,
               area: tuple[str, float, float], cats: dict[str, TemplateCategory], images: bool,
               report: SeedReport) -> CraftsmanProfile:
    pin = _pin(rng, area)
    profile = CraftsmanProfile(
        user_id=user.id, display_name=f"{TAG} {name}", status="approved", city="Multan",
        address_text=f"{area[0]}, Multan", location=to_point(pin), offers_delivery=rng.random() < 0.6,
        bio=f"{NOTE} {years} years of {', '.join(skills[:2])} work.", years_experience=years,
        submitted_at=datetime.now(UTC), reviewed_at=datetime.now(UTC),
    )
    if profile.offers_delivery:
        profile.delivery_radius_km, profile.delivery_base_fee, profile.delivery_fee_per_km = 15, 250, 30
    db.add(profile)
    db.flush()
    for s in skills:
        db.add(CraftsmanSkill(craftsman_id=profile.id, category_id=cats[s].id))
    for i, s in enumerate(skills[:2]):
        item = PortfolioItem(craftsman_id=profile.id, category_id=cats[s].id, status="approved",
                             title=f"{TAG} {cats[s].name} build {i + 1}", description=NOTE)
        db.add(item)
        db.flush()
        if images:
            add_image(db, user, "portfolio_item_id", item.id, _photo(item.title, (120 + 20 * i, 100, 80)), True)
            report.images += 1
        report.portfolio_items += 1
    for t in db.scalars(select(Template).where(Template.category_id.in_([cats[s].id for s in skills]),
                                               Template.status == "published")):
        hours = float(t.est_hours or 2)
        db.add(CraftsmanTemplateRate(craftsman_id=profile.id, template_id=t.id,
                                     labour_fee=_round50(hours * rng.choice([400, 500, 600])), notes=NOTE))
        report.labour_rates += 1
    report.craftsmen += 1
    return profile


def seed(db: Session, images: bool = True) -> SeedReport:
    report = SeedReport()
    report.removed_users = remove_seed(db)
    rng = random.Random(RANDOM_SEED)
    pw = hash_password(_password())
    types = {t.slug: t for t in db.scalars(select(MaterialType))}
    kinds = dict(db.execute(select(MaterialCategory.id, MaterialCategory.kind)).all())
    missing = sorted(set(MATERIALS) - set(types))
    cats = {c.slug: c for c in db.scalars(select(TemplateCategory))}
    missing += sorted({s for _, skills, _ in CRAFTSMEN for s in skills} - set(cats))
    if missing:
        raise SeedError(f"Reference data missing ({', '.join(missing)}). Run alembic upgrade head first.")
    if not db.scalar(select(func.count()).select_from(Template).where(Template.status == "published")):
        report.notes.append("No published templates, so no labour rates were added. "
                            "Run python -m scripts.load_templates first.")

    try:
        seller_profiles: dict[str, tuple[User, SellerProfile]] = {}
        for i, (name, count) in enumerate(zip(SELLERS, LISTINGS_PER_SELLER, strict=True)):
            area = AREAS[i % len(AREAS)]
            user = _user(db, "dual" if name == DUAL[0] else f"seller{i + 1}", name, pw)
            pin = _pin(rng, area)
            delivers = i % 3 != 1
            profile = SellerProfile(
                user_id=user.id, business_name=f"{TAG} {name}", status="approved", city="Multan",
                address_text=f"{area[0]}, Multan", location=to_point(pin), offers_delivery=delivers,
                delivery_radius_km=rng.choice([8, 12, 20]) if delivers else None,
                delivery_base_fee=rng.choice([150, 200, 300]) if delivers else None,
                delivery_fee_per_km=rng.choice([20, 30, 40]) if delivers else None,
                submitted_at=datetime.now(UTC), reviewed_at=datetime.now(UTC),
            )
            db.add(profile)
            db.flush()
            seller_profiles[name] = (user, profile)
            report.sellers += 1
            _listings(db, rng, user, profile, pin, count, types, kinds, images, report)

        by_skill: dict[str, list[tuple[User, CraftsmanProfile]]] = {}
        dual_user, _ = seller_profiles[DUAL[0]]
        crafters = [(_user(db, f"craftsman{i + 1}", name, pw), name, skills, years, AREAS[(i + 3) % len(AREAS)])
                    for i, (name, skills, years) in enumerate(CRAFTSMEN)]
        crafters.append((dual_user, DUAL[1], DUAL[2], DUAL[3], AREAS[7]))
        for user, name, skills, years, area in crafters:
            c = _craftsman(db, rng, user, name, skills, years, area, cats, images, report)
            for s in skills:
                by_skill.setdefault(s, []).append((user, c))
        for title, cat, price, (length, width, height) in PRODUCTS:
            user, c = rng.choice(by_skill[cat])
            p = Product(
                craftsman_id=c.id, category_id=cats[cat].id, title=f"{title}"[:120],
                description=f"{NOTE} Made by {c.display_name.removeprefix(TAG).strip()} from reclaimed material.",
                price=price, quantity=rng.randint(1, 3), length_mm=length, width_mm=width, height_mm=height,
                delivery_available=c.offers_delivery, location=c.location, status="active", is_seeded=True,
                published_at=datetime.now(UTC),
            )
            db.add(p)
            db.flush()
            if images:
                add_image(db, user, "product_id", p.id, _photo(title, (140, 110, 90)), True)
                report.images += 1
            report.products += 1
        db.commit()
    except Exception:
        db.rollback()
        raise
    report.links = refresh_links(db)["links"]  # can-become links for the new listings (4.6)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--remove", action="store_true", help="only remove the seed data")
    ap.add_argument("--no-images", action="store_true", help="skip the generated placeholder photos")
    args = ap.parse_args(argv)

    from app.db.session import SessionLocal

    with SessionLocal() as db:
        try:
            if args.remove:
                print(f"Removed {remove_seed(db)} seeded accounts.")
                return 0
            r = seed(db, images=not args.no_images)
        except SeedError as exc:
            print(exc)
            return 1
    print(f"Removed {r.removed_users} earlier seeded accounts.")
    print(f"Seeded {r.sellers} sellers, {r.craftsmen} craftsmen (one account is both), {r.listings} listings, "
          f"{r.products} products, {r.portfolio_items} portfolio items, {r.labour_rates} labour rates, "
          f"{r.images} images, {r.links} listing-project links.")
    for n in r.notes:
        print(n)
    print(f"Log in as seller1@{DOMAIN}, craftsman1@{DOMAIN} or dual@{DOMAIN}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
