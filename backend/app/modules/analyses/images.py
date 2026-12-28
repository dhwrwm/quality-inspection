from pathlib import Path
from typing import NamedTuple
from uuid import uuid4

from anyio import to_thread

MAX_IMAGE_BYTES = 10 * 1024 * 1024
# The image, plus room for the multipart form around it.
MAX_REQUEST_BYTES = MAX_IMAGE_BYTES + 100 * 1024


class ImageType(NamedTuple):
    media_type: str
    extension: str


JPEG = ImageType("image/jpeg", ".jpg")
PNG = ImageType("image/png", ".png")
WEBP = ImageType("image/webp", ".webp")
IMAGE_TYPES = (JPEG, PNG, WEBP)


def detect_image_type(content: bytes) -> ImageType | None:
    """Identify an image by its first bytes. Client-supplied names and types are not trusted."""
    if content.startswith(b"\xff\xd8\xff"):
        return JPEG
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return PNG
    if content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return WEBP
    return None


class ImageStore:
    """Keeps uploaded images in a local folder, under generated names."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    async def save(self, content: bytes, image_type: ImageType) -> str:
        """Store an image and return the reference that identifies it."""
        image_ref = f"{uuid4()}{image_type.extension}"
        # File access blocks, so it runs in a thread to keep other requests moving.
        try:
            await to_thread.run_sync(self._write, image_ref, content)
        except OSError:
            # A full disk can leave part of the file behind.
            await self.delete(image_ref)
            raise
        return image_ref

    async def delete(self, image_ref: str) -> None:
        await to_thread.run_sync(lambda: self.path(image_ref).unlink(missing_ok=True))

    def _write(self, image_ref: str, content: bytes) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        self.path(image_ref).write_bytes(content)

    def path(self, image_ref: str) -> Path:
        return self._directory / image_ref
