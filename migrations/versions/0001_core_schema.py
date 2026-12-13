"""Core schema: users, games and history.

The same schema as the Spring Boot API's Flyway migrations V1 and V2, so
either API can run against the same database.

Revision ID: 0001
Revises:
Create Date: 2026-12-13
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # gen_random_uuid() for UUID primary keys.
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.execute("""
        CREATE TABLE users (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            auth0_id     TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX idx_users_auth0_id ON users(auth0_id)")

    # At most one in-progress game per user.
    op.execute("""
        CREATE TABLE games (
            id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id     UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            difficulty  TEXT NOT NULL CHECK (difficulty IN ('EASY', 'MEDIUM', 'HARD')),
            puzzle      JSONB NOT NULL,
            entries     JSONB NOT NULL,
            notes       JSONB NOT NULL,
            solution    JSONB NOT NULL,
            elapsed_ms  BIGINT NOT NULL DEFAULT 0,
            started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)

    # Completed games; rows are only ever added.
    op.execute("""
        CREATE TABLE history_entries (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            difficulty   TEXT NOT NULL CHECK (difficulty IN ('EASY', 'MEDIUM', 'HARD')),
            elapsed_ms   BIGINT NOT NULL,
            completed_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX idx_history_user_difficulty ON history_entries(user_id, difficulty)")
    op.execute(
        "CREATE INDEX idx_history_user_completed ON history_entries(user_id, completed_at DESC)"
    )


def downgrade() -> None:
    op.execute("DROP TABLE history_entries")
    op.execute("DROP TABLE games")
    op.execute("DROP TABLE users")
