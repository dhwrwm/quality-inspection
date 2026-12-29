import asyncio
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.modules.analyses.defects import DefectType
from app.modules.analyses.images import MAX_IMAGE_BYTES, MAX_REQUEST_BYTES
from app.modules.analyses.models import AiAnalysis, AnalysisStatus
from app.modules.analyses.vision import Prediction, VisionError, VisionErrorCode
from app.seed import USERS

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

ENGINEER, SUPERVISOR = ({"X-User-Id": str(user["id"])} for user in USERS)
PNG = b"\x89PNG\r\n\x1a\nphoto"


class FakeProvider:
    name = "fake"
    model = "fake-1"

    def __init__(self) -> None:
        self.error: Exception | None = None
        self.images: list[tuple[bytes, str]] = []
        self.status_during_call: AnalysisStatus | None = None
        self.connections_during_call: int | None = None

    async def classify(self, image: bytes, media_type: str) -> Prediction:
        self.images.append((image, media_type))
        self.connections_during_call = app.state.engine.pool.checkedout()
        async with app.state.session_factory() as session:
            self.status_during_call = await session.scalar(select(AiAnalysis.status))
        if self.error:
            raise self.error
        return Prediction(DefectType.DENT, 0.83, {"text": "raw"})

    async def close(self) -> None:
        pass


@pytest.fixture
async def provider(api_client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> FakeProvider:
    provider = FakeProvider()
    monkeypatch.setattr(app.state, "vision_provider", provider)
    return provider


async def upload(
    client: AsyncClient, content: bytes = PNG, headers: dict[str, str] = ENGINEER
) -> Response:
    # The name and type are wrong on purpose: only the content counts.
    files = {"image": ("../../evil.html", content, "text/html")}
    return await client.post("/analyses", files=files, headers=headers)


async def count_analyses() -> int:
    async with app.state.session_factory() as session:
        return await session.scalar(select(func.count()).select_from(AiAnalysis))


async def test_prediction_is_saved_and_returned(
    api_client: AsyncClient, provider: FakeProvider
) -> None:
    response = await upload(api_client)

    assert response.status_code == 201
    body = response.json()
    assert (body["status"], body["predicted_defect_type"]) == ("succeeded", "Dent")
    assert (body["confidence"], body["provider"], body["model"]) == (0.83, "fake", "fake-1")
    assert "raw_response" not in body
    assert provider.images == [(PNG, "image/png")]
    async with app.state.session_factory() as session:
        analysis = (await session.scalars(select(AiAnalysis))).one()
    assert str(analysis.id) == body["id"]
    assert analysis.uploaded_by == USERS[0]["id"]
    assert analysis.raw_response == {"text": "raw"}
    assert analysis.completed_at is not None


async def test_pending_row_is_committed_and_no_connection_held_during_the_call(
    api_client: AsyncClient, provider: FakeProvider
) -> None:
    await upload(api_client)

    assert provider.status_during_call == AnalysisStatus.PENDING
    assert provider.connections_during_call == 0


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (VisionError(VisionErrorCode.TIMEOUT, "Too slow"), "timeout"),
        (VisionError(VisionErrorCode.INVALID_RESPONSE, "Bad", {"text": "?"}), "invalid_response"),
        (RuntimeError("secret detail"), "provider_error"),
    ],
)
async def test_failure_is_saved_and_can_be_classified_manually(
    api_client: AsyncClient, provider: FakeProvider, error: Exception, code: str
) -> None:
    provider.error = error

    response = await upload(api_client)

    assert response.status_code == 201
    body = response.json()
    assert (body["status"], body["error_code"]) == ("failed", code)
    assert body["predicted_defect_type"] is None
    assert "secret detail" not in response.text
    submission = {
        "ai_analysis_id": body["id"],
        "batch_id": "BATCH-001",
        "final_defect_type": "Dent",
    }
    inspection = await api_client.post("/inspections", json=submission, headers=ENGINEER)
    assert inspection.status_code == 201
    assert inspection.json()["was_overridden"] is None


async def test_failure_is_logged_without_the_providers_message(
    api_client: AsyncClient, provider: FakeProvider, caplog: pytest.LogCaptureFixture
) -> None:
    provider.error = VisionError(VisionErrorCode.PROVIDER_ERROR, "Unavailable")
    provider.error.__cause__ = ConnectionError("secret detail")

    analysis_id = (await upload(api_client)).json()["id"]

    assert f"Analysis {analysis_id} failed: provider_error (ConnectionError)" in caplog.text
    assert "secret detail" not in caplog.text


async def test_without_an_api_key_the_analysis_fails_clearly(api_client: AsyncClient) -> None:
    response = await upload(api_client)

    assert response.status_code == 201
    assert response.json()["error_code"] == "not_configured"


@pytest.mark.parametrize(("headers", "status"), [({}, 401), (SUPERVISOR, 403)])
async def test_only_engineers_can_upload(
    api_client: AsyncClient, provider: FakeProvider, headers: dict, status: int
) -> None:
    assert (await upload(api_client, headers=headers)).status_code == status
    assert provider.images == []
    assert await count_analyses() == 0


@pytest.mark.parametrize(
    ("content", "status"),
    [(b"<html>", 415), (b"", 415), (PNG.ljust(MAX_IMAGE_BYTES + 1, b"x"), 413)],
)
async def test_unusable_upload_is_rejected_before_the_ai_call(
    api_client: AsyncClient, provider: FakeProvider, tmp_path: Path, content: bytes, status: int
) -> None:
    assert (await upload(api_client, content)).status_code == status
    assert provider.images == []
    assert await count_analyses() == 0
    assert not (tmp_path / "uploads").exists()


async def test_missing_file_is_rejected(api_client: AsyncClient) -> None:
    assert (await api_client.post("/analyses", headers=ENGINEER)).status_code == 422


async def test_image_is_served_with_its_real_type(
    api_client: AsyncClient, provider: FakeProvider
) -> None:
    analysis_id = (await upload(api_client)).json()["id"]

    response = await api_client.get(f"/analyses/{analysis_id}/image")

    assert response.status_code == 200
    assert response.content == PNG
    assert response.headers["content-type"] == "image/png"
    assert response.headers["x-content-type-options"] == "nosniff"


async def test_missing_image_is_not_found(
    api_client: AsyncClient, provider: FakeProvider, tmp_path: Path
) -> None:
    body = (await upload(api_client)).json()
    (tmp_path / "uploads" / body["image_ref"]).unlink()

    assert (await api_client.get(f"/analyses/{body['id']}/image")).status_code == 404
    assert (await api_client.get(f"/analyses/{uuid4()}/image")).status_code == 404


@pytest.mark.parametrize("declare_length", [True, False])
async def test_oversized_request_is_stopped_while_uploading(
    api_client: AsyncClient, declare_length: bool
) -> None:
    chunk = b"x" * 1024 * 1024
    chunks_sent = 0

    async def body():
        nonlocal chunks_sent
        yield b'--b\r\nContent-Disposition: form-data; name="image"; filename="a"\r\n\r\n'
        for _ in range(50):
            chunks_sent += 1
            yield chunk

    headers = {"Content-Type": "multipart/form-data; boundary=b"}
    if declare_length:
        headers["Content-Length"] = str(50 * len(chunk))

    # No user header: the limit applies before the user is checked.
    response = await api_client.post("/analyses", content=body(), headers=headers)

    assert response.status_code == 413
    assert chunks_sent <= MAX_REQUEST_BYTES // len(chunk) + 1


async def test_download_holds_no_database_connection(
    api_client: AsyncClient, provider: FakeProvider
) -> None:
    analysis_id = (await upload(api_client)).json()["id"]
    connections = []

    async def receive() -> None:
        # The client stays connected and sends nothing more.
        await asyncio.Event().wait()

    async def send(message: dict) -> None:
        connections.append(app.state.engine.pool.checkedout())

    path = f"/analyses/{analysis_id}/image"
    scope = {
        "type": "http",
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [],
    }
    async with asyncio.timeout(5):
        await app(scope, receive, send)

    assert len(connections) >= 2
    assert set(connections) == {0}


async def test_photo_is_removed_when_its_row_cannot_be_saved(
    api_client: AsyncClient,
    provider: FakeProvider,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail(self: AsyncSession) -> None:
        raise ConnectionError("database is gone")

    monkeypatch.setattr(AsyncSession, "commit", fail)

    with pytest.raises(ConnectionError):
        await upload(api_client)

    assert list((tmp_path / "uploads").iterdir()) == []
    assert provider.images == []
