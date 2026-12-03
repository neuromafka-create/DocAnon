"""IMEI (15 цифр, контрольная цифра Луна)."""

from __future__ import annotations

from presidio_analyzer import Pattern, PatternRecognizer


def luhn_ok(digits: str) -> bool:
    if not digits.isdigit():
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


class ImeiRecognizer(PatternRecognizer):
    """15-значный IMEI. Случайная последовательность той же длины отсекается Луном.

    IMEISV (16 цифр) не размечается.
    """

    ENTITY = "EME_IMEI"
    LANGUAGE = "ru"

    def __init__(self) -> None:
        patterns = [
            Pattern(
                name="imei_15",
                regex=r"(?<!\d)(?:\d[\s\-]?){14}\d(?!\d)",
                score=0.6,
            ),
        ]
        context = [
            "imei",
            "имей",
        ]
        super().__init__(
            supported_entity=self.ENTITY,
            supported_language=self.LANGUAGE,
            patterns=patterns,
            context=context,
        )

    def validate_result(self, pattern_text: str) -> float:
        digits = "".join(c for c in pattern_text if c.isdigit())
        if len(digits) != 15 or not luhn_ok(digits):
            return 0.0
        return 0.95
