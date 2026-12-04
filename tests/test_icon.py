"""Значок приложения собран и квадратный."""

from pathlib import Path

from PIL import Image


def test_icon_png_and_ico_exist() -> None:
    root = Path(__file__).resolve().parent.parent
    png = root / "assets" / "docanon.png"
    ico = root / "build" / "docanon.ico"
    assert png.is_file()
    assert ico.is_file()
    assert ico.stat().st_size > 10_000
    with Image.open(png) as image:
        assert image.size == (1024, 1024)
        assert image.mode == "RGBA"
