"""Generates valid Sudoku puzzles.

Starts from a known-valid grid and applies transformations that keep it
valid: relabelling digits, shuffling rows within a band, shuffling bands,
and the same for columns and stacks. Then blanks out cells for the puzzle.
"""

import random

from sudoku_api.domain import BOX, SIZE, Difficulty, Grid, Puzzle
from sudoku_api.domain.grid import Cells


class PuzzleGenerator:
    def __init__(self, rng: random.Random | None = None) -> None:
        # Pass a seeded Random for deterministic output (e.g. in tests).
        self._rng = rng or random.Random()

    def generate(self, difficulty: Difficulty) -> Puzzle:
        solution = self.generate_solution()
        puzzle = self.remove_cells(solution, difficulty.cells_to_remove)
        return Puzzle(puzzle=puzzle, solution=solution, difficulty=difficulty)

    def generate_solution(self) -> Grid:
        cells = build_base_grid()
        cells = self._relabel_digits(cells)
        cells = self._shuffle_rows_within_bands(cells)
        cells = self._shuffle_bands(cells)
        cells = self._shuffle_columns_within_stacks(cells)
        cells = self._shuffle_stacks(cells)
        return Grid(cells)

    def remove_cells(self, solution: Grid, count: int) -> Grid:
        """Blanks out `count` randomly chosen cells of a copy of `solution`."""
        cells = solution.copy().cells
        for position in self._rng.sample(range(SIZE * SIZE), count):
            row, col = divmod(position, SIZE)
            cells[row][col] = 0
        return Grid(cells)

    # --- validity-preserving transformations ---------------------------

    def _relabel_digits(self, cells: Cells) -> Cells:
        """Swaps digit labels by a random permutation of 1..9."""
        mapping = self._shuffled(range(1, SIZE + 1))
        return [[mapping[value - 1] for value in row] for row in cells]

    def _shuffle_rows_within_bands(self, cells: Cells) -> Cells:
        result: Cells = []
        for band in range(BOX):
            for i in self._shuffled(range(BOX)):
                result.append(list(cells[band * BOX + i]))
        return result

    def _shuffle_bands(self, cells: Cells) -> Cells:
        result: Cells = []
        for source_band in self._shuffled(range(BOX)):
            for i in range(BOX):
                result.append(list(cells[source_band * BOX + i]))
        return result

    def _shuffle_columns_within_stacks(self, cells: Cells) -> Cells:
        column_order = [
            stack * BOX + i for stack in range(BOX) for i in self._shuffled(range(BOX))
        ]
        return _reorder_columns(cells, column_order)

    def _shuffle_stacks(self, cells: Cells) -> Cells:
        column_order = [
            source_stack * BOX + i
            for source_stack in self._shuffled(range(BOX))
            for i in range(BOX)
        ]
        return _reorder_columns(cells, column_order)

    def _shuffled(self, values: range) -> list[int]:
        items = list(values)
        self._rng.shuffle(items)
        return items


def build_base_grid() -> Cells:
    """Builds a known-valid Sudoku grid using a row-shift pattern.

    Row r is the sequence 1..9 shifted left by

        shift(r) = BOX * position_in_band(r) + band_index(r)

    - position_in_band(r) = r % 3, times 3: rows inside a band shift by 3
      each, so every 3x3 box holds all nine digits.
    - band_index(r) = r // 3: the extra +1 per band stops the first row of
      the next band repeating an earlier row, so every column holds 1..9.
    """
    grid: Cells = []
    for r in range(SIZE):
        shift = BOX * (r % BOX) + r // BOX
        grid.append([(shift + c) % SIZE + 1 for c in range(SIZE)])
    return grid


def _reorder_columns(cells: Cells, column_order: list[int]) -> Cells:
    return [[row[source] for source in column_order] for row in cells]
