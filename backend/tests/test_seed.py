import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.batches.models import Batch
from app.modules.users.models import User, UserRole
from app.seed import seed

pytestmark = [pytest.mark.integration, pytest.mark.anyio]


async def test_seed_twice_creates_no_duplicates(db_session: AsyncSession) -> None:
    await seed(db_session)
    await seed(db_session)

    roles = (await db_session.scalars(select(User.role))).all()
    batch_ids = (await db_session.scalars(select(Batch.id))).all()

    assert sorted(roles) == sorted(UserRole)
    assert sorted(batch_ids) == ["BATCH-001", "BATCH-002"]


async def test_seed_keeps_existing_changes(db_session: AsyncSession) -> None:
    await seed(db_session)
    user = (await db_session.scalars(select(User).limit(1))).one()
    user.name = "Renamed"
    await db_session.flush()

    await seed(db_session)
    await db_session.refresh(user)

    assert user.name == "Renamed"
