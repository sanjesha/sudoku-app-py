"""Builds the FastAPI application.

Run locally with:  uvicorn sudoku_api.main:app --reload --port 8080
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sudoku_api.config import Settings, get_settings
from sudoku_api.db.session import create_db_engine, create_session_factory
from sudoku_api.security.tokens import TokenVerifier, jwks_key_resolver
from sudoku_api.services.generator import PuzzleGenerator
from sudoku_api.web.errors import register_error_handlers
from sudoku_api.web.routes import games, health


def create_app(
    settings: Settings | None = None,
    token_verifier: TokenVerifier | None = None,
) -> FastAPI:
    """Pass `token_verifier` to replace Auth0 key lookup (used by tests)."""
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = FastAPI(title="Sudoku API", version="0.1.0")

    app.state.session_factory = create_session_factory(create_db_engine(settings.database_url))
    app.state.puzzle_generator = PuzzleGenerator()
    app.state.token_verifier = token_verifier or TokenVerifier(
        issuer=settings.auth0_issuer,
        audience=settings.auth0_audience,
        resolve_key=jwks_key_resolver(settings.resolved_jwks_url),
    )

    app.include_router(health.router)
    app.include_router(games.router)
    register_error_handlers(app)

    # (Each request is logged by uvicorn's access log.)
    # CORS is added last so it is the outermost layer: CORS headers then appear on
    # every response, errors included.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        allow_credentials=True,
        max_age=3600,
    )
    return app


app = create_app()
