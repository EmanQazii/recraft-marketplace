"""Engine cases T1 to T9 (section 10) on the fixed fixture (task 1.6), plus candidate
selection (task 3.4).

Every case passes the fixture listing ids as the candidate pool, so other listings in the
test database never change the expected values. Changes made inside a test (sold out,
paused, suspended) are only flushed, and the db fixture rolls them back.
"""

import pytest
from sqlalchemy import select

from app.core.geo import Pin
from app.engine.naive import naive_feasible, naive_units
from app.engine.parts import PartRequirement
from app.models import Listing, SellerProfile
from app.schemas.plans import PlanResult, PlanResultWithSavings, plan_result
from app.services.plan_inputs import build_parts, fit_settings, published_template
from app.services.planner import candidate_listings, plan_for, savings_visible
from tests.actors import PIN

DEST = Pin(**PIN)
SHELF = {"W": 800, "D": 200}
EXTRAS = 90 + 75 + 88  # half a pack of wall plugs, a quarter of the screws and of the sandpaper (dev baseline)


@pytest.fixture
def fx(db, loaded_templates, engine_listings):
    return engine_listings


def shelf(db, fx, keys=None, quantity=1, params=None, **kw):
    ids = list(fx.values()) if keys is None else [fx[k] for k in keys]
    kw.setdefault("destination", DEST)
    _, outcome = plan_for(db, "wall-shelf", params or SHELF, quantity, listing_ids=ids, **kw)
    return outcome


def used(outcome, fx) -> dict[str, int]:
    names = {v: k for k, v in fx.items()}
    return {names[s.candidate.listing_id]: s.units for s in outcome.choice.sources}


def missing_parts(outcome) -> dict[str, int]:
    out: dict[str, int] = {}
    for g in outcome.choice.groups:
        for n in g.new_lines:
            for p in n.pieces:
                out[p.part_key] = out.get(p.part_key, 0) + 1
    return out


def shelf_parts(db, quantity=1, params=None):
    return build_parts(db, published_template(db, "wall-shelf"), params or SHELF, quantity)[1]


# ---------- T1 to T9 ----------

def test_t1_shelf_w800_d200_x1(db, fx):
    o = shelf(db, fx)
    assert o.verdict == "feasible" and not o.over_budget
    assert used(o, fx) == {"ply18_half": 1}  # 1 half-sheet beats the 1,400 blockboard sheet
    assert (o.costs.material, o.costs.missing, o.costs.extras, o.costs.delivery) == (1100, 0, EXTRAS, 200)
    assert o.costs.total == 1100 + EXTRAS + 200 and o.seller_count == 1
    # Full-sheet baseline checked separately (7.3): one new 2440 x 1220 sheet plus the same extras.
    assert o.savings.new_equivalent_cost == 7500 + EXTRAS
    assert o.savings.savings_amount == o.savings.new_equivalent_cost - (1100 + EXTRAS)  # delivery excluded (7.4)
    # ... and no savings claim while savings_verified is false (DB9).
    assert savings_visible(db) is False
    body = plan_result(published_template(db, "wall-shelf"), o, show_savings=False).model_dump()
    assert type(plan_result(published_template(db, "wall-shelf"), o, show_savings=False)) is PlanResult
    assert "savings" not in body and "new_equivalent_cost" not in str(body)
    assert not any("saving" in r.lower() for r in o.reasons)


def test_t2_x6_needs_three_sheets_where_the_area_check_says_two(db, fx):
    o = shelf(db, fx, quantity=6)
    assert o.verdict == "feasible"
    assert used(o, fx) == {"ply18_half": 3} and o.costs.material == 3300
    assert o.costs.per_unit == round(o.costs.total / 6)
    assert naive_units(shelf_parts(db, 6), 1220, 610) == 2  # naive area check: wrong


def test_t3_x11_two_sellers_with_blockboard_substitution(db, fx):
    o = shelf(db, fx, quantity=11)
    assert o.verdict == "feasible" and o.seller_count == 2
    assert used(o, fx) == {"ply18_half": 5, "block18": 1}  # blockboard allowed by the template (E12)
    assert o.costs.material == 5 * 1100 + 1400
    assert o.three_seller is None


def test_t4_x30_stock_covers_fewer_units_and_the_rest_is_priced_new(db, fx):
    o = shelf(db, fx, quantity=30)
    assert o.verdict == "possible_with_extras"
    assert o.choice.sources and o.costs.missing > 0
    assert sum(missing_parts(o).values()) + sum(sum(s.placed.values()) for s in o.choice.sources) == 60
    for s in o.choice.sources:
        assert s.units <= s.candidate.quantity
    assert o.seller_count <= 2
    assert o.costs.total == o.costs.material + o.costs.missing + o.costs.extras + o.costs.delivery


def test_t5_only_grade_c_plywood(db, fx):
    o = shelf(db, fx, keys=["ply18_small"])
    assert o.verdict == "possible_with_extras"  # the board needs grade B or better
    assert any("Shelf board: no active listing" in r and "grade B or better" in r for r in o.reasons)
    # The grade C sheet could cut the batten, but the new sheet bought for the board holds the
    # batten too, so using the offcut would only add Rs 1,100 (E1: lowest landed cost).
    assert not o.choice.sources and missing_parts(o) == {"board": 1, "batten": 1}
    assert o.costs.missing == 7500
    # The board is never cut from grade C stock, whatever the price.
    assert all(s.placed.get("board", 0) == 0 for s in o.choice.sources)
    small = db.get(Listing, fx["ply18_small"])
    assert naive_feasible(shelf_parts(db), [small])  # naive says feasible


def test_t6_only_12mm_plywood_is_a_thickness_mismatch(db, fx):
    o = shelf(db, fx, keys=["ply12_half"])
    assert o.verdict == "possible_with_extras" and not o.choice.sources
    assert missing_parts(o) == {"board": 1, "batten": 1}
    assert any("Shelf board: no active listing" in r and "18 mm (±1)" in r for r in o.reasons)
    assert naive_feasible(shelf_parts(db), [db.get(Listing, fx["ply12_half"])])  # naive says feasible


def test_t7_w1200_d300_on_1200_x_590_usable_fits_with_zero_slack(db, fx):
    o = shelf(db, fx, keys=["ply18_half"], params={"W": 1200, "D": 300})
    assert o.verdict == "feasible" and used(o, fx) == {"ply18_half": 1}
    fit = o.choice.sources[0].fit
    assert (fit.usable_length_mm, fit.usable_width_mm) == (1200, 590)
    board = next(p for p in fit.layouts[0].placements if p.part_key == "board")
    assert (board.x, board.length_mm, board.rotated) == (0, 1200, False)


def test_t8_budget_1000_on_t1_is_feasible_and_over_budget(db, fx):
    o = shelf(db, fx, budget=1000)
    assert o.verdict == "feasible" and o.over_budget is True
    assert any("over your budget of Rs 1,000" in r for r in o.reasons)
    assert shelf(db, fx, budget=10_000).over_budget is False


def test_t9_only_listing_sold_out_is_excluded_and_the_part_priced_new(db, fx):
    db.get(Listing, fx["ply18_half"]).quantity = 0
    db.flush()
    o = shelf(db, fx, keys=["ply18_half"])
    assert fx["ply18_half"] not in o.listing_ids and not o.choice.sources
    assert o.verdict == "possible_with_extras" and missing_parts(o) == {"board": 1, "batten": 1}
    assert o.costs.missing == 7500  # one new 18 mm plywood sheet


# ---------- other pipeline rules ----------

def test_invalid_parameters_are_not_feasible_with_the_problems(db, fx):
    o = shelf(db, fx, params={"W": 1250})
    assert o.verdict == "not_feasible" and o.choice is None and o.costs.total == 0
    assert o.problems[0]["key"] == "W" and "between 400 and 1200" in o.reasons[1]
    out = plan_result(published_template(db, "wall-shelf"), o, show_savings=False)
    assert out.verdict == "not_feasible" and out.sources == [] and out.problems


def test_no_destination_pin_skips_delivery_with_a_reason(db, fx):
    o = shelf(db, fx, destination=None)
    assert o.costs.delivery == 0 and o.choice.deliveries[0].method == "not_estimated"
    assert any("no destination pin" in r for r in o.reasons)


def test_savings_are_shown_only_when_verified(db, fx):
    from app.models import SystemSetting

    o = shelf(db, fx)
    db.get(SystemSetting, "savings_verified").value = True
    db.flush()
    assert savings_visible(db) is True
    out = plan_result(published_template(db, "wall-shelf"), o, show_savings=savings_visible(db))
    assert isinstance(out, PlanResultWithSavings)
    assert out.savings.new_equivalent_cost == 7500 + EXTRAS


def test_plan_result_contract(db, fx):
    o = shelf(db, fx, quantity=11)
    out = plan_result(published_template(db, "wall-shelf"), o, show_savings=False)
    assert out.listing_ids == [fx["ply18_half"], fx["block18"]]
    src = out.sources[0]
    assert src.units == 5 and src.units_available == 5 and src.layout.units[0].rows
    assert {d.method for d in out.deliveries} == {"seller_delivery", "pickup"}
    assert out.costs.total == sum((out.costs.material, out.costs.missing, out.costs.extras, out.costs.delivery))
    assert all(e.buy_elsewhere and e.price_is_estimate for e in out.extras)


@pytest.mark.parametrize("slug", ["wall-shelf", "plant-stand", "small-table", "storage-box", "serving-tray",
                                  "picture-frame", "tile-coasters", "tile-tray"])
def test_every_template_plans_on_the_fixture(db, fx, slug):
    _, o = plan_for(db, slug, None, 1, destination=DEST, listing_ids=list(fx.values()))
    assert o.verdict in {"feasible", "possible_with_extras"}, o.reasons
    assert o.costs.total > 0 and o.seller_count <= 2


def test_tile_coasters_use_the_tile_listing_with_breakage(db, fx):
    _, o = plan_for(db, "tile-coasters", None, 1, destination=DEST, listing_ids=list(fx.values()))
    assert o.verdict == "feasible" and used(o, fx) == {"tile300": o.choice.sources[0].units}
    placed = sum(o.choice.sources[0].placed.values())
    assert placed == fit_tile_needed(db, 4)


def fit_tile_needed(db, n: int) -> int:
    from app.engine.fit import TileGridStrategy

    s = fit_settings(db)
    return TileGridStrategy(s.kerf_mm, s.edge_allowance_mm, s.breakage_percent).pieces_needed(n)


# ---------- task 3.4: candidate selection ----------

def _board_only(thickness=18) -> list[PartRequirement]:
    return [PartRequirement("board", "Shelf board", "sheet-boards", "sheet", ("plywood", "blockboard"), thickness,
                            800, 200, 1, True, "B")]


def _ids(db, fx, parts, **kw):
    names = {v: k for k, v in fx.items()}
    found = candidate_listings(db, parts, fit_settings(db), listing_ids=list(fx.values()), **kw)
    return sorted(names[c.listing_id] for c in found)


def test_candidates_match_category_thickness_type_and_grade(db, fx):
    assert _ids(db, fx, _board_only()) == ["block18", "ply18_half"]  # ply18_small is grade C: excluded
    assert _ids(db, fx, shelf_parts(db)) == ["block18", "ply18_half", "ply18_small"]  # it can cut the batten
    assert _ids(db, fx, _board_only(17)) == ["block18", "ply18_half"]  # within the 1 mm tolerance
    assert _ids(db, fx, _board_only(16)) == []
    assert _ids(db, fx, _board_only(12)) == ["ply12_half"]


def test_sold_out_paused_and_unapproved_listings_are_excluded(db, fx):
    db.get(Listing, fx["ply18_half"]).quantity = 0
    db.get(Listing, fx["block18"]).status = "sold_out"
    db.flush()
    assert _ids(db, fx, _board_only()) == []
    db.get(Listing, fx["block18"]).status = "active"
    seller = db.get(SellerProfile, db.get(Listing, fx["block18"]).seller_id)
    seller.status = "suspended"
    db.flush()
    assert _ids(db, fx, _board_only()) == []


def test_own_listings_are_excluded(db, fx):
    """C17: the near seller planning a shelf never sees their own stock."""
    near_user = db.scalar(select(SellerProfile.user_id).join(Listing, Listing.seller_id == SellerProfile.id)
                          .where(Listing.id == fx["ply18_half"]))
    assert _ids(db, fx, _board_only(), user_id=near_user) == ["block18"]
    o = shelf(db, fx, user_id=near_user)
    assert fx["ply18_half"] not in o.listing_ids and used(o, fx) == {"block18": 1}
