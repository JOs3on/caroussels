"""Render an ordered photo brief and a local, manual swipe preview."""

import argparse
import html
import json
import re
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .render import DISPLAY, MED, H, W, font

ROOT = Path(__file__).resolve().parents[1]
ITALIC = Path("/System/Library/Fonts/Supplemental/Georgia Italic.ttf")
GOLD = "#FFE899"
MARGIN = 72


def load_image(path):
    with Image.open(ROOT / path) as src:
        return ImageOps.exif_transpose(src).convert("RGB")


def background(brief, slide):
    name = slide["image"]
    if "tile" in slide:
        img = load_image(brief["sheets"][name])
        # Six-photo sheets are three columns by two rows, numbered from one.
        tile = slide["tile"]
        if not 1 <= tile <= 6:
            raise ValueError("Expected a tile in 1..6")
        r, c = divmod(tile - 1, 3)
        w, h = img.width // 3, img.height // 2
        img = img.crop((c * w + 5, r * h + 5, (c + 1) * w - 5, (r + 1) * h - 5))
    else:
        img = load_image(name)
    return ImageOps.fit(img, (W, H), method=Image.Resampling.LANCZOS)


def typeset(slide):
    cover = slide["role"] == "cover"
    blocks = [(slide["headline"], DISPLAY, 100 if cover else 92, "white", 0)]
    if slide.get("accent"):
        blocks.append((slide["accent"], ITALIC, 108, GOLD, 16))
    if slide["role"] in ("cover", "close"):
        blocks.append((slide["body"], MED, 51, "white" if cover else GOLD, 40))
    else:
        blocks.append((slide["body"], ITALIC, 71, GOLD, 45))
    lines = []
    y = 0
    for text, face, size, color, gap in blocks:
        family = face if face.exists() else MED
        rows = text.splitlines()
        while size >= 46:
            f = font(family, size)
            boxes = [f.getbbox(s) for s in rows]
            if max(b[2] - b[0] for b in boxes) <= W - 2 * MARGIN:
                break
            size -= 1
        else:
            raise ValueError(f"Shorten copy: {text}")
        y += gap
        baseline = y - min(b[1] for b in boxes)
        for ix, (s, b) in enumerate(zip(rows, boxes)):
            offset = baseline + round(ix * size * (1.18 if face != DISPLAY else 1.06))
            lines.append((MARGIN - b[0], offset, s, f, color))
            y = offset + b[3]
    return lines, y


def render(brief, slide):
    img = background(brief, slide)
    bottom = slide.get("position") == "bottom"
    lines, height = typeset(slide)
    if height > H * 0.45:
        raise ValueError("Text block occupies too much of the image")
    margin = 112 if bottom else 105
    top = H - margin - height if bottom else margin
    mask = Image.new("L", (1, H))
    # Keep the face or subject clear of the gradient.
    for y in range(H):
        dist = H - y if bottom else y
        t = max(0, min(1, (dist - margin - height + 80) / 485))
        mask.putpixel((0, y), round(188 * (1 - t * t * (3 - 2 * t)) + 4))
    img = Image.composite(
        Image.new("RGB", img.size, (17, 13, 12)), img, mask.resize(img.size)
    )
    draw = ImageDraw.Draw(img)
    for x, y, s, f, color in lines:
        draw.text((x, top + y), s, font=f, fill=color)
    return img


def build(plan):
    brief = json.loads(plan.read_text())
    if not re.fullmatch(r"[a-z0-9-]+", brief["slug"]):
        raise ValueError("Invalid slug")
    slides = brief["slides"]
    if [s["role"] for s in slides[:2]] != ["cover", "hook"] or slides[-1][
        "role"
    ] != "close":
        raise ValueError("Expected two hooks and a closing slide")
    out = ROOT / "data/carousels" / brief["slug"]
    out.mkdir(exist_ok=True, parents=True)
    avatar = brief["avatar"]
    src = load_image(avatar["image"])
    box = [round(x * d) for x, d in zip(avatar["box"], src.size * 2)]
    ImageOps.fit(src.crop(box), (120, 120)).save(out / "avatar.jpg", quality=92)
    files = []
    alts = []
    tags = []
    for i, slide in enumerate(slides, 1):
        name = f"{i:02d}.jpg"
        render(brief, slide).save(out / name, quality=96, subsampling=0)
        files.append(name)
        alt = " ".join(
            slide.get(k, "").replace("\n", " ")
            for k in ("alt", "headline", "accent", "body")
            if slide.get(k)
        )
        alts.append(f"{i}. {alt}")
        tags.append(
            f'<img src="{name}" width="{W}" height="{H}" alt="{html.escape(alt)}" draggable="false">'
        )
    template = Path(__file__).with_name("swipe.html").read_text()
    fields = {k: html.escape(brief[k]) for k in ("title", "author", "caption")}
    fields["slides"] = "\n".join(tags)
    (out / "index.html").write_text(
        re.sub(r"{{(\w+)}}", lambda m: fields[m[1]], template)
    )
    (out / "caption.txt").write_text(brief["caption"] + "\n")
    (out / "alt.txt").write_text("\n\n".join(alts) + "\n")
    (out / "credits.txt").write_text(brief["credits"] + "\n")
    with zipfile.ZipFile(out / "carousel.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name in files + [
            "index.html",
            "avatar.jpg",
            "caption.txt",
            "credits.txt",
            "alt.txt",
        ]:
            z.write(out / name, name)
        z.write(plan, "brief.json")
    print(out / "index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    build(parser.parse_args().plan)
