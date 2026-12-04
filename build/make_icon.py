"""Значок DocAnon: документ и щит, без надписей. Размеры для Windows."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 1024
ROOT = Path(__file__).resolve().parent.parent
OUT_PNG = ROOT / "assets" / "docanon.png"
OUT_ICO = Path(__file__).resolve().parent / "docanon.ico"

GREEN = (20, 108, 67, 255)
GREEN_DARK = (10, 64, 40, 255)
PAPER = (247, 244, 236, 255)
FOLD = (224, 216, 200, 255)
BAR = (27, 122, 76, 255)


def _round(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int, fill: tuple[int, int, int, int]) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def _shield(draw: ImageDraw.ImageDraw, cx: int, top: int, width: int, height: int, fill: tuple[int, int, int, int]) -> None:
    left = cx - width // 2
    right = cx + width // 2
    bottom = top + height
    draw.polygon(
        [
            (cx, top),
            (right, top + int(height * 0.18)),
            (right - int(width * 0.04), top + int(height * 0.52)),
            (cx, bottom),
            (left + int(width * 0.04), top + int(height * 0.52)),
            (left, top + int(height * 0.18)),
        ],
        fill=fill,
    )


def draw_icon() -> Image.Image:
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    margin = 40
    _round(draw, (margin, margin, SIZE - margin, SIZE - margin), 190, GREEN)

    x, y, width, height = 268, 196, 420, 560
    _round(draw, (x + 10, y + 16, x + width + 10, y + height + 16), 36, (8, 48, 30, 50))
    _round(draw, (x, y, x + width, y + height), 36, PAPER)

    fold = 96
    draw.polygon(
        [
            (x + width - fold, y),
            (x + width, y + fold),
            (x + width - fold, y + fold),
        ],
        fill=FOLD,
    )

    bar_x = x + 52
    bar_width = width - 160
    for index, factor in enumerate((1.0, 0.62, 0.84)):
        top = y + 168 + index * 86
        used = int(bar_width * factor)
        _round(draw, (bar_x, top, bar_x + used, top + 40), 20, BAR)

    _shield(draw, 700, 500, 300, 360, GREEN_DARK)
    _shield(draw, 700, 528, 236, 292, PAPER)
    _shield(draw, 700, 562, 168, 214, GREEN)
    return image


def main() -> None:
    image = draw_icon()
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUT_PNG, "PNG")
    image.save(
        OUT_ICO,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


if __name__ == "__main__":
    main()
