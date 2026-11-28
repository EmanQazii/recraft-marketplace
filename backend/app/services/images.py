"""Image upload for every owner type (task 1.5, DB3, DB4). Listings use it now; products,
portfolio items and job requests reuse it in later phases by passing a different owner column.

On upload the file is opened with Pillow (the declared content type is not trusted), turned
upright from its EXIF orientation, stripped of metadata (EXIF can carry the GPS position of a
seller's home), resized to a main image and a thumbnail, and written as JPEG through the
StorageBackend. Only keys and metadata go in the images table.
"""

import io
import uuid
from dataclasses import dataclass
from typing import Literal

from PIL import Image as PILImage
from PIL import ImageOps, UnidentifiedImageError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.storage import get_storage
from app.models import Image, User
from app.schemas.images import ImageOut

Owner = Literal["listing_id", "product_id", "portfolio_item_id", "request_id"]
_FOLDER = {"listing_id": "listings", "product_id": "products", "portfolio_item_id": "portfolio",
           "request_id": "requests"}
ALLOWED_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
MAX_PIXELS = 40_000_000  # refuses decompression bombs long before memory runs out
JPEG_QUALITY = 85


@dataclass(frozen=True)
class Processed:
    main: bytes
    thumb: bytes
    width: int
    height: int


def _jpeg(img: PILImage.Image, longest: int) -> tuple[bytes, int, int]:
    img = img.copy()
    img.thumbnail((longest, longest), PILImage.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
    return buf.getvalue(), img.width, img.height


def process(data: bytes) -> Processed:
    s = get_settings()
    if len(data) > s.image_max_upload_mb * 1024 * 1024:
        raise AppError("IMAGE_TOO_LARGE", details={"max_mb": s.image_max_upload_mb})
    if not data:
        raise AppError("IMAGE_INVALID", details={"reason": "The file is empty."})
    try:
        img = PILImage.open(io.BytesIO(data))
        if img.format not in ALLOWED_FORMATS:
            raise AppError("IMAGE_INVALID", details={"reason": "Use a JPEG, PNG or WebP photo.",
                                                     "allowed": sorted(ALLOWED_FORMATS.values())})
        if img.width * img.height > MAX_PIXELS:
            raise AppError("IMAGE_INVALID", details={"reason": "The image has too many pixels."})
        img.load()
    except AppError:
        raise
    except (UnidentifiedImageError, OSError, PILImage.DecompressionBombError, ValueError) as exc:
        raise AppError("IMAGE_INVALID", details={"reason": "The file is not a readable image."}) from exc

    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        flat = PILImage.new("RGB", img.size, (255, 255, 255))  # transparent areas become white
        flat.paste(img, mask=img.getchannel("A"))
        img = flat
    elif img.mode != "RGB":
        img = img.convert("RGB")
    main, w, h = _jpeg(img, s.image_max_px)
    thumb, _, _ = _jpeg(img, s.image_thumb_px)
    return Processed(main=main, thumb=thumb, width=w, height=h)


def to_out(img: Image) -> ImageOut:
    storage = get_storage()
    return ImageOut(id=img.id, url=storage.url(img.storage_key), thumb_url=storage.url(img.thumb_key),
                    width=img.width, height=img.height, size_bytes=img.size_bytes,
                    content_type=img.content_type, is_primary=img.is_primary, sort_order=img.sort_order)


def images_for(db: Session, owner: Owner, owner_id: int) -> list[Image]:
    col = getattr(Image, owner)
    return list(db.scalars(select(Image).where(col == owner_id).order_by(Image.sort_order, Image.id)))


def count_for(db: Session, owner: Owner, owner_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Image).where(getattr(Image, owner) == owner_id))


def add_image(db: Session, user: User, owner: Owner, owner_id: int, data: bytes,
              is_primary: bool | None) -> Image:
    """The caller has locked the owner row and checks ownership. Not committed here.

    is_primary: True asks for primary and fails if another image already is; None makes the
    first image primary; False never does. A second primary is rejected (1.5).
    """
    existing = images_for(db, owner, owner_id)
    limit = get_settings().image_max_per_item
    if len(existing) >= limit:
        raise AppError("IMAGE_LIMIT_REACHED", details={"max": limit})
    has_primary = any(i.is_primary for i in existing)
    if is_primary and has_primary:
        raise AppError("PRIMARY_IMAGE_EXISTS")
    primary = bool(is_primary) or (is_primary is None and not has_primary)

    processed = process(data)
    stem = f"{_FOLDER[owner]}/{owner_id}/{uuid.uuid4().hex}"
    row = Image(**{owner: owner_id}, uploaded_by=user.id, storage_key=f"{stem}.jpg",
                thumb_key=f"{stem}_thumb.jpg", content_type="image/jpeg", size_bytes=len(processed.main),
                width=processed.width, height=processed.height, is_primary=primary,
                sort_order=max((i.sort_order for i in existing), default=-1) + 1)
    storage = get_storage()
    storage.put(row.storage_key, processed.main, "image/jpeg")
    storage.put(row.thumb_key, processed.thumb, "image/jpeg")
    db.add(row)
    try:
        db.flush()
    except IntegrityError as exc:  # a parallel upload took the primary slot
        db.rollback()
        discard_files(row)
        raise AppError("PRIMARY_IMAGE_EXISTS") from exc
    return row


def get_image(db: Session, owner: Owner, owner_id: int, image_id: int) -> Image:
    img = db.get(Image, image_id)
    if img is None or getattr(img, owner) != owner_id:
        raise AppError("NOT_FOUND", details={"image_id": image_id})
    return img


def set_primary(db: Session, owner: Owner, owner_id: int, image_id: int) -> Image:
    img = get_image(db, owner, owner_id, image_id)
    for other in images_for(db, owner, owner_id):
        if other.is_primary and other.id != img.id:
            other.is_primary = False
    db.flush()  # clear the old primary before the unique index sees the new one
    img.is_primary = True
    db.flush()
    return img


def remove_image(db: Session, owner: Owner, owner_id: int, image_id: int) -> Image:
    """Deletes the row; if it was primary, the next image becomes primary. Files are removed
    by the caller after commit (discard_files), so a failed commit never loses a photo."""
    img = get_image(db, owner, owner_id, image_id)
    was_primary = img.is_primary
    db.delete(img)
    db.flush()
    if was_primary:
        rest = images_for(db, owner, owner_id)
        if rest:
            rest[0].is_primary = True
            db.flush()
    return img


def discard_files(img: Image) -> None:
    storage = get_storage()
    for key in (img.storage_key, img.thumb_key):
        try:
            storage.delete(key)
        except Exception:  # noqa: BLE001 - a leftover file is harmless; a failed request is not
            pass
