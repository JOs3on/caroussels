"""Render step.

Batch-renders every clip × variant in the manifest by calling the Remotion
CLI once per combination with per-render props:

    npx remotion render <Composition> <out.mp4> --props=<props.json>

Files are staged into renderer/public/input/ so the compositions can use
`staticFile()` (Remotion can't read arbitrary absolute paths). Outputs land
in data/ready-to-post/<product>/ with an outputs.json mapping each file to
its clip/variant/hook so the dashboard can show copy with the video.

The renderer project must be installed first:
    cd renderer && npm install
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from ..config import SETTINGS
from . import verify as verify_step

RENDERER_DIR = Path(__file__).resolve().parent.parent.parent / "renderer"
STAGE_DIR = RENDERER_DIR / "public" / "input"


def _slug(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len] or "variant"


def _stage(manifest: dict) -> dict:
    """Copy unique clips + audio into renderer/public/input/, return rewritten manifest.

    Staged files referenced by the manifest are kept: re-rendering from
    data/ready-to-post/<product>/manifest.json (where src is already
    "input/...") used to delete its own inputs, then fail to load them.
    """
    STAGE_DIR.mkdir(parents=True, exist_ok=True)
    keep: set[str] = set()

    for clip in manifest.get("clips", []):
        for key in ("src", "audio"):
            value = clip.get(key)
            if not value:
                continue
            name = Path(value).name
            if str(value).startswith("input/"):
                if not (STAGE_DIR / name).exists():
                    # Re-staging from an already-staged manifest: find the
                    # original in whichever source dir it came from.
                    source_dirs = (
                        SETTINGS.raw_dir,
                        SETTINGS.audio_dir,
                        SETTINGS.references_dir,
                    )
                    fallback = next(
                        (d / name for d in source_dirs if (d / name).exists()), None
                    )
                    if fallback is None:
                        raise RuntimeError(
                            f"Staged input {value} is missing from {STAGE_DIR} and "
                            f"from {', '.join(str(d) for d in source_dirs)} — "
                            "re-run from the raw clip."
                        )
                    shutil.copy2(fallback, STAGE_DIR / name)
                clip[key] = f"input/{name}"
                keep.add(name)
            else:
                dest = STAGE_DIR / name
                shutil.copy2(Path(value), dest)
                clip[key] = f"input/{name}"
                keep.add(name)

    # Clean previous staging that this manifest does not use.
    for f in STAGE_DIR.iterdir():
        if f.is_file() and f.name not in keep:
            f.unlink()
    return manifest


def _preflight(manifest: dict) -> None:
    """Fail before spawning renders if the manifest can't produce visible copy.

    An empty hook or a missing emoji used to render cleanly and exit 0, so a
    text-free video could land in ready-to-post. Now the batch is refused.
    """
    clips = manifest.get("clips") or []
    if not clips:
        raise RuntimeError("Refusing to render: manifest has no clips.")

    problems: list[str] = []
    for ci, clip in enumerate(clips):
        src = clip.get("src")
        if not src:
            problems.append(f"clip {ci}: missing src")
        elif not str(src).startswith("input/") and not Path(src).exists():
            problems.append(f"clip {ci}: source not found ({src})")
        trim = clip.get("trim") or {}
        start, end = trim.get("start"), trim.get("end")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)) or end <= start:
            problems.append(f"clip {ci}: invalid trim {trim}")
        variants = clip.get("variants") or []
        if not variants:
            problems.append(f"clip {ci}: no variants")
        for vi, variant in enumerate(variants):
            if not str(variant.get("hook", "")).strip():
                problems.append(f"clip {ci} variant {vi}: empty hook")
            if not str(variant.get("emoji", "")).strip():
                problems.append(f"clip {ci} variant {vi}: empty emoji")
    if problems:
        raise RuntimeError(
            "Refusing to render — invalid manifest:\n  " + "\n  ".join(problems)
        )


def _render_one(composition: str, props: dict, out_path: Path, props_path: Path) -> None:
    props_path.parent.mkdir(parents=True, exist_ok=True)
    props_path.write_text(json.dumps(props, ensure_ascii=False))
    cmd = [
        "npx", "remotion", "render",
        composition,
        str(out_path.resolve()),
        f"--props={props_path.resolve()}",
        "--concurrency=2",
        "--log=error",
    ]
    proc = subprocess.run(cmd, cwd=str(RENDERER_DIR), capture_output=True, text=True, timeout=1800)
    if proc.returncode != 0:
        # Props are kept next to the output so the failure can be reproduced.
        raise RuntimeError(
            f"Remotion render failed ({out_path.name}); props kept at {props_path}: "
            f"{proc.stderr[-1200:]}"
        )


def render_manifest(manifest_path: Path, composition: str = "StickerVideo",
                    product: str = "sticker") -> list[Path]:
    """Render all clip × variant combinations. Returns produced files."""
    manifest = json.loads(manifest_path.read_text())
    _preflight(manifest)
    manifest = _stage(manifest)

    dest = SETTINGS.ready_dir / product
    dest.mkdir(parents=True, exist_ok=True)
    props_dir = dest / "_props"
    props_dir.mkdir(exist_ok=True)
    for f in props_dir.glob("*.props.json"):
        f.unlink(missing_ok=True)
    # clean previous run outputs for this product (keep posted/)
    for f in dest.glob("*.mp4"):
        f.unlink(missing_ok=True)
    if (dest / "outputs.json").exists():
        (dest / "outputs.json").unlink()

    with_flash = composition != "ScrapedVideo"
    produced: list[Path] = []
    entries: list[dict] = []
    verified: list[dict] = []
    for ci, clip in enumerate(manifest["clips"]):
        for vi, variant in enumerate(clip.get("variants", [])):
            props = {
                "clip": ci,
                "variant": vi,
                "manifest": manifest,
            }
            hook = variant.get("hook", "variant")
            out_name = f"{Path(clip['src']).stem}_c{ci}_v{vi}_{_slug(hook)}.mp4"
            out_path = dest / out_name
            props_path = props_dir / f"{out_path.stem}.props.json"
            _render_one(composition, props, out_path, props_path)

            cut_frame, total_frames = verify_step.expected_frames(clip, with_flash)
            report = verify_step.measure(
                out_path, cut_frame, total_frames, expect_flash=with_flash,
                text=variant.get("text"),
            )
            verified.append(report)
            if report["problems"]:
                out_path.unlink(missing_ok=True)
                raise RuntimeError(
                    f"Render verification failed for {out_path.name} "
                    f"(cut {cut_frame}, total {total_frames} frames): "
                    + "; ".join(report["problems"])
                )

            produced.append(out_path)
            entries.append({
                "file": out_path.name,
                "clip_index": ci,
                "variant_index": vi,
                "hook": hook,
                "emoji": variant.get("emoji", ""),
                "caption": variant.get("caption", ""),
                "hashtags": variant.get("hashtags", []),
                "trim": clip.get("trim", {}),
                "beats": clip.get("beats", []),
                "audio": clip.get("audio", ""),
            })

    # Keep the (staged-path) manifest + an outputs mapping for the dashboard
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    (dest / "outputs.json").write_text(json.dumps(entries, indent=2, ensure_ascii=False))
    (dest / "verify.json").write_text(json.dumps(verified, indent=2, ensure_ascii=False))
    return produced


def render_scraped(manifest_path: Path) -> list[Path]:
    """Scraped-product renders use the ScrapedVideo composition (mirror+crop)."""
    return render_manifest(manifest_path, composition="ScrapedVideo", product="scraped")
