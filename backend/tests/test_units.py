"""Unit conversion service (task 1.3): '3/4 inch gives 19, 8x4 ft gives 2438 x 1219'."""

import pytest

from app.core.errors import AppError
from app.services.units import Size, parse_size, to_mm
from tests.helpers import API


@pytest.mark.parametrize(("value", "unit", "mm"), [
    ("3/4", "in", 19),  # 19.05 -> 19 (D1)
    ("8", "ft", 2438),
    ("4", "ft", 1219),
    (18, "mm", 18),
    (18.4, "mm", 18),
    ("0.5", "mm", 1),  # half rounds up
    ("1 1/2", "in", 38),
    ("2.5", "cm", 25),
    ("1.2", "m", 1200),
    ("18mm", "in", 18),  # a unit in the text wins over the selector
    ("3/4 in", "mm", 19),
    ('3/4"', "mm", 19),
    ("8'", "mm", 2438),
    ("4' 6\"", "mm", 1372),
    ("4 ft 6 in", "mm", 1372),
    ("2 feet", "mm", 610),
])
def test_to_mm(value, unit, mm):
    assert to_mm(value, unit) == mm


@pytest.mark.parametrize("value", ["", "abc", "0", "0.2", "-3", "18 furlongs", "4 6 in", "1/0"])
def test_to_mm_rejects(value):
    with pytest.raises(AppError) as exc:
        to_mm(value, "mm")
    assert exc.value.code.code == "UNIT_PARSE_ERROR"


@pytest.mark.parametrize(("text", "size"), [
    ("8x4 ft", Size(2438, 1219, None)),
    ("8x4 ft, 18mm", Size(2438, 1219, 18)),
    ("4x8 ft, 18mm", Size(2438, 1219, 18)),  # length is always the longer side
    ("2440 x 1220 x 18 mm", Size(2440, 1220, 18)),
    ("8' x 4' x 3/4\"", Size(2438, 1219, 19)),
    ("8 by 4 feet; 3/4 inch", Size(2438, 1219, 19)),
    ("4 ft x 600 mm", Size(1219, 600, None)),
    ("18mm", Size(None, None, 18)),
    ("2440×1220", Size(2440, 1220, None)),
])
def test_parse_size(text, size):
    assert parse_size(text, default_unit="mm") == size


@pytest.mark.parametrize("text", ["", "8x4x3x2 ft", "18mm, 12mm", "8x4 ft, 6x2 ft", "lots of wood"])
def test_parse_size_rejects(text):
    with pytest.raises(AppError) as exc:
        parse_size(text, default_unit="mm")
    assert exc.value.code.code == "UNIT_PARSE_ERROR"


def test_parse_needs_a_unit_somewhere():
    with pytest.raises(AppError):
        parse_size("8x4")
    assert parse_size("8x4", default_unit="ft") == Size(2438, 1219, None)


def test_unit_endpoints(client):
    r = client.post(f"{API}/units/parse", json={"text": "8x4 ft, 18mm"})
    assert r.status_code == 200 and r.json() == {"length_mm": 2438, "width_mm": 1219, "thickness_mm": 18}
    r = client.post(f"{API}/units/convert", json={"value": "3/4", "unit": "in"})
    assert r.json() == {"mm": 19}
    r = client.post(f"{API}/units/parse", json={"text": "plenty"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "UNIT_PARSE_ERROR"
