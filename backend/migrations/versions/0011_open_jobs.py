"""public jobs: a request posted to every craftsman nearby instead of up to 3 invited ones

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-15
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

# Inserted only if missing, so admin edits survive.
SEED = [
    ("open_job_radius_km", 50, "Craftsmen within this distance of a public job's delivery pin can see and quote it"),
    ("open_job_days", 7, "Days a public job stays on the job board"),
    ("open_job_max_quotes", 10, "A public job leaves the job board once it has this many quotes"),
]


def upgrade() -> None:
    op.add_column("service_requests", sa.Column("visibility", sa.String(10), server_default="direct",
                                                nullable=False))
    op.add_column("service_requests", sa.Column("open_until", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(op.f("ck_service_requests_visibility"), "service_requests",
                               "visibility IN ('direct', 'open')")
    op.create_check_constraint(op.f("ck_service_requests_open_until"), "service_requests",
                               "visibility = 'direct' OR open_until IS NOT NULL")
    op.create_index("ix_service_requests_board", "service_requests", ["visibility", "status", "open_until"])
    op.create_table(
        "request_hides",
        sa.Column("request_id", sa.BigInteger, nullable=False),
        sa.Column("craftsman_id", sa.BigInteger, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["request_id"], ["service_requests.id"], ondelete="CASCADE",
                                name=op.f("fk_request_hides_request_id_service_requests")),
        sa.ForeignKeyConstraint(["craftsman_id"], ["craftsman_profiles.id"], ondelete="CASCADE",
                                name=op.f("fk_request_hides_craftsman_id_craftsman_profiles")),
        sa.PrimaryKeyConstraint("request_id", "craftsman_id", name=op.f("pk_request_hides")),
    )
    stmt = sa.text(
        "INSERT INTO system_settings (key, value, description) "
        "VALUES (:key, CAST(:value AS jsonb), :description) ON CONFLICT (key) DO NOTHING"
    )
    for key, value, desc in SEED:
        op.execute(stmt.bindparams(key=key, value=json.dumps(value), description=desc))


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM system_settings WHERE key = ANY(:keys)").bindparams(keys=[k for k, _, _ in SEED]))
    op.drop_table("request_hides")
    op.drop_index("ix_service_requests_board", "service_requests")
    op.drop_constraint(op.f("ck_service_requests_open_until"), "service_requests")
    op.drop_constraint(op.f("ck_service_requests_visibility"), "service_requests")
    op.drop_column("service_requests", "open_until")
    op.drop_column("service_requests", "visibility")
