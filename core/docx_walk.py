"""Обход поверхностей DOCX, куда не доходит ``document.paragraphs``.

Колонтитулы, сноски, концевые сноски и текст внутри ``w:txbxContent``
(надписи и текстовые блоки). Тело документа и таблицы сюда не входят:
их по-прежнему читают вызывающие стороны.
"""

from __future__ import annotations

from collections.abc import Iterator

from docx.document import Document as DocumentType
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.part import XmlPart
from docx.text.paragraph import Paragraph

_NOTE_RELS = {RT.FOOTNOTES, RT.ENDNOTES}
_TXBX = qn("w:txbxContent")
_P = qn("w:p")


def header_footer_parts(section) -> Iterator:
    """Колонтитулы секции.

    Обычные header/footer — как и раньше. Первый и чётный только если
    в секции уже есть ссылка, чтобы не создавать пустую часть.
    """
    yield section.header
    yield section.footer
    sect = section._sectPr
    header_types = {
        el.get(qn("w:type")) for el in sect.findall(qn("w:headerReference"))
    }
    footer_types = {
        el.get(qn("w:type")) for el in sect.findall(qn("w:footerReference"))
    }
    if "first" in header_types:
        yield section.first_page_header
    if "even" in header_types:
        yield section.even_page_header
    if "first" in footer_types:
        yield section.first_page_footer
    if "even" in footer_types:
        yield section.even_page_footer


def iter_txbx_paragraphs(element, parent) -> Iterator[Paragraph]:
    """Абзацы внутри текстовых блоков. Вложенный блок не дублируется."""
    seen: set[int] = set()
    for txbx in element.iter(_TXBX):
        for p_elm in txbx.iter(_P):
            if _inside_nested_txbx(p_elm, txbx):
                continue
            key = id(p_elm)
            if key in seen:
                continue
            seen.add(key)
            yield Paragraph(p_elm, parent)


def iter_note_paragraphs(document: DocumentType) -> Iterator[Paragraph]:
    """Абзацы сносок и концевых сносок.

    python-docx не регистрирует эти части как XML, поэтому после
    чтения пакета корень разбирается из blob. Класс части поднимается
    до XmlPart, чтобы правка текста попала в сохранение.
    """
    for rel in document.part.rels.values():
        if getattr(rel, "is_external", False):
            continue
        if rel.reltype not in _NOTE_RELS:
            continue
        root = _note_root(rel.target_part)
        if root is None:
            continue
        for p_elm in root.iter(_P):
            yield Paragraph(p_elm, document)


def _note_root(part):
    element = getattr(part, "_element", None)
    if element is None:
        blob = getattr(part, "blob", None)
        if not blob:
            return None
        element = parse_xml(blob)
        part._element = element
    if not isinstance(part, XmlPart):
        part.__class__ = XmlPart
    return element


def _inside_nested_txbx(p_elm, txbx) -> bool:
    node = p_elm.getparent()
    while node is not None and node is not txbx:
        if node.tag == _TXBX:
            return True
        node = node.getparent()
    return False
