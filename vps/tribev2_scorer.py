"""TRIBE v2 remote scorer — deploy this on the VPS.

The pipeline's TRIBE v2 toggle (TRIBEV2_ENABLED=true, TRIBEV2_MODE=remote)
POSTs rendered videos here and gets back a normalized attention score.

Run on the VPS (GPU):
    pip install -r requirements.txt
    git clone https://github.com/facebookresearch/tribev2 && cd tribev2 && pip install -e .
    uvicorn tribev2_scorer:app --host 0.0.0.0 --port 8787

Endpoints:
    GET  /health        → {"status": "ok", "model_loaded": bool}
    POST /score         → multipart file "video" → {"score": 0..1, "detail": {...}}
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, UploadFile

app = FastAPI(title="TRIBE v2 Scorer", version="0.1.0")

_model = None
_model_name = ""


def _load_model() -> None:
    global _model, _model_name  # noqa: PLW0603
    if _model is not None:
        return
    from tribev2 import TribeModel

    _model_name = "facebook/tribev2"
    _model = TribeModel.from_pretrained(_model_name)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model_loaded": _model is not None, "model": _model_name}


@app.post("/score")
async def score(video: UploadFile = File(...)) -> dict:
    if _model is None:
        _load_model()

    # Save upload to a temp file (video_path required by the model API)
    suffix = Path(video.filename or "clip.mp4").suffix or ".mp4"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await video.read())
        tmp_path = Path(tmp.name)

    try:
        df = _model.get_events_dataframe(video_path=str(tmp_path))
        preds, segments = _model.predict(events=df)
        # Normalize to 0..1: clamp the max mean-vertex response.
        raw = float(preds.mean(axis=1).max())
        score_norm = max(0.0, min(1.0, raw / 100.0))
        return {
            "score": round(score_norm, 4),
            "detail": {
                "timesteps": int(preds.shape[0]),
                "segments": len(segments),
                "raw": round(raw, 4),
            },
        }
    finally:
        tmp_path.unlink(missing_ok=True)
