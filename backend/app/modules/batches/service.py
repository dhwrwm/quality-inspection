from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.batches.models import Batch


async def list_batches(session: AsyncSession) -> Sequence[Batch]:
    return (await session.scalars(select(Batch).order_by(Batch.id))).all()
