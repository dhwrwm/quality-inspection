"""Tests against the real PostgreSQL configured by DATABASE_URL. Run: pytest -m integration"""

from collections.abc import Iterator
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.main import app as main_app
from app.main import lifespan

pytestmark = pytest.mark.integration


@pytest.fixture
def app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)

    @app.get("/query")
    async def query(session: Annotated[AsyncSession, Depends(get_session)]) -> dict[str, int]:
        value = await session.scalar(text("SELECT 1"))
        return {"value": value, "checked_out": app.state.engine.pool.checkedout()}

    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


def test_ready_when_database_is_available() -> None:
    with TestClient(main_app) as client:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_session_returns_its_connection_to_the_pool(app: FastAPI, client: TestClient) -> None:
    for _ in range(3):
        assert client.get("/query").json() == {"value": 1, "checked_out": 1}

    assert app.state.engine.pool.checkedout() == 0
    assert app.state.engine.pool.checkedin() == 1
