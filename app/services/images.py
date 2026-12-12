from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads" / "products"
UPLOAD_URL = "/static/uploads/products"

MAX_IMAGES = 6
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB


class ImageError(ValueError):
    pass


def detect_extension(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


async def read_images(
    files: list[UploadFile], required: bool = True
) -> list[tuple[bytes, str]]:
    files = [file for file in files if file.filename]
    if not files:
        if required:
            raise ImageError("Voeg minstens één foto toe")
        return []
    if len(files) > MAX_IMAGES:
        raise ImageError(f"Maximaal {MAX_IMAGES} foto's per product")

    images = []
    for file in files:
        data = await file.read(MAX_IMAGE_SIZE + 1)
        if len(data) > MAX_IMAGE_SIZE:
            raise ImageError(f"{file.filename} is groter dan 5 MB")
        extension = detect_extension(data)
        if extension is None:
            raise ImageError(f"{file.filename} is geen JPG, PNG of WebP")
        images.append((data, extension))
    return images


def save_images(images: list[tuple[bytes, str]]) -> list[str]:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    urls = []
    for data, extension in images:
        filename = f"{uuid4().hex}{extension}"
        (UPLOAD_DIR / filename).write_bytes(data)
        urls.append(f"{UPLOAD_URL}/{filename}")
    return urls


def delete_images(urls: list[str]) -> None:
    for url in urls:
        (UPLOAD_DIR / url.rsplit("/", 1)[-1]).unlink(missing_ok=True)