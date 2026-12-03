from __future__ import annotations

import logging
import re
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

from core.docx_walk import (
    header_footer_parts,
    iter_note_paragraphs,
    iter_txbx_paragraphs,
)
from core.models import AnonymizedDocument
from core.xlsx_cells import apply_mapping_to_text
from exporters.base import Exporter

_GRAPHIC_TAGS = (qn("w:drawing"), qn("w:pict"), qn("w:object"))

logger = logging.getLogger(__name__)


def _run_has_graphic(run) -> bool:
    return any(el.tag in _GRAPHIC_TAGS for el in run._r.iter())


def _strip_run_text(run) -> None:
    """Убрать ``w:t``, не трогая рисунок и надпись в том же run."""
    element = run._r
    for child in list(element):
        if child.tag == qn("w:t"):
            element.remove(child)


def _set_paragraph_text_keep_style(paragraph: Paragraph, new_text: str) -> None:
    """Заменить текст параграфа, сохранив стиль первого run (грубо).

    Run с рисунком или надписью не очищается целиком: иначе пропадёт
    текстовый блок, вложенный в этот абзац.
    """
    if paragraph.text == new_text:
        return

    runs = list(paragraph.runs)
    if not runs:
        paragraph.add_run(new_text)
        return

    text_runs = []
    for run in runs:
        if _run_has_graphic(run):
            _strip_run_text(run)
        else:
            text_runs.append(run)

    if not text_runs:
        paragraph.add_run(new_text)
        return

    for run in text_runs:
        run.text = ""
    text_runs[0].text = new_text


def _replace_in_paragraph(paragraph: Paragraph, mapping: dict[str, str]) -> bool:
    full = paragraph.text
    if not full or not mapping:
        return False
    new = apply_mapping_to_text(full, mapping)
    if new == full:
        return False
    _set_paragraph_text_keep_style(paragraph, new)
    return True


def _iter_table_paragraphs(table):
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                yield paragraph


def _iter_all_paragraphs(document: Document):
    for p in document.paragraphs:
        yield p
    for table in document.tables:
        yield from _iter_table_paragraphs(table)
    for section in document.sections:
        for story in header_footer_parts(section):
            for p in story.paragraphs:
                yield p
            for table in story.tables:
                yield from _iter_table_paragraphs(table)
            yield from iter_txbx_paragraphs(story._element, story)
    yield from iter_txbx_paragraphs(document.element, document)
    yield from iter_note_paragraphs(document)


class DocxExporter(Exporter):
    """D4: экспорт DOCX.

    - если есть исходный ``.docx`` (source_path) — round-trip с заменой
      в абзацах, таблицах, колонтитулах, сносках и текстовых блоках
      (стиль абзаца и первый run сохраняются);
    - иначе — новый документ из обезличенного текста.
    """

    def export(self, doc: AnonymizedDocument, output_path: Path) -> Path:
        output_path = Path(output_path).with_suffix(".docx")
        src = Path(doc.source_path) if doc.source_path else None

        if src and src.exists() and src.suffix.lower() == ".docx":
            return self.export_from_source(src, doc.mapping, output_path)

        return self.export_from_text(doc.anonymized_text, output_path)

    def export_from_source(
        self,
        source_path: Path,
        mapping: dict[str, str],
        output_path: Path,
    ) -> Path:
        output_path = Path(output_path).with_suffix(".docx")
        document = Document(str(source_path))
        changed = 0
        for paragraph in _iter_all_paragraphs(document):
            if _replace_in_paragraph(paragraph, mapping):
                changed += 1
        logger.info("DOCX round-trip: %d paragraphs updated", changed)
        document.save(str(output_path))
        return output_path

    def export_from_text(self, text: str, output_path: Path) -> Path:
        output_path = Path(output_path).with_suffix(".docx")
        document = Document()

        # разбить на абзацы; пустые строки — пустой paragraph
        lines = text.split("\n")
        for line in lines:
            p = document.add_paragraph(line if line.strip() else "")
            # простой эвристический «заголовок»
            if line.isupper() and 3 < len(line) < 80:
                try:
                    p.style = "Heading 1"
                except Exception:
                    pass
            elif re.match(r"^(#{1,3}\s|ДОГОВОР|Договор|Отчет|ОТЧЕТ)", line):
                try:
                    p.style = "Heading 2"
                except Exception:
                    pass

        document.save(str(output_path))
        return output_path
