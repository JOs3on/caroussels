"""Audio step.

- `detect_beats(audio_path)`: librosa onset/beat tracking → list of beat
  times (seconds) written into the render manifest so Remotion can land the
  door-close cut exactly on a beat.
- `attach_audio(manifest, audio_path)`: point every clip at the track.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def detect_beats(audio_path: Path, min_bpm: float = 90.0) -> list[float]:
    """Return beat timestamps in seconds for the audio file."""
    import librosa

    y, sr = librosa.load(str(audio_path), sr=22050, mono=True)
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
    if tempo < min_bpm:  # double-time fallback for slow tracks
        _, beats = librosa.beat.beat_track(y=y, sr=sr, bpm=tempo * 2)
    return [round(float(librosa.frames_to_time(b, sr=sr)), 2) for b in beats]


def attach_audio(manifest_path: Path, audio_path: Path) -> list[dict[str, Any]]:
    """Add beats + audio path to every clip in the manifest, return clips."""
    manifest = json.loads(manifest_path.read_text())
    beats = detect_beats(audio_path)
    rel_audio = str(audio_path)
    for clip in manifest.get("clips", []):
        clip["audio"] = rel_audio
        # Keep only beats inside the trimmed window, rebased to 0
        s, e = clip["trim"]["start"], clip["trim"]["end"]
        clip["beats"] = [round(b - s, 2) for b in beats if s <= b <= e]
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    return manifest["clips"]
