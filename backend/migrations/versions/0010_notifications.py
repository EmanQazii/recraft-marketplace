"""quote expiry reminder for notifications (task 6.6)

Revision ID: 0010
Revises: 0009
Create Date: 2026-11-29
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

# Inserted only if missing, so admin edits survive.
SEED = [
    ("quote_expiry_reminder_hours", 24,
     "Hours before a quote's validity ends when the customer is reminded to decide (module 14)"),
]


def upgrade() -> None:
    op.add_column("quotes", sa.Column("expiry_reminder_sent_at", sa.DateTime(timezone=True), nullable=True))
    stmt = sa.text(
        "INSERT INTO system_settings (key, value, description) "
        "VALUES (:key, CAST(:value AS jsonb), :description) ON CONFLICT (key) DO NOTHING"
    )
    for key, value, desc in SEED:
        op.execute(stmt.bindparams(key=key, value=json.dumps(value), description=desc))


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM system_settings WHERE key = ANY(:keys)").bindparams(keys=[k for k, _, _ in SEED]))
    op.drop_column("quotes", "expiry_reminder_sent_at")
