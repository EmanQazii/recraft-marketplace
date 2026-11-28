"""listing review columns and material reference data

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-28
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

# Reference data, not demo data: the listing form needs material types from day one. Kinds
# drive the fit strategy (sheet vs tile). Densities are typical values in kg/m3 for the weight
# formula (O6); sellers can override weight per listing. Inserted only if missing.
CATEGORIES = [
    ("sheet-boards", "Sheet boards", "sheet", 1),
    ("solid-wood", "Solid wood", "lumber", 2),
    ("tiles", "Tiles", "tile", 3),
    ("other", "Other", "other", 4),
]
TYPES = [
    ("sheet-boards", "plywood", "Plywood", 600, True),
    ("sheet-boards", "blockboard", "Blockboard", 550, True),
    ("sheet-boards", "mdf", "MDF", 750, False),
    ("sheet-boards", "particle-board", "Particle board (chipboard)", 650, False),
    ("sheet-boards", "hardboard", "Hardboard", 900, False),
    ("solid-wood", "kikar", "Kikar (acacia)", 800, True),
    ("solid-wood", "sheesham", "Sheesham (rosewood)", 770, True),
    ("solid-wood", "deodar", "Deodar (cedar)", 560, True),
    ("solid-wood", "pine", "Pine", 500, True),
    ("solid-wood", "mango-wood", "Mango wood", 650, True),
    ("tiles", "ceramic-tile", "Ceramic tile", 2000, False),
    ("tiles", "porcelain-tile", "Porcelain tile", 2400, False),
    ("tiles", "marble-tile", "Marble tile", 2700, False),
    ("other", "other-material", "Other material", None, False),
]


def upgrade() -> None:
    op.add_column("listings", sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("listings", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("listings", sa.Column("reviewed_by", sa.BigInteger(), nullable=True))
    op.create_foreign_key(op.f("fk_listings_reviewed_by_users"), "listings", "users", ["reviewed_by"], ["id"],
                          ondelete="SET NULL")
    op.create_index("ix_listings_status_submitted", "listings", ["status", "submitted_at"], unique=False)

    cat = sa.text("INSERT INTO material_categories (slug, name, kind, sort_order) "
                  "VALUES (:slug, :name, :kind, :sort) ON CONFLICT (slug) DO NOTHING")
    for slug, name, kind, sort in CATEGORIES:
        op.execute(cat.bindparams(slug=slug, name=name, kind=kind, sort=sort))
    typ = sa.text(
        "INSERT INTO material_types (category_id, slug, name, density_kg_m3, has_grain) "
        "SELECT id, :slug, :name, :density, :grain FROM material_categories WHERE slug = :cat "
        "ON CONFLICT (slug) DO NOTHING"
    )
    for cat_slug, slug, name, density, grain in TYPES:
        op.execute(typ.bindparams(sa.bindparam("density", type_=sa.Integer), cat=cat_slug, slug=slug, name=name,
                                  density=density, grain=grain))


def downgrade() -> None:
    # Only unused reference rows are removed; rows that listings or templates use stay.
    op.execute(sa.text(
        "DELETE FROM material_types mt WHERE mt.slug = ANY(:s) "
        "AND NOT EXISTS (SELECT 1 FROM listings l WHERE l.material_type_id = mt.id)"
    ).bindparams(s=[t[1] for t in TYPES]))
    op.execute(sa.text(
        "DELETE FROM material_categories mc WHERE mc.slug = ANY(:s) "
        "AND NOT EXISTS (SELECT 1 FROM material_types mt WHERE mt.category_id = mc.id) "
        "AND NOT EXISTS (SELECT 1 FROM template_parts tp WHERE tp.material_category_id = mc.id)"
    ).bindparams(s=[c[0] for c in CATEGORIES]))
    op.drop_index("ix_listings_status_submitted", table_name="listings")
    op.drop_constraint(op.f("fk_listings_reviewed_by_users"), "listings", type_="foreignkey")
    op.drop_column("listings", "reviewed_by")
    op.drop_column("listings", "reviewed_at")
    op.drop_column("listings", "submitted_at")
