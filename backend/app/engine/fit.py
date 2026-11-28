"""Fit strategies (task 3.3, section 7.2).

A FitStrategy answers one question: how many units of one listing are needed to cut a list
of pieces, and how are they laid out? The engine only talks to the FitStrategy interface, so
a 2D optimiser can replace RowPackerStrategy later without touching the rest.

Coordinates are in mm inside the usable area of one unit. x runs along the listing's length,
which is also its grain direction (E4); y runs across its width.
"""

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Protocol

from app.engine.parts import PartRequirement

EDGE_ALLOWANCE_GRADES = frozenset({"B", "C"})  # E13: grade A uses the full size


@dataclass(frozen=True)
class Piece:
    """One physical piece to cut. Parts with quantity 3 become three pieces."""

    part_key: str
    length_mm: int
    width_mm: int
    grain_locked: bool = False


@dataclass(frozen=True)
class Stock:
    """One listing as the packer sees it. units is the quantity on offer; None means no limit
    (used later for full new sheets in the new-equivalent baseline, section 7.3)."""

    length_mm: int
    width_mm: int
    grade: str = "A"
    units: int | None = 1


@dataclass(frozen=True)
class Placement:
    part_key: str
    x: int
    y: int
    length_mm: int  # along the unit's length
    width_mm: int  # across the unit's width
    rotated: bool


@dataclass
class Row:
    y: int
    height: int
    used_length: int = 0
    placements: list[Placement] = field(default_factory=list)


@dataclass
class UnitLayout:
    """One unit of the listing, row by row, for the plan explanation."""

    index: int
    rows: list[Row] = field(default_factory=list)

    @property
    def placements(self) -> list[Placement]:
        return [p for r in self.rows for p in r.placements]

    def next_row_y(self, kerf: int) -> int:
        if not self.rows:
            return 0
        last = self.rows[-1]
        return last.y + last.height + kerf


@dataclass
class FitResult:
    strategy: str
    usable_length_mm: int
    usable_width_mm: int
    units_used: int
    layouts: list[UnitLayout]
    unplaced: list[Piece]
    pieces_needed: int  # pieces the result had to place; tiles include the breakage allowance

    @property
    def fits_all(self) -> bool:
        return not self.unplaced

    @property
    def placed_count(self) -> int:
        return sum(len(u.placements) for u in self.layouts)

    def utilisation(self) -> float:
        """Share of the usable area of the used units covered by pieces, 0 to 1."""
        area = self.usable_length_mm * self.usable_width_mm * self.units_used
        if area <= 0:
            return 0.0
        used = sum(p.length_mm * p.width_mm for u in self.layouts for p in u.placements)
        return round(used / area, 4)


class FitStrategy(Protocol):
    name: str

    def fit(self, pieces: Sequence[Piece], stock: Stock) -> FitResult: ...


def pieces_for(parts: Iterable[PartRequirement]) -> list[Piece]:
    """Expand part requirements into single pieces."""
    return [Piece(p.key, p.length_mm, p.width_mm, p.grain_along_length) for p in parts for _ in range(p.quantity)]


def usable_size(stock: Stock, edge_allowance_mm: int) -> tuple[int, int]:
    """Grade B and C lose the edge allowance on each side (E13). Never below 0."""
    trim = 2 * edge_allowance_mm if stock.grade in EDGE_ALLOWANCE_GRADES else 0
    return max(stock.length_mm - trim, 0), max(stock.width_mm - trim, 0)


def _orientations(piece: Piece) -> list[tuple[int, int, bool]]:
    """(along length, across width, rotated). A grain-locked piece keeps its length along the grain."""
    out = [(piece.length_mm, piece.width_mm, False)]
    if not piece.grain_locked and piece.length_mm != piece.width_mm:
        out.append((piece.width_mm, piece.length_mm, True))
    return out


def _sort_key(piece: Piece) -> tuple[int, int, str]:
    return (-piece.length_mm, -piece.width_mm, piece.part_key)


class RowPackerStrategy:
    """Version 1 packer (section 7.2).

    Pieces are taken longest first (first-fit decreasing). Each piece goes into the first row,
    on any unit already in use, that still has room for it; rows run along the unit's length
    and stack across its width. When no row has room, a new row starts on the first unit with
    width left, and only then is another unit used. The saw kerf is added between pieces in a
    row and between rows, not at the outer edges. Rotation is allowed unless the part is grain
    locked. A row is as tall as the piece that opened it.
    """

    name = "row_packer_v1"

    def __init__(self, kerf_mm: int = 3, edge_allowance_mm: int = 10):
        if kerf_mm < 0 or edge_allowance_mm < 0:
            raise ValueError("kerf and edge allowance cannot be negative")
        self.kerf = kerf_mm
        self.edge = edge_allowance_mm

    def fit(self, pieces: Sequence[Piece], stock: Stock) -> FitResult:
        length, width = usable_size(stock, self.edge)
        units: list[UnitLayout] = []
        unplaced: list[Piece] = []
        for piece in sorted(pieces, key=_sort_key):
            options = [o for o in _orientations(piece) if o[0] <= length and o[1] <= width]
            if not options or not (self._into_row(piece, options, units, length)
                                   or self._new_row(piece, options, units, width)
                                   or self._new_unit(piece, options, units, stock)):
                unplaced.append(piece)
        return FitResult(self.name, length, width, len(units), units, unplaced, len(pieces))

    def _into_row(self, piece: Piece, options, units: list[UnitLayout], length: int) -> bool:
        for unit in units:
            for row in unit.rows:
                for along, across, rotated in options:
                    x = row.used_length + self.kerf
                    if across <= row.height and x + along <= length:
                        self._place(row, piece, x, along, across, rotated)
                        return True
        return False

    def _new_row(self, piece: Piece, options, units: list[UnitLayout], width: int) -> bool:
        for unit in units:
            y = unit.next_row_y(self.kerf)
            fitting = [o for o in options if y + o[1] <= width]
            if fitting:
                along, across, rotated = min(fitting, key=lambda o: (o[1], o[2]))  # lowest row first
                row = Row(y=y, height=across)
                unit.rows.append(row)
                self._place(row, piece, 0, along, across, rotated)
                return True
        return False

    def _new_unit(self, piece: Piece, options, units: list[UnitLayout], stock: Stock) -> bool:
        if stock.units is not None and len(units) >= stock.units:
            return False
        unit = UnitLayout(index=len(units))
        units.append(unit)
        along, across, rotated = min(options, key=lambda o: (o[1], o[2]))
        row = Row(y=0, height=across)
        unit.rows.append(row)
        self._place(row, piece, 0, along, across, rotated)
        return True

    @staticmethod
    def _place(row: Row, piece: Piece, x: int, along: int, across: int, rotated: bool) -> None:
        row.placements.append(Placement(piece.part_key, x, row.y, along, across, rotated))
        row.used_length = x + along


class TileGridStrategy:
    """Tiles (section 7.2): each part size is cut on a grid, and the pieces needed are
    parts x (1 + tile_breakage_allowance_percent / 100), rounded up. Pieces of different sizes
    are cut from separate tiles, which keeps the layout simple to follow on a tile cutter.
    A piece the size of the usable tile area takes one whole tile.
    """

    name = "tile_grid_v1"

    def __init__(self, kerf_mm: int = 3, edge_allowance_mm: int = 10, breakage_percent: float = 10):
        if kerf_mm < 0 or edge_allowance_mm < 0 or breakage_percent < 0:
            raise ValueError("kerf, edge allowance and breakage cannot be negative")
        self.kerf = kerf_mm
        self.edge = edge_allowance_mm
        self.breakage = breakage_percent

    def pieces_needed(self, count: int) -> int:
        # Round before ceil so 10 x 1.1 is 11, not 12 from float error.
        return math.ceil(round(count * (1 + self.breakage / 100), 6))

    def with_allowance(self, pieces: Sequence[Piece]) -> list[Piece]:
        """The pieces plus the breakage allowance, per part size. Sourcing adds the allowance
        once up front and then fits with exact(), so a second listing or the new-purchase
        price never adds it again to what is left over."""
        groups: dict[Piece, int] = {}
        for p in sorted(pieces, key=_sort_key):
            groups[p] = groups.get(p, 0) + 1
        return [p for p, n in groups.items() for _ in range(self.pieces_needed(n))]

    def exact(self) -> "TileGridStrategy":
        """The same grid with no breakage allowance."""
        return TileGridStrategy(self.kerf, self.edge, 0)

    def per_tile(self, piece: Piece, length: int, width: int) -> tuple[int, int, bool]:
        """(columns, rows, rotated) for the better orientation; (0, 0, False) if it never fits."""
        best = (0, 0, False)
        for along, across, rotated in _orientations(piece):
            if along > length or across > width:
                continue
            cols = (length + self.kerf) // (along + self.kerf)
            rows = (width + self.kerf) // (across + self.kerf)
            if cols * rows > best[0] * best[1]:
                best = (cols, rows, rotated)
        return best

    def fit(self, pieces: Sequence[Piece], stock: Stock) -> FitResult:
        length, width = usable_size(stock, self.edge)
        groups: dict[tuple[str, int, int, bool], list[Piece]] = {}
        for p in sorted(pieces, key=_sort_key):
            groups.setdefault((p.part_key, p.length_mm, p.width_mm, p.grain_locked), []).append(p)

        units: list[UnitLayout] = []
        unplaced: list[Piece] = []
        needed_total = 0
        for group in groups.values():
            sample = group[0]
            needed = self.pieces_needed(len(group))
            needed_total += needed
            cols, rows, rotated = self.per_tile(sample, length, width)
            if cols * rows == 0:
                unplaced.extend([sample] * needed)
                continue
            along, across = (sample.width_mm, sample.length_mm) if rotated else (sample.length_mm, sample.width_mm)
            left = needed
            while left > 0:
                if stock.units is not None and len(units) >= stock.units:
                    unplaced.extend([sample] * left)
                    break
                unit = UnitLayout(index=len(units))
                units.append(unit)
                for r in range(rows):
                    if left == 0:
                        break
                    row = Row(y=r * (across + self.kerf), height=across)
                    unit.rows.append(row)
                    for c in range(cols):
                        if left == 0:
                            break
                        x = c * (along + self.kerf)
                        row.placements.append(Placement(sample.part_key, x, row.y, along, across, rotated))
                        row.used_length = x + along
                        left -= 1
        return FitResult(self.name, length, width, len(units), units, unplaced, needed_total)


def strategy_for(kind: str, *, kerf_mm: int, edge_allowance_mm: int, breakage_percent: float) -> FitStrategy:
    """Tiles use the grid; sheets, lumber and other materials use the row packer."""
    if kind == "tile":
        return TileGridStrategy(kerf_mm, edge_allowance_mm, breakage_percent)
    return RowPackerStrategy(kerf_mm, edge_allowance_mm)


@dataclass(frozen=True)
class FitSettings:
    """Engine settings read from system_settings by the plan service (never constants)."""

    kerf_mm: int = 3
    edge_allowance_mm: int = 10
    breakage_percent: float = 10
    thickness_tolerance_mm: int = 1

    def strategy(self, kind: str) -> FitStrategy:
        return strategy_for(kind, kerf_mm=self.kerf_mm, edge_allowance_mm=self.edge_allowance_mm,
                            breakage_percent=self.breakage_percent)

    def sourcing(self, kind: str, pieces: Sequence[Piece]) -> tuple[FitStrategy, list[Piece]]:
        """The strategy and piece list sourcing works with: tiles get the breakage allowance
        added once, then fit exactly (see TileGridStrategy.with_allowance)."""
        strategy = self.strategy(kind)
        if isinstance(strategy, TileGridStrategy):
            return strategy.exact(), strategy.with_allowance(pieces)
        return strategy, list(pieces)
