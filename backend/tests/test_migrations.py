import asyncio

import pytest
from alembic import command
from alembic.config import Config
from conftest import ALEMBIC_INI
from sqlalchemy import URL, inspect

from app.db.models import Base
from app.db.session import create_engine

pytestmark = pytest.mark.integration


async def table_names(database_url: URL) -> set[str]:
    engine = create_engine(database_url)
    try:
        async with engine.connect() as connection:
            names = await connection.run_sync(lambda sync: inspect(sync).get_table_names())
            return set(names) - {"alembic_version"}
    finally:
        await engine.dispose()


def test_migrations_downgrade_and_upgrade(
    test_database_url: URL, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("POSTGRES_DB", test_database_url.database)
    config = Config(ALEMBIC_INI)

    command.downgrade(config, "base")
    assert asyncio.run(table_names(test_database_url)) == set()

    command.upgrade(config, "head")
    assert asyncio.run(table_names(test_database_url)) == set(Base.metadata.tables)
    # Raises if the models have changes that no migration covers.
    command.check(config)
