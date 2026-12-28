import pytest
from factories import save_inspection
from httpx import AsyncClient

from app.modules.analyses.defects import DefectType
from app.seed import USERS

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

ENGINEER, SUPERVISOR = ({"X-User-Id": str(user["id"])} for user in USERS)


@pytest.fixture
async def client(api_client: AsyncClient) -> AsyncClient:
    await save_inspection(DefectType.DENT, DefectType.DENT)
    # The final decision counts: this one passed, although the AI predicted a dent.
    await save_inspection(DefectType.NO_DEFECT, DefectType.DENT)
    await save_inspection(DefectType.SCRATCH, None)
    await save_inspection(DefectType.NO_DEFECT, DefectType.NO_DEFECT, batch_id="BATCH-002")
    return api_client


@pytest.mark.parametrize("headers", [ENGINEER, SUPERVISOR])
async def test_both_roles_see_all_batches(client: AsyncClient, headers: dict) -> None:
    response = await client.get("/dashboard", headers=headers)

    assert response.status_code == 200
    assert response.json() == {
        "total_inspected": 4,
        "passed": 2,
        "rejected": 2,
        "defect_rate": 50.0,
        "ai_accepted": 2,
        "ai_predictions": 3,
        "ai_acceptance_rate": 66.7,
        "defect_breakdown": {
            "Scratch": 1,
            "Dent": 1,
            "Paint Issue": 0,
            "Missing Component": 0,
        },
    }


async def test_dashboard_for_one_batch(client: AsyncClient) -> None:
    response = await client.get("/dashboard", params={"batch_id": "BATCH-001"}, headers=ENGINEER)

    body = response.json()
    assert (body["total_inspected"], body["passed"], body["rejected"]) == (3, 1, 2)
    assert (body["defect_rate"], body["ai_acceptance_rate"]) == (66.7, 50.0)


async def test_dashboard_without_inspections(api_client: AsyncClient) -> None:
    response = await api_client.get("/dashboard", headers=ENGINEER)

    assert response.status_code == 200
    assert response.json()["total_inspected"] == 0
    assert response.json()["defect_rate"] is None


async def test_unknown_user_cannot_view(api_client: AsyncClient) -> None:
    assert (await api_client.get("/dashboard")).status_code == 401


async def test_unknown_filter_is_rejected(api_client: AsyncClient) -> None:
    response = await api_client.get("/dashboard", params={"batch": "X"}, headers=ENGINEER)

    assert response.status_code == 422
