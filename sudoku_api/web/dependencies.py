"""FastAPI dependencies: how each request gets its session, user and services.

Long-lived objects (session factory, token verifier, puzzle generator) are
created once in main.create_app() and kept on app.state.
"""

from collections.abc import Iterator
from typing import Annotated, Any

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from sudoku_api.db.models import User
from sudoku_api.db.session import session_scope
from sudoku_api.services.game_service import GameService
from sudoku_api.services.user_service import UserService
from sudoku_api.web.errors import MissingTokenError

_bearer = HTTPBearer(auto_error=False)


def get_session(request: Request) -> Iterator[Session]:
    yield from session_scope(request.app.state.session_factory)


def get_token_claims(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> dict[str, Any]:
    if credentials is None:
        raise MissingTokenError()
    return request.app.state.token_verifier.verify(credentials.credentials)


SessionDep = Annotated[Session, Depends(get_session)]
ClaimsDep = Annotated[dict[str, Any], Depends(get_token_claims)]


def get_current_user(claims: ClaimsDep, session: SessionDep) -> User:
    return UserService(session).get_or_create_from_claims(claims)


def get_game_service(request: Request, session: SessionDep) -> GameService:
    return GameService(session, request.app.state.puzzle_generator)


CurrentUser = Annotated[User, Depends(get_current_user)]
GameServiceDep = Annotated[GameService, Depends(get_game_service)]
