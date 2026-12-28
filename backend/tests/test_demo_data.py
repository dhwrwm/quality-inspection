from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo_data import EXAMPLES, add_demo_data
from app.modules.analyses.models import AiAnalysis
from app.modules.dashboard.schemas import DashboardQuery
from app.modules.dashboard.service import get_dashboard
from app.modules.inspections.models import Inspection

pytestmark = [pytest.mark.integration, pytest.mark.anyio]


async def test_demo_data_twice_creates_no_duplicates(
    db_session: AsyncSession, tmp_path: Path
) -> None:
    await add_demo_data(db_session, tmp_path)
    await add_demo_data(db_session, tmp_path)

    assert len((await db_session.scalars(select(Inspection.id))).all()) == len(EXAMPLES)
    image_refs = (await db_session.scalars(select(AiAnalysis.image_ref))).all()
    assert all((tmp_path / image_ref).is_file() for image_ref in image_refs)


async def test_batch_002_is_the_assignments_worked_example(
    db_session: AsyncSession, tmp_path: Path
) -> None:
    await add_demo_data(db_session, tmp_path)

    dashboard = await get_dashboard(db_session, DashboardQuery(batch_id="BATCH-002"))

    assert (dashboard.total_inspected, dashboard.passed, dashboard.rejected) == (10, 6, 4)
    assert (dashboard.defect_rate, dashboard.ai_acceptance_rate) == (40.0, 80.0)
    assert list(dashboard.defect_breakdown.values()) == [1, 2, 1, 0]
