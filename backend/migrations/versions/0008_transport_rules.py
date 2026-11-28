"""transport fee rules and the dispute queue index

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-29
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

# Task 5.3 (C26, O6): the platform-arranged fee formula reads these. Inserted only if missing,
# so admin edits survive. Classes are tried in order; the first whose limits fit is used,
# and the last has no limits so every load has a vehicle.
TRANSPORT_CLASSES = [
    {"class": "motorbike", "max_kg": 30, "max_length_mm": 1200, "base_fee": 150, "per_km": 20},
    {"class": "loader_rickshaw", "max_kg": 500, "max_length_mm": 2500, "base_fee": 400, "per_km": 35},
    {"class": "pickup", "max_kg": 1500, "max_length_mm": 3700, "base_fee": 1200, "per_km": 60},
    {"class": "truck", "max_kg": None, "max_length_mm": None, "base_fee": 3500, "per_km": 120},
]
SEED = [
    ("transport_classes", TRANSPORT_CLASSES,
     "Vehicle classes for platform-arranged transport, smallest first: weight and length limits, "
     "base fee and fee per km (O6)"),
    ("transport_loading_fee_per_100kg", 100, "Loading surcharge for every started 100 kg above the first 100 kg"),
    ("transport_long_distance_km", 25, "Straight-line km above which the long-distance surcharge applies"),
    ("transport_long_distance_percent", 20, "Long-distance surcharge, percent of the base and distance fee"),
    ("transport_fee_round_to", 10, "Suggested transport fees are rounded to this many rupees"),
]


def upgrade() -> None:
    stmt = sa.text(
        "INSERT INTO system_settings (key, value, description) "
        "VALUES (:key, CAST(:value AS jsonb), :description) ON CONFLICT (key) DO NOTHING"
    )
    for key, value, desc in SEED:
        op.execute(stmt.bindparams(key=key, value=json.dumps(value), description=desc))
    # The admin dispute queue lists open disputes oldest first (5.10).
    op.create_index("ix_disputes_status_created", "disputes", ["status", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_disputes_status_created", table_name="disputes")
    op.execute(sa.text("DELETE FROM system_settings WHERE key = ANY(:keys)").bindparams(keys=[k for k, _, _ in SEED]))
