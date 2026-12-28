import pytest
from pydantic import ValidationError

from app.core.config import Settings

ASYNCPG_URL = "postgresql+asyncpg://user:s3cret@localhost:5432/db"


@pytest.mark.parametrize("url", [ASYNCPG_URL, f"{ASYNCPG_URL}?ssl=require"])
def test_asyncpg_url_is_accepted(monkeypatch: pytest.MonkeyPatch, url: str) -> None:
    monkeypatch.setenv("DATABASE_URL", url)

    assert str(Settings(_env_file=None).database_url) == url


@pytest.mark.parametrize("scheme", ["postgresql", "postgres", "postgresql+psycopg"])
def test_url_without_asyncpg_driver_is_rejected(
    monkeypatch: pytest.MonkeyPatch, scheme: str
) -> None:
    monkeypatch.setenv("DATABASE_URL", ASYNCPG_URL.replace("postgresql+asyncpg", scheme))

    with pytest.raises(ValidationError, match=r"DATABASE_URL must use .*asyncpg://") as error:
        Settings(_env_file=None)
    assert "s3cret" not in str(error.value)


def test_sslmode_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", f"{ASYNCPG_URL}?sslmode=require")

    with pytest.raises(ValidationError, match=r"sslmode.*\?ssl=require") as error:
        Settings(_env_file=None)
    assert "s3cret" not in str(error.value)
