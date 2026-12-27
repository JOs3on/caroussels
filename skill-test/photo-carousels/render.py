"""Render the photo-carousel comparison from the reviewed copy and local images."""

import json
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE.parent / "ai-utility/preview/photo"
FONT_DIR = ROOT / "carousel/assets/fonts"
SERIF_DIR = ROOT / "vendor/instagram-carousel-skill/skills/instagram-carousel-skill/fonts"
SIZE = (1080, 1350)
STYLES = {
    "direct": ("Archivo Black", "En haut à gauche", FONT_DIR / "ArchivoBlack-Regular.ttf"),
    "editorial": ("Instrument Serif", "En haut, centré", SERIF_DIR / "InstrumentSerif-Regular.ttf"),
}


def wrap(draw, text, font, width):
    lines = []
    for paragraph in text.splitlines():
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}".strip()
            if line and draw.textlength(candidate, font=font) > width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return lines


def fit(draw, text, path, start, floor, width, line_limit):
    for px in range(start, floor - 1, -2):
        font = ImageFont.truetype(path, px)
        lines = wrap(draw, text, font, width)
        if len(lines) <= line_limit and all(draw.textlength(line, font=font) <= width for line in lines):
            return font, lines
    raise ValueError(f"Text exceeds the layout at the minimum size: {text}")


def render(photo, deck, slide, style, path, opening):
    section, title, body = slide
    canvas = photo.copy()
    draw = ImageDraw.Draw(canvas)
    title_path = STYLES[style][2]
    centered = style == "editorial"
    left, right = 78, 1002
    width = right - left
    x = SIZE[0] // 2 if centered else left
    anchor = "mt" if centered else "lt"
    y = {"direct": 100, "editorial": 116}[style]
    kicker = section if section.startswith("Nº") else deck["series"]
    kicker_font = ImageFont.truetype(FONT_DIR / "Poppins-SemiBold.ttf", 30)
    headline_px = {"direct": 94, "editorial": 122}[style] if opening else {
        "direct": 80, "editorial": 106
    }[style]
    title_font, headline = fit(draw, title, title_path, headline_px, 58, width, 3)
    body_font, paragraph = fit(draw, body, FONT_DIR / "Poppins-Regular.ttf", 42, 36, width, 4)
    heading_y = y + 64
    line_height = round(title_font.size * 1.08)
    body_y = heading_y + line_height * len(headline) + 26
    end = (body_y + 56 * len(paragraph)) if paragraph else (heading_y + line_height * len(headline))
    overlay = Image.new("RGBA", SIZE)
    shade = ImageDraw.Draw(overlay)
    fade = min(SIZE[1], end + 178)
    for row in range(fade):
        alpha = 192 if row <= end else round(192 * (fade - row) / (fade - end))
        shade.line((0, row, SIZE[0], row), fill=(20, 22, 19, alpha))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    draw.text((x, y), kicker.upper(), fill=ImageColor.getrgb(deck["accent"]), font=kicker_font, anchor=anchor)
    for index, line in enumerate(headline):
        draw.text((x, heading_y + index * line_height), line, font=title_font, fill="#fffaf1", anchor=anchor)
    for index, line in enumerate(paragraph):
        draw.text((x, body_y + index * 56), line, font=body_font, fill="#fffaf1", anchor=anchor)
    canvas.save(path, quality=92, optimize=True, subsampling=0)


def main():
    decks = json.loads((HERE / "decks.json").read_text())
    for name, deck in decks.items():
        asset = HERE / "assets" / deck.get("image_pending", f"{name}.jpeg")
        deck["using_preview_image"] = not asset.exists() and "preview_image" in deck
        if deck["using_preview_image"]:
            asset = asset.with_name(deck["preview_image"])
        with Image.open(asset) as source:
            photo = ImageOps.fit(ImageOps.exif_transpose(source).convert("RGB"), SIZE, Image.Resampling.LANCZOS)
        for style in STYLES:
            target = OUT / name / style
            target.mkdir(parents=True, exist_ok=True)
            for index, slide in enumerate(deck["slides"], 1):
                render(photo, deck, slide, style, target / f"{index:02}.jpg", index <= 2)
            if "alternate" in deck:
                render(photo, deck, deck["alternate"], style, target / "cover-b.jpg", True)
    styles = {key: value[:2] for key, value in STYLES.items()}
    (OUT / "decks.js").write_text(
        "const DECKS = " + json.dumps(decks, ensure_ascii=False) + ";\n"
        "const STYLES = " + json.dumps(styles, ensure_ascii=False) + ";\n"
    )


if __name__ == "__main__":
    main()
