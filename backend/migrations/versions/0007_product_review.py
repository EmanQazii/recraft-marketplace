"""product review columns

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-28
"""
import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Products follow the listing review flow (UC-06, UC-11): the admin queue is ordered by
    # submission, and each decision records who made it and when.
    op.add_column("products", sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("products", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("products", sa.Column("reviewed_by", sa.BigInteger(), nullable=True))
    op.create_foreign_key(op.f("fk_products_reviewed_by_users"), "products", "users",
                          ["reviewed_by"], ["id"], ondelete="SET NULL")
    op.create_index("ix_products_status_submitted", "products", ["status", "submitted_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_products_status_submitted", table_name="products")
    op.drop_constraint(op.f("fk_products_reviewed_by_users"), "products", type_="foreignkey")
    op.drop_column("products", "reviewed_by")
    op.drop_column("products", "reviewed_at")
    op.drop_column("products", "submitted_at")
