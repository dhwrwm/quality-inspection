import logging
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analyses.images import ImageStore, detect_image_type
from app.modules.analyses.models import AiAnalysis, AnalysisStatus
from app.modules.analyses.vision import VisionError, VisionErrorCode, VisionProvider
from app.modules.users.models import User

logger = logging.getLogger(__name__)


class UnsupportedImageError(Exception):
    """The upload is not a supported type of image."""


async def analyse_image(
    session: AsyncSession,
    provider: VisionProvider,
    images: ImageStore,
    uploader: User,
    content: bytes,
) -> AiAnalysis:
    """Store an image and record the AI's prediction, or why there is none."""
    image_type = detect_image_type(content)
    if image_type is None:
        raise UnsupportedImageError("The image must be a JPEG, PNG or WebP")

    image_ref = await images.save(content, image_type)
    analysis = AiAnalysis(
        image_ref=image_ref,
        uploaded_by=uploader.id,
        status=AnalysisStatus.PENDING,
        provider=provider.name,
        model=provider.model,
    )
    session.add(analysis)
    try:
        # Also returns the connection to the pool, so none is held during the slow AI call.
        await session.commit()
    except Exception:
        # Without a row, nothing would ever refer to the image.
        await images.delete(image_ref)
        raise

    try:
        prediction = await provider.classify(content, image_type.media_type)
    except Exception as error:  # Whatever fails, the analysis must not stay pending.
        # Only the type: the message and traceback can repeat the provider's raw answer.
        cause = type(error.__cause__ or error).__name__
        if not isinstance(error, VisionError):
            error = VisionError(VisionErrorCode.PROVIDER_ERROR, "The AI call failed")
        logger.warning("Analysis %s failed: %s (%s)", analysis.id, error.code, cause)
        analysis.status = AnalysisStatus.FAILED
        analysis.error_code = error.code
        analysis.error_message = error.message
        analysis.raw_response = error.raw_response
    else:
        analysis.status = AnalysisStatus.SUCCEEDED
        analysis.predicted_defect_type = prediction.defect_type
        analysis.confidence = prediction.confidence
        analysis.raw_response = prediction.raw_response
    analysis.completed_at = datetime.now(UTC)
    await session.commit()
    return analysis
