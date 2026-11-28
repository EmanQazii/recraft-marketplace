"""portfolio item review columns

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-28
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The owner sees why an item was rejected, edits it and it goes back to review (UC-06).
    op.add_column("portfolio_items", sa.Column("rejection_reason", sa.Text(), nullable=True))
    op.add_column("portfolio_items", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("portfolio_items", sa.Column("reviewed_by", sa.BigInteger(), nullable=True))
    op.create_foreign_key(op.f("fk_portfolio_items_reviewed_by_users"), "portfolio_items", "users",
                          ["reviewed_by"], ["id"], ondelete="SET NULL")
    op.create_index("ix_portfolio_items_status_updated", "portfolio_items", ["status", "updated_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_portfolio_items_status_updated", table_name="portfolio_items")
    op.drop_constraint(op.f("fk_portfolio_items_reviewed_by_users"), "portfolio_items", type_="foreignkey")
    op.drop_column("portfolio_items", "reviewed_by")
    op.drop_column("portfolio_items", "reviewed_at")
    op.drop_column("portfolio_items", "rejection_reason")
