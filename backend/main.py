"""AIXPT Pipeline Dashboard — backend (v2).

Connects everything behind one local API + a static dashboard UI:

    GET    /api/health
    GET    /api/settings                 → current .env settings (secrets redacted)
    POST   /api/settings/tribev2         → {enabled, mode?} toggle
    GET    /api/raw                      → raw footage library (thumbs, badges)
    POST   /api/upload                   → multipart video → data/raw/ + thumbnail
    POST   /api/run/sticker              → {clip?, dry?} → starts job, returns job_id
    POST   /api/run/scraped              → {profiles?, dry?} → starts job, returns job_id
    GET    /api/jobs                     → job list (status, log tail)
    WS     /ws/jobs/{job_id}             → live log streaming
    GET    /api/sounds                   → audio library (BPM) + saved TikTok sounds
    POST   /api/sounds/upload            → audio file → library
    POST   /api/sounds/tiktok            → {url, product} → yt-dlp pull (background job)
    POST   /api/sounds/saved             → {product, url, label} → saved list
    GET    /api/outputs                  → ready-to-post per product (copy + preview)
    POST   /api/outputs/posted           → {product, name} → mark posted
    GET    /media/...                    → thumbnails + video previews

Run:  uvicorn main:app --app-dir backend --port 8788
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.config import SETTINGS  # noqa: E402
from pipeline.pipeline import run_scraped, run_sticker  # noqa: E402

app = FastAPI(title="AIXPT Pipeline Dashboard", version="0.2.0")

THUMBS_DIR = PROJECT_ROOT / "data" / "thumbs"
THUMBS_DIR.mkdir(parents=True, exist_ok=True)

_SECRET_KEYS = {"gemini_api_key", "dashscope_api_key", "siliconflow_api_key", "kie_api_key", "tiktok_ms_token"}

# ------------------------------------------------------------------ jobs

JOBS: dict[str, dict[str, Any]] = {}
JOBS_LOCK = threading.Lock()


class JobLog:
    """Redirect target for pipeline prints → job log list."""

    def __init__(self, job: dict[str, Any]):
        self.job = job

    def write(self, text: str) -> None:
        for line in text.splitlines():
            if line:
                self.job["log"].append(line)

    def flush(self) -> None:
        pass


def _new_job(product: str) -> dict[str, Any]:
    job: dict[str, Any] = {
        "id": uuid.uuid4().hex[:10],
        "product": product,
        "status": "running",
        "log": [],
        "result": None,
        "error": None,
        "created": time.time(),
        "updated": time.time(),
    }
    with JOBS_LOCK:
        JOBS[job["id"]] = job
    return job


def start_job(product: str, fn: Callable[..., Any], **kwargs: Any) -> str:
    job = _new_job(product)

    def _run() -> None:
        try:
            with contextlib.redirect_stdout(JobLog(job)):
                job["result"] = fn(**kwargs)
            job["status"] = "done"
        except Exception as exc:  # noqa: BLE001
            job["error"] = str(exc)
            job["status"] = "error"
        finally:
            job["updated"] = time.time()

    threading.Thread(target=_run, daemon=True).start()
    return job["id"]


# ------------------------------------------------------------------ helpers

def _redact(settings: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for k, v in settings.items():
        if k in _SECRET_KEYS and v:
            out[k] = f"{str(v)[:4]}…{str(v)[-2:]}" if len(str(v)) > 6 else "***"
        else:
            out[k] = v
    return out


def _settings_dict() -> dict[str, Any]:
    s = SETTINGS
    return {
        "gemini_model": s.gemini_model,
        "gemini_api_key": s.gemini_api_key,
        "tribev2_enabled": s.tribev2_enabled,
        "tribev2_mode": s.tribev2_mode,
        "tribev2_url": s.tribev2_url,
        "tiktok_profiles": s.tiktok_profiles,
        "tiktok_scraper": s.tiktok_scraper,
        "tiktok_ms_token": s.tiktok_ms_token,
        "tiktok_max_videos": s.tiktok_max_videos,
        "video_length": s.video_length,
        "sticker_visible_by": s.sticker_visible_by,
        "keep_top_k": s.keep_top_k,
        "variants_per_clip": s.variants_per_clip,
        "text_style": s.text_style,
        "text_anchor": s.text_anchor,
        "text_y_pct": s.text_y_pct,
        "text_size_px": s.text_size_px,
        "raw_dir": str(s.raw_dir),
        "ready_dir": str(s.ready_dir),
    }


def _write_env(key: str, value: str) -> None:
    env_path = PROJECT_ROOT / ".env"
    lines = env_path.read_text().splitlines() if env_path.exists() else []
    found = False
    for i, line in enumerate(lines):
        if line.startswith(f"{key}="):
            lines[i] = f"{key}={value}"
            found = True
    if not found:
        lines.append(f"{key}={value}")
    env_path.write_text("\n".join(lines) + "\n")
    os.environ[key] = value
    object.__setattr__(SETTINGS, key.lower(), value)


def _safe_name(filename: str) -> str:
    base = Path(filename).name
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", base)
    return base or "file"


def make_thumb(video: Path, at: float = 0.5) -> Path | None:
    """Extract a frame with ffmpeg → data/thumbs/{stem}.jpg (320px wide)."""
    thumb = THUMBS_DIR / f"{video.stem}.jpg"
    if thumb.exists():
        return thumb
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(at), "-i", str(video),
             "-frames:v", "1", "-vf", "scale=320:-1", "-q:v", "5", str(thumb)],
            capture_output=True, timeout=30,
        )
    except Exception:  # noqa: BLE001
        return None
    return thumb if thumb.exists() else None


def detect_bpm(path: Path) -> int | None:
    """Lazy librosa BPM detection (cached in a sidecar json)."""
    cache = path.with_suffix(path.suffix + ".bpm.json")
    if cache.exists():
        try:
            return json.loads(cache.read_text()).get("bpm")
        except Exception:  # noqa: BLE001
            pass
    try:
        import librosa  # heavy, lazy
        y, sr = librosa.load(str(path), sr=22050, mono=True, duration=90)
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        bpm = int(round(float(tempo)))
        cache.write_text(json.dumps({"bpm": bpm}))
        return bpm
    except Exception:  # noqa: BLE001
        return None


def _audio_library() -> list[dict[str, Any]]:
    lib = PROJECT_ROOT / "data" / "audio" / "library"
    lib.mkdir(parents=True, exist_ok=True)
    files = []
    for f in sorted(lib.iterdir()):
        if f.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg", ".flac"}:
            files.append({
                "name": f.name,
                "path": str(f),
                "size_mb": round(f.stat().st_size / 1e6, 2),
                "bpm": detect_bpm(f),
            })
    return files


def _saved_sounds() -> dict[str, Any]:
    path = PROJECT_ROOT / "data" / "sounds.json"
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:  # noqa: BLE001
            pass
    return {"sticker": [], "scraped": []}


def _save_sounds(data: dict[str, Any]) -> None:
    (PROJECT_ROOT / "data" / "sounds.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))


# ------------------------------------------------------------------ API

@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "jobs_running": sum(1 for j in JOBS.values() if j["status"] == "running")}


@app.get("/api/settings")
def settings() -> dict:
    return _redact(_settings_dict())


class Tribev2Toggle(BaseModel):
    enabled: bool
    mode: str | None = None


@app.post("/api/settings/tribev2")
def set_tribev2(payload: Tribev2Toggle) -> dict:
    _write_env("TRIBEV2_ENABLED", "true" if payload.enabled else "false")
    if payload.mode in {"remote", "local"}:
        _write_env("TRIBEV2_MODE", payload.mode)
    return _redact(_settings_dict())


# ---------------------------------------------------------------- raw library

@app.get("/api/raw")
def raw_library() -> dict:
    clips = []
    for f in sorted(SETTINGS.raw_dir.iterdir()) if SETTINGS.raw_dir.exists() else []:
        if f.suffix.lower() not in {".mp4", ".mov", ".mkv", ".webm"}:
            continue
        moments = SETTINGS.raw_dir / f"{f.stem}_moments.json"
        manifest = SETTINGS.raw_dir / f"{f.stem}_manifest.json"
        clips.append({
            "name": f.name,
            "path": str(f),
            "size_mb": round(f.stat().st_size / 1e6, 2),
            "thumbnail": f"/media/thumb/{f.stem}.jpg",
            "has_moments": moments.exists(),
            "has_manifest": manifest.exists(),
        })
    return {"clips": clips}


@app.post("/api/upload")
async def upload(video: UploadFile = File(...)) -> dict:
    if not video.filename:
        raise HTTPException(400, "no filename")
    dest = SETTINGS.raw_dir / _safe_name(video.filename)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as fh:
        while chunk := await video.read(1024 * 1024):
            fh.write(chunk)
    thumb = make_thumb(dest)
    return {
        "name": dest.name,
        "path": str(dest),
        "thumbnail": f"/media/thumb/{dest.stem}.jpg" if thumb else None,
    }


# ---------------------------------------------------------------- pipeline runs

class TextSpecRequest(BaseModel):
    """Overrides for the hook overlay (renderer/src/textStyles.ts).

    Only the fields sent are overridden; the rest come from the style preset.
    """

    style: str | None = None
    anchor: str | None = None
    y_pct: float | None = None
    size_px: int | None = None


class RunStickerRequest(BaseModel):
    clip: str | None = None
    dry: bool = False
    text: TextSpecRequest | None = None


@app.post("/api/run/sticker")
def run_sticker_api(payload: RunStickerRequest) -> dict:
    clip = Path(payload.clip) if payload.clip else None
    text = payload.text.model_dump(exclude_none=True) if payload.text else None
    job_id = start_job("sticker", run_sticker, clip=clip, dry=payload.dry, text=text)
    return {"job_id": job_id, "product": "sticker", "text": text}


class RunScrapedRequest(BaseModel):
    profiles: list[str] | None = None
    dry: bool = False


@app.post("/api/run/scraped")
def run_scraped_api(payload: RunScrapedRequest) -> dict:
    job_id = start_job("scraped", run_scraped, profiles=payload.profiles or [], dry=payload.dry)
    return {"job_id": job_id, "product": "scraped"}


@app.get("/api/jobs")
def jobs() -> dict:
    with JOBS_LOCK:
        items = sorted(JOBS.values(), key=lambda j: j["created"], reverse=True)
        return {"jobs": [{k: j[k] for k in ("id", "product", "status", "error", "created", "updated")}
                         | {"log_tail": j["log"][-15:]} for j in items]}


@app.websocket("/ws/jobs/{job_id}")
async def ws_job(websocket: WebSocket, job_id: str) -> None:
    await websocket.accept()
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        await websocket.send_json({"status": "error", "log": ["job not found"]})
        await websocket.close()
        return

    last = 0
    try:
        while job["status"] == "running":
            with JOBS_LOCK:
                new_lines = job["log"][last:]
                last = len(job["log"])
                status = job["status"]
            if new_lines:
                await websocket.send_json({"status": status, "log": new_lines})
            await asyncio.sleep(0.5)
        # final state
        with JOBS_LOCK:
            new_lines = job["log"][last:]
            result = job.get("result")
            error = job.get("error")
            status = job["status"]
        await websocket.send_json({"status": status, "log": new_lines, "result": result, "error": error})
    except WebSocketDisconnect:
        pass
    finally:
        await websocket.close()


# ---------------------------------------------------------------- sounds

@app.get("/api/sounds")
def sounds() -> dict:
    return {"library": _audio_library(), "saved": _saved_sounds()}


@app.post("/api/sounds/upload")
async def sounds_upload(audio: UploadFile = File(...)) -> dict:
    if not audio.filename:
        raise HTTPException(400, "no filename")
    lib = PROJECT_ROOT / "data" / "audio" / "library"
    lib.mkdir(parents=True, exist_ok=True)
    dest = lib / _safe_name(audio.filename)
    with dest.open("wb") as fh:
        while chunk := await audio.read(1024 * 1024):
            fh.write(chunk)
    return {"name": dest.name, "path": str(dest), "bpm": detect_bpm(dest)}


class TiktokSoundRequest(BaseModel):
    url: str
    product: str = "sticker"


@app.post("/api/sounds/tiktok")
def sounds_tiktok(payload: TiktokSoundRequest) -> dict:
    from pipeline.steps.scrape import pull_sound  # lazy import

    lib = PROJECT_ROOT / "data" / "audio" / "library"

    def _pull() -> Path:
        return pull_sound(payload.url, lib)

    job_id = start_job("sound", _pull)
    return {"job_id": job_id}


class SaveSoundRequest(BaseModel):
    product: str
    url: str
    label: str = ""


@app.post("/api/sounds/saved")
def sounds_saved(payload: SaveSoundRequest) -> dict:
    saved = _saved_sounds()
    if payload.product not in saved:
        saved[payload.product] = []
    saved[payload.product].append({
        "url": payload.url,
        "label": payload.label,
        "added": time.strftime("%Y-%m-%d %H:%M"),
    })
    _save_sounds(saved)
    return saved


# ---------------------------------------------------------------- outputs

@app.get("/api/outputs")
def outputs() -> dict:
    products = {}
    for product_dir in sorted(SETTINGS.ready_dir.iterdir()) if SETTINGS.ready_dir.exists() else []:
        if not product_dir.is_dir():
            continue
        entries = []
        for f in sorted(product_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True):
            entries.append({
                "name": f.name,
                "url": f"/media/video/{product_dir.name}/{f.name}",
                "thumbnail": f"/media/thumb/{f.stem}.jpg",
                "size_mb": round(f.stat().st_size / 1e6, 2),
            })
        manifest = None
        mpath = product_dir / "manifest.json"
        if mpath.exists():
            manifest = json.loads(mpath.read_text())
        products[product_dir.name] = {"videos": entries, "manifest": manifest}
    return {"products": products}


class MarkPostedRequest(BaseModel):
    product: str
    name: str


@app.post("/api/outputs/posted")
def outputs_posted(payload: MarkPostedRequest) -> dict:
    src = SETTINGS.ready_dir / payload.product / _safe_name(payload.name)
    if not src.exists():
        raise HTTPException(404, "video not found")
    posted_dir = SETTINGS.ready_dir / payload.product / "posted"
    posted_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(posted_dir / src.name))
    return {"moved": str(posted_dir / src.name)}


# ---------------------------------------------------------------- media + UI

@app.get("/media/thumb/{name}")
def media_thumb(name: str) -> FileResponse:
    p = THUMBS_DIR / _safe_name(name)
    if not p.exists():
        raise HTTPException(404, "no thumbnail")
    return FileResponse(p, media_type="image/jpeg")


@app.get("/media/video/{product}/{name}")
def media_video(product: str, name: str) -> FileResponse:
    p = SETTINGS.ready_dir / product / _safe_name(name)
    if not p.exists():
        raise HTTPException(404, "no video")
    return FileResponse(p, media_type="video/mp4")


@app.get("/media/raw/{name}")
def media_raw(name: str) -> FileResponse:
    p = SETTINGS.raw_dir / _safe_name(name)
    if not p.exists():
        raise HTTPException(404, "no raw clip")
    return FileResponse(p, media_type="video/mp4")


STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
