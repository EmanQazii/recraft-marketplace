"""Saved items (task 4.11, module 5): materials, projects, products and craftsmen."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.enums import SAVED_ITEM_TYPES
from app.schemas.common import Page

SavedType = Literal[SAVED_ITEM_TYPES]  # type: ignore[valid-type]
MAX_SAVED = 500


class SavedItemOut(BaseModel):
    """One saved item with enough to draw a card. An item that is no longer public stays in the
    list with available=false, so the user sees why it is gone, and can remove it."""

    item_type: SavedType = Field(description="listing (a material), template (a project), product or craftsman")
    item_id: int
    saved_at: datetime
    available: bool = Field(description="Public and, for listings and products, in stock")
    title: str | None = Field(description="Null when the item no longer exists")
    subtitle: str | None = Field(description="The seller, craftsman, category or city")
    price: int | None = Field(description="Rupees, for listings and products")
    image_url: str | None = Field(description="A thumbnail")
    slug: str | None = Field(default=None, description="Templates only: the project page is /projects/{slug}")


class SavedIdsOut(BaseModel):
    """Every saved id by type, so the client can fill in the save icons on any screen."""

    listing: list[int]
    template: list[int]
    product: list[int]
    craftsman: list[int]


SavedPage = Page[SavedItemOut]
