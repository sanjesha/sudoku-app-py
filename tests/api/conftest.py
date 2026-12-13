"""Fixtures for API tests: a real PostgreSQL test database and signed tokens.

Needs PostgreSQL running (docker compose up -d). The tests use a separate
database, `sudoku_test` by default, which is dropped and recreated at the start
of each test run. Override it with TEST_DATABASE_URL.
"""

import os
import time
from collections.abc import Callable, Iterator

import jwt
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.orm import Session

from sudoku_api.config import Settings
from sudoku_api.main import create_app
from sudoku_api.security.tokens import TokenVerifier

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://sudoku:sudoku_dev@localhost:5432/sudoku_test"
)
ISSUER = "https://issuer.test/"
AUDIENCE = "https://api.test"
SIGNING_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)

TokenFactory = Callable[..., str]


def _recreate_database(url: str) -> None:
    target = make_url(url)
    admin = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{target.database}" WITH (FORCE)'))
        conn.execute(text(f'CREATE DATABASE "{target.database}"'))
    admin.dispose()


@pytest.fixture(scope="session")
def database_url() -> str:
    _recreate_database(TEST_DATABASE_URL)
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    command.upgrade(config, "head")
    return TEST_DATABASE_URL


@pytest.fixture(scope="session")
def app(database_url):
    settings = Settings(database_url=database_url, auth0_issuer=ISSUER, auth0_audience=AUDIENCE)
    verifier = TokenVerifier(ISSUER, AUDIENCE, resolve_key=lambda _: SIGNING_KEY.public_key())
    return create_app(settings, token_verifier=verifier)


@pytest.fixture
def db(app) -> Iterator[Session]:
    """A session on the test database, for arranging and checking data."""
    with app.state.session_factory() as session:
        yield session


@pytest.fixture(autouse=True)
def clean_tables(db: Session) -> None:
    db.execute(text("TRUNCATE users, games, history_entries CASCADE"))
    db.commit()


@pytest.fixture
def make_token() -> TokenFactory:
    def factory(sub: str = "auth0|player-1", **claims) -> str:
        now = int(time.time())
        payload = {"sub": sub, "iss": ISSUER, "aud": AUDIENCE, "iat": now, "exp": now + 300}
        return jwt.encode(payload | claims, SIGNING_KEY, algorithm="RS256")

    return factory


@pytest.fixture
def client(app, make_token) -> TestClient:
    """A client signed in as auth0|player-1."""
    test_client = TestClient(app)
    test_client.headers["Authorization"] = f"Bearer {make_token(name='Player One')}"
    return test_client


@pytest.fixture
def anonymous_client(app) -> TestClient:
    return TestClient(app)
