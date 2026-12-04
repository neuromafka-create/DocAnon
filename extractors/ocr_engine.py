"""Локальный OCR: RapidOCR, детектор PP-OCRv5, распознавание eslav.

Модели качаются при первом вызове в кэш RapidOCR и дальше работают без сети.
Облачный OCR сюда не подходит: на скане ещё нет обезличенного текста.
"""

from __future__ import annotations

import threading

import numpy as np
from PIL import Image

_engine = None
_lock = threading.RLock()


def _build_engine():
    try:
        from rapidocr import EngineType, ModelType, OCRVersion, RapidOCR
    except ImportError as exc:
        raise RuntimeError(
            "Распознавание недоступно: установите rapidocr и onnxruntime"
        ) from exc

    return RapidOCR(
        params={
            "Det.engine_type": EngineType.ONNXRUNTIME,
            "Det.lang_type": "multi",
            "Det.model_type": ModelType.MOBILE,
            "Det.ocr_version": OCRVersion.PPOCRV5,
            "Rec.engine_type": EngineType.ONNXRUNTIME,
            "Rec.lang_type": "eslav",
            "Rec.model_type": ModelType.MOBILE,
            "Rec.ocr_version": OCRVersion.PPOCRV5,
            "Cls.engine_type": EngineType.ONNXRUNTIME,
            "Cls.lang_type": "multi",
            "Cls.model_type": ModelType.MOBILE,
            "Cls.ocr_version": OCRVersion.PPOCRV5,
        }
    )


def get_engine():
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                _engine = _build_engine()
    return _engine


def _text_from_result(result) -> str:
    if result is None:
        return ""
    txts = getattr(result, "txts", None)
    if not txts:
        return ""
    try:
        markdown = result.to_markdown()
    except Exception:
        markdown = ""
    if isinstance(markdown, str) and markdown.strip():
        return markdown.strip()
    return "\n".join(piece for piece in txts if piece).strip()


def recognize_pil(image: Image.Image) -> str:
    rgb = image.convert("RGB")
    with _lock:
        result = get_engine()(np.array(rgb))
    return _text_from_result(result)
