from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from openpyxl.cell.cell import Cell, MergedCell

from core.models import ExtractionResult
from core.xlsx_cells import cell_value_to_str, formula_string_literals
from extractors.base import TextExtractor


class XlsxExtractor(TextExtractor):
    """Извлечение текста из Excel (.xlsx / .xlsm).

    Каждый лист → блок с заголовком; строки таблиц → " | "-разделённые ячейки,
    чтобы Presidio/spaCy видели контекст (ФИО рядом с «Контакт», ИНН в колонке и т.д.).
    Отдельно добавляются строковые литералы формул и текст комментариев.
    """

    def supported_extensions(self) -> list[str]:
        return [".xlsx", ".xlsm"]

    def extract(self, file_path: Path) -> ExtractionResult:
        blocks, order, total_rows = _read_cached_values(file_path)
        _append_formula_literals_and_comments(file_path, blocks, order)

        sheets_text = ["\n".join(blocks[name]) for name in order]
        text = "\n\n".join(sheets_text)
        return ExtractionResult(
            text=text,
            source_format="xlsx",
            pages=sheets_text,
            metadata={
                "file_name": file_path.name,
                "sheets": len(sheets_text),
                "rows": total_rows,
            },
        )


def _read_cached_values(
    file_path: Path,
) -> tuple[dict[str, list[str]], list[str], int]:
    """Значения ячеек (кэш формул). Сами формулы сюда не попадают."""
    wb = load_workbook(str(file_path), read_only=True, data_only=True)
    blocks: dict[str, list[str]] = {}
    order: list[str] = []
    total_rows = 0
    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            lines: list[str] = [f"=== {sheet_name} ==="]
            sheet_rows = 0
            for row in ws.iter_rows(values_only=True):
                cells = [cell_value_to_str(c) for c in row]
                cells = [c for c in cells if c]
                if not cells:
                    continue
                lines.append(" | ".join(cells))
                sheet_rows += 1
            if sheet_rows > 0:
                blocks[sheet_name] = lines
                order.append(sheet_name)
                total_rows += sheet_rows
    finally:
        wb.close()
    return blocks, order, total_rows


def _append_formula_literals_and_comments(
    file_path: Path,
    blocks: dict[str, list[str]],
    order: list[str],
) -> None:
    """Строки в кавычках формул и текст комментариев — в тот же текст листа.

    ``=C2`` литералов не содержит и в текст не добавляется.
    """
    wb = load_workbook(str(file_path), data_only=False, read_only=False)
    try:
        for ws in wb.worksheets:
            extras: list[str] = []
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell, MergedCell) or not isinstance(cell, Cell):
                        continue
                    value = cell.value
                    if isinstance(value, str) and value.startswith("="):
                        extras.extend(formula_string_literals(value))
                    comment = cell.comment
                    if comment is not None and comment.text and comment.text.strip():
                        extras.append(comment.text.strip())
            if not extras:
                continue
            if ws.title not in blocks:
                blocks[ws.title] = [f"=== {ws.title} ==="]
                order.append(ws.title)
            blocks[ws.title].extend(extras)
    finally:
        wb.close()
