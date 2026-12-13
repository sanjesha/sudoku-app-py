"""Checks Sudoku grids against the row, column and box rules."""

from collections.abc import Iterable

from sudoku_api.domain import BOX, SIZE, Grid

ALL_DIGITS = frozenset(range(1, SIZE + 1))


def has_conflict(grid: Grid, row: int, col: int, value: int) -> bool:
    """Returns True if placing `value` at (row, col) clashes with another
    cell in the same row, column or 3x3 box.

    The cell at (row, col) itself is ignored, so this works whether or not
    it already holds `value`. A value of 0 (empty) never conflicts.
    """
    if value == 0:
        return False
    return any(grid.at(r, c) == value for r, c in _peers(row, col))


def is_complete(grid: Grid) -> bool:
    """Returns True if every row, column and 3x3 box holds exactly 1..9."""
    return all(set(unit) == ALL_DIGITS for unit in _units(grid))


def _peers(row: int, col: int) -> set[tuple[int, int]]:
    """Every other cell that shares a row, column or box with (row, col)."""
    box_row, box_col = (row // BOX) * BOX, (col // BOX) * BOX
    peers = {(row, c) for c in range(SIZE)}
    peers |= {(r, col) for r in range(SIZE)}
    peers |= {(r, c) for r in range(box_row, box_row + BOX) for c in range(box_col, box_col + BOX)}
    peers.discard((row, col))
    return peers


def _units(grid: Grid) -> Iterable[list[int]]:
    """Yields the values of each row, each column and each 3x3 box."""
    for i in range(SIZE):
        yield [grid.at(i, j) for j in range(SIZE)]
        yield [grid.at(j, i) for j in range(SIZE)]
    for box_row in range(0, SIZE, BOX):
        for box_col in range(0, SIZE, BOX):
            yield [
                grid.at(r, c)
                for r in range(box_row, box_row + BOX)
                for c in range(box_col, box_col + BOX)
            ]
