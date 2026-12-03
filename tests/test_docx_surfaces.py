"""Колонтитулы, сноски и текстовые блоки доходят до разбора и до выгрузки."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.opc.constants import CONTENT_TYPE as CT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import XmlPart
from docx.oxml import parse_xml
from docx.shared import Inches

from exporters.docx_exporter import DocxExporter
from extractors.docx_extractor import DocxExtractor

_TXBX = """
<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
     xmlns:v="urn:schemas-microsoft-com:vml">
  <w:pict>
    <v:shape>
      <v:textbox>
        <w:txbxContent>
          <w:p>
            <w:r><w:t>Сидоров Сидор</w:t></w:r>
          </w:p>
        </w:txbxContent>
      </v:textbox>
    </v:shape>
  </w:pict>
</w:r>
"""


def _add_footnote(document: Document, text: str) -> None:
    xml = (
        '<w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:footnote w:id="1"><w:p><w:r><w:t>'
        f"{text}"
        "</w:t></w:r></w:p></w:footnote></w:footnotes>"
    )
    part = XmlPart(
        PackURI("/word/footnotes.xml"),
        CT.WML_FOOTNOTES,
        parse_xml(xml),
        document.part.package,
    )
    document.part.relate_to(part, RT.FOOTNOTES)


def test_header_footer_textbox_footnote_roundtrip(tmp_path: Path) -> None:
    document = Document()
    document.add_paragraph("Текст договора без фамилий.")
    box = document.add_paragraph()
    box._p.append(parse_xml(_TXBX))

    section = document.sections[0]
    section.header.paragraphs[0].text = "Директор Иванов Иван"
    section.footer.paragraphs[0].text = "Копия: Смирнова Ольга"
    table = section.header.add_table(1, 1, Inches(3))
    table.cell(0, 0).text = "Юрист Кузнецов"
    _add_footnote(document, "Подписал Петров Пётр")

    src = tmp_path / "surfaces.docx"
    document.save(str(src))

    extracted = DocxExtractor().extract(src)
    for name in (
        "Иванов Иван",
        "Смирнова Ольга",
        "Кузнецов",
        "Сидоров Сидор",
        "Петров Пётр",
    ):
        assert name in extracted.text

    mapping = {
        "Иванов Иван": "<PERSON_1>",
        "Смирнова Ольга": "<PERSON_2>",
        "Кузнецов": "<PERSON_3>",
        "Сидоров Сидор": "<PERSON_4>",
        "Петров Пётр": "<PERSON_5>",
    }
    out = tmp_path / "surfaces_anon.docx"
    DocxExporter().export_from_source(src, mapping, out)

    again = DocxExtractor().extract(out)
    for name in mapping:
        assert name not in again.text
    for placeholder in mapping.values():
        assert placeholder in again.text
