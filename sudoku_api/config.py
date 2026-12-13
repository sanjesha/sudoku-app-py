"""Application settings, read from environment variables (or a local .env file)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "https://sudoku-app.sanjesh-ananda.workers.dev",
    "https://sanyogsar.com",
    "https://www.sanyogsar.com",
    "https://sudoku.sanyogsar.com",
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://sudoku:sudoku_dev@localhost:5432/sudoku"

    auth0_issuer: str = "https://dev-werz3nwy4h7wd62i.us.auth0.com/"
    auth0_audience: str = "https://api.sudoku-app.com"
    # Where the token signing keys are published. Defaults to Auth0's
    # standard location under the issuer.
    jwks_url: str | None = None

    cors_origins: list[str] = DEFAULT_CORS_ORIGINS

    log_level: str = "INFO"

    @property
    def resolved_jwks_url(self) -> str:
        if self.jwks_url:
            return self.jwks_url
        return self.auth0_issuer.rstrip("/") + "/.well-known/jwks.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
