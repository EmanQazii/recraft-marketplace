"""template categories, development price baseline, cover illustration flag

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-28
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

# Reference data, not demo data. Template categories are also the craftsman skill list (C10),
# so the craftsman form needs them from day one. Inserted only if missing.
CATEGORIES = [
    ("shelves", "Shelves", 1),
    ("tables", "Tables", 2),
    ("plant-stands", "Plant stands", 3),
    ("trays", "Trays", 4),
    ("frames", "Frames and wall decor", 5),
    ("storage", "Storage boxes", 6),
    ("tile-crafts", "Tile crafts", 7),
    ("seating", "Seating", 8),
]

# Development estimates for new-purchase prices (E9, 7.3). is_verified stays false and the
# app labels them estimates until an admin enters real shop prices (PUT /admin/price-baselines).
# Admin edits are never overwritten: rows are inserted only if the key is missing.
# (key, name, material type slug, thickness mm, unit, price Rs, standard length mm, width mm)
BASELINE = [
    ("plywood-18-sheet", "Plywood 18 mm, full sheet 8x4 ft", "plywood", 18, "sheet", 7500, 2440, 1220),
    ("plywood-12-sheet", "Plywood 12 mm, full sheet 8x4 ft", "plywood", 12, "sheet", 5800, 2440, 1220),
    ("plywood-6-sheet", "Plywood 6 mm, full sheet 8x4 ft", "plywood", 6, "sheet", 3400, 2440, 1220),
    ("blockboard-18-sheet", "Blockboard 18 mm, full sheet 8x4 ft", "blockboard", 18, "sheet", 8200, 2440, 1220),
    ("mdf-18-sheet", "MDF 18 mm, full sheet 8x4 ft", "mdf", 18, "sheet", 6200, 2440, 1220),
    ("mdf-6-sheet", "MDF 6 mm, full sheet 8x4 ft", "mdf", 6, "sheet", 2600, 2440, 1220),
    ("hardboard-3-sheet", "Hardboard 3 mm, full sheet 8x4 ft", "hardboard", 3, "sheet", 1500, 2440, 1220),
    ("kikar-25-plank", "Kikar plank 25 mm, 8 ft x 6 in", "kikar", 25, "piece", 1900, 2440, 150),
    ("sheesham-25-plank", "Sheesham plank 25 mm, 8 ft x 6 in", "sheesham", 25, "piece", 4800, 2440, 150),
    ("deodar-25-plank", "Deodar plank 25 mm, 8 ft x 6 in", "deodar", 25, "piece", 3300, 2440, 150),
    ("pine-18-plank", "Pine plank 18 mm, 8 ft x 6 in", "pine", 18, "piece", 1600, 2440, 150),
    ("ceramic-tile-8", "Ceramic tile 8 mm, 300 x 300", "ceramic-tile", 8, "piece", 130, 300, 300),
    ("wood-glue", "Wood glue, 250 ml bottle", None, None, "piece", 450, None, None),
    ("screws-pack", "Wood screws, pack of 50", None, None, "pack", 300, None, None),
    ("wall-plugs-pack", "Wall plugs and screws, pack of 10", None, None, "pack", 180, None, None),
    ("shelf-brackets-pair", "Shelf brackets, pair", None, None, "pack", 550, None, None),
    ("hinges-pair", "Cabinet hinges, pair", None, None, "pack", 400, None, None),
    ("sandpaper-pack", "Sandpaper, mixed grit pack", None, None, "pack", 350, None, None),
    ("wood-finish", "Wood oil or varnish, 250 ml", None, None, "piece", 950, None, None),
    ("felt-pads-pack", "Felt pads, pack of 16", None, None, "pack", 250, None, None),
    ("picture-hanger-pack", "Picture hangers and nails, pack", None, None, "pack", 150, None, None),
    ("tile-adhesive-kg", "Tile adhesive", None, None, "kg", 120, None, None),
    ("grout-kg", "Tile grout", None, None, "kg", 200, None, None),
    ("cork-sheet", "Cork backing sheet, 300 x 300", None, None, "piece", 300, None, None),
]
SOURCE = "Development estimate, not checked against shop prices"
PRODUCT_CATEGORIES = ["shelves", "tables", "plant-stands", "trays", "frames", "storage", "tile-crafts", "seating"]


def upgrade() -> None:
    op.add_column("templates", sa.Column("cover_is_illustration", sa.Boolean(), server_default="false",
                                         nullable=False))

    cat = sa.text("INSERT INTO template_categories (slug, name, sort_order) VALUES (:slug, :name, :sort) "
                  "ON CONFLICT (slug) DO NOTHING")
    for slug, name, sort in CATEGORIES:
        op.execute(cat.bindparams(slug=slug, name=name, sort=sort))

    row = sa.text(
        "INSERT INTO price_baseline (key, name, material_type_id, thickness_mm, unit, unit_price, "
        "sheet_length_mm, sheet_width_mm, is_verified, source) "
        "VALUES (:key, :name, (SELECT id FROM material_types WHERE slug = :type), :thick, :unit, :price, "
        ":sl, :sw, false, :source) ON CONFLICT (key) DO NOTHING"
    ).bindparams(sa.bindparam("type", type_=sa.String), sa.bindparam("thick", type_=sa.Integer),
                 sa.bindparam("sl", type_=sa.Integer), sa.bindparam("sw", type_=sa.Integer))
    for key, name, type_slug, thick, unit, price, sl, sw in BASELINE:
        op.execute(row.bindparams(key=key, name=name, type=type_slug, thick=thick, unit=unit, price=price,
                                  sl=sl, sw=sw, source=SOURCE))

    # Finished products may use every category (C20) unless the admin has already narrowed it.
    op.execute(sa.text(
        "UPDATE system_settings SET value = CAST(:v AS jsonb) "
        "WHERE key = 'product_category_whitelist' AND value = '[]'::jsonb"
    ).bindparams(v=json.dumps(PRODUCT_CATEGORIES)))


def downgrade() -> None:
    op.execute(sa.text(
        "UPDATE system_settings SET value = '[]'::jsonb "
        "WHERE key = 'product_category_whitelist' AND value = CAST(:v AS jsonb)"
    ).bindparams(v=json.dumps(PRODUCT_CATEGORIES)))
    # Only rows nothing refers to are removed.
    op.execute(sa.text(
        "DELETE FROM price_baseline b WHERE b.key = ANY(:k) AND b.source = :source AND NOT b.is_verified "
        "AND NOT EXISTS (SELECT 1 FROM template_extras e WHERE e.baseline_id = b.id)"
    ).bindparams(k=[b[0] for b in BASELINE], source=SOURCE))
    op.execute(sa.text(
        "DELETE FROM template_categories c WHERE c.slug = ANY(:s) "
        "AND NOT EXISTS (SELECT 1 FROM templates t WHERE t.category_id = c.id) "
        "AND NOT EXISTS (SELECT 1 FROM craftsman_skills k WHERE k.category_id = c.id) "
        "AND NOT EXISTS (SELECT 1 FROM products p WHERE p.category_id = c.id)"
    ).bindparams(s=[c[0] for c in CATEGORIES]))
    op.drop_column("templates", "cover_is_illustration")
