from __future__ import annotations

from pathlib import Path

import pdfplumber

from core.models import ExtractionResult
from extractors.base import TextExtractor
from extractors.ocr_engine import recognize_pil

# Короче этого — страница без текстового слоя (номер страницы, пустой скан).
_MIN_TEXT_CHARS = 15
_OCR_DPI = 200


def _text_chars(text: str) -> int:
    return sum(1 for char in text if not char.isspace())


def _page_chunks(page) -> list[str]:
    chunks: list[str] = []
    text = page.extract_text()
    if text and text.strip():
        chunks.append(text)
    for table in page.extract_tables() or []:
        for row in table:
            cells = [str(cell).strip() for cell in row if cell]
            if cells:
                chunks.append(" | ".join(cells))
    return chunks


class PdfExtractor(TextExtractor):
    def supported_extensions(self) -> list[str]:
        return [".pdf"]

    def extract(self, file_path: Path) -> ExtractionResult:
        pages: list[str] = []
        with pdfplumber.open(str(file_path)) as pdf:
            page_count = len(pdf.pages)
            for page in pdf.pages:
                chunks = _page_chunks(page)
                layer = "\n\n".join(chunks)
                if _text_chars(layer) < _MIN_TEXT_CHARS:
                    image = page.to_image(resolution=_OCR_DPI).original
                    recognized = recognize_pil(image).strip()
                    chunks = [recognized] if recognized else []
                if chunks:
                    pages.append("\n\n".join(chunks))

        return ExtractionResult(
            text="\n\n".join(pages),
            source_format="pdf",
            pages=pages,
            metadata={"file_name": file_path.name, "total_pages": page_count},
        )
