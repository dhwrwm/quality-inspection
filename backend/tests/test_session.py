from typing import Annotated
from unittest.mock import AsyncMock

import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.session import get_session

pytestmark = pytest.mark.anyio

SessionDep = Annotated[AsyncSession, Depends(get_session)]


class TrackingSession(AsyncSession):
    """A real session, with no database attached, that records its lifecycle."""

    created: list["TrackingSession"] = []

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.events: list[str] = []
        self.created.append(self)

    async def commit(self) -> None:
        self.events.append("commit")
        await super().commit()

    async def close(self) -> None:
        self.events.append("close")
        await super().close()


@pytest.fixture
def sessions(monkeypatch: pytest.MonkeyPatch) -> list[TrackingSession]:
    created: list[TrackingSession] = []
    monkeypatch.setattr(TrackingSession, "created", created)
    return created


@pytest.fixture
def app() -> FastAPI:
    app = FastAPI()
    app.state.session_factory = async_sessionmaker(class_=TrackingSession)

    @app.get("/ok")
    async def ok(session: SessionDep) -> dict[str, bool]:
        return {"open_during_request": session.events == []}

    @app.get("/error")
    async def error(session: SessionDep) -> None:
        raise RuntimeError("handler failed")

    return app


async def test_each_request_gets_its_own_session(
    client: AsyncClient, sessions: list[TrackingSession]
) -> None:
    await client.get("/ok")
    await client.get("/ok")

    assert len(sessions) == 2
    assert sessions[0] is not sessions[1]


async def test_session_is_closed_without_commit_after_request(
    client: AsyncClient, sessions: list[TrackingSession]
) -> None:
    response = await client.get("/ok")

    assert response.json() == {"open_during_request": True}
    assert [session.events for session in sessions] == [["close"]]


async def test_session_is_closed_without_commit_when_handler_fails(
    app: FastAPI, sessions: list[TrackingSession]
) -> None:
    # Return the 500 response, as a server would, instead of raising into the test.
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/error")

    assert response.status_code == 500
    assert [session.events for session in sessions] == [["close"]]


async def test_session_dependency_can_be_overridden(
    app: FastAPI, client: AsyncClient, sessions: list[TrackingSession]
) -> None:
    app.dependency_overrides[get_session] = lambda: AsyncMock(spec=AsyncSession, events=[])

    assert (await client.get("/ok")).status_code == 200
    assert sessions == []
