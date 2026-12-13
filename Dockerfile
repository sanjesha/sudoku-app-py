FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/app/.venv

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Install dependencies first so this layer is cached between code changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY README.md alembic.ini ./
COPY migrations/ migrations/
COPY sudoku_api/ sudoku_api/
RUN uv sync --frozen --no-dev

RUN useradd --system app
USER app

EXPOSE 8080

# Apply pending migrations (as Flyway did on startup), then serve.
CMD ["sh", "-c", ".venv/bin/alembic upgrade head && .venv/bin/uvicorn sudoku_api.main:app --host 0.0.0.0 --port 8080 --proxy-headers"]
