from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Application configuration. Environment variables take precedence over the root .env."""

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        extra="ignore",
        # Validation errors reach the logs, so they must not echo credentials.
        hide_input_in_errors=True,
    )

    # Required: a default could silently connect to the wrong database.
    postgres_host: str = Field(min_length=1)
    postgres_port: int = Field(ge=1, le=65535)
    postgres_user: str = Field(min_length=1)
    postgres_password: SecretStr = Field(min_length=1)
    postgres_db: str = Field(min_length=1)

    # When unset, asyncpg tries TLS but silently falls back to plaintext. Only modes that
    # refuse to fall back are accepted.
    postgres_ssl_mode: Literal["require", "verify-ca", "verify-full"] | None = None

    # Optional: without a key, analyses fail with "not_configured" and the rest works.
    gemini_api_key: SecretStr | None = None
    gemini_model: str = Field(default="gemini-3.5-flash-lite", min_length=1, max_length=100)
    ai_timeout_seconds: float = Field(default=30, gt=0)
    upload_dir: Path = ROOT_DIR / "backend" / "uploads"

    @property
    def database_url(self) -> URL:
        # URL.create escapes special characters, and the URL masks its password when printed.
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
            query={"ssl": self.postgres_ssl_mode} if self.postgres_ssl_mode else {},
        )
