"""Request and response bodies. JSON field names are camelCase, as the
web client expects; Python attributes stay snake_case."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StrictBool
from pydantic.alias_generators import to_camel

from sudoku_api.domain import SIZE, Difficulty

MAX_ELAPSED_MS = 2**63 - 1  # fits a Postgres BIGINT


def _to_utc_iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


UtcTimestamp = Annotated[datetime, PlainSerializer(_to_utc_iso, return_type=str)]

Cell = Annotated[int, Field(ge=0, le=SIZE)]
Row = Annotated[list[Cell], Field(min_length=SIZE, max_length=SIZE)]
CellGrid = Annotated[list[Row], Field(min_length=SIZE, max_length=SIZE)]
"""A 9x9 grid of digits, with 0 for an empty cell."""

CellNotes = Annotated[list[StrictBool], Field(min_length=SIZE, max_length=SIZE)]
NotesRow = Annotated[list[CellNotes], Field(min_length=SIZE, max_length=SIZE)]
NotesGrid = Annotated[list[NotesRow], Field(min_length=SIZE, max_length=SIZE)]
"""9x9 cells, each with 9 flags: notes[r][c][d] marks digit d+1 as a candidate."""

ElapsedMs = Annotated[int, Field(ge=0, le=MAX_ELAPSED_MS)]


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


# --- requests ------------------------------------------------------------


class StartGameRequest(ApiModel):
    difficulty: Difficulty


class SaveGameRequest(ApiModel):
    entries: CellGrid
    notes: NotesGrid
    elapsed_ms: ElapsedMs


class CompleteGameRequest(ApiModel):
    entries: CellGrid
    elapsed_ms: ElapsedMs


# --- responses -----------------------------------------------------------


class GameResponse(ApiModel):
    id: uuid.UUID
    difficulty: Difficulty
    puzzle: list[list[int]]
    entries: list[list[int]]
    notes: list[list[list[bool]]]
    elapsed_ms: int
    started_at: UtcTimestamp
    updated_at: UtcTimestamp


class HistoryEntryResponse(ApiModel):
    id: uuid.UUID
    difficulty: Difficulty
    elapsed_ms: int
    completed_at: UtcTimestamp


class ErrorResponse(ApiModel):
    timestamp: UtcTimestamp
    status: int
    error: str
    message: str


class HealthResponse(ApiModel):
    status: str
    timestamp: UtcTimestamp
