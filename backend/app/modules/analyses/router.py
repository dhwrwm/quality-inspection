from uuid import UUID

from fastapi import APIRouter, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.db.session import SessionDep
from app.modules.analyses import service
from app.modules.analyses.dependencies import ImageStoreDep, VisionProviderDep
from app.modules.analyses.images import IMAGE_TYPES, MAX_IMAGE_BYTES
from app.modules.analyses.models import AiAnalysis
from app.modules.analyses.schemas import AnalysisRead
from app.modules.users.dependencies import QualityEngineer

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def analyse_image(
    image: UploadFile,
    engineer: QualityEngineer,
    session: SessionDep,
    provider: VisionProviderDep,
    images: ImageStoreDep,
) -> AnalysisRead:
    """Upload a photo and get the AI's prediction.

    An AI failure also returns 201, with status "failed": the photo is saved, and the engineer can
    classify it manually.
    """
    content = await image.read(MAX_IMAGE_BYTES + 1)
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, detail="The image must be at most 10 MB"
        )
    try:
        analysis = await service.analyse_image(session, provider, images, engineer, content)
    except service.UnsupportedImageError as error:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(error)) from error
    return AnalysisRead.model_validate(analysis)


@router.get("/{analysis_id}/image")
async def get_image(analysis_id: UUID, session: SessionDep, images: ImageStoreDep) -> FileResponse:
    """Serve the photo. Open to anyone with the ID: <img> tags cannot send X-User-Id."""
    analysis = await session.get(AiAnalysis, analysis_id)
    # FastAPI closes the session only after the response is sent. Closing it now means that slow
    # downloads do not hold database connections.
    await session.close()
    if analysis is None or not images.path(analysis.image_ref).is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Image not found")
    path = images.path(analysis.image_ref)
    media_types = {image_type.extension: image_type.media_type for image_type in IMAGE_TYPES}
    return FileResponse(
        path,
        media_type=media_types.get(path.suffix),
        headers={"X-Content-Type-Options": "nosniff"},
    )
