"""Pillow slide composition for 1080x1350 Instagram carousels.

The look is deliberately editorial: full-bleed photo, dark top/bottom
gradients, one huge display line, one small supporting block. Every slide
uses the same grid so a 9-slide carousel feels like one object.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

W, H = 1080, 1350
M = 76

ACCENT = "#F5C451"
WHITE = "#FFFFFF"
CREAM = "#F4EDE2"
DIM = "#D9D1C5"
INK = "#121212"

FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"
DISPLAY = FONT_DIR / "ArchivoBlack-Regular.ttf"
SEMI = FONT_DIR / "Poppins-SemiBold.ttf"
MED = FONT_DIR / "Poppins-Medium.ttf"
REG = FONT_DIR / "Poppins-Regular.ttf"


@lru_cache(maxsize=64)
def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def _cover(path: Path, focus: tuple[float, float] = (0.5, 0.5)) -> Image.Image:
    image = Image.open(path)
    image = ImageOps.exif_transpose(image).convert("RGB")
    scale = max(W / image.width, H / image.height)
    resized = image.resize(
        (math.ceil(image.width * scale), math.ceil(image.height * scale)),
        Image.LANCZOS,
    )
    left = max(0, min(resized.width - W, round((resized.width - W) * focus[0])))
    top = max(0, min(resized.height - H, round((resized.height - H) * focus[1])))
    return resized.crop((left, top, left + W, top + H))


def _grade(image: Image.Image) -> Image.Image:
    image = ImageEnhance.Color(image).enhance(1.06)
    image = ImageEnhance.Contrast(image).enhance(1.04)
    image = ImageEnhance.Brightness(image).enhance(0.95)
    warm = Image.new("RGB", image.size, (255, 178, 92))
    return Image.blend(image, warm, 0.035)


def _overlay(image: Image.Image) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    # A light global tint keeps white type readable even on bright food shots.
    draw.rectangle((0, 0, W, H), fill=(0, 0, 0, 42))

    # Top gradient: strongest behind the kicker and headline.
    for y in range(0, 760):
        alpha = int(222 * (1 - y / 760) ** 1.5)
        draw.line((0, y, W, y), fill=(0, 0, 0, alpha))

    # Bottom gradient: starts high enough to carry the body copy, not just
    # the footer. Food photography is busy; white type needs a floor.
    for y in range(520, H):
        alpha = int(238 * ((y - 520) / (H - 520)) ** 1.35)
        draw.line((0, y, W, y), fill=(0, 0, 0, alpha))

    return Image.alpha_composite(image.convert("RGBA"), layer).convert("RGB")


def _wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=f) <= width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _fit_display(
    draw: ImageDraw.ImageDraw,
    text: str,
    *,
    width: int,
    max_lines: int,
    max_height: int | None = None,
    start: int = 116,
    min_size: int = 62,
) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    size = start
    while size >= min_size:
        f = font(DISPLAY, size)
        lines = _wrap(draw, text, f, width)
        height_ok = max_height is None or len(lines) * size * 1.06 <= max_height
        if len(lines) <= max_lines and height_ok:
            return f, lines
        size -= 4
    f = font(DISPLAY, min_size)
    return f, _wrap(draw, text, f, width)


def _draw_lines(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    lines: Iterable[str],
    f: ImageFont.FreeTypeFont,
    fill: str,
    *,
    line_height: float = 1.08,
    width: int | None = None,
    align: str = "left",
    stroke_width: int = 0,
) -> int:
    def put(px: float, py: int, line: str) -> None:
        draw.text(
            (px, py),
            line,
            font=f,
            fill=fill,
            anchor="la",
            stroke_width=stroke_width,
            stroke_fill="#000000",
        )

    for line in lines:
        if align == "center" and width is not None:
            line_width = draw.textlength(line, font=f)
            put(x + (width - line_width) / 2, y, line)
        elif align == "right" and width is not None:
            line_width = draw.textlength(line, font=f)
            put(x + width - line_width, y, line)
        else:
            put(x, y, line)
        y += round(f.size * line_height)
    return y


def _draw_spaced(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    f: ImageFont.FreeTypeFont,
    fill: str,
    *,
    tracking: int = 4,
) -> int:
    for char in text:
        draw.text((x, y), char, font=f, fill=fill, anchor="la")
        x += draw.textlength(char, font=f) + tracking
    return x


def _kicker(draw: ImageDraw.ImageDraw, x: int, y: int, text: str) -> None:
    draw.rectangle((x, y + 38, x + 44, y + 45), fill=ACCENT)
    _draw_spaced(draw, x, y, text.upper(), font(SEMI, 26), WHITE, tracking=4)


def _pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    *,
    f: ImageFont.FreeTypeFont | None = None,
    fg: str = INK,
    bg: str = ACCENT,
) -> tuple[int, int]:
    f = f or font(SEMI, 30)
    pad_x, pad_y = 30, 17
    text_width = draw.textlength(text, font=f)
    width = round(text_width + pad_x * 2)
    height = f.size + pad_y * 2
    draw.rounded_rectangle((x, y, x + width, y + height), radius=height // 2, fill=bg)
    draw.text((x + width / 2, y + height / 2), text, font=f, fill=fg, anchor="mm")
    return width, height


def _footer(draw: ImageDraw.ImageDraw, text: str, index: int, total: int) -> None:
    draw.text((M, H - 64), text.upper(), font=font(MED, 24), fill=DIM, anchor="la")
    draw.text(
        (W - M, H - 64),
        f"{index:02d} / {total:02d}",
        font=font(MED, 22),
        fill=DIM,
        anchor="ra",
    )


def _draw_body(
    image: Image.Image,
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    lines: list[str],
    f: ImageFont.FreeTypeFont,
    fill: str,
    *,
    line_height: float = 1.36,
) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Body copy with a soft black halo.

    Food photos are busy and often bright exactly where the lower third sits.
    A 1px stroke is not enough; a blurred halo keeps the type crisp without
    putting a opaque card over the photo.
    """
    glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    gy = y
    for line in lines:
        glow_draw.text(
            (x, gy),
            line,
            font=f,
            fill=(0, 0, 0, 170),
            anchor="la",
            stroke_width=10,
            stroke_fill=(0, 0, 0, 170),
        )
        gy += round(f.size * line_height)
    glow = glow.filter(ImageFilter.GaussianBlur(9))
    image = Image.alpha_composite(image.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(image)
    _draw_lines(draw, x, y, lines, f, fill, line_height=line_height, stroke_width=1)
    return image, draw


def render_slide(slide: dict[str, Any], image_path: Path, out_path: Path, index: int, total: int) -> None:
    image = _overlay(_grade(_cover(image_path, tuple(slide.get("focus", (0.5, 0.5))))))
    draw = ImageDraw.Draw(image)
    layout = slide.get("layout", "statement")
    kicker = slide.get("kicker")
    title = slide.get("title", "")
    body = slide.get("body", "")
    footer = slide.get("footer", "")

    if kicker:
        _kicker(draw, M, 88, kicker)

    if layout == "hook":
        title_font, lines = _fit_display(
            draw, title, width=W - 2 * M, max_lines=4, max_height=560, start=118
        )
        y = _draw_lines(draw, M, 184, lines, title_font, WHITE, line_height=1.04, stroke_width=2)
        subtitle = slide.get("subtitle", "")
        if subtitle:
            y += 26
            sub_font = font(MED, 40)
            sub_lines = _wrap(draw, subtitle, sub_font, W - 2 * M)
            _draw_lines(draw, M, y, sub_lines, sub_font, CREAM, line_height=1.3, stroke_width=1)

    elif layout == "statement":
        title_font, lines = _fit_display(
            draw, title, width=W - 2 * M, max_lines=4, max_height=380, start=94
        )
        y = _draw_lines(draw, M, 184, lines, title_font, WHITE, line_height=1.06, stroke_width=2)
        if body:
            body_y = max(820, y + 54)
            body_font = font(MED, 40)
            body_lines = _wrap(draw, body, body_font, W - 2 * M - 20)
            image, draw = _draw_body(image, draw, M, body_y, body_lines, body_font, CREAM)

    elif layout == "item":
        number = slide.get("number", "")
        if number:
            draw.text((M, 72), number, font=font(DISPLAY, 112), fill=ACCENT, anchor="la")

        title_font, lines = _fit_display(
            draw, title, width=W - 2 * M - 20, max_lines=2, max_height=270, start=112
        )
        y = _draw_lines(draw, M, 206, lines, title_font, WHITE, line_height=1.04, stroke_width=2)

        tag = slide.get("tag", "")
        if tag:
            _pill(draw, M, y + 28, tag.upper(), f=font(SEMI, 26))

        if body:
            body_y = max(760, y + 150)
            draw.text((M, body_y - 52), "L'AJUSTEMENT", font=font(SEMI, 22), fill=ACCENT, anchor="la")
            body_font = font(MED, 42)
            body_lines = _wrap(draw, body, body_font, W - 2 * M - 20)
            image, draw = _draw_body(image, draw, M, body_y, body_lines, body_font, CREAM)

    elif layout == "recap":
        title_font, lines = _fit_display(
            draw, title, width=W - 2 * M, max_lines=3, max_height=400, start=112
        )
        y = _draw_lines(draw, M, 250, lines, title_font, WHITE, line_height=1.05, stroke_width=2)
        if body:
            body_font = font(MED, 42)
            body_lines = _wrap(draw, body, body_font, W - 2 * M - 20)
            image, draw = _draw_body(image, draw, M, max(900, y + 60), body_lines, body_font, CREAM)

    elif layout == "cta":
        title_font, lines = _fit_display(
            draw, title, width=W - 2 * M, max_lines=3, max_height=380, start=118
        )
        y = _draw_lines(draw, M, 190, lines, title_font, WHITE, line_height=1.04, stroke_width=2)
        if body:
            body_font = font(MED, 40)
            body_lines = _wrap(draw, body, body_font, W - 2 * M - 20)
            y = max(700, y + 48)
            image, draw = _draw_body(image, draw, M, y, body_lines, body_font, CREAM)
            y = y + len(body_lines) * round(body_font.size * 1.36)
        pill_text = slide.get("pill", "")
        if pill_text:
            _pill(draw, M, min(1000, y + 64), pill_text.upper(), f=font(SEMI, 30))

    _footer(draw, footer, index, total)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(out_path, "JPEG", quality=92, subsampling=0, optimize=True)
