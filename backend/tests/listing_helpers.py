"""Shared helpers for listing tests; later phases (search, engine, orders) reuse them."""

import io
from urllib.parse import urlparse

from PIL import Image as PILImage
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MaterialType
from tests.helpers import API


def material_type_id(db: Session, slug: str = "plywood") -> int:
    return db.scalar(select(MaterialType.id).where(MaterialType.slug == slug))


def listing_body(db: Session, **over) -> dict:
    body = {"material_type_id": material_type_id(db), "title": "18mm plywood offcut", "length": 1200,
            "width": 600, "thickness": 18, "quantity": 2, "grade": "B", "price": 1100}
    body.update(over)
    return body


def image_bytes(size=(2400, 1200), fmt="JPEG", mode="RGB", color=(180, 140, 90)) -> bytes:
    buf = io.BytesIO()
    PILImage.new(mode, size, color).save(buf, fmt)
    return buf.getvalue()


def create_listing(client, headers, db, **over) -> dict:
    r = client.post(f"{API}/listings", headers=headers, json=listing_body(db, **over))
    assert r.status_code == 201, r.text
    return r.json()


def upload(client, headers, listing_id: int, data: bytes | None = None, is_primary: bool | None = None,
           filename="photo.jpg", content_type="image/jpeg"):
    form = {} if is_primary is None else {"is_primary": str(is_primary).lower()}
    return client.post(f"{API}/listings/{listing_id}/images", headers=headers, data=form,
                       files={"file": (filename, data if data is not None else image_bytes(), content_type)})


def fetch(client, url: str):
    """Fetches a stored file through the app's /media mount."""
    return client.get(urlparse(url).path)


def submitted_listing(client, headers, db, **over) -> dict:
    listing = create_listing(client, headers, db, **over)
    assert upload(client, headers, listing["id"]).status_code == 201
    r = client.post(f"{API}/listings/{listing['id']}/submit", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def active_listing(client, headers, admin_headers, db, **over) -> dict:
    listing = submitted_listing(client, headers, db, **over)
    r = client.post(f"{API}/admin/listings/{listing['id']}/approve", headers=admin_headers)
    assert r.status_code == 200, r.text
    return r.json()["listing"]
