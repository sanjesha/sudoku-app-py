"""Endpoints for the signed-in user's game and history."""

from fastapi import APIRouter, Response, status

from sudoku_api.web.dependencies import CurrentUser, GameServiceDep
from sudoku_api.web.schemas import (
    CompleteGameRequest,
    GameResponse,
    HistoryEntryResponse,
    SaveGameRequest,
    StartGameRequest,
)

router = APIRouter(prefix="/api", tags=["games"])


@router.post("/games", status_code=status.HTTP_201_CREATED, response_model=GameResponse)
def start_game(body: StartGameRequest, user: CurrentUser, games: GameServiceDep):
    return games.start_game(user, body.difficulty)


@router.get(
    "/games/active",
    response_model=GameResponse,
    responses={404: {"description": "No game in progress (empty body)"}},
)
def get_active_game(user: CurrentUser, games: GameServiceDep):
    game = games.find_active_game(user.id)
    if game is None:
        return Response(status_code=status.HTTP_404_NOT_FOUND)
    return game


@router.patch("/games/active", response_model=GameResponse)
def save_progress(body: SaveGameRequest, user: CurrentUser, games: GameServiceDep):
    return games.save_progress(user.id, body.entries, body.notes, body.elapsed_ms)


@router.delete("/games/active", status_code=status.HTTP_204_NO_CONTENT)
def abandon_game(user: CurrentUser, games: GameServiceDep) -> None:
    games.abandon_game(user.id)


@router.post("/games/active/complete", response_model=HistoryEntryResponse)
def complete_game(body: CompleteGameRequest, user: CurrentUser, games: GameServiceDep):
    return games.complete_game(user, body.entries, body.elapsed_ms)


@router.get("/history", response_model=list[HistoryEntryResponse])
def get_history(user: CurrentUser, games: GameServiceDep):
    return games.find_history(user.id)
