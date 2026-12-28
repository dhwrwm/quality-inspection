import pytest
from httpx import AsyncClient

from app.seed import BATCHES, USERS

pytestmark = [pytest.mark.integration, pytest.mark.anyio]


async def test_users_are_listed_without_choosing_one_first(api_client: AsyncClient) -> None:
    response = await api_client.get("/users")

    assert response.status_code == 200
    assert response.json() == [
        {"id": str(USERS[1]["id"]), "name": "Daniel Reyes", "role": "PRODUCTION_SUPERVISOR"},
        {"id": str(USERS[0]["id"]), "name": "Priya Singh", "role": "QUALITY_ENGINEER"},
    ]


@pytest.mark.parametrize("user", USERS)
async def test_batches_are_listed_for_both_roles(api_client: AsyncClient, user: dict) -> None:
    response = await api_client.get("/batches", headers={"X-User-Id": str(user["id"])})

    assert response.status_code == 200
    assert response.json() == BATCHES


async def test_unknown_user_cannot_list_batches(api_client: AsyncClient) -> None:
    assert (await api_client.get("/batches")).status_code == 401
