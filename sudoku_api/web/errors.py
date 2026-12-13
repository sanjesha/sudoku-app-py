"""Turns exceptions into HTTP responses with a consistent JSON error body."""

from datetime import UTC, datetime
from http import HTTPStatus

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from sudoku_api.security.tokens import InvalidTokenError
from sudoku_api.services.exceptions import GameNotFoundError, InvalidCompletionError
from sudoku_api.web.schemas import ErrorResponse


class MissingTokenError(Exception):
    """The request has no bearer token."""


def error_response(status: HTTPStatus, message: str) -> JSONResponse:
    body = ErrorResponse(
        timestamp=datetime.now(UTC),
        status=status.value,
        error=status.phrase,
        message=message,
    )
    return JSONResponse(status_code=status.value, content=body.model_dump(mode="json", by_alias=True))


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(GameNotFoundError)
    async def game_not_found(_: Request, exc: GameNotFoundError) -> Response:
        return error_response(HTTPStatus.NOT_FOUND, str(exc))

    @app.exception_handler(InvalidCompletionError)
    async def invalid_completion(_: Request, exc: InvalidCompletionError) -> Response:
        return error_response(HTTPStatus.UNPROCESSABLE_ENTITY, str(exc))

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, exc: RequestValidationError) -> Response:
        return error_response(HTTPStatus.BAD_REQUEST, _first_validation_message(exc))

    # 401s follow the OAuth 2.0 bearer-token convention (RFC 6750): an empty
    # body and a WWW-Authenticate header saying what went wrong.
    @app.exception_handler(MissingTokenError)
    async def missing_token(_: Request, __: MissingTokenError) -> Response:
        return Response(status_code=401, headers={"WWW-Authenticate": "Bearer"})

    @app.exception_handler(InvalidTokenError)
    async def invalid_token(_: Request, exc: InvalidTokenError) -> Response:
        description = str(exc).replace('"', "'")
        header = f'Bearer error="invalid_token", error_description="{description}"'
        return Response(status_code=401, headers={"WWW-Authenticate": header})


def _first_validation_message(exc: RequestValidationError) -> str:
    errors = exc.errors()
    if not errors:
        return "Validation failed"
    first = errors[0]
    # Drop the leading "body" so the path reads like the JSON, e.g. "entries.0.3".
    location = ".".join(str(part) for part in first["loc"] if part != "body")
    return f"{location}: {first['msg']}" if location else first["msg"]
