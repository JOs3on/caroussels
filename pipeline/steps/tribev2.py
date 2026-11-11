"""TRIBE v2 scoring step — the flag/button toggle.

Two modes (see .env):
- remote: POST each rendered video to the VPS scorer
  (vps/tribev2_scorer.py) and get a saliency/attention score back.
- local: run facebook/tribev2 in-process on this machine (needs GPU).

Honest caveat baked in: TRIBE predicts *neural attention*, a proxy for
retention — the real calibration comes from posting + platform analytics.

When TRIBEV2_ENABLED=false this step is a no-op pass-through (fast path).
"""
from __future__ import annotations

import json
from pathlib import Path

import requests

from ..config import SETTINGS


def score_video(path: Path) -> float:
    """Score a single video, returns a normalized attention score 0..1."""
    if not SETTINGS.tribev2_enabled:
        return 0.5  # neutral; unused when disabled

    if SETTINGS.tribev2_mode == "remote":
        return _score_remote(path)
    return _score_local(path)


def _score_remote(path: Path) -> float:
    url = SETTINGS.tribev2_url.rstrip("/") + "/score"
    with path.open("rb") as fh:
        resp = requests.post(url, files={"video": fh}, timeout=600)
    resp.raise_for_status()
    data = resp.json()
    # Scorer returns {"score": 0..1, "detail": {...}}
    return float(data.get("score", 0.5))


def _score_local(path: Path) -> float:
    # Lazy import: torch + tribev2 are heavy and only needed in local mode.
    try:
        from tribev2 import TribeModel  # type: ignore
    except ImportError:
        raise RuntimeError(
            "tribev2 not importable — run in remote mode or install vendor/tribev2"
        )

    model = TribeModel.from_pretrained(SETTINGS.tribev2_hf_repo)
    df = model.get_events_dataframe(video_path=str(path))
    preds, _segments = model.predict(events=df)
    # Collapse the cortical prediction to a scalar attention proxy.
    # Shape: (n_timesteps, ~20k vertices) — mean over vertices, peak over time.
    return float(preds.mean(axis=1).max())


def rank_and_filter(rendered: list[Path], manifest_path: Path) -> list[Path]:
    """Score all rendered variants, keep top-K, write ranked list JSON."""
    if not SETTINGS.tribev2_enabled or not rendered:
        return rendered

    scored = []
    for p in rendered:
        try:
            score = score_video(p)
        except Exception as exc:  # noqa: BLE001 — don't kill the batch
            print(f"[tribev2] scoring {p.name} failed ({exc}); skipping")
            continue
        scored.append({"file": str(p), "score": round(score, 4)})

    scored.sort(key=lambda x: x["score"], reverse=True)
    keep = scored[: SETTINGS.keep_top_k]

    ranked_out = manifest_path.parent / "tribev2_rankings.json"
    ranked_out.write_text(json.dumps(
        {"all": scored, "kept": keep}, indent=2, ensure_ascii=False
    ))
    return [Path(k["file"]) for k in keep]
