"""Изображения и многостраничный TIFF: текст через RapidOCR eslav."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from core.models import ExtractionResult
from extractors.base import TextExtractor
from extractors.ocr_engine import recognize_pil

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif")


class ImageExtractor(TextExtractor):
    def supported_extensions(self) -> list[str]:
        return list(IMAGE_EXTENSIONS)

    def extract(self, file_path: Path) -> ExtractionResult:
        pages: list[str] = []
        with Image.open(file_path) as image:
            frames = getattr(image, "n_frames", 1)
            for index in range(frames):
                image.seek(index)
                text = recognize_pil(image.copy()).strip()
                if text:
                    pages.append(text)

        return ExtractionResult(
            text="\n\n".join(pages),
            source_format="image",
            pages=pages,
            metadata={"file_name": file_path.name, "total_pages": len(pages)},
        )
