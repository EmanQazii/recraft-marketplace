"""Part generation (task 3.2) and T10: every wall-shelf slider step passes or fails correctly."""

import pytest
from sqlalchemy import select

from app.core.errors import AppError
from app.engine.fit import RowPackerStrategy, Stock, pieces_for
from app.engine.parts import (
    MAX_QUANTITY,
    ParameterDef,
    ParameterError,
    generate_parts,
    part_def,
    resolve_params,
)
from app.models import Template
from app.services.plan_inputs import build_parts, fit_settings, published_template, template_definitions

W = ParameterDef("W", "Width", 400, 800, 1200, 50)
D = ParameterDef("D", "Depth", 150, 200, 300, 25)
DEFS = [W, D]
PARTS = [
    part_def("board", "Shelf board", "sheet-boards", "sheet", ["plywood", "blockboard"], 18, "W", "D", {"W", "D"},
             grain_along_length=True, min_condition="B"),
    part_def("batten", "Wall batten", "sheet-boards", "sheet", ["blockboard", "plywood"], 18, "W - 40", 60,
             {"W", "D"}),
]


def test_defaults_fill_missing_values():
    assert resolve_params(DEFS, None) == {"W": 800, "D": 200}
    assert resolve_params(DEFS, {"D": 225}) == {"W": 800, "D": 225}
    assert resolve_params(DEFS, {"W": 900.0}) == {"W": 900, "D": 200}


@pytest.mark.parametrize(("given", "message"), [
    ({"W": 1250}, "between 400 and 1200"),
    ({"W": 350}, "between 400 and 1200"),
    ({"W": 825}, "steps of 50"),
    ({"D": 160}, "steps of 25"),
    ({"W": 800.5}, "whole number"),
    ({"W": "800"}, "whole number"),
    ({"W": True}, "whole number"),
    ({"H": 10}, "H is not a parameter"),
])
def test_bad_parameters_give_a_clear_error(given, message):
    with pytest.raises(ParameterError) as exc:
        resolve_params(DEFS, given)
    assert any(message in p["message"] for p in exc.value.problems), exc.value.problems
    assert message in str(exc.value)


def test_every_problem_is_reported_at_once():
    with pytest.raises(ParameterError) as exc:
        resolve_params(DEFS, {"W": 1300, "D": 160, "X": 1})
    assert [p["key"] for p in exc.value.problems] == ["X", "W", "D"]
    w = exc.value.problems[1]
    assert (w["min"], w["max"], w["step"], w["value"]) == (400, 1200, 50, 1300)


def test_parts_are_sized_and_multiplied():
    params, parts = generate_parts(DEFS, PARTS, {"W": 1000, "D": 250}, quantity=3)
    assert params == {"W": 1000, "D": 250}
    assert [(p.key, p.length_mm, p.width_mm, p.quantity) for p in parts] == [
        ("board", 1000, 250, 3), ("batten", 960, 60, 3)]
    assert parts[0].grain_along_length and parts[0].min_condition == "B"
    assert parts[0].group_key == parts[1].group_key  # same category, thickness and allowed types (E12)


@pytest.mark.parametrize("quantity", [0, -1, MAX_QUANTITY + 1, 2.0, True, "2"])
def test_quantity_multiplier_bounds(quantity):
    with pytest.raises(ParameterError, match="Quantity"):
        generate_parts(DEFS, PARTS, None, quantity=quantity)


# ---------- T10 ----------

def test_t10_wall_shelf_slider_steps(db, loaded_templates):
    template = published_template(db, "wall-shelf")
    defs, _ = template_definitions(db, template)
    w = next(d for d in defs if d.key == "W")
    assert (w.min, w.max, w.step) == (400, 1200, 50)
    s = fit_settings(db)
    packer = RowPackerStrategy(s.kerf_mm, s.edge_allowance_mm)
    half_sheet = Stock(1220, 610, "B", units=1)  # the fixture's ply18_half

    for value in w.allowed_values():  # 400, 450, ..., 1200: 17 steps, all valid
        params, parts = build_parts(db, template, {"W": value})
        assert params["W"] == value
        board = next(p for p in parts if p.key == "board")
        assert (board.length_mm, board.width_mm) == (value, 200)
        fit = packer.fit(pieces_for(parts), half_sheet)
        assert fit.fits_all and fit.units_used == 1, value
    assert len(w.allowed_values()) == 17

    for value in (350, 375, 425, 1175, 1210, 1250):
        with pytest.raises(AppError) as exc:
            build_parts(db, template, {"W": value})
        assert exc.value.code.code == "INVALID_PARAMETERS" and exc.value.code.status == 422
        assert exc.value.details["problems"][0]["key"] == "W"


def test_repository_templates_build_at_their_defaults(db, loaded_templates):
    for template in db.scalars(select(Template).where(Template.status == "published")):
        _, parts = build_parts(db, template, None)
        assert parts and all(p.length_mm > 0 and p.width_mm > 0 for p in parts), template.slug
        assert all(p.kind in {"sheet", "lumber", "tile", "other"} for p in parts)


def test_fit_settings_come_from_system_settings(db):
    s = fit_settings(db)
    assert (s.kerf_mm, s.edge_allowance_mm, s.breakage_percent, s.thickness_tolerance_mm) == (3, 10, 10.0, 1)
    assert s.strategy("tile").name == "tile_grid_v1" and s.strategy("sheet").name == "row_packer_v1"


def test_unknown_template_is_not_found(db):
    with pytest.raises(AppError) as exc:
        published_template(db, "no-such-template")
    assert exc.value.code.code == "NOT_FOUND"
