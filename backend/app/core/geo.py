"""Location pins as PostGIS geography(Point, 4326) (DB5). The API always speaks lat/lng."""

import math

from geoalchemy2 import Geometry
from geoalchemy2.elements import WKTElement
from pydantic import BaseModel, Field
from sqlalchemy import cast, func


class Pin(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


def to_point(pin: Pin | None) -> WKTElement | None:
    if pin is None:
        return None
    return WKTElement(f"POINT({pin.lng} {pin.lat})", srid=4326)  # WKT order is lng lat


def lat_lng(column):
    """Select expressions (lat, lng) for a geography column, for use in queries."""
    geom = cast(column, Geometry)
    return func.ST_Y(geom).label("lat"), func.ST_X(geom).label("lng")


def pin_or_none(lat: float | None, lng: float | None) -> Pin | None:
    return None if lat is None or lng is None else Pin(lat=lat, lng=lng)


EARTH_RADIUS_KM = 6371.0088


def haversine_km(a: Pin, b: Pin) -> float:
    """Straight-line distance in km (O4). Always shown as an estimate, never a road distance."""
    lat1, lat2 = math.radians(a.lat), math.radians(b.lat)
    dlat, dlng = lat2 - lat1, math.radians(b.lng - a.lng)
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(h)))
