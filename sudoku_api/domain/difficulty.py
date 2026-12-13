from enum import StrEnum


class Difficulty(StrEnum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"

    @property
    def cells_to_remove(self) -> int:
        """How many cells are blanked out of a solved grid to make the puzzle."""
        return _CELLS_TO_REMOVE[self]


_CELLS_TO_REMOVE = {
    Difficulty.EASY: 40,
    Difficulty.MEDIUM: 48,
    Difficulty.HARD: 54,
}
