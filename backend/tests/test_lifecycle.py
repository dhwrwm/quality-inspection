import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine

pytestmark = pytest.mark.anyio


@pytest.fixture(autouse=True)
def unreachable_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_HOST", "127.0.0.1")
    # Nothing listens on port 1, so connections are refused immediately.
    monkeypatch.setenv("POSTGRES_PORT", "1")
    monkeypatch.setenv("POSTGRES_USER", "user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "s3cret")
    monkeypatch.setenv("POSTGRES_DB", "db")


async def test_app_is_healthy_but_not_ready_without_database(client: AsyncClient) -> None:
    assert (await client.get("/health")).status_code == 200

    response = await client.get("/health/ready")

    assert response.status_code == 503
    # The exact body also proves that no connection details are exposed.
    assert response.json() == {"detail": "Database unavailable"}


async def test_engine_is_shared_by_requests_and_disposed_on_shutdown(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    disposed: list[AsyncEngine] = []

    async def dispose(self: AsyncEngine, close: bool = True) -> None:
        disposed.append(self)

    monkeypatch.setattr(AsyncEngine, "dispose", dispose)

    # Not the client fixture: the test must observe what happens after shutdown.
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        engine = app.state.engine
        await client.get("/health/ready")
        await client.get("/health/ready")
        assert app.state.engine is engine
        assert disposed == []

    assert disposed == [engine]
