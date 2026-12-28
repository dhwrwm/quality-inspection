from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient

from app.main import app
from app.modules.analyses.defects import DefectType
from app.modules.analyses.models import AiAnalysis, AnalysisStatus
from app.modules.inspections.models import Inspection
from app.seed import USERS

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

ENGINEER, SUPERVISOR = ({"X-User-Id": str(user["id"])} for user in USERS)
START = datetime(2026, 8, 3, 9, 0, tzinfo=UTC)

# Final defect type, prediction (None: the AI call failed), batch, minutes after START.
RECORDS = [
    (DefectType.DENT, DefectType.DENT, "BATCH-001", 0),
    (DefectType.PAINT_ISSUE, DefectType.DENT, "BATCH-001", 1),
    (DefectType.DENT, None, "BATCH-002", 2),
    # Same time as the previous record, to test that paging is stable.
    (DefectType.NO_DEFECT, DefectType.NO_DEFECT, "BATCH-002", 2),
]


@pytest.fixture
async def client(api_client: AsyncClient) -> AsyncClient:
    """The API with RECORDS saved. Each image_ref is the record's index."""
    async with app.state.session_factory.begin() as session:
        for index, (final, prediction, batch_id, minutes) in enumerate(RECORDS):
            analysis = AiAnalysis(
                image_ref=str(index),
                uploaded_by=USERS[0]["id"],
                provider="fake",
                model="fake-1",
                status=AnalysisStatus.SUCCEEDED if prediction else AnalysisStatus.FAILED,
                predicted_defect_type=prediction,
                error_code=None if prediction else "timeout",
                completed_at=START,
            )
            session.add(analysis)
            await session.flush()
            session.add(
                Inspection(
                    ai_analysis_id=analysis.id,
                    batch_id=batch_id,
                    final_defect_type=final,
                    was_overridden=final != prediction if prediction else None,
                    inspector_id=USERS[0]["id"],
                    inspected_at=START + timedelta(minutes=minutes),
                )
            )
    return api_client


async def image_refs(client: AsyncClient, **params: object) -> list[str]:
    response = await client.get("/inspections", params=params, headers=ENGINEER)
    assert response.status_code == 200
    return [item["image_ref"] for item in response.json()["items"]]


@pytest.mark.parametrize("headers", [ENGINEER, SUPERVISOR])
async def test_both_roles_see_inspections_newest_first(client: AsyncClient, headers: dict) -> None:
    response = await client.get("/inspections", headers=headers)

    assert response.status_code == 200
    body = response.json()
    refs = [item["image_ref"] for item in body["items"]]
    assert body["total"] == 4
    assert set(refs[:2]) == {"2", "3"}
    assert refs[2:] == ["1", "0"]


async def test_rows_show_the_decision_and_the_ai_result(client: AsyncClient) -> None:
    response = await client.get("/inspections", headers=ENGINEER)

    rows = {item["image_ref"]: item for item in response.json()["items"]}
    assert {ref: row["was_overridden"] for ref, row in rows.items()} == {
        "0": False,
        "1": True,
        "2": None,
        "3": False,
    }
    assert rows["1"]["final_defect_type"] == "Paint Issue"
    assert rows["1"]["ai_predicted_defect_type"] == "Dent"
    assert rows["1"]["inspector"] == "Demo Quality Engineer"
    assert datetime.fromisoformat(rows["1"]["inspected_at"]) == START + timedelta(minutes=1)


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        # The final decision counts, not the prediction: record 1 was predicted as Dent.
        ({"defect_type": "Dent"}, {"0", "2"}),
        ({"defect_type": "No Defect"}, {"3"}),
        ({"defect_type": "Scratch"}, set()),
        ({"batch_id": "BATCH-002"}, {"2", "3"}),
        ({"defect_type": "Dent", "batch_id": "BATCH-001"}, {"0"}),
        ({"batch_id": "BATCH-999"}, set()),
    ],
)
async def test_filters(client: AsyncClient, filters: dict, expected: set[str]) -> None:
    response = await client.get("/inspections", params=filters, headers=ENGINEER)

    assert response.status_code == 200
    assert {item["image_ref"] for item in response.json()["items"]} == expected
    assert response.json()["total"] == len(expected)


async def test_pages_cover_every_inspection_once(client: AsyncClient) -> None:
    everything = await image_refs(client)

    pages = [await image_refs(client, limit=1, offset=offset) for offset in range(5)]

    assert pages == [[ref] for ref in everything] + [[]]


async def test_total_counts_all_pages(client: AsyncClient) -> None:
    response = await client.get("/inspections", params={"limit": 1}, headers=ENGINEER)

    assert len(response.json()["items"]) == 1
    assert response.json()["total"] == 4


async def test_unknown_user_cannot_list(client: AsyncClient) -> None:
    assert (await client.get("/inspections")).status_code == 401


@pytest.mark.parametrize(
    "params",
    [
        {"defect_type": "Rust"},
        {"defect": "Dent"},
        {"batch_id": "a\x00b"},
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"offset": 10**30},
    ],
)
async def test_invalid_query_is_rejected(client: AsyncClient, params: dict) -> None:
    response = await client.get("/inspections", params=params, headers=ENGINEER)

    assert response.status_code == 422
