"""GeminiProvider with the real SDK, but simulated HTTP responses from Google."""

import asyncio
import base64
import json
from collections.abc import Callable

import httpx2
import pytest
from google.genai import types

from app.modules.analyses import gemini
from app.modules.analyses.defects import DefectType
from app.modules.analyses.gemini import GeminiProvider
from app.modules.analyses.vision import VisionError, VisionErrorCode

pytestmark = pytest.mark.anyio


def provider_with(handler: Callable, timeout_seconds: float = 5) -> GeminiProvider:
    options = types.HttpOptions(async_client_args={"transport": httpx2.MockTransport(handler)})
    return GeminiProvider("test-key", "test-model", timeout_seconds, options)


def answer(text: str) -> httpx2.Response:
    output = {"type": "model_output", "content": [{"type": "text", "text": text}]}
    return httpx2.Response(
        200,
        json={
            "id": "1",
            "object": "interaction",
            "status": "completed",
            "created": "2026-08-03T09:00:00Z",
            "updated": "2026-08-03T09:00:00Z",
            "steps": [output],
        },
    )


async def test_photo_is_sent_and_the_answer_is_parsed() -> None:
    requests = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(json.loads(request.content))
        return answer('{"predicted_defect_type": "Paint Issue", "confidence": 0.7}')

    provider = provider_with(handler)
    prediction = await provider.classify(b"photo", "image/png")
    await provider.close()

    assert (prediction.defect_type, prediction.confidence) == (DefectType.PAINT_ISSUE, 0.7)
    [body] = requests
    assert body["model"] == "test-model"
    assert body["store"] is False
    [user_input] = body["input"]
    assert user_input["content"][1] == {
        "type": "image",
        "data": base64.b64encode(b"photo").decode(),
        "mime_type": "image/png",
    }


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (400, VisionErrorCode.PROVIDER_ERROR),
        (401, VisionErrorCode.PROVIDER_ERROR),
        (429, VisionErrorCode.RATE_LIMITED),
        (500, VisionErrorCode.PROVIDER_ERROR),
    ],
)
async def test_http_errors_are_translated_without_retrying(
    status: int, code: VisionErrorCode
) -> None:
    calls = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(status, json={"error": {"message": "secret detail"}})

    with pytest.raises(VisionError) as error:
        await provider_with(handler).classify(b"photo", "image/png")

    assert error.value.code == code
    assert "secret detail" not in error.value.message
    assert calls == 1


async def test_slow_answer_times_out() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(5)
        return answer("{}")

    with pytest.raises(VisionError) as error:
        await provider_with(handler, timeout_seconds=0.05).classify(b"photo", "image/png")

    assert error.value.code == VisionErrorCode.TIMEOUT


async def test_lost_connection_is_a_provider_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("no network")

    with pytest.raises(VisionError) as error:
        await provider_with(handler).classify(b"photo", "image/png")

    assert error.value.code == VisionErrorCode.PROVIDER_ERROR


async def test_empty_answer_is_invalid() -> None:
    with pytest.raises(VisionError) as error:
        await provider_with(lambda request: answer("")).classify(b"photo", "image/png")

    assert error.value.code == VisionErrorCode.INVALID_RESPONSE


@pytest.mark.parametrize("second_status", [200, 503])
async def test_overload_is_retried_once(
    monkeypatch: pytest.MonkeyPatch, second_status: int
) -> None:
    monkeypatch.setattr(gemini, "RETRY_DELAY_SECONDS", 0)
    overloaded = httpx2.Response(503, json={"error": {"message": "high demand"}})
    success = answer('{"predicted_defect_type": "Dent"}')
    # A third request would find the list empty and fail the test.
    responses = [overloaded, success if second_status == 200 else overloaded]
    provider = provider_with(lambda request: responses.pop(0))

    if second_status == 200:
        assert (await provider.classify(b"photo", "image/png")).defect_type == DefectType.DENT
    else:
        with pytest.raises(VisionError) as error:
            await provider.classify(b"photo", "image/png")
        assert error.value.code == VisionErrorCode.PROVIDER_ERROR
    assert responses == []


async def test_time_limit_includes_the_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gemini, "RETRY_DELAY_SECONDS", 5)
    provider = provider_with(lambda request: httpx2.Response(503, json={}), timeout_seconds=0.2)

    with pytest.raises(VisionError) as error:
        await provider.classify(b"photo", "image/png")

    assert error.value.code == VisionErrorCode.TIMEOUT


async def test_environment_cannot_change_the_google_service(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.setenv("GOOGLE_GENAI_USE_ENTERPRISE", "true")
    hosts = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        hosts.append(request.url.host)
        return answer('{"predicted_defect_type": "Dent"}')

    await provider_with(handler).classify(b"photo", "image/png")

    assert hosts == ["generativelanguage.googleapis.com"]
