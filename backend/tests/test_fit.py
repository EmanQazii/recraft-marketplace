"""FitStrategy unit tests (task 3.3, section 7.2): single row, multiple rows, rotation, grain
lock, kerf, margins, unit limits and tiles. Pure functions, no database."""

import pytest

from app.engine.fit import (
    FitStrategy,
    Piece,
    RowPackerStrategy,
    Stock,
    TileGridStrategy,
    pieces_for,
    strategy_for,
    usable_size,
)
from app.engine.parts import PartRequirement

PACKER = RowPackerStrategy(kerf_mm=3, edge_allowance_mm=10)


def _pieces(key: str, length: int, width: int, n: int = 1, locked: bool = False) -> list[Piece]:
    return [Piece(key, length, width, locked) for _ in range(n)]


def _xy(result) -> list[tuple[int, int, int, str]]:
    return [(p.x, p.y, u.index, p.part_key) for u in result.layouts for p in u.placements]


def test_strategies_satisfy_the_interface():
    strategies: list[FitStrategy] = [PACKER, TileGridStrategy()]  # checked structurally by type checkers
    for s in strategies:
        assert s.name and s.fit([], Stock(100, 100)).units_used == 0


# ---------- usable area (E13) ----------

@pytest.mark.parametrize(("grade", "size"), [("A", (1220, 610)), ("B", (1200, 590)), ("C", (1200, 590))])
def test_edge_allowance_applies_to_grade_b_and_c_only(grade, size):
    assert usable_size(Stock(1220, 610, grade), 10) == size


def test_margin_decides_whether_a_piece_fits():
    piece = _pieces("p", 1210, 100, locked=True)
    assert PACKER.fit(piece, Stock(1220, 610, "A")).fits_all
    b = PACKER.fit(piece, Stock(1220, 610, "B"))
    assert not b.fits_all and b.units_used == 0 and b.unplaced == piece


def test_exact_usable_size_fits_with_zero_slack():
    r = PACKER.fit(_pieces("p", 1200, 590, locked=True), Stock(1220, 610, "B"))
    assert r.fits_all and r.units_used == 1 and r.utilisation() == 1.0


# ---------- rows and kerf ----------

def test_single_row_left_to_right_with_kerf():
    r = PACKER.fit(_pieces("p", 300, 100, 3), Stock(1000, 500, "A"))
    assert r.fits_all and r.units_used == 1
    assert [(x, y) for x, y, _, _ in _xy(r)] == [(0, 0), (303, 0), (606, 0)]
    assert len(r.layouts[0].rows) == 1 and r.layouts[0].rows[0].used_length == 906


def test_kerf_pushes_the_last_piece_into_a_new_row():
    four = _pieces("p", 250, 100, 4)
    with_kerf = PACKER.fit(four, Stock(1000, 500, "A"))
    assert [(x, y) for x, y, _, _ in _xy(with_kerf)] == [(0, 0), (253, 0), (506, 0), (0, 103)]
    no_kerf = RowPackerStrategy(kerf_mm=0, edge_allowance_mm=10).fit(four, Stock(1000, 500, "A"))
    assert [(x, y) for x, y, _, _ in _xy(no_kerf)] == [(0, 0), (250, 0), (500, 0), (750, 0)]


def test_rows_stack_across_the_width_with_kerf_between_rows():
    two = PACKER.fit(_pieces("p", 1000, 100, 2, locked=True), Stock(1000, 205, "A"))
    assert two.units_used == 1 and [y for _, y, _, _ in _xy(two)] == [0, 103]
    three = PACKER.fit(_pieces("p", 1000, 100, 3, locked=True), Stock(1000, 205, "A", units=None))
    assert three.units_used == 2 and [(y, u) for _, y, u, _ in _xy(three)] == [(0, 0), (103, 0), (0, 1)]


def test_first_fit_decreasing_and_shorter_pieces_join_an_existing_row():
    mixed = _pieces("small", 500, 100, 2) + _pieces("big", 600, 200, locked=True)
    r = PACKER.fit(mixed, Stock(1220, 610, "B"))
    assert _xy(r) == [(0, 0, 0, "big"), (603, 0, 0, "small"), (0, 203, 0, "small")]
    assert [row.height for row in r.layouts[0].rows] == [200, 100]


def test_input_order_does_not_change_the_result():
    pieces = _pieces("a", 400, 150, 2) + _pieces("b", 700, 90, locked=True) + _pieces("c", 200, 200, 3)
    first = _xy(PACKER.fit(pieces, Stock(1220, 610, "B")))
    assert _xy(PACKER.fit(list(reversed(pieces)), Stock(1220, 610, "B"))) == first


# ---------- rotation and grain lock (E4) ----------

def test_rotation_when_the_piece_only_fits_turned():
    r = PACKER.fit(_pieces("p", 250, 900), Stock(1000, 300, "A"))
    assert r.fits_all
    p = r.layouts[0].placements[0]
    assert (p.rotated, p.length_mm, p.width_mm) == (True, 900, 250)


def test_grain_locked_piece_is_never_rotated():
    locked = _pieces("p", 250, 900, locked=True)
    assert PACKER.fit(locked, Stock(1000, 300, "A")).unplaced == locked
    across_grain = _pieces("p", 1000, 200, locked=True)
    assert not PACKER.fit(across_grain, Stock(600, 1200, "A")).fits_all
    free = PACKER.fit(_pieces("p", 1000, 200), Stock(600, 1200, "A"))
    assert free.fits_all and free.layouts[0].placements[0].rotated


def test_new_row_prefers_the_lower_orientation():
    # 400 x 100 could open a 400-high row turned, or a 100-high row as given.
    r = PACKER.fit(_pieces("p", 100, 400), Stock(1000, 1000, "A"))
    p = r.layouts[0].placements[0]
    assert (p.length_mm, p.width_mm, p.rotated) == (400, 100, True)


# ---------- units ----------

def test_units_on_offer_limit_the_fit():
    pieces = _pieces("p", 1000, 300, 3, locked=True)
    limited = PACKER.fit(pieces, Stock(1000, 500, "A", units=1))
    assert limited.units_used == 1 and len(limited.unplaced) == 2 and limited.placed_count == 1
    two = PACKER.fit(pieces, Stock(1000, 500, "A", units=2))
    assert two.units_used == 2 and len(two.unplaced) == 1
    unlimited = PACKER.fit(pieces, Stock(1000, 500, "A", units=None))
    assert unlimited.units_used == 3 and unlimited.fits_all and unlimited.pieces_needed == 3


def test_empty_piece_list_uses_no_units():
    r = PACKER.fit([], Stock(1220, 610, "B"))
    assert (r.units_used, r.fits_all, r.utilisation()) == (0, True, 0.0)


def test_wall_shelf_default_on_a_half_sheet():
    parts = [
        PartRequirement("board", "Shelf board", "sheet-boards", "sheet", ("plywood",), 18, 800, 200, 1, True, "B"),
        PartRequirement("batten", "Wall batten", "sheet-boards", "sheet", ("plywood",), 18, 760, 60, 1, False, "C"),
    ]
    r = PACKER.fit(pieces_for(parts), Stock(1220, 610, "B", units=1))
    assert r.fits_all and r.units_used == 1
    assert _xy(r) == [(0, 0, 0, "board"), (0, 203, 0, "batten")]
    assert r.utilisation() == round((800 * 200 + 760 * 60) / (1200 * 590), 4)


def test_pieces_for_expands_quantities():
    part = PartRequirement("leg", "Leg", "solid-wood", "lumber", (), 25, 450, 40, 4, True, "C")
    assert pieces_for([part]) == [Piece("leg", 450, 40, True)] * 4


def test_negative_settings_are_rejected():
    with pytest.raises(ValueError):
        RowPackerStrategy(kerf_mm=-1)
    with pytest.raises(ValueError):
        TileGridStrategy(breakage_percent=-5)


# ---------- tiles ----------

TILES = TileGridStrategy(kerf_mm=3, edge_allowance_mm=10, breakage_percent=10)


@pytest.mark.parametrize(("count", "needed"), [(0, 0), (1, 2), (4, 5), (6, 7), (10, 11), (20, 22)])
def test_breakage_allowance_rounds_up(count, needed):
    assert TILES.pieces_needed(count) == needed


def test_tile_coasters_grid():
    # 4 coasters of 100 + 10% = 5 pieces; a grade B 300 tile has 280 usable, so 2 x 2 per tile.
    r = TILES.fit(_pieces("tile", 100, 100, 4), Stock(300, 300, "B", units=8))
    assert r.fits_all and r.pieces_needed == 5 and r.units_used == 2 and r.placed_count == 5
    assert [(p.x, p.y) for p in r.layouts[0].placements] == [(0, 0), (103, 0), (0, 103), (103, 103)]


def test_tile_tray_one_piece_per_tile_and_stock_limit():
    six = _pieces("tile", 150, 150, 6)
    assert TILES.fit(six, Stock(300, 300, "B", units=8)).units_used == 7
    short = TILES.fit(six, Stock(300, 300, "B", units=5))
    assert short.units_used == 5 and len(short.unplaced) == 2


def test_tile_grid_uses_the_better_orientation_and_rejects_oversize():
    # 90 x 130 on 280 x 280 gives 3 x 2 either way; keep the unrotated one on a tie.
    assert TILES.per_tile(Piece("t", 90, 130), 280, 280) == (3, 2, False)
    assert TILES.per_tile(Piece("t", 140, 60), 280, 280) == (1, 4, False)
    assert TILES.per_tile(Piece("t", 130, 90, grain_locked=True), 280, 280) == (2, 3, False)
    big = TILES.fit(_pieces("t", 290, 290), Stock(300, 300, "B"))
    assert big.units_used == 0 and len(big.unplaced) == 2  # 1 piece + breakage, none fit


def test_strategy_for_kind():
    assert isinstance(strategy_for("tile", kerf_mm=3, edge_allowance_mm=10, breakage_percent=10), TileGridStrategy)
    for kind in ("sheet", "lumber", "other"):
        assert isinstance(strategy_for(kind, kerf_mm=3, edge_allowance_mm=10, breakage_percent=10),
                          RowPackerStrategy)
