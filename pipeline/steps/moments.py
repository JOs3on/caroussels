"""Moment finding step.

Turns long raw footage into candidate ~10s windows matching the sticker
formula:
  1. PySceneDetect finds scene cuts (the door-open moment, the door close).
  2. faster-whisper transcribes speech (if any).
  3. Gemini proposes concrete `[start_sec, end_sec]` windows that start at
     the door-open frame and show the sticker by second 2-3.

Output: a JSON file of candidate windows per source clip.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from ..config import SETTINGS
from . import gemini


def _probe_duration(path: Path) -> float:
    """Clip length in seconds: ffprobe when present, OpenCV otherwise.

    The pipeline must not hard-require a system ffprobe: it is missing on a
    plain `pip install -r pipeline/requirements.txt` machine (ffmpeg-python is
    only a wrapper). OpenCV is already installed via scenedetect[opencv].
    """
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True,
        ).stdout.strip()
        if out:
            return float(out)
    except (FileNotFoundError, ValueError):
        pass

    import cv2

    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
    cap.release()
    return float(frames / fps) if fps else 0.0


def scene_cuts(path: Path, threshold: float = 27.0) -> list[float]:
    """Return scene-cut timestamps (seconds) using PySceneDetect."""
    from scenedetect import ContentDetector, open_video, SceneManager

    video = open_video(str(path))
    sm = SceneManager()
    sm.add_detector(ContentDetector(threshold=threshold))
    sm.detect_scenes(video)
    cuts = []
    for scene in sm.get_scene_list():
        cuts.append(float(scene[0].get_seconds()))
        cuts.append(float(scene[1].get_seconds()))
    return sorted(set(round(c, 2) for c in cuts if c > 0))


def transcript(path: Path) -> str:
    """Transcribe speech with faster-whisper (local, free)."""
    from faster_whisper import WhisperModel

    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(path), vad_filter=True)
    return " ".join(s.text.strip() for s in segments)


def propose_windows(path: Path, transcript_text: str, cuts: list[float]) -> list[dict[str, Any]]:
    """Ask Gemini to pick concrete [start, end] windows that fit the formula.

    Falls back to heuristic windows when no Gemini key is configured.
    """
    duration = _probe_duration(path)
    length = SETTINGS.video_length
    visible_by = SETTINGS.sticker_visible_by

    # --- Gemini path ---
    if SETTINGS.gemini_api_key:
        try:
            prompt = f"""You are a video editor for short-form car-sticker content.

A clip is {duration:.1f}s long. Scene cuts at (seconds): {cuts}
Transcript: {transcript_text or "(none)"}

Your formula: the product is the STICKER, not the car or the intro.
- Video must be ~{length:.0f}s when edited.
- Start the edit at/near the door-open frame (the hand opening the door).
- The sticker must be visible by second {visible_by:.0f}.
- End right after the door closes (beat-synced cut).

Return JSON only, no markdown:
{{"windows": [{{"start": 0.0, "end": 10.0, "reason": "short"}}]}}
with 2-5 candidate windows as numbers in seconds, in order of preference."""

            data = gemini.generate_json(prompt, label="moments")
            # JSON mode sometimes returns the bare array instead of the wrapper.
            windows = data.get("windows", []) if isinstance(data, dict) else data
            # Sanitize + clamp
            out = []
            for w in windows:
                s, e = float(w.get("start", 0)), float(w.get("end", length))
                if e - s > 1.0:
                    out.append({"start": max(0.0, s), "end": min(duration, e),
                                "reason": w.get("reason", "")})
            if out:
                return out
        except Exception as exc:  # noqa: BLE001 — degrade gracefully
            print(f"[moments] Gemini proposal failed ({exc}); using heuristic")

    # --- Heuristic fallback: anchor on scene cuts ---
    anchor = [c for c in cuts if 0.5 < c < duration - length]
    if not anchor:
        anchor = [max(0.0, duration / 2 - length / 2)]
    windows = []
    for i, a in enumerate(anchor[:5]):
        windows.append({
            "start": round(max(0.0, a - 0.2), 2),
            "end": round(min(duration, a - 0.2 + length), 2),
            "reason": f"heuristic anchor {i + 1} (scene cut at {a}s)",
        })
    return windows


def frame_at(clip: Path, seconds: float, out_png: Path) -> Path:
    """Write a single PNG frame so a vision model can see the product.

    Hooks written blind are generic; the same model shown the sticker frame
    writes copy about the actual clip.
    """
    import cv2

    cap = cv2.VideoCapture(str(clip))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open {clip} to grab a frame")
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, seconds) * 1000)
    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        raise RuntimeError(f"no frame at {seconds:.2f}s in {clip.name}")

    # Downscale: vision reads a 720-wide frame just as well and the upload
    # drops from ~8 MB to ~1 MB per batch.
    h, w = frame.shape[:2]
    if w > 720:
        frame = cv2.resize(frame, (720, int(h * 720 / w)), interpolation=cv2.INTER_AREA)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".png", frame)
    if not ok:
        raise RuntimeError(f"could not encode a PNG for {clip.name}")
    buf.tofile(str(out_png))
    return out_png


def find_moments(clip: Path, out_json: Path) -> list[dict[str, Any]]:
    """Run the full moment-finding pipeline for one clip."""
    cuts = scene_cuts(clip)
    try:
        text = transcript(clip)
    except Exception:  # noqa: BLE001
        text = ""
    windows = propose_windows(clip, text, cuts)
    result = {
        "clip": clip.name,
        "duration": _probe_duration(clip),
        "scene_cuts": cuts,
        "transcript": text[:2000],
        "windows": windows,
    }
    out_json.write_text(json.dumps(result, indent=2))
    return result
