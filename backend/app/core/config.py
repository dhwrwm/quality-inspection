from pathlib import Path

from pydantic import Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application configuration. Environment variables take precedence over backend/.env."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        extra="ignore",
        # Validation errors reach the logs, so they must not echo credentials.
        hide_input_in_errors=True,
    )

    # Required: a default could silently connect to the wrong database.
    database_url: PostgresDsn = Field(repr=False)

    @field_validator("database_url")
    @classmethod
    def require_asyncpg_url(cls, url: PostgresDsn) -> PostgresDsn:
        """Reject URLs that are valid for PostgreSQL but would fail later with asyncpg."""
        if url.scheme != "postgresql+asyncpg":
            raise ValueError(
                "DATABASE_URL must use the asyncpg driver: "
                "postgresql+asyncpg://user:password@host:port/database"
            )
        if any(name == "sslmode" for name, _ in url.query_params()):
            raise ValueError(
                "DATABASE_URL must not contain sslmode, which asyncpg does not accept here. "
                "Use ssl instead, e.g. ?ssl=require"
            )
        return url
