from typing import Annotated

from fastapi import Depends, Request

from app.modules.analyses.images import ImageStore
from app.modules.analyses.vision import VisionProvider


def get_vision_provider(request: Request) -> VisionProvider:
    return request.app.state.vision_provider


def get_image_store(request: Request) -> ImageStore:
    return request.app.state.image_store


VisionProviderDep = Annotated[VisionProvider, Depends(get_vision_provider)]
ImageStoreDep = Annotated[ImageStore, Depends(get_image_store)]
