#!/usr/bin/env python3
"""AIXPT content pipeline — one command per product.

Usage:
    python -m pipeline.pipeline --product sticker [--clip data/raw/foo.mp4]
    python -m pipeline.pipeline --product scraped [--profiles handle1,handle2]
    python -m pipeline.pipeline --product sticker --dry   # no render, just plan

Flow (sticker):  raw clip -> moments -> hooks(Gemini) -> audio beats
                 -> Remotion render -> TRIBE v2 rank -> ready-to-post/
Flow (scraped):  profile scrape (yt-dlp) -> transform manifest
                 -> Remotion (mirror+crop+text box) -> TRIBE v2 vs reference
                 -> ready-to-post/
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .config import SETTINGS
from .steps import audio as audio_step
from .steps import hooks as hooks_step
from .steps import render as render_step
from .steps import scrape as scrape_step
from .steps import tribev2 as tribev2_step
from .steps.moments import find_moments, frame_at


def _first_clip() -> Path:
    clips = sorted(SETTINGS.raw_dir.glob("*.mp4")) + sorted(SETTINGS.raw_dir.glob("*.mov"))
    if not clips:
        raise RuntimeError(f"No clips in {SETTINGS.raw_dir} — drop raw footage there first.")
    return clips[0]


def run_sticker(clip: Path | None = None, dry: bool = False,
                text: dict[str, Any] | None = None) -> list[Path]:
    SETTINGS.ensure_dirs()
    clip = clip or _first_clip()
    print(f"[sticker] clip: {clip}")

    # 1. Moments — candidate 10s windows
    moments_json = SETTINGS.raw_dir / f"{clip.stem}_moments.json"
    moments = find_moments(clip, moments_json)
    windows = moments["windows"]
    print(f"[sticker] found {len(windows)} candidate windows")

    # 2. Hooks — Gemini copywriting manifest. Send the frame where the sticker
    # is visible so the copy is about this clip instead of generic car ads.
    keyframe = None
    try:
        keyframe = frame_at(
            clip,
            float(windows[0].get("start", 0.0)) + SETTINGS.sticker_visible_by,
            SETTINGS.raw_dir / f"{clip.stem}_keyframe.png",
        )
        print(f"[sticker] keyframe for vision: {keyframe.name}")
    except Exception as exc:  # noqa: BLE001 — copy still works without the image
        print(f"[sticker] could not grab a keyframe ({exc}); writing hooks blind")

    variants = hooks_step.generate_hooks(
        "sticker", SETTINGS.variants_per_clip, frame=keyframe
    )
    manifest_path = SETTINGS.raw_dir / f"{clip.stem}_manifest.json"
    hooks_step.write_variant_manifest(
        clip.name, windows, variants, manifest_path, text=text
    )
    print(f"[sticker] {len(variants)} hook variants written to {manifest_path.name}")
    print(f"[sticker] text style: {json.dumps(text or SETTINGS.text_spec())}")

    # 3. Audio — attach beats if a track exists in audio dir
    tracks = sorted(SETTINGS.audio_dir.glob("*.mp3"))
    if tracks:
        audio_step.attach_audio(manifest_path, tracks[0])
        print(f"[sticker] beats attached from {tracks[0].name}")

    if dry:
        print("[sticker] DRY RUN — skipping render. Manifest ready for review.")
        return []

    # 4. Render — Remotion batch
    rendered = render_step.render_manifest(manifest_path, composition="StickerVideo", product="sticker")
    print(f"[sticker] rendered {len(rendered)} variants")

    # 5. TRIBE v2 — rank + keep top-K (toggle in .env / dashboard)
    kept = tribev2_step.rank_and_filter(rendered, manifest_path)
    print(f"[sticker] TRIBE v2 {'enabled' if SETTINGS.tribev2_enabled else 'DISABLED'} — kept {len(kept)}")
    return kept


def run_scraped(profiles: list[str], dry: bool = False) -> list[Path]:
    SETTINGS.ensure_dirs()
    profiles = profiles or SETTINGS.tiktok_profiles
    if not profiles:
        raise RuntimeError("No profiles — pass --profiles h1,h2 or set TIKTOK_PROFILES in .env")

    # 1. Scrape reference videos (no watermark)
    refs: list[Path] = []
    for handle in profiles:
        print(f"[scraped] scraping @{handle}...")
        refs += scrape_step.scrape_profile(handle, SETTINGS.references_dir / handle)
    print(f"[scraped] scraped {len(refs)} reference videos")

    if dry:
        print("[scraped] DRY RUN — skipping transform/render.")
        return []

    # 2. Build a transform manifest: mirror + crop + text box (one entry per ref)
    variants = hooks_step.generate_hooks("scraped product", 2)
    manifest = {"clips": []}
    for i, ref in enumerate(refs[:10]):  # cap batch size
        manifest["clips"].append({
            "src": str(ref),
            "trim": {"start": 0.0, "end": 10.0},
            "sticker_visible_by": 2.0,
            "beats": [],
            "audio": "",
            "mirror": True,
            "crop_watermark": True,
            "variants": variants,
        })
    manifest_path = SETTINGS.references_dir / "scraped_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))

    # 3. Render (mirror+crop+text overlay composition)
    rendered = render_step.render_scraped(manifest_path)
    print(f"[scraped] rendered {len(rendered)} rework variants")

    # 4. TRIBE v2 — keep variants scoring >= reference (toggle)
    kept = tribev2_step.rank_and_filter(rendered, manifest_path)
    print(f"[scraped] TRIBE v2 {'enabled' if SETTINGS.tribev2_enabled else 'DISABLED'} — kept {len(kept)}")
    return kept


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product", choices=["sticker", "scraped"], required=True)
    parser.add_argument("--clip", type=Path, help="specific raw clip (sticker)")
    parser.add_argument("--profiles", type=str, help="comma-separated TikTok handles (scraped)")
    parser.add_argument("--dry", action="store_true", help="plan only, skip render")
    args = parser.parse_args()

    try:
        if args.product == "sticker":
            run_sticker(args.clip, dry=args.dry)
        else:
            profiles = [p.strip() for p in args.profiles.split(",")] if args.profiles else []
            run_scraped(profiles, dry=args.dry)
    except RuntimeError as exc:
        print(f"\n❌ {exc}", file=sys.stderr)
        return 1

    print(f"\n✅ Done. Outputs in {SETTINGS.ready_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
