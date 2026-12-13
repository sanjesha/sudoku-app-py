from dataclasses import dataclass

SIZE = 9
"""Rows (and columns) in a Sudoku grid."""

BOX = 3
"""Rows (and columns) in one 3x3 box."""

Cells = list[list[int]]


@dataclass(frozen=True)
class Grid:
    """A 9x9 Sudoku grid. A value of 0 means the cell is empty."""

    cells: Cells

    def __post_init__(self) -> None:
        if len(self.cells) != SIZE:
            raise ValueError(f"Grid must have {SIZE} rows")
        if any(len(row) != SIZE for row in self.cells):
            raise ValueError(f"Each row must have {SIZE} columns")

    @classmethod
    def empty(cls) -> "Grid":
        return cls([[0] * SIZE for _ in range(SIZE)])

    def at(self, row: int, col: int) -> int:
        return self.cells[row][col]

    def copy(self) -> "Grid":
        return Grid([list(row) for row in self.cells])
