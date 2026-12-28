from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.main import app as main_app


@pytest.fixture
def anyio_backend() -> str:
    # asyncpg supports asyncio only, so do not also run the tests on trio.
    return "asyncio"


@pytest.fixture
def app() -> FastAPI:
    """The application under test. Modules can override this fixture."""
    return main_app


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    # ASGITransport does not run the lifespan, so enter it explicitly.
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        yield client
