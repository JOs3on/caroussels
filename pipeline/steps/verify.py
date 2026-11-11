"""Post-render verification gate.

The editor used to fail silently: bad props rendered the Remotion Placeholder
(or an empty overlay) and `npx remotion render` still exited 0, so a bare clip
could be saved to ready-to-post and look "done". Every render now has to pass
these checks or the job fails and the file is deleted:

- 1080x1920 at 30 fps
- length matches the cut + flash computed in renderer/src/timing.ts
- frame 0 is real footage, not the Placeholder
- white hook glyphs are measurable where the manifest says the text sits, at
  frame 0 and mid-clip (top-anchored by default, not under TikTok's UI)
- the final frame is the (near-black) punchline flash, not leftover footage

Uses OpenCV only: the repo already depends on it (scenedetect[opencv]) and the
system has no ffprobe on every host.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

FPS = 30
WIDTH = 1080
HEIGHT = 1920
MAX_FRAMES = 10 * FPS
FLASH_FRAMES = 5

MIN_HOOK_PIXELS = 400  # glyph pixels; measured renders have ~20k

# Mirrors renderer/src/textStyles.ts PRESETS. Only the geometry needed to
# find the text on screen is duplicated here (the renderer owns the look).
TEXT_PRESETS = {
    "capcut-classic": {"y_pct": 22.0, "size_px": 132},
    "meme-lowercase": {"y_pct": 22.0, "size_px": 118},
    "plate": {"y_pct": 22.0, "size_px": 96},
}
PLACEHOLDER_BG = (15, 17, 23)  # renderer/src/Placeholder.tsx #0f1117 (RGB)
MAX_LAST_FRAME_LUMA = 45.0  # flash is 0.92 black over footage


def expected_frames(clip: dict, with_flash: bool = True) -> tuple[int, int]:
    """Mirror renderer/src/timing.ts → (cutFrame, composition length).

    `with_flash` is False for the scraped composition, which ends on the cut.
    """
    trim = clip.get("trim") or {}
    trim_seconds = float(trim.get("end", 0)) - float(trim.get("start", 0))
    trim_frames = max(1, int(round(trim_seconds * FPS)))

    beats = [
        float(b) for b in (clip.get("beats") or [])
        if isinstance(b, (int, float)) and np.isfinite(b) and b >= 0
    ]
    last_beat = beats[-1] if beats else None
    if last_beat is not None and last_beat >= trim_seconds - 0.6:
        beat_cut = int(round(last_beat * FPS))
    else:
        beat_cut = trim_frames

    cut_frame = min(max(1, beat_cut), trim_frames, MAX_FRAMES - FLASH_FRAMES)
    return cut_frame, cut_frame + (FLASH_FRAMES if with_flash else 0)


def _read(cap: "cv2.VideoCapture", index: int) -> np.ndarray | None:
    cap.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, frame = cap.read()
    return frame if ok else None


def hook_band(text: dict | None) -> tuple[int, int]:
    """Vertical range the hook should occupy, from the manifest's text spec."""
    spec = text or {}
    style = str(spec.get("style") or "capcut-classic")
    preset = TEXT_PRESETS.get(style, TEXT_PRESETS["capcut-classic"])
    try:
        y_pct = float(spec.get("y_pct", preset["y_pct"]))
        size_px = float(spec.get("size_px", preset["size_px"]))
    except (TypeError, ValueError):
        y_pct, size_px = preset["y_pct"], preset["size_px"]
    center = y_pct / 100 * HEIGHT
    half = max(240.0, size_px * 2)
    return int(max(0, center - half)), int(min(HEIGHT, center + half))


def _hook_pixels(frame: np.ndarray, band: tuple[int, int]) -> int:
    strip = frame[band[0]:band[1], :, :]
    b, g, r = cv2.split(strip)
    return int(np.count_nonzero((b > 238) & (g > 238) & (r > 238)))


def _luma(frame: np.ndarray) -> float:
    return float(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).mean())


def _looks_like_placeholder(frame: np.ndarray) -> bool:
    """The Placeholder is a flat #0f1117 card, so its border ring is uniform."""
    border = np.concatenate(
        [
            frame[0:20, :, :].reshape(-1, 3),
            frame[-20:, :, :].reshape(-1, 3),
            frame[:, 0:20, :].reshape(-1, 3),
            frame[:, -20:, :].reshape(-1, 3),
        ]
    ).astype(np.int16)
    # OpenCV is BGR, the palette is RGB.
    target = np.array(PLACEHOLDER_BG[::-1], dtype=np.int16)
    close = np.all(np.abs(border - target) <= 4, axis=1)
    return bool(close.mean() > 0.85)


def measure(
    path: Path, cut_frame: int, total_frames: int, expect_flash: bool = True,
    text: dict | None = None,
) -> dict:
    problems: list[str] = []
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return {"file": path.name, "problems": ["unreadable video file"]}

    reported_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
    first = _read(cap, 0)
    if first is None:
        cap.release()
        return {"file": path.name, "problems": ["no decodable frames"]}

    height, width = first.shape[:2]
    last = _read(cap, max(0, total_frames - 1))
    if last is None:
        last = _read(cap, max(0, reported_frames - 1))
    mid = _read(cap, int(cut_frame * 0.4))
    cap.release()

    duration = reported_frames / fps if fps and reported_frames else 0.0
    expected_duration = total_frames / FPS

    if width != WIDTH or height != HEIGHT:
        problems.append(f"frame size {width}x{height}, expected {WIDTH}x{HEIGHT}")
    if abs(fps - FPS) > 0.5:
        problems.append(f"fps {fps:.2f}, expected {FPS}")
    if abs(duration - expected_duration) > 0.2:
        problems.append(
            f"duration {duration:.2f}s ({reported_frames} frames), "
            f"expected {expected_duration:.2f}s ({total_frames} frames)"
        )
    if duration > (MAX_FRAMES / FPS) + 0.05:
        problems.append(f"duration {duration:.2f}s exceeds the 10 s cap")
    if _looks_like_placeholder(first):
        problems.append("frame 0 is the Remotion Placeholder, not staged footage")

    band = hook_band(text)
    hook_first = _hook_pixels(first, band)
    hook_mid = _hook_pixels(mid, band) if mid is not None else 0
    if hook_first < MIN_HOOK_PIXELS:
        problems.append(
            f"no hook text at frame 0 ({hook_first} white pixels in y "
            f"{band[0]}-{band[1]})"
        )
    if hook_mid < MIN_HOOK_PIXELS:
        problems.append(
            f"no hook text mid-clip ({hook_mid} white pixels in y "
            f"{band[0]}-{band[1]})"
        )

    last_luma = _luma(last) if last is not None else 255.0
    if last is None:
        problems.append("could not decode the final frame")
    elif expect_flash and last_luma > MAX_LAST_FRAME_LUMA:
        problems.append(
            f"final frame is not the punchline flash (mean luma {last_luma:.0f} > "
            f"{MAX_LAST_FRAME_LUMA:.0f})"
        )

    return {
        "file": path.name,
        "width": width,
        "height": height,
        "fps": round(fps, 3),
        "frames": reported_frames,
        "duration_s": round(duration, 3),
        "expected_duration_s": round(expected_duration, 3),
        "hook_band": list(band),
        "hook_pixels_frame0": hook_first,
        "hook_pixels_mid": hook_mid,
        "last_frame_luma": round(last_luma, 1),
        "problems": problems,
    }
