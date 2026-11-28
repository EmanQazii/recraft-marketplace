from pydantic import BaseModel, Field


class ImageOut(BaseModel):
    """Shared by listings, products, portfolio items and job requests (DB4)."""

    id: int
    url: str = Field(description="Main image, longest side at most IMAGE_MAX_PX (1600)")
    thumb_url: str = Field(description="Thumbnail, longest side at most IMAGE_THUMB_PX (400)")
    width: int
    height: int
    size_bytes: int
    content_type: str
    is_primary: bool
    sort_order: int
