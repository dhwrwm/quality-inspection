from collections.abc import Iterable
from typing import NamedTuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analyses.defects import DefectType
from app.modules.dashboard.schemas import Dashboard, DashboardQuery
from app.modules.inspections.models import Inspection


class DecisionCount(NamedTuple):
    """How many inspections share a final decision and an override status."""

    final_defect_type: DefectType
    was_overridden: bool | None
    count: int


def percentage(part: int, whole: int) -> float | None:
    return round(100 * part / whole, 1) if whole else None


def calculate_dashboard(counts: Iterable[DecisionCount]) -> Dashboard:
    breakdown = {defect: 0 for defect in DefectType if defect != DefectType.NO_DEFECT}
    passed = accepted = overridden = 0
    for final_defect_type, was_overridden, count in counts:
        if final_defect_type == DefectType.NO_DEFECT:
            passed += count
        else:
            breakdown[final_defect_type] += count
        # None means the AI gave no prediction, so there was nothing to accept or override.
        if was_overridden is False:
            accepted += count
        elif was_overridden is True:
            overridden += count

    rejected = sum(breakdown.values())
    total = passed + rejected
    return Dashboard(
        total_inspected=total,
        passed=passed,
        rejected=rejected,
        defect_rate=percentage(rejected, total),
        ai_accepted=accepted,
        ai_predictions=accepted + overridden,
        ai_acceptance_rate=percentage(accepted, accepted + overridden),
        defect_breakdown=breakdown,
    )


async def get_dashboard(session: AsyncSession, query: DashboardQuery) -> Dashboard:
    # A single query, so that all figures describe the same moment.
    statement = select(
        Inspection.final_defect_type, Inspection.was_overridden, func.count()
    ).group_by(Inspection.final_defect_type, Inspection.was_overridden)
    if query.batch_id is not None:
        statement = statement.where(Inspection.batch_id == query.batch_id)

    rows = await session.execute(statement)
    return calculate_dashboard(DecisionCount(*row) for row in rows.tuples())
