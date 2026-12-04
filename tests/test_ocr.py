"""OCR-вход: картинка и пустой PDF идут в распознавание, текстовый PDF — нет."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from extractors.image_extractor import ImageExtractor
from extractors.pdf_extractor import PdfExtractor


def _write_pdf(path: Path, stream: bytes) -> None:
    header = b"%PDF-1.4\n"
    objects = [
        b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n",
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n",
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n",
        b"4 0 obj<< /Length %d >>stream\n" % len(stream) + stream + b"\nendstream\nendobj\n",
        b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n",
    ]
    body = header
    offsets = []
    for obj in objects:
        offsets.append(len(body))
        body += obj
    xref_at = len(body)
    xref = b"xref\n0 6\n0000000000 65535 f \n"
    xref += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets)
    trailer = f"trailer<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n".encode()
    path.write_bytes(body + xref + trailer)


def test_image_extractor_reads_ocr_text(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "extractors.image_extractor.recognize_pil",
        lambda _image: "Иванов Иван",
    )
    image_path = tmp_path / "scan.png"
    Image.new("RGB", (40, 20), "white").save(image_path)

    result = ImageExtractor().extract(image_path)

    assert result.source_format == "image"
    assert result.text == "Иванов Иван"


def test_multipage_tiff_keeps_each_frame(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[int, int]] = []

    def fake(image: Image.Image) -> str:
        seen.append(image.size)
        return f"стр {len(seen)}"

    monkeypatch.setattr("extractors.image_extractor.recognize_pil", fake)
    path = tmp_path / "scan.tiff"
    frames = [Image.new("RGB", (10, 10), "white"), Image.new("RGB", (12, 12), "white")]
    frames[0].save(path, save_all=True, append_images=frames[1:])

    result = ImageExtractor().extract(path)

    assert result.pages == ["стр 1", "стр 2"]
    assert seen == [(10, 10), (12, 12)]


def test_text_pdf_does_not_call_ocr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(_image: Image.Image) -> str:
        raise AssertionError("текстовый слой не должен уходить в OCR")

    monkeypatch.setattr("extractors.pdf_extractor.recognize_pil", fail)
    path = tmp_path / "text.pdf"
    _write_pdf(path, b"BT /F1 12 Tf 20 100 Td (Ivanov Ivan Petrovich lives here) Tj ET")

    result = PdfExtractor().extract(path)

    assert "Ivanov Ivan Petrovich" in result.text
    assert result.metadata["total_pages"] == 1


def test_blank_pdf_uses_ocr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "extractors.pdf_extractor.recognize_pil",
        lambda _image: "Скан Иванов",
    )
    path = tmp_path / "blank.pdf"
    _write_pdf(path, b" ")

    result = PdfExtractor().extract(path)

    assert result.text == "Скан Иванов"
    assert result.metadata["total_pages"] == 1


def test_eslav_reads_cyrillic_name(tmp_path: Path) -> None:
    pytest.importorskip("rapidocr")
    font_path = Path(r"C:\Windows\Fonts\arial.ttf")
    if not font_path.is_file():
        pytest.skip("нет Arial для кириллицы")

    from PIL import ImageDraw, ImageFont

    from extractors.ocr_engine import recognize_pil

    image = Image.new("RGB", (900, 180), "white")
    draw = ImageDraw.Draw(image)
    draw.text((30, 50), "Иванов Иван", fill="black", font=ImageFont.truetype(str(font_path), 72))
    image_path = tmp_path / "name.png"
    image.save(image_path)

    text = ImageExtractor().extract(image_path).text

    assert "Иванов" in text
    assert "Иван" in text
