"""Generate a ready-to-post Instagram carousel from a JSON plan.

Usage:
    python3 -m carousel.generate carousel/plans/quebec-classiques.json

The plan owns the copy and the layout intent. This module resolves images,
renders 1080x1350 slides, and writes the caption, credits, lead magnet and a
local preview. It never publishes anything.
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from .render import render_slide
from .sources import wikimedia

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "carousels"


def _read_plan(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _write_text(path: Path, value: str) -> None:
    path.write_text(value.strip() + "\n", encoding="utf-8")


def _contact_sheet(slides: list[Path], out_path: Path) -> None:
    columns, rows = 3, (len(slides) + 2) // 3
    cell_w, cell_h, pad = 360, 450, 12
    sheet = Image.new(
        "RGB",
        (columns * (cell_w + pad) + pad, rows * (cell_h + pad) + pad),
        (18, 18, 18),
    )
    for index, slide_path in enumerate(slides):
        image = Image.open(slide_path).convert("RGB")
        thumb = ImageOps.fit(image, (cell_w, cell_h), method=Image.LANCZOS)
        x = pad + (index % columns) * (cell_w + pad)
        y = pad + (index // columns) * (cell_h + pad)
        sheet.paste(thumb, (x, y))
    sheet.save(out_path, "JPEG", quality=88, optimize=True)


def _preview(
    plan: dict[str, Any],
    slides: list[Path],
    credits: list[dict[str, Any]],
    out_path: Path,
) -> None:
    title = html.escape(plan.get("slug", "carousel"))
    caption = html.escape(plan.get("caption", ""))
    hashtags = html.escape(" ".join(plan.get("hashtags", [])))
    first_comment = html.escape(plan.get("first_comment", ""))

    cards = "\n".join(
        f'<figure><img src="{html.escape(path.name)}" alt="Slide {index}">'
        f"<figcaption>Slide {index:02d}</figcaption></figure>"
        for index, path in enumerate(slides, 1)
    )
    credit_rows = "\n".join(
        "<tr>"
        f"<td>{item['slide']:02d}</td>"
        f"<td>{html.escape(item['title'].replace('File:', ''))}</td>"
        f"<td>{html.escape(item['artist'])}</td>"
        f"<td>{html.escape(item['license'])}</td>"
        f'<td><a href="{html.escape(item["page_url"])}">source</a></td>'
        "</tr>"
        for item in credits
    )

    out_path.write_text(
        f"""<!doctype html>
<html lang="fr-CA">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #111; color: #f4ede2;
          font: 16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
  main {{ max-width: 1180px; margin: 0 auto; padding: 40px 24px 80px; }}
  h1 {{ font-size: 28px; margin: 0 0 6px; }}
  .meta {{ color: #b9afa1; margin-bottom: 28px; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }}
  figure {{ margin: 0; }}
  img {{ width: 100%; display: block; border-radius: 8px; }}
  figcaption {{ color: #b9afa1; font-size: 12px; padding: 6px 2px; }}
  section {{ margin-top: 34px; padding: 22px; border: 1px solid #2c2c2c; border-radius: 12px; }}
  h2 {{ font-size: 16px; text-transform: uppercase; letter-spacing: .08em; color: #f5c451; }}
  pre {{ white-space: pre-wrap; font: 15px/1.6 ui-monospace, SFMono-Regular, Menlo, monospace; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 8px; border-bottom: 1px solid #2c2c2c; vertical-align: top; }}
  th {{ color: #b9afa1; font-weight: 500; }}
  a {{ color: #f5c451; }}
  @media (max-width: 760px) {{ .grid {{ grid-template-columns: repeat(2, 1fr); }} }}
</style>
<main>
  <h1>{html.escape(plan.get("account_angle", ""))}</h1>
  <div class="meta">{title} · {html.escape(plan.get("format", ""))} · {html.escape(plan.get("language", ""))}</div>
  <div class="grid">
    {cards}
  </div>
  <section>
    <h2>Caption</h2>
    <pre>{caption}</pre>
    <pre>{hashtags}</pre>
  </section>
  <section>
    <h2>First comment</h2>
    <pre>{first_comment}</pre>
  </section>
  <section>
    <h2>Image credits</h2>
    <table>
      <tr><th>#</th><th>File</th><th>Author</th><th>License</th><th>Source</th></tr>
      {credit_rows}
    </table>
  </section>
</main>
</html>
""",
        encoding="utf-8",
    )


def generate(plan_path: Path) -> Path:
    plan = _read_plan(plan_path)
    slug = plan["slug"]
    out_dir = OUT_DIR / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    slides = plan["slides"]
    slide_paths: list[Path] = []
    credits: list[dict[str, Any]] = []

    for index, slide in enumerate(slides, 1):
        spec = slide.get("image") or {}
        asset = wikimedia.resolve(title=spec.get("title"), query=spec.get("query"))
        image_path = wikimedia.download(asset)
        out_path = out_dir / f"slide-{index:02d}.jpg"
        render_slide(slide, image_path, out_path, index, len(slides))
        slide_paths.append(out_path)
        credits.append({"slide": index, **asset.asdict()})
        print(f"[{index:02d}/{len(slides)}] {slide.get('title', '')} ← {asset.title} ({asset.license})")

    caption = plan.get("caption", "").strip()
    hashtags = " ".join(plan.get("hashtags", []))
    _write_text(out_dir / "caption.txt", f"{caption}\n\n{hashtags}" if hashtags else caption)
    _write_text(out_dir / "first-comment.txt", plan.get("first_comment", ""))
    _write_text(out_dir / "hashtags.txt", hashtags)
    if plan.get("lead_magnet"):
        _write_text(out_dir / "lead-magnet.md", plan["lead_magnet"])

    (out_dir / "credits.json").write_text(
        json.dumps(credits, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "manifest.json").write_text(
        json.dumps(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "plan": plan,
                "slides": [path.name for path in slide_paths],
                "credits_file": "credits.json",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    _preview(plan, slide_paths, credits, out_dir / "preview.html")
    _contact_sheet(slide_paths, out_dir / "contact-sheet.jpg")

    # Phone-friendly export: only the images, numbered in posting order.
    upload_dir = out_dir / "upload"
    upload_dir.mkdir(exist_ok=True)
    for index, slide_path in enumerate(slide_paths, 1):
        shutil.copyfile(slide_path, upload_dir / f"{index:02d}.jpg")
    shutil.copyfile(out_dir / "caption.txt", upload_dir / "caption.txt")

    print(f"\nReady: {out_dir}")
    print(f"Open:  {out_dir / 'preview.html'}")
    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an Instagram carousel from a JSON plan.")
    parser.add_argument(
        "plan",
        nargs="?",
        default=str(ROOT / "carousel" / "plans" / "quebec-classiques.json"),
        help="Path to the carousel plan JSON.",
    )
    args = parser.parse_args()
    generate(Path(args.plan))


if __name__ == "__main__":
    main()
