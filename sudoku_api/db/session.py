"""Database engine and session factory."""

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def create_db_engine(database_url: str) -> Engine:
    return create_engine(
        database_url,
        pool_pre_ping=True,
        # Store and read every timestamp in UTC.
        connect_args={"options": "-c timezone=UTC"},
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    # Keep loaded values after commit, so responses can be built from them
    # without another round trip to the database.
    return sessionmaker(bind=engine, expire_on_commit=False)


def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Yields one session per request. Services commit their own work;
    anything left uncommitted is rolled back when the session closes."""
    with factory() as session:
        yield session
