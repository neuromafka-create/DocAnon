"""Папка вывода: один каталог для одиночного файла и пакета."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from core.models import AnonymizedDocument
from gui.main_window import MainWindow
from gui.output_folder import export_anonymized_files, initial_output_dir


def test_stored_path_wins_over_documents(tmp_path: Path) -> None:
    chosen = tmp_path / "сюда"
    assert initial_output_dir(str(chosen), home=tmp_path) == chosen


def test_default_is_documents_docanon(tmp_path: Path) -> None:
    documents = tmp_path / "Documents"
    documents.mkdir()
    assert initial_output_dir("", home=tmp_path) == documents / "DocAnon"


def test_default_without_documents_is_home(tmp_path: Path) -> None:
    assert initial_output_dir("  ", home=tmp_path) == tmp_path / "DocAnon"


def test_txt_and_docx_land_in_chosen_folder(tmp_path: Path) -> None:
    from docx import Document

    src = tmp_path / "in" / "Договор.docx"
    src.parent.mkdir()
    Document().save(src)
    doc = AnonymizedDocument(
        original_text="Иванов",
        anonymized_text="<PERSON_1>",
        source_file=src.name,
        source_path=str(src),
        mapping={"Иванов": "<PERSON_1>"},
    )
    out = tmp_path / "out"

    written = export_anonymized_files([doc], doc.mapping, out)

    assert (out / "Договор_anonymized.txt").read_text(encoding="utf-8") == "<PERSON_1>"
    assert (out / "Договор_anonymized.docx").is_file()
    assert set(written) == {
        out / "Договор_anonymized.txt",
        out / "Договор_anonymized.docx",
    }


def test_single_result_writes_into_the_field_folder(tmp_path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        str(tmp_path / "settings"),
    )
    app = QApplication.instance() or QApplication([])
    assert app is not None

    window = MainWindow()
    out = tmp_path / "chosen"
    window._output_dir.setText(str(out))
    window._on_result(
        AnonymizedDocument(
            original_text="текст",
            anonymized_text="обезличено",
            source_file="заметка.txt",
        )
    )

    assert (out / "заметка_anonymized.txt").read_text(encoding="utf-8") == "обезличено"
    assert str(out) in window._status.text()
    window.close()
