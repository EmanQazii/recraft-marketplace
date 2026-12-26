"""ReCraft commission: the commission_percent setting and the rate each order and job keeps

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-26
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

# The business plan's "small commission on completed orders and jobs (around 5%)". Payment
# happens outside the app, so this is what providers owe ReCraft; the reports add it up.
SEED = [
    ("commission_percent", 5.0,
     "ReCraft commission in percent: of a completed order's item total (not its delivery fee) and of a "
     "completed job's labour fee. Each new order and job keeps the rate it was created with"),
]


def upgrade() -> None:
    stmt = sa.text(
        "INSERT INTO system_settings (key, value, description) "
        "VALUES (:key, CAST(:value AS jsonb), :description) ON CONFLICT (key) DO NOTHING"
    )
    for key, value, desc in SEED:
        op.execute(stmt.bindparams(key=key, value=json.dumps(value), description=desc))
    for table in ("orders", "jobs"):
        op.add_column(table, sa.Column("commission_percent", sa.Numeric(5, 2), server_default="0", nullable=False))
        op.create_check_constraint(
            op.f(f"ck_{table}_commission_percent_range"), table, "commission_percent >= 0 AND commission_percent <= 100"
        )
        # Rows made before this migration take the rate that is in force now.
        op.execute(sa.text(
            f"UPDATE {table} SET commission_percent = "
            "(SELECT (value #>> '{}')::numeric FROM system_settings WHERE key = 'commission_percent')"
        ))
    # Reports filter by when things happened.
    op.create_index(op.f("ix_orders_created_at"), "orders", ["created_at"])
    op.create_index(op.f("ix_orders_completed_at"), "orders", ["completed_at"])
    op.create_index(op.f("ix_jobs_completed_at"), "jobs", ["completed_at"])


def downgrade() -> None:
    op.drop_index(op.f("ix_jobs_completed_at"), table_name="jobs")
    op.drop_index(op.f("ix_orders_completed_at"), table_name="orders")
    op.drop_index(op.f("ix_orders_created_at"), table_name="orders")
    for table in ("orders", "jobs"):
        op.drop_constraint(op.f(f"ck_{table}_commission_percent_range"), table, type_="check")
        op.drop_column(table, "commission_percent")
    op.execute(sa.text("DELETE FROM system_settings WHERE key = ANY(:keys)").bindparams(keys=[k for k, _, _ in SEED]))
