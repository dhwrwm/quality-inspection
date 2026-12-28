import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select

from app.main import app
from app.modules.analyses.defects import DefectType
from app.modules.analyses.models import AiAnalysis, AnalysisStatus
from app.modules.inspections.models import Inspection
from app.seed import USERS

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

ENGINEER, SUPERVISOR = ({"X-User-Id": str(user["id"])} for user in USERS)


async def create_analysis(
    status: AnalysisStatus = AnalysisStatus.SUCCEEDED,
    prediction: DefectType | None = DefectType.DENT,
) -> UUID:
    succeeded = status == AnalysisStatus.SUCCEEDED
    analysis = AiAnalysis(
        image_ref="unit.jpg",
        uploaded_by=USERS[0]["id"],
        provider="fake",
        model="fake-1",
        status=status,
        predicted_defect_type=prediction if succeeded else None,
        confidence=0.83 if succeeded else None,
        error_code="timeout" if status == AnalysisStatus.FAILED else None,
        completed_at=None if status == AnalysisStatus.PENDING else datetime.now(UTC),
    )
    async with app.state.session_factory.begin() as session:
        session.add(analysis)
    return analysis.id


async def count_inspections() -> int:
    async with app.state.session_factory() as session:
        return await session.scalar(select(func.count()).select_from(Inspection))


async def submit(
    client: AsyncClient,
    analysis_id: UUID,
    headers: dict[str, str] = ENGINEER,
    **changes: object,
) -> Response:
    body = {
        "ai_analysis_id": str(analysis_id),
        "batch_id": "BATCH-001",
        "final_defect_type": "Dent",
    }
    return await client.post("/inspections", json=body | changes, headers=headers)


async def test_override_is_saved_with_the_original_prediction(api_client: AsyncClient) -> None:
    analysis_id = await create_analysis()

    response = await submit(
        api_client, analysis_id, final_defect_type="Paint Issue", comments=" Not a dent "
    )

    assert response.status_code == 201
    body = response.json()
    assert datetime.fromisoformat(body.pop("inspected_at")).tzinfo is not None
    async with app.state.session_factory() as session:
        inspection = (await session.scalars(select(Inspection))).one()
        analysis = await session.get(AiAnalysis, analysis_id)
    assert body == {
        "id": str(inspection.id),
        "ai_analysis_id": str(analysis_id),
        "batch_id": "BATCH-001",
        "image_ref": "unit.jpg",
        "ai_predicted_defect_type": "Dent",
        "ai_confidence": 0.83,
        "final_defect_type": "Paint Issue",
        "was_overridden": True,
        "comments": "Not a dent",
        "inspector": "Demo Quality Engineer",
    }
    assert inspection.was_overridden is True
    assert inspection.final_defect_type == DefectType.PAINT_ISSUE
    assert inspection.inspector_id == USERS[0]["id"]
    assert analysis.predicted_defect_type == DefectType.DENT


async def test_accepted_prediction_is_not_an_override(api_client: AsyncClient) -> None:
    analysis_id = await create_analysis(prediction=DefectType.NO_DEFECT)

    response = await submit(api_client, analysis_id, final_defect_type="No Defect", comments="  ")

    assert response.status_code == 201
    assert response.json()["was_overridden"] is False
    assert response.json()["comments"] is None


async def test_failed_analysis_can_be_classified_manually(api_client: AsyncClient) -> None:
    response = await submit(api_client, await create_analysis(AnalysisStatus.FAILED))

    assert response.status_code == 201
    assert response.json()["ai_predicted_defect_type"] is None
    assert response.json()["was_overridden"] is None


@pytest.mark.parametrize("headers", [{}, {"X-User-Id": "not-a-uuid"}, {"X-User-Id": str(uuid4())}])
async def test_unknown_user_is_rejected(api_client: AsyncClient, headers: dict) -> None:
    response = await submit(api_client, await create_analysis(), headers)

    assert response.status_code == 401
    assert await count_inspections() == 0


async def test_supervisor_cannot_submit(api_client: AsyncClient) -> None:
    response = await submit(api_client, await create_analysis(), SUPERVISOR)

    assert response.status_code == 403
    assert await count_inspections() == 0


async def test_role_sent_by_the_client_is_ignored(api_client: AsyncClient) -> None:
    headers = SUPERVISOR | {"X-User-Role": "QUALITY_ENGINEER"}

    assert (await submit(api_client, await create_analysis(), headers)).status_code == 403


async def test_unknown_analysis_and_batch_are_not_found(api_client: AsyncClient) -> None:
    unknown_analysis = await submit(api_client, uuid4())
    unknown_batch = await submit(api_client, await create_analysis(), batch_id="BATCH-999")

    assert (unknown_analysis.status_code, unknown_batch.status_code) == (404, 404)
    assert unknown_analysis.json() == {"detail": "Analysis not found"}
    assert unknown_batch.json() == {"detail": "Batch not found"}


async def test_pending_analysis_cannot_be_submitted(api_client: AsyncClient) -> None:
    response = await submit(api_client, await create_analysis(AnalysisStatus.PENDING))

    assert response.status_code == 409
    assert await count_inspections() == 0


async def test_simultaneous_submissions_save_only_one(api_client: AsyncClient) -> None:
    analysis_id = await create_analysis()

    responses = await asyncio.gather(*(submit(api_client, analysis_id) for _ in range(2)))

    assert sorted(response.status_code for response in responses) == [201, 409]
    assert await count_inspections() == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"final_defect_type": "Rust"},
        {"was_overridden": False},
        {"inspector": "Someone Else"},
        {"comments": "x" * 2001},
        {"comments": "a\x00b"},
        {"batch_id": "a\x00b"},
    ],
)
async def test_invalid_submission_is_rejected(api_client: AsyncClient, changes: dict) -> None:
    response = await submit(api_client, await create_analysis(), **changes)

    assert response.status_code == 422
    assert await count_inspections() == 0


# Sent as raw text, because these values cannot be written as standard JSON.
@pytest.mark.parametrize("comments", ["NaN", r'"\ud800"'])
async def test_input_that_cannot_be_echoed_is_rejected(
    api_client: AsyncClient, comments: str
) -> None:
    body = (
        f'{{"ai_analysis_id": "{await create_analysis()}", "batch_id": "BATCH-001",'
        f' "final_defect_type": "Dent", "comments": {comments}}}'
    )

    response = await api_client.post(
        "/inspections", content=body, headers=ENGINEER | {"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error["loc"] == ["body", "comments"]
    assert set(error) == {"type", "loc", "msg"}
    assert await count_inspections() == 0
