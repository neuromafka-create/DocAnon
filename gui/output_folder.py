"""Куда класть обезличенные файлы из окна программы."""

from __future__ import annotations

from pathlib import Path

from core.models import AnonymizedDocument
from exporters.docx_exporter import DocxExporter
from exporters.txt_exporter import TxtExporter
from exporters.xlsx_exporter import XLSX_EXTENSIONS, XlsxExporter


def initial_output_dir(stored: str = "", home: Path | None = None) -> Path:
    """Папка по умолчанию: прошлый выбор или «Документы\\DocAnon»."""
    text = stored.strip()
    if text:
        return Path(text)
    home = home or Path.home()
    documents = home / "Documents"
    if documents.is_dir():
        return documents / "DocAnon"
    return home / "DocAnon"


def export_anonymized_files(
    documents: list[AnonymizedDocument],
    mapping: dict[str, str],
    output_dir: Path,
) -> list[Path]:
    """TXT для каждого файла. Word и Excel — ещё и в исходном формате."""
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    xlsx_exporter = XlsxExporter()
    docx_exporter = DocxExporter()
    for doc in documents:
        stem = Path(doc.source_file).stem or "document"
        written.append(TxtExporter().export(doc, output_dir / f"{stem}_anonymized"))
        src = Path(doc.source_path) if doc.source_path else None
        if src and src.suffix.lower() in XLSX_EXTENSIONS and src.is_file():
            written.append(
                xlsx_exporter.export_workbook(
                    src,
                    mapping,
                    output_dir / f"{stem}_anonymized{src.suffix}",
                )
            )
        if src and src.suffix.lower() == ".docx" and src.is_file():
            written.append(
                docx_exporter.export_from_source(
                    src,
                    mapping,
                    output_dir / f"{stem}_anonymized.docx",
                )
            )
    return written
