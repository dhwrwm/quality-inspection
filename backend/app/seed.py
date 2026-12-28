"""Adds demo data for local development. Safe to run repeatedly: python -m app.seed"""

import asyncio
from uuid import UUID

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.session import create_engine, create_session_factory
from app.modules.batches.models import Batch
from app.modules.users.models import User, UserRole

# Fixed IDs are what make the seed repeatable: a second run finds the same rows.
USERS = [
    {
        "id": UUID("00000000-0000-4000-8000-000000000001"),
        "name": "Demo Quality Engineer",
        "role": UserRole.QUALITY_ENGINEER,
    },
    {
        "id": UUID("00000000-0000-4000-8000-000000000002"),
        "name": "Demo Production Supervisor",
        "role": UserRole.PRODUCTION_SUPERVISOR,
    },
]

BATCHES = [
    {
        "id": "BATCH-001",
        "product_name": "Steel Bracket — Model X200",
        "production_line": "Line 3",
    },
    {
        "id": "BATCH-002",
        "product_name": "Aluminium Housing — Model A100",
        "production_line": "Line 1",
    },
]


async def seed(session: AsyncSession) -> None:
    """Insert missing rows and leave existing ones unchanged. The caller commits."""
    await session.execute(
        insert(User).values(USERS).on_conflict_do_nothing(index_elements=[User.id])
    )
    await session.execute(
        insert(Batch).values(BATCHES).on_conflict_do_nothing(index_elements=[Batch.id])
    )


async def main() -> None:
    engine = create_engine(Settings().database_url)
    try:
        # begin() commits on success and rolls back on error.
        async with create_session_factory(engine).begin() as session:
            await seed(session)
    finally:
        await engine.dispose()
    print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(main())
