from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from app.modules.analyses.defects import DefectType
from app.modules.analyses.models import AiAnalysis, AnalysisStatus
from app.modules.batches.models import Batch
from app.modules.inspections.models import Inspection
from app.modules.inspections.schemas import (
    InspectionCreate,
    InspectionDetail,
    InspectionPage,
    InspectionQuery,
    InspectionRead,
)
from app.modules.users.models import User


class NotFoundError(Exception):
    """The request refers to a record that does not exist."""


class ConflictError(Exception):
    """The analysis is not in a state that allows this submission."""


def derive_was_overridden(predicted: DefectType | None, final: DefectType) -> bool | None:
    """None means there was no prediction to accept or override."""
    if predicted is None:
        return None
    return final != predicted


async def submit_inspection(
    session: AsyncSession, inspector: User, submission: InspectionCreate
) -> InspectionRead:
    """Record the engineer's decision on an analysis, and commit it."""
    analysis = await session.get(AiAnalysis, submission.ai_analysis_id)
    if analysis is None:
        raise NotFoundError("Analysis not found")
    if await session.get(Batch, submission.batch_id) is None:
        raise NotFoundError("Batch not found")
    if analysis.status == AnalysisStatus.PENDING:
        raise ConflictError("The analysis is still pending")

    inspection = Inspection(
        ai_analysis_id=analysis.id,
        batch_id=submission.batch_id,
        final_defect_type=submission.final_defect_type,
        was_overridden=derive_was_overridden(
            analysis.predicted_defect_type, submission.final_defect_type
        ),
        comments=submission.comments,
        inspector_id=inspector.id,
    )
    session.add(inspection)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        # Checking beforehand could miss a simultaneous submission. The constraint cannot.
        if "uq_inspections_ai_analysis_id" in str(error.orig):
            raise ConflictError("The analysis already has an inspection") from error
        raise
    return InspectionRead.from_records(inspection, analysis, inspector)


def select_with_records() -> Select[tuple[Inspection, AiAnalysis, User]]:
    """Load all three records in one query, instead of extra queries for every row."""
    return (
        select(Inspection, AiAnalysis, User)
        .join(AiAnalysis, Inspection.ai_analysis_id == AiAnalysis.id)
        .join(User, Inspection.inspector_id == User.id)
        .options(defer(AiAnalysis.raw_response))
    )


async def get_inspection(session: AsyncSession, inspection_id: UUID) -> InspectionDetail:
    rows = await session.execute(select_with_records().where(Inspection.id == inspection_id))
    row = rows.tuples().one_or_none()
    if row is None:
        raise NotFoundError("Inspection not found")
    return InspectionDetail.from_records(*row)


async def list_inspections(session: AsyncSession, query: InspectionQuery) -> InspectionPage:
    """Return one page of matching inspections, newest first."""
    filters = []
    if query.defect_type is not None:
        filters.append(Inspection.final_defect_type == query.defect_type)
    if query.batch_id is not None:
        filters.append(Inspection.batch_id == query.batch_id)

    total = await session.scalar(select(func.count()).select_from(Inspection).where(*filters))
    rows = await session.execute(
        select_with_records()
        .where(*filters)
        # The ID settles ties, so that the order is the same for every page.
        .order_by(Inspection.inspected_at.desc(), Inspection.id.desc())
        .limit(query.limit)
        .offset(query.offset)
    )
    items = [InspectionRead.from_records(*row) for row in rows.tuples()]
    return InspectionPage(items=items, total=total or 0)
