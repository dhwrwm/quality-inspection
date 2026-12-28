import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.models import Base
from app.db.session import create_engine
from app.main import app as main_app
from app.seed import seed

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


@pytest.fixture
def anyio_backend() -> str:
    # asyncpg supports asyncio only, so do not also run the tests on trio.
    return "asyncio"


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No test may call the real AI provider or write to the real upload folder."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))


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


async def recreate_database(server_url: URL, name: str) -> None:
    engine = create_engine(server_url)
    try:
        async with engine.connect() as connection:
            # CREATE and DROP DATABASE cannot run inside a transaction.
            await connection.execution_options(isolation_level="AUTOCOMMIT")
            quoted_name = engine.dialect.identifier_preparer.quote(name)
            await connection.execute(text(f"DROP DATABASE IF EXISTS {quoted_name} WITH (FORCE)"))
            await connection.execute(text(f"CREATE DATABASE {quoted_name}"))
    finally:
        await engine.dispose()


@pytest.fixture(scope="session")
def test_database_url() -> URL:
    """A new, fully migrated database, so that tests never touch development data."""
    settings = Settings()
    # The database is dropped first, and on a shared server it could belong to someone else.
    if settings.postgres_host not in LOCAL_HOSTS:
        pytest.fail(
            f"Refusing to recreate a test database on {settings.postgres_host!r}: not local"
        )
    # Always suffixed: the configured database itself can never be dropped.
    name = f"{settings.postgres_db}_test"
    asyncio.run(recreate_database(settings.database_url, name))
    with pytest.MonkeyPatch.context() as monkeypatch:
        # Alembic's env.py reads the application settings.
        monkeypatch.setenv("POSTGRES_DB", name)
        command.upgrade(Config(ALEMBIC_INI), "head")
    return settings.database_url.set(database=name)


@pytest.fixture
async def db_session(test_database_url: URL) -> AsyncIterator[AsyncSession]:
    """A session whose work is rolled back, so tests cannot affect each other."""
    engine = create_engine(test_database_url)
    try:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session
    finally:
        await engine.dispose()


@pytest.fixture
async def api_client(
    test_database_url: URL, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AsyncClient]:
    """The real application on the seeded test database. Its commits are real, so clean up."""
    monkeypatch.setenv("POSTGRES_DB", test_database_url.database)
    async with (
        main_app.router.lifespan_context(main_app),
        AsyncClient(transport=ASGITransport(app=main_app), base_url="http://test") as client,
    ):
        try:
            async with main_app.state.session_factory.begin() as session:
                await seed(session)
            yield client
        finally:
            async with main_app.state.engine.begin() as connection:
                await connection.execute(text(f"TRUNCATE {', '.join(Base.metadata.tables)}"))
