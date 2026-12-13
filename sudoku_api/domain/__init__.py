"""Pure Sudoku domain types: no web or database code lives here."""

from sudoku_api.domain.difficulty import Difficulty
from sudoku_api.domain.grid import BOX, SIZE, Grid
from sudoku_api.domain.puzzle import Puzzle

__all__ = ["BOX", "SIZE", "Difficulty", "Grid", "Puzzle"]
