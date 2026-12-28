"""The only module that knows about Google Gemini."""

import asyncio
import base64

from google import genai
from google.genai import types

# The SDK has no public path for these. uv.lock pins the version, and tests cover each error.
from google.genai._interactions import APIError, APITimeoutError, RateLimitError

from app.modules.analyses.vision import (
    ANSWER_SCHEMA,
    PROMPT,
    Prediction,
    VisionError,
    VisionErrorCode,
    parse_answer,
)

HTTP_SERVICE_UNAVAILABLE = 503
RETRY_DELAY_SECONDS = 1


class GeminiProvider:
    name = "google"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float,
        http_options: types.HttpOptions | None = None,
    ) -> None:
        self.model = model
        self._timeout_seconds = timeout_seconds
        options = http_options or types.HttpOptions()
        # The SDK retries many errors by default. classify() retries only a brief overload.
        options.retry_options = types.HttpRetryOptions(attempts=1)
        self._client = genai.Client(
            # Otherwise an environment variable could send photos to Google's enterprise service.
            enterprise=False,
            api_key=api_key,
            http_options=options,
        )

    async def classify(self, image: bytes, media_type: str) -> Prediction:
        try:
            # The SDK's timeout covers each network operation. This one covers everything,
            # including the retry.
            async with asyncio.timeout(self._timeout_seconds):
                try:
                    text = await self._ask(image, media_type)
                except APIError as error:
                    if error.status_code != HTTP_SERVICE_UNAVAILABLE:
                        raise
                    # Gemini is briefly overloaded quite often, and one more try usually works.
                    await asyncio.sleep(RETRY_DELAY_SECONDS)
                    text = await self._ask(image, media_type)
        except (TimeoutError, APITimeoutError) as error:
            raise VisionError(VisionErrorCode.TIMEOUT, "The AI took too long to answer") from error
        except RateLimitError as error:
            raise VisionError(
                VisionErrorCode.RATE_LIMITED, "The AI's request limit has been reached"
            ) from error
        except APIError as error:
            raise VisionError(
                VisionErrorCode.PROVIDER_ERROR, "The AI service is unavailable"
            ) from error
        return parse_answer(text)

    async def _ask(self, image: bytes, media_type: str) -> str:
        interaction = await self._client.aio.interactions.create(
            model=self.model,
            input=[
                {"type": "text", "text": PROMPT},
                {
                    "type": "image",
                    "data": base64.b64encode(image).decode(),
                    "mime_type": media_type,
                },
            ],
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": ANSWER_SCHEMA,
            },
            # Do not keep the request on Google's side for later retrieval.
            store=False,
            timeout=self._timeout_seconds,
        )
        return interaction.output_text or ""

    async def close(self) -> None:
        await self._client.aio.aclose()
