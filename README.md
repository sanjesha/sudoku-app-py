# Sudoku API (Python)

The Sudoku app's backend, in Python with FastAPI. It is a port of the Spring
Boot API in `sudoku-app/api`, with the same endpoints, JSON shapes, status
codes, database schema and Auth0 token checks, so the web app works with
either backend unchanged.

## Endpoints

All `/api/games*` and `/api/history` endpoints need an Auth0 access token
(`Authorization: Bearer <token>`). The user is created on their first request.

| Method | Path                         | Success               | Errors                        |
|--------|------------------------------|-----------------------|-------------------------------|
| GET    | `/api/health`                | 200 `{status, timestamp}` | (public)                  |
| POST   | `/api/games`                 | 201 game              | 400                           |
| GET    | `/api/games/active`          | 200 game              | 404 (empty body)              |
| PATCH  | `/api/games/active`          | 200 game              | 400, 404                      |
| DELETE | `/api/games/active`          | 204                   |                               |
| POST   | `/api/games/active/complete` | 200 history entry     | 400, 404, 422 (wrong solution)|
| GET    | `/api/history`               | 200 list, newest first|                               |

Errors other than 401 have the body `{timestamp, status, error, message}`.
Interactive docs are served at `/docs` while the app runs.

## Project layout

```
sudoku_api/
  main.py            app factory: wires settings, database, auth, routes
  config.py          settings from environment variables / .env
  domain/            pure Sudoku types: Grid, Difficulty, Puzzle
  services/
    generator.py     builds random valid puzzles
    validator.py     Sudoku rule checks
    game_service.py  game lifecycle (start, save, abandon, complete)
    user_service.py  maps an Auth0 identity onto a user row
  db/
    models.py        SQLAlchemy models
    repositories.py  queries, one class per table
    session.py       engine and sessions
  security/tokens.py verifies Auth0 JWTs (issuer, audience, expiry, signature)
  web/
    routes/          HTTP endpoints
    schemas.py       request/response bodies (camelCase JSON)
    dependencies.py  per-request session, current user, services
    errors.py        exceptions -> HTTP error responses
migrations/          Alembic migrations (same schema as the Flyway ones)
tests/unit/          generator, validator and token tests
tests/api/           HTTP tests against a real PostgreSQL
```

Requests flow `routes -> services -> repositories -> database`. Domain code
has no web or database imports. Each service method that changes data
commits its own transaction.

## Running locally

Needs [uv](https://docs.astral.sh/uv/) and Docker.

```sh
uv sync                          # install dependencies into .venv
docker compose up -d --wait      # PostgreSQL on localhost:5432
uv run alembic upgrade head      # create the tables
uv run uvicorn sudoku_api.main:app --reload --port 8080
```

Settings come from environment variables or a `.env` file. See
`.env.example`. The defaults match the docker-compose database and the dev
Auth0 tenant.

## Tests

```sh
uv run pytest
```

The API tests need PostgreSQL running. They use a separate `sudoku_test`
database, which is recreated on every run (override with `TEST_DATABASE_URL`).
They sign their own tokens with a throwaway RSA key, so the real JWT
verification code runs without Auth0.

## Moving over from the Java API

The schema is identical. To point this API at a database that Flyway
already set up, tell Alembic the tables exist instead of creating them:

```sh
uv run alembic stamp 0001
```

The Docker image runs `alembic upgrade head` on start, as Flyway did.
Set `DATABASE_URL` in the `postgresql+psycopg://user:pass@host:port/db`
format.

### Deliberate differences

- Request bodies are checked more strictly. Grids must be 9x9, notes 9x9x9,
  and digits 0 to 9. The Java API accepted any shape and failed with a 500
  on bad ones. These now return 400.
- Bad JSON and unknown difficulties return the standard
  `{timestamp, status, error, message}` 400 body.
- Creating a user on first sight cannot fail when two of that user's first
  requests arrive together.
