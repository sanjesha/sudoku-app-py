from dataclasses import dataclass

from sudoku_api.domain.difficulty import Difficulty
from sudoku_api.domain.grid import Grid


@dataclass(frozen=True)
class Puzzle:
    puzzle: Grid
    solution: Grid
    difficulty: Difficulty
