from __future__ import annotations

from pathlib import Path

from docx import Document

from core.docx_walk import (
    header_footer_parts,
    iter_note_paragraphs,
    iter_txbx_paragraphs,
)
from core.models import ExtractionResult
from extractors.base import TextExtractor


def _append_paragraph(parts: list[str], text: str) -> None:
    stripped = text.strip()
    if stripped:
        parts.append(stripped)


def _append_table(parts: list[str], table) -> None:
    for row in table.rows:
        cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
        if cells:
            parts.append(" | ".join(cells))


class DocxExtractor(TextExtractor):
    def supported_extensions(self) -> list[str]:
        return [".docx"]

    def extract(self, file_path: Path) -> ExtractionResult:
        doc = Document(str(file_path))
        parts: list[str] = []

        for paragraph in doc.paragraphs:
            _append_paragraph(parts, paragraph.text)

        for table in doc.tables:
            _append_table(parts, table)

        for section in doc.sections:
            for story in header_footer_parts(section):
                for paragraph in story.paragraphs:
                    _append_paragraph(parts, paragraph.text)
                for table in story.tables:
                    _append_table(parts, table)
                for paragraph in iter_txbx_paragraphs(story._element, story):
                    _append_paragraph(parts, paragraph.text)

        for paragraph in iter_txbx_paragraphs(doc.element, doc):
            _append_paragraph(parts, paragraph.text)
        for paragraph in iter_note_paragraphs(doc):
            _append_paragraph(parts, paragraph.text)

        text = "\n".join(parts)
        return ExtractionResult(
            text=text,
            source_format="docx",
            metadata={"file_name": file_path.name, "paragraphs": len(doc.paragraphs)},
        )
