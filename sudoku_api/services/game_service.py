"""Game lifecycle: start, resume, save, abandon and complete.

Each public method that changes data is one transaction: it commits on
success, and anything left uncommitted after an error is rolled back.
"""

import uuid

from sqlalchemy.orm import Session

from sudoku_api.db.models import Game, HistoryEntry, User, utc_now
from sudoku_api.db.repositories import GameRepository, HistoryRepository
from sudoku_api.domain import SIZE, Difficulty, Grid
from sudoku_api.domain.grid import Cells
from sudoku_api.services import validator
from sudoku_api.services.exceptions import GameNotFoundError, InvalidCompletionError
from sudoku_api.services.generator import PuzzleGenerator

Notes = list[list[list[bool]]]


class GameService:
    def __init__(self, session: Session, generator: PuzzleGenerator) -> None:
        self._session = session
        self._generator = generator
        self._games = GameRepository(session)
        self._history = HistoryRepository(session)

    def start_game(self, user: User, difficulty: Difficulty) -> Game:
        """Starts a new game, replacing any game the user has in progress."""
        self._games.delete_by_user_id(user.id)

        puzzle = self._generator.generate(difficulty)
        game = Game(
            user_id=user.id,
            difficulty=difficulty,
            puzzle=puzzle.puzzle.cells,
            solution=puzzle.solution.cells,
            entries=_empty_entries(),
            notes=_empty_notes(),
            elapsed_ms=0,
        )
        self._games.add(game)
        self._session.commit()
        return game

    def find_active_game(self, user_id: uuid.UUID) -> Game | None:
        return self._games.find_by_user_id(user_id)

    def save_progress(
        self, user_id: uuid.UUID, entries: Cells, notes: Notes, elapsed_ms: int
    ) -> Game:
        game = self._games.find_by_user_id(user_id)
        if game is None:
            raise GameNotFoundError("No active game for user")

        game.entries = entries
        game.notes = notes
        game.elapsed_ms = elapsed_ms
        game.updated_at = utc_now()
        self._session.commit()
        return game

    def abandon_game(self, user_id: uuid.UUID) -> None:
        self._games.delete_by_user_id(user_id)
        self._session.commit()

    def complete_game(self, user: User, entries: Cells, elapsed_ms: int) -> HistoryEntry:
        """Checks the submitted grid, then moves the game into history."""
        game = self._games.find_by_user_id(user.id)
        if game is None:
            raise GameNotFoundError("No active game to complete")

        if not validator.is_complete(_merge(game.puzzle, entries)):
            raise InvalidCompletionError("Submitted solution is incomplete or invalid")

        entry = HistoryEntry(user_id=user.id, difficulty=game.difficulty, elapsed_ms=elapsed_ms)
        self._history.add(entry)
        self._games.delete(game)
        self._session.commit()
        return entry

    def find_history(self, user_id: uuid.UUID) -> list[HistoryEntry]:
        return self._history.find_by_user_id_newest_first(user_id)


def _merge(puzzle: Cells, entries: Cells) -> Grid:
    """Lays the player's entries over the puzzle; given clues always win."""
    return Grid(
        [
            [clue or entry for clue, entry in zip(puzzle_row, entry_row, strict=True)]
            for puzzle_row, entry_row in zip(puzzle, entries, strict=True)
        ]
    )


def _empty_entries() -> Cells:
    return [[0] * SIZE for _ in range(SIZE)]


def _empty_notes() -> Notes:
    return [[[False] * SIZE for _ in range(SIZE)] for _ in range(SIZE)]
