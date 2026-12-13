"""Data access, one small class per table. Repositories never commit:
that is the job of the service that owns the unit of work."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from sudoku_api.db.models import Game, HistoryEntry, User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_by_auth0_id(self, auth0_id: str) -> User | None:
        return self._session.scalar(select(User).where(User.auth0_id == auth0_id))

    def get_or_create(self, auth0_id: str, display_name: str) -> User:
        """Returns the user with this Auth0 id, creating it if needed.

        Uses INSERT ... ON CONFLICT so two first requests from the same new
        user, arriving together, cannot both try to create it.
        """
        existing = self.find_by_auth0_id(auth0_id)
        if existing is not None:
            return existing

        self._session.execute(
            insert(User)
            .values(id=uuid.uuid4(), auth0_id=auth0_id, display_name=display_name)
            .on_conflict_do_nothing(index_elements=[User.auth0_id])
        )
        return self._session.scalars(select(User).where(User.auth0_id == auth0_id)).one()


class GameRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_by_user_id(self, user_id: uuid.UUID) -> Game | None:
        return self._session.scalar(select(Game).where(Game.user_id == user_id))

    def add(self, game: Game) -> None:
        self._session.add(game)

    def delete(self, game: Game) -> None:
        self._session.delete(game)

    def delete_by_user_id(self, user_id: uuid.UUID) -> None:
        self._session.execute(delete(Game).where(Game.user_id == user_id))


class HistoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, entry: HistoryEntry) -> None:
        self._session.add(entry)

    def find_by_user_id_newest_first(self, user_id: uuid.UUID) -> list[HistoryEntry]:
        query = (
            select(HistoryEntry)
            .where(HistoryEntry.user_id == user_id)
            .order_by(HistoryEntry.completed_at.desc())
        )
        return list(self._session.scalars(query))
