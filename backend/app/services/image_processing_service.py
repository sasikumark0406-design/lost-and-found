"""Image validation, decoding, and preprocessing using Pillow."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Optional
import uuid

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import ALLOWED_IMAGE_CONTENT_TYPES, Settings, get_settings


@dataclass
class ProcessedImage:
    """Validated image payload ready for storage and CLIP embedding inference."""

    raw_bytes: bytes
    pil_image: Image.Image
    original_filename: str
    stored_filename: str
    content_type: str


class ImageProcessingService:
    """Validates uploaded images and prevents corrupted/oversized inputs."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()

    async def process_upload(self, image: Optional[UploadFile]) -> Optional[ProcessedImage]:
        """Validate MIME type, byte size, and Pillow image integrity."""
        if image is None or not image.filename:
            return None

        content_type = (image.content_type or "").lower()
        if content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported image type. Allowed formats: JPEG, PNG, WEBP, GIF.",
            )

        raw_bytes = await image.read()
        if not raw_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded image file is empty.",
            )

        if len(raw_bytes) > self._settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=(
                    f"Image exceeds maximum allowed size of "
                    f"{self._settings.max_upload_size_mb} MB."
                ),
            )

        pil_image = self.decode_bytes(raw_bytes)

        ext = Path(image.filename).suffix.lower()
        if ext not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            ext = {
                "image/jpeg": ".jpg",
                "image/png": ".png",
                "image/webp": ".webp",
                "image/gif": ".gif",
            }.get(content_type, ".jpg")

        stored_filename = f"{uuid.uuid4().hex}{ext}"

        return ProcessedImage(
            raw_bytes=raw_bytes,
            pil_image=pil_image,
            original_filename=image.filename,
            stored_filename=stored_filename,
            content_type=content_type,
        )

    @staticmethod
    def decode_bytes(raw_bytes: bytes) -> Image.Image:
        """Verify image integrity and convert to normalized RGB PIL Image."""
        try:
            with Image.open(BytesIO(raw_bytes)) as probe:
                probe.verify()
            with Image.open(BytesIO(raw_bytes)) as img:
                transposed = ImageOps.exif_transpose(img)
                return transposed.convert("RGB")
        except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded image appears corrupted or unreadable.",
            ) from exc


_image_processing_service = ImageProcessingService()


def get_image_processing_service() -> ImageProcessingService:
    """Dependency provider for image processing."""
    return _image_processing_service

