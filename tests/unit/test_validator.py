import pytest

from sudoku_api.domain import Grid
from sudoku_api.services.validator import has_conflict, is_complete

SOLVED = Grid(
    [
        [5, 3, 4, 6, 7, 8, 9, 1, 2],
        [6, 7, 2, 1, 9, 5, 3, 4, 8],
        [1, 9, 8, 3, 4, 2, 5, 6, 7],
        [8, 5, 9, 7, 6, 1, 4, 2, 3],
        [4, 2, 6, 8, 5, 3, 7, 9, 1],
        [7, 1, 3, 9, 2, 4, 8, 5, 6],
        [9, 6, 1, 5, 3, 7, 2, 8, 4],
        [2, 8, 7, 4, 1, 9, 6, 3, 5],
        [3, 4, 5, 2, 8, 6, 1, 7, 9],
    ]
)


def grid_with(row: int, col: int, value: int, base: Grid | None = None) -> Grid:
    grid = (base or Grid.empty()).copy()
    grid.cells[row][col] = value
    return grid


class TestHasConflict:
    def test_empty_value_never_conflicts(self):
        assert not has_conflict(SOLVED, 0, 0, 0)

    def test_any_value_fits_an_empty_grid(self):
        assert not has_conflict(Grid.empty(), 0, 0, 5)

    def test_duplicate_in_same_row(self):
        assert has_conflict(grid_with(0, 3, 5), 0, 7, 5)

    def test_same_column_different_row_and_box_is_fine(self):
        assert not has_conflict(grid_with(5, 3, 5), 0, 7, 5)

    def test_duplicate_in_same_column(self):
        assert has_conflict(grid_with(3, 2, 7), 8, 2, 7)

    def test_duplicate_in_same_box(self):
        assert has_conflict(grid_with(0, 0, 9), 2, 2, 9)

    def test_same_value_in_a_different_box_is_fine(self):
        assert not has_conflict(grid_with(0, 0, 9), 3, 3, 9)

    def test_cell_is_not_checked_against_itself(self):
        assert not has_conflict(grid_with(0, 0, 5), 0, 0, 5)


class TestIsComplete:
    def test_valid_solved_grid(self):
        assert is_complete(SOLVED)

    def test_empty_grid(self):
        assert not is_complete(Grid.empty())

    @pytest.mark.parametrize(
        ("row", "col", "value", "reason"),
        [
            (4, 4, 0, "empty cell"),
            (0, 1, 5, "duplicate in row"),
            (1, 0, 5, "duplicate in column"),
            (1, 1, 5, "duplicate in box"),
        ],
    )
    def test_broken_grids(self, row, col, value, reason):
        assert not is_complete(grid_with(row, col, value, base=SOLVED)), reason


def test_grid_rejects_wrong_dimensions():
    with pytest.raises(ValueError):
        Grid([[0] * 9] * 8)
    with pytest.raises(ValueError):
        Grid([[0] * 8] * 9)
