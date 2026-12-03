from __future__ import annotations

import re
from datetime import date, datetime, time

# Строковый литерал Excel: кавычки внутри удваиваются.
_FORMULA_STRING = re.compile(r'"((?:[^"]|"")*)"')


def cell_value_to_str(value: object) -> str:
    """Нормализация значения ячейки Excel для extract и round-trip export."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "да" if value else "нет"
    if isinstance(value, datetime):
        if value.time() != time(0, 0):
            return value.strftime("%d.%m.%Y %H:%M")
        return value.strftime("%d.%m.%Y")
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return str(value)
    if isinstance(value, int):
        return str(value)
    return str(value).strip()


def apply_mapping_to_text(text: str, mapping: dict[str, str]) -> str:
    """Замена original → placeholder.

    Длинные ключи первыми. Совпадение только по границе слова:
    «Иван» не режет «Иванов», цифры ИНН не режут более длинный ряд.
    """
    if not text or not mapping:
        return text
    result = text
    for original, placeholder in sorted(
        mapping.items(), key=lambda item: len(item[0]), reverse=True
    ):
        if not original or original not in result:
            continue
        pattern = re.compile(
            r"(?<![\w])" + re.escape(original) + r"(?![\w])"
        )
        result = pattern.sub(lambda _m, ph=placeholder: ph, result)
    return result


def formula_string_literals(formula: str) -> list[str]:
    """Тексты в двойных кавычках формулы. ``""`` → одна кавычка."""
    found: list[str] = []
    for match in _FORMULA_STRING.finditer(formula):
        literal = match.group(1).replace('""', '"').strip()
        if literal:
            found.append(literal)
    return found


def apply_mapping_to_formula(formula: str, mapping: dict[str, str]) -> str:
    """Подмена только внутри строковых литералов. ``=C2`` не меняется."""

    def repl(match: re.Match[str]) -> str:
        inner = match.group(1).replace('""', '"')
        new = apply_mapping_to_text(inner, mapping)
        if new == inner:
            return match.group(0)
        return '"' + new.replace('"', '""') + '"'

    return _FORMULA_STRING.sub(repl, formula)


def apply_mapping_to_cell_value(
    value: object, mapping: dict[str, str]
) -> object:
    """Применить mapping к значению ячейки.

    Ссылки и арифметика формулы остаются. Меняется текст в кавычках.
    """
    if value is None:
        return None
    if isinstance(value, str) and value.startswith("="):
        return apply_mapping_to_formula(value, mapping)

    text = cell_value_to_str(value)
    if not text:
        return value

    new_text = apply_mapping_to_text(text, mapping)
    if new_text == text:
        return value
    return new_text
