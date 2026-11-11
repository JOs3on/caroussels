"""Copywriting step (Gemini).

Generates the JSON that drives Remotion batch rendering:
- N hook variants (text overlay lines + emojis)
- one caption + car-specific hashtags per hook

Supports both the sticker product (own footage) and scraped rework
(mirror + text-box overlay) by parameterizing the "product context".
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import SETTINGS
from . import gemini

STICKER_SYSTEM = """You write the on-screen text for TikTok, not ad copy. The product is a
funny warning sticker on a car door, and the sticker is the punchline.

The video is ~10s: a hand opens the door and the sticker lands on screen at
second 2-3. The text is on screen the whole time; it is the thing that stops
the scroll.

Voice rules:
- lowercase, deadpan, first person, like a caption the poster wrote
- 3-6 words, no product name, no brand, no call to action
- at most one emoji, at the end
- never use: shop, buy, link, order, upgrade, transform, commute, must-have
- it should read as the viewer's own thought, or a dare / contradiction

Example styles: "shouldve read the sticker", "do not read this",
"my intrusive thoughts won", "the door warned me".

If an image of the frame is attached, use what it actually shows.
Return JSON only, no markdown."""

SCRAPED_SYSTEM = """You write short-form copy for a dropshipping store selling
[{product}]. We rework viral reference videos: mirrored, cropped, with a
text-box overlay containing your hook. Keep hooks punchy (max 6 words), fit
for a meme/entertainment audience, with emojis.

Return JSON only, no markdown."""


def generate_hooks(
    product_context: str, n: int, frame: Path | None = None
) -> list[dict[str, str]]:
    """Return [{hook, emoji, caption, hashtags: [...]}, ...].

    `frame` is a PNG of the moment the product is visible. Without it the
    model guesses what the clip is and writes generic car content.
    """
    if not SETTINGS.gemini_api_key:
        print("[hooks] GEMINI_API_KEY not set — using fallback hooks")
        return _fallback_hooks(product_context, n)

    system = SCRAPED_SYSTEM if product_context != "sticker" else STICKER_SYSTEM
    # `system` used to be computed and then never sent: the model only saw the
    # product name, which is why the hooks read like a store description.
    prompt = f"""{system}

Product context: {product_context}
Write exactly {n} variants. For each also give:
- "caption": one 1-2 sentence TikTok caption, the same voice, no "link in bio"
- "hashtags": 5-8 lowercase hashtags mixing product, niche and car tags
- "emoji": exactly ONE emoji, the one that goes on screen next to the hook

Return JSON only: {{"variants": [{{"hook": "...", "emoji": "...",
"caption": "...", "hashtags": ["#..."]}}]}}"""

    try:
        data = gemini.generate_json(prompt, image=frame, label="hooks")
    except Exception as exc:  # noqa: BLE001 — copy must never kill the run
        print(f"[hooks] Gemini failed ({exc}); using fallback hooks")
        return _fallback_hooks(product_context, n)

    variants = data.get("variants", []) if isinstance(data, dict) else data
    if not isinstance(variants, list):
        variants = []
    # Normalize
    for v in variants:
        v.setdefault("hashtags", [])
    if variants:
        return _validate_variants(variants[:n], product_context)
    return _fallback_hooks(product_context, n)


def _validate_variants(variants: list[dict[str, Any]], product_context: str) -> list[dict[str, Any]]:
    """Reject copy that would render as a text-free video.

    Gemini occasionally returns a variant with an empty/missing hook, which the
    renderer used to draw as an empty overlay while still exiting 0.
    """
    out = []
    for i, v in enumerate(variants):
        hook = str(v.get("hook", "")).strip()
        emoji = str(v.get("emoji", "")).strip()
        if not hook:
            raise RuntimeError(
                f"Gemini returned an empty hook for {product_context} variant {i} — "
                "refusing to render text-free video"
            )
        if not emoji:
            raise RuntimeError(
                f"Gemini returned an empty emoji for {product_context} variant {i}"
            )
        v = dict(v)
        v["hook"] = hook
        v["emoji"] = emoji
        v.setdefault("caption", "")
        v.setdefault("hashtags", [])
        out.append(v)
    return out


def _fallback_hooks(product_context: str, n: int) -> list[dict[str, str]]:
    base = [
        {"hook": "Why it's important to read the warning labels 😅",
         "emoji": "😅", "caption": "The sticker knew. The sticker always knew.",
         "hashtags": ["#funnywarning", "#cartok", "#stickers", "#cars", "#meme"]},
        {"hook": "Are you serious?? 💀",
         "emoji": "💀", "caption": "Some warnings write themselves.",
         "hashtags": ["#warningsticker", "#carhumor", "#fyp", "#cars", "#meme"]},
        {"hook": "The sticker was right 🚨",
         "emoji": "🚨", "caption": "Read the door before you open it.",
         "hashtags": ["#cartok", "#warningsticker", "#funny", "#fyp", "#meme"]},
    ]
    if product_context != "sticker":
        base = [
            {"hook": "Wait for it... 💀", "emoji": "💀",
             "caption": "We had to rewind this one.",
             "hashtags": ["#fyp", "#viral", "#meme", "#giftok"]},
            {"hook": "This is unhinged 😭", "emoji": "😭",
             "caption": "No notes. Just chaos.",
             "hashtags": ["#fyp", "#viral", "#reaction", "#meme"]},
        ]
    out = []
    for i in range(n):
        out.append(dict(base[i % len(base)]))
    return out


def write_variant_manifest(clip_name: str, windows: list[dict[str, Any]],
                           variants: list[dict[str, str]], out_path: Path,
                           text: dict[str, Any] | None = None) -> None:
    """Build the JSON manifest the Remotion renderer consumes.

    Manifest shape:
    {
      "clips": [
        {
          "src": "data/raw/clip.mp4",
          "trim": {"start": 1.2, "end": 11.2},
          "sticker_visible_by": 3.0,
          "beats": [0.5, 1.0, ...],
          "audio": "data/audio/sound.mp3",
          "variants": [
            {"hook": "...", "emoji": "...", "caption": "...", "hashtags": [...]}
          ]
        }
      ]
    }
    """
    # The overlay treatment travels with the copy, so a manifest is enough to
    # reproduce (or restyle) a render.
    spec = dict(text or SETTINGS.text_spec())
    variants = [{**v, "text": spec} for v in variants]

    clips = []
    for w in windows:
        clips.append({
            "src": f"data/raw/{clip_name}",
            "trim": {"start": w.get("start", 0.0), "end": w.get("end", 10.0)},
            "sticker_visible_by": SETTINGS.sticker_visible_by,
            "beats": [],
            "audio": "",
            "variants": variants,
        })
    manifest = {"clips": clips}
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
