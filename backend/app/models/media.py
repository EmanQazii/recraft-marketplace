"""Media group: one shared images table (DB3, DB4). Files live in object storage; the
database stores only the storage keys and metadata."""

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, exactly_one, pk

OWNERS = ("listing_id", "product_id", "portfolio_item_id", "request_id")


def _one_primary(owner: str) -> Index:
    return Index(
        f"uq_images_primary_{owner}", owner, unique=True,
        postgresql_where=text(f"is_primary AND {owner} IS NOT NULL"),
    )


class Image(CreatedAtMixin, Base):
    __tablename__ = "images"
    __table_args__ = (
        exactly_one(*OWNERS, name="exactly_one_owner"),
        CheckConstraint("size_bytes > 0 AND width > 0 AND height > 0", name="metadata_positive"),
        *(_one_primary(o) for o in OWNERS),
    )

    id: Mapped[int] = pk()
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    portfolio_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("portfolio_items.id", ondelete="CASCADE"), index=True
    )
    request_id: Mapped[int | None] = mapped_column(
        ForeignKey("service_requests.id", ondelete="CASCADE"), index=True
    )
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    storage_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    thumb_key: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
