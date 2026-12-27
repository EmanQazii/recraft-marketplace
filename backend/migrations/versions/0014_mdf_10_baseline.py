"""Price baseline for 10 mm MDF, so the slim wall cabinet's back panel can be bought new

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-27
"""
import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

SOURCE = "Development estimate, not checked against shop prices"
KEY = "mdf-10-sheet"


def upgrade() -> None:
    # ON CONFLICT: a database where the admin already added this baseline keeps theirs.
    op.execute(sa.text(
        "INSERT INTO price_baseline (key, name, material_type_id, thickness_mm, unit, unit_price, "
        "sheet_length_mm, sheet_width_mm, is_verified, source) "
        "VALUES (:key, 'MDF 10 mm, full sheet 8x4 ft', (SELECT id FROM material_types WHERE slug = 'mdf'), "
        "10, 'sheet', 4000, 2440, 1220, false, :source) ON CONFLICT (key) DO NOTHING"
    ).bindparams(key=KEY, source=SOURCE))


def downgrade() -> None:
    # Only an unverified estimate that nothing refers to is removed.
    op.execute(sa.text(
        "DELETE FROM price_baseline b WHERE b.key = :key AND b.source = :source AND NOT b.is_verified "
        "AND NOT EXISTS (SELECT 1 FROM template_extras e WHERE e.baseline_id = b.id)"
    ).bindparams(key=KEY, source=SOURCE))
