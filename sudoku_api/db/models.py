"""ORM models. They map onto the tables created in migrations/."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from sudoku_api.domain import Difficulty


def utc_now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


# Stored as plain TEXT holding the enum name ('EASY', ...), as in the schema.
DifficultyColumn = Enum(Difficulty, native_enum=False, create_constraint=False)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    auth0_id: Mapped[str] = mapped_column(Text, unique=True)
    display_name: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Game(Base):
    """A user's in-progress game. Each user has at most one."""

    __tablename__ = "games"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    difficulty: Mapped[Difficulty] = mapped_column(DifficultyColumn)
    puzzle: Mapped[list[list[int]]] = mapped_column(JSONB)
    entries: Mapped[list[list[int]]] = mapped_column(JSONB)
    notes: Mapped[list[list[list[bool]]]] = mapped_column(JSONB)
    solution: Mapped[list[list[int]]] = mapped_column(JSONB)
    elapsed_ms: Mapped[int] = mapped_column(BigInteger, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class HistoryEntry(Base):
    """A completed game. Rows are only ever added."""

    __tablename__ = "history_entries"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    difficulty: Mapped[Difficulty] = mapped_column(DifficultyColumn)
    elapsed_ms: Mapped[int] = mapped_column(BigInteger)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
