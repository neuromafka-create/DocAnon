from __future__ import annotations

import json
from pathlib import Path

from core.models import AnonymizedDocument, Entity
from exporters.json_exporter import JsonExporter


def test_report_has_no_source_values(tmp_path: Path) -> None:
    secret = "7707083893"
    doc = AnonymizedDocument(
        original_text=f"ИНН {secret}",
        anonymized_text="ИНН <RU_INN_1>",
        entities=[Entity(secret, "RU_INN", 4, 14, 0.95)],
        mapping={secret: "<RU_INN_1>"},
        source_file="contract.txt",
    )

    path = JsonExporter().export(doc, tmp_path / "report")
    raw = path.read_text(encoding="utf-8")

    assert secret not in raw
    data = json.loads(raw)
    assert "mapping" not in data
    assert data["entities"][0]["placeholder"] == "<RU_INN_1>"
    assert "text" not in data["entities"][0]
    assert secret not in data["anonymized_text"]
