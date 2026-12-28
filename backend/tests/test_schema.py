"""The database itself rejects invalid data, whatever the application does."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analyses.defects import DefectType
from app.modules.analyses.models import AiAnalysis, AnalysisStatus
from app.modules.inspections.models import Inspection
from app.seed import BATCHES, USERS, seed

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

ENGINEER_ID = USERS[0]["id"]
NOW = datetime.now(UTC)
SUCCEEDED = {
    "status": AnalysisStatus.SUCCEEDED,
    "predicted_defect_type": DefectType.DENT,
    "completed_at": NOW,
}
FAILED = {"status": AnalysisStatus.FAILED, "error_code": "timeout", "completed_at": NOW}


@pytest.fixture
async def session(db_session: AsyncSession) -> AsyncSession:
    await seed(db_session)
    return db_session


async def add_analysis(session: AsyncSession, **values: object) -> AiAnalysis:
    analysis = AiAnalysis(
        image_ref="unit.jpg", uploaded_by=ENGINEER_ID, provider="fake", model="fake-1", **values
    )
    session.add(analysis)
    await session.flush()
    return analysis


async def add_inspection(session: AsyncSession, analysis: AiAnalysis, **values: object) -> None:
    defaults = {"final_defect_type": DefectType.DENT, "was_overridden": False}
    session.add(
        Inspection(
            ai_analysis_id=analysis.id,
            batch_id=BATCHES[0]["id"],
            inspector_id=ENGINEER_ID,
            **(defaults | values),
        )
    )
    await session.flush()


@pytest.mark.parametrize(
    "values",
    [
        {},
        SUCCEEDED,
        SUCCEEDED | {"confidence": 0.0},
        SUCCEEDED | {"confidence": 1.0},
        FAILED,
        FAILED | {"error_message": "No answer", "raw_response": {"text": "?"}},
    ],
)
async def test_valid_analyses_are_accepted(session: AsyncSession, values: dict) -> None:
    analysis = await add_analysis(session, **values)
    await session.refresh(analysis)

    assert analysis.status == values.get("status", AnalysisStatus.PENDING)
    assert analysis.created_at.tzinfo is not None


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"predicted_defect_type": DefectType.DENT}, "prediction_matches_status"),
        (FAILED | {"predicted_defect_type": DefectType.DENT}, "prediction_matches_status"),
        (SUCCEEDED | {"predicted_defect_type": None}, "prediction_matches_status"),
        (SUCCEEDED | {"confidence": -0.01}, "confidence_range"),
        (SUCCEEDED | {"confidence": 1.01}, "confidence_range"),
        (SUCCEEDED | {"confidence": float("nan")}, "confidence_range"),
        ({"confidence": 0.5}, "confidence_requires_success"),
        (FAILED | {"confidence": 0.5}, "confidence_requires_success"),
        ({"completed_at": NOW}, "completed_at_matches_status"),
        (SUCCEEDED | {"completed_at": None}, "completed_at_matches_status"),
        (FAILED | {"completed_at": None}, "completed_at_matches_status"),
        (FAILED | {"error_code": None}, "error_matches_status"),
        (SUCCEEDED | {"error_code": "timeout"}, "error_matches_status"),
        ({"error_message": "No answer"}, "error_matches_status"),
    ],
)
async def test_invalid_analyses_are_rejected(
    session: AsyncSession, values: dict, constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=f"ck_ai_analyses_{constraint}"):
        await add_analysis(session, **values)


# Fails if a value is added to DefectType without a migration.
@pytest.mark.parametrize("defect_type", DefectType)
async def test_every_defect_type_is_accepted(
    session: AsyncSession, defect_type: DefectType
) -> None:
    analysis = await add_analysis(session, **SUCCEEDED | {"predicted_defect_type": defect_type})
    await add_inspection(session, analysis, final_defect_type=defect_type)

    stored = await session.execute(
        text(
            "SELECT predicted_defect_type, final_defect_type"
            " FROM ai_analyses JOIN inspections ON ai_analysis_id = ai_analyses.id"
        )
    )
    assert stored.one() == (defect_type.value, defect_type.value)


@pytest.mark.parametrize(
    ("table", "column"),
    [("ai_analyses", "predicted_defect_type"), ("inspections", "final_defect_type")],
)
async def test_unknown_defect_type_is_rejected(
    session: AsyncSession, table: str, column: str
) -> None:
    await add_inspection(session, await add_analysis(session, **SUCCEEDED))

    # Raw SQL, to bypass the Python enum.
    with pytest.raises(IntegrityError, match=f"ck_{table}_{column}"):
        await session.execute(text(f"UPDATE {table} SET {column} = 'Rust'"))


async def test_failed_analysis_can_be_inspected_without_override_status(
    session: AsyncSession,
) -> None:
    analysis = await add_analysis(session, **FAILED)

    await add_inspection(session, analysis, was_overridden=None)


async def test_second_inspection_of_an_analysis_is_rejected(session: AsyncSession) -> None:
    analysis = await add_analysis(session, **SUCCEEDED)
    await add_inspection(session, analysis)

    with pytest.raises(IntegrityError, match="uq_inspections_ai_analysis_id"):
        await add_inspection(session, analysis)


async def test_enum_values_are_stored_instead_of_names(session: AsyncSession) -> None:
    paint_issue = {"predicted_defect_type": DefectType.PAINT_ISSUE}
    analysis = await add_analysis(session, **SUCCEEDED | paint_issue)
    await add_inspection(session, analysis, final_defect_type=DefectType.MISSING_COMPONENT)

    # Raw SQL returns the stored text. The names would be SUCCEEDED, PAINT_ISSUE and so on.
    stored = await session.execute(
        text(
            "SELECT status, predicted_defect_type, final_defect_type"
            " FROM ai_analyses JOIN inspections ON ai_analysis_id = ai_analyses.id"
        )
    )
    assert stored.one() == ("succeeded", "Paint Issue", "Missing Component")


async def test_timestamp_columns_are_timezone_aware(db_session: AsyncSession) -> None:
    columns = await db_session.execute(
        text(
            "SELECT table_name, column_name, data_type FROM information_schema.columns"
            " WHERE table_schema = 'public' AND data_type LIKE 'timestamp%'"
        )
    )
    assert set(columns.tuples()) == {
        ("ai_analyses", "created_at", "timestamp with time zone"),
        ("ai_analyses", "completed_at", "timestamp with time zone"),
        ("inspections", "inspected_at", "timestamp with time zone"),
    }
