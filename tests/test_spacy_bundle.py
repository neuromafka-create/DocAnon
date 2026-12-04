"""Путь к spaCy в сборке должен указывать на каталог с config.cfg."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.engine import resolve_spacy_model


def test_package_dir_resolves_to_model_data(monkeypatch: pytest.MonkeyPatch) -> None:
    ru_core_news_lg = pytest.importorskip("ru_core_news_lg")
    package_dir = Path(ru_core_news_lg.__path__[0])
    monkeypatch.setenv("DOCANON_SPACY_MODEL", str(package_dir))

    resolved = Path(resolve_spacy_model())

    assert (resolved / "config.cfg").is_file()
    assert resolved.name.startswith("ru_core_news_lg-")
