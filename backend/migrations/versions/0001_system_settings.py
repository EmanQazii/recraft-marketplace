"""system_settings table and P1.1 seed values

Revision ID: 0001
Revises:
Create Date: 2026-11-28
"""
import json

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# P1.1: inserted only if missing, so admin edits are never overwritten.
SEED = [
    ("thickness_tolerance_mm", 1, "Thickness match tolerance in mm (D1)"),
    ("max_open_orders_per_buyer", 3, "Max open orders per buyer (O1)"),
    ("noshow_limit", 3, "Expired-after-confirm orders before a buyer is limited to 1 open order (O1)"),
    ("rank_w_savings", 0, "Ranking weight: savings, 0 until the price baseline is validated (E11)"),
    ("rank_w_preference", 40, "Ranking weight: preference fit (E11)"),
    ("rank_w_availability", 35, "Ranking weight: availability (E11)"),
    ("rank_w_distance", 25, "Ranking weight: distance (E11)"),
    ("edge_allowance_mm", 10, "Edge allowance for grade B and C boards in mm (E13)"),
    ("default_kerf_mm", 3, "Saw kerf in mm"),
    ("tile_breakage_allowance_percent", 10, "Extra tiles allowed for breakage, percent"),
    ("fee_revision_hold_hours", 12, "Hours the buyer has to accept a revised fee (O3)"),
    ("order_expiry_placed_hours", 24, "Hours before a placed order expires"),
    ("order_expiry_confirmed_hours", 48, "Hours before a confirmed order expires"),
    ("order_expiry_ready_hours", 48, "Hours before a ready order expires"),
]


def upgrade() -> None:
    op.create_table(
        "system_settings",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column("value", JSONB, nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("key", name="pk_system_settings"),
    )
    stmt = sa.text(
        "INSERT INTO system_settings (key, value, description) "
        "VALUES (:key, CAST(:value AS jsonb), :description) ON CONFLICT (key) DO NOTHING"
    )
    for key, value, desc in SEED:
        op.execute(stmt.bindparams(key=key, value=json.dumps(value), description=desc))


def downgrade() -> None:
    op.drop_table("system_settings")
