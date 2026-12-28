import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.main import app

# Nothing listens on port 1, so connections are refused immediately.
UNREACHABLE_URL = "postgresql+asyncpg://user:s3cret@127.0.0.1:1/db"


def test_app_is_healthy_but_not_ready_without_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", UNREACHABLE_URL)

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_engine_is_shared_by_requests_and_disposed_on_shutdown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", UNREACHABLE_URL)
    disposed: list[AsyncEngine] = []

    async def dispose(self: AsyncEngine, close: bool = True) -> None:
        disposed.append(self)

    monkeypatch.setattr(AsyncEngine, "dispose", dispose)

    with TestClient(app) as client:
        engine = app.state.engine
        client.get("/ready")
        client.get("/ready")
        assert app.state.engine is engine
        assert disposed == []

    assert disposed == [engine]


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None)


def test_settings_do_not_expose_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", UNREACHABLE_URL)
    assert "s3cret" not in repr(Settings())

    monkeypatch.setenv("DATABASE_URL", UNREACHABLE_URL.replace("postgresql", "invalid"))
    with pytest.raises(ValidationError) as error:
        Settings()
    assert "s3cret" not in str(error.value)
