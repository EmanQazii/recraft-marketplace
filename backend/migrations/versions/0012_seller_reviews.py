"""seller reviews: buyers rate the seller of a completed material order

A review is about exactly one craftsman or one seller. A material-order review names the seller
and no product; product-order and job reviews keep naming the craftsman.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-26
"""
import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("seller_profiles", sa.Column("rating_avg", sa.Numeric(3, 2), nullable=True))
    op.add_column("seller_profiles", sa.Column("rating_count", sa.Integer, server_default="0", nullable=False))
    op.create_check_constraint(op.f("ck_seller_profiles_rating_count_positive"), "seller_profiles",
                               "rating_count >= 0")

    op.add_column("reviews", sa.Column("seller_id", sa.BigInteger, nullable=True))
    op.create_foreign_key(op.f("fk_reviews_seller_id_seller_profiles"), "reviews", "seller_profiles",
                          ["seller_id"], ["id"], ondelete="RESTRICT")
    op.create_index(op.f("ix_reviews_seller_id"), "reviews", ["seller_id"])
    op.alter_column("reviews", "craftsman_id", existing_type=sa.BigInteger, nullable=True)
    op.create_check_constraint(op.f("ck_reviews_exactly_one_reviewee"), "reviews",
                               "num_nonnulls(craftsman_id, seller_id) = 1")
    op.drop_constraint(op.f("ck_reviews_order_review_has_product"), "reviews")
    op.create_check_constraint(op.f("ck_reviews_order_review_has_product"), "reviews",
                               "order_id IS NULL OR product_id IS NOT NULL OR seller_id IS NOT NULL")


def downgrade() -> None:
    op.execute("DELETE FROM reviews WHERE seller_id IS NOT NULL")
    op.drop_constraint(op.f("ck_reviews_order_review_has_product"), "reviews")
    op.create_check_constraint(op.f("ck_reviews_order_review_has_product"), "reviews",
                               "order_id IS NULL OR product_id IS NOT NULL")
    op.drop_constraint(op.f("ck_reviews_exactly_one_reviewee"), "reviews")
    op.alter_column("reviews", "craftsman_id", existing_type=sa.BigInteger, nullable=False)
    op.drop_index(op.f("ix_reviews_seller_id"), "reviews")
    op.drop_constraint(op.f("fk_reviews_seller_id_seller_profiles"), "reviews")
    op.drop_column("reviews", "seller_id")
    op.drop_constraint(op.f("ck_seller_profiles_rating_count_positive"), "seller_profiles")
    op.drop_column("seller_profiles", "rating_count")
    op.drop_column("seller_profiles", "rating_avg")
