from pathlib import Path

import pytest

from app.modules.analyses.images import JPEG, PNG, WEBP, ImageStore, ImageType, detect_image_type


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (b"\xff\xd8\xff\xe0rest", JPEG),
        (b"\x89PNG\r\n\x1a\nrest", PNG),
        (b"RIFF\x00\x00\x00\x00WEBPrest", WEBP),
        (b"RIFF\x00\x00\x00\x00WAVErest", None),
        (b"GIF89a", None),
        (b"<svg onload='alert(1)'>", None),
        (b"", None),
    ],
)
def test_image_type_comes_from_the_content(content: bytes, expected: ImageType | None) -> None:
    assert detect_image_type(content) == expected


@pytest.mark.anyio
async def test_images_get_unique_names(tmp_path: Path) -> None:
    store = ImageStore(tmp_path / "new folder")

    first, second = await store.save(b"one", PNG), await store.save(b"two", PNG)

    assert first != second
    assert store.path(first).read_bytes() == b"one"
    assert store.path(second).read_bytes() == b"two"


@pytest.mark.anyio
async def test_partly_written_image_is_removed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def disk_full(path: Path, content: bytes) -> None:
        path.touch()
        raise OSError("No space left on device")

    monkeypatch.setattr(Path, "write_bytes", disk_full)

    with pytest.raises(OSError, match="No space"):
        await ImageStore(tmp_path).save(b"photo", PNG)

    assert list(tmp_path.iterdir()) == []
