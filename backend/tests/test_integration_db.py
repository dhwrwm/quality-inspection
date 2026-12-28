"""Tests against the PostgreSQL configured by POSTGRES_*. Run: pytest -m integration"""

import asyncio
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.main import app as main_app
from app.main import lifespan

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@pytest.fixture
def sessions() -> list[AsyncSession]:
    return []


@pytest.fixture
def app(sessions: list[AsyncSession]) -> FastAPI:
    """The real lifespan, with endpoints that use a session."""
    app = FastAPI(lifespan=lifespan)
    both_requests_running = asyncio.Barrier(2)

    @app.get("/query")
    async def query(session: SessionDep) -> dict[str, int]:
        value = await session.scalar(text("SELECT 1"))
        return {"value": value, "checked_out": app.state.engine.pool.checkedout()}

    @app.get("/concurrent")
    async def concurrent(session: SessionDep) -> int:
        sessions.append(session)
        connection_id = await session.scalar(text("SELECT pg_backend_pid()"))
        # Hold the session until the other request has one too.
        async with asyncio.timeout(5):
            await both_requests_running.wait()
        return connection_id

    return app


async def test_session_returns_its_connection_to_the_pool(
    app: FastAPI, client: AsyncClient
) -> None:
    for _ in range(3):
        assert (await client.get("/query")).json() == {"value": 1, "checked_out": 1}

    assert app.state.engine.pool.checkedout() == 0
    assert app.state.engine.pool.checkedin() == 1


async def test_concurrent_requests_use_separate_sessions_and_connections(
    client: AsyncClient, sessions: list[AsyncSession]
) -> None:
    first, second = await asyncio.gather(client.get("/concurrent"), client.get("/concurrent"))

    assert first.status_code == second.status_code == 200
    assert first.json() != second.json()
    assert len(sessions) == 2
    assert sessions[0] is not sessions[1]


class TestMainApp:
    @pytest.fixture
    def app(self) -> FastAPI:
        return main_app

    async def test_ready_when_database_is_available(self, client: AsyncClient) -> None:
        response = await client.get("/health/ready")

        assert response.status_code == 200
        assert response.json() == {"status": "ready"}
