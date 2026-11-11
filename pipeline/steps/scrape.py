"""Scraping step.

Two jobs:
- `scrape_profile(handle)`: pull every video from a TikTok profile with
  yt-dlp — served WITHOUT watermark from the CDN.
- `pull_sound(url)`: download the audio of a TikTok sound page so the
  renderer can beat-sync to the exact trending track.

Both shell out to `yt-dlp`, which must be installed (see requirements.txt).
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from ..config import SETTINGS


def _clean_handle(handle: str) -> str:
    """Normalize a user-supplied profile reference to a bare handle.

    Accepts 'eternalsoulshaven', '@eternalsoulshaven', or a full profile
    URL like 'https://www.tiktok.com/@eternalsoulshaven' (with or without
    trailing slash / query string).
    """
    h = handle.strip().split("?")[0].rstrip("/")
    if h.startswith("http"):
        h = h.split("@")[-1]
    return h.lstrip("@").strip()


def _base_args() -> list[str]:
    """Extra yt-dlp args from settings: logged-in browser cookies.

    TikTok blocks anonymous scraping of user pages ("Unable to extract
    secondary user ID"). Passing cookies from a logged-in browser is the
    standard fix. Configure via TIKTOK_COOKIES_BROWSER=chrome|safari|...
    in .env (or TIKTOK_COOKIES_FILE=/path/to/cookies.txt).
    """
    if SETTINGS.tiktok_cookies_browser:
        return ["--cookies-from-browser", SETTINGS.tiktok_cookies_browser]
    if SETTINGS.tiktok_cookies_file:
        return ["--cookies", SETTINGS.tiktok_cookies_file]
    return []


def _yt_dlp() -> list[str]:
    """Resolve yt-dlp: prefer the console script, else fall back to the module.

    pip often installs the script into a user bin dir (e.g.
    ~/Library/Python/3.13/bin) that isn't on PATH, so `python3 -m yt_dlp`
    is the robust form. Returns the argv prefix, e.g. ["yt-dlp"] or
    ["/usr/bin/python3", "-m", "yt_dlp"].
    """
    import sys

    path = shutil.which("yt-dlp")
    if path:
        return [path]
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        raise RuntimeError(
            "yt-dlp not found — run `npm run setup` (or `pip install yt-dlp`)"
        ) from None
    return [sys.executable, "-m", "yt_dlp"]


def _scrape_with_ytdlp(handle: str, out_dir: Path) -> list[Path]:
    """Primary scraper: yt-dlp downloads each video from the watermark-free CDN."""
    handle = _clean_handle(handle)
    out_dir.mkdir(parents=True, exist_ok=True)
    url = f"https://www.tiktok.com/@{handle}"
    cmd = [
        *_yt_dlp(),
        *_base_args(),
        url,
        "--flat-playlist",
        "--print", "after_move:filepath",
        "--print", "before_dl:video_id",
        "-o", str(out_dir / f"{handle}_%(id)s.%(ext)s"),
        "--no-playlist",
        "--ignore-errors",
        "--no-warnings",
        "-f", "bv*+ba/b",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        raise RuntimeError(f"yt-dlp failed for {handle}: {proc.stderr[-500:]}")

    # Reconstruct the (video_id, path) pairs from the printed lines.
    lines = [l for l in proc.stdout.splitlines() if l.strip()]
    pairs: dict[str, str] = {}
    i = 0
    while i + 1 < len(lines):
        vid, path = lines[i].strip(), lines[i + 1].strip()
        pairs.setdefault(vid, path)
        i += 2
    return [Path(p) for p in pairs.values() if Path(p).exists()]


def _scrape_with_tiktokapi(handle: str, out_dir: Path) -> list[Path]:
    """Fallback scraper via the unofficial TikTok-Api (davidteather/TikTok-Api).

    Needed because yt-dlp's TikTok extractor periodically breaks site-wide
    ("Unable to extract secondary user ID" / "universal data for rehydration").
    Requires TIKTOK_MS_TOKEN in .env — your logged-in ms_token cookie from
    tiktok.com. Downloads use the watermark-free CDN address.
    """
    handle = _clean_handle(handle)
    if not SETTINGS.tiktok_ms_token:
        raise RuntimeError(
            "yt-dlp TikTok scraping is currently broken (upstream extractor bug). "
            "Set TIKTOK_MS_TOKEN in .env — your logged-in TikTok ms_token cookie "
            "(DevTools → Application → Cookies → tiktok.com → ms_token) — and retry."
        )

    import asyncio

    import httpx
    from TikTokApi import TikTokApi  # heavy import, only on the fallback path

    out_dir.mkdir(parents=True, exist_ok=True)

    async def _run() -> list[Path]:
        saved: list[Path] = []
        async with TikTokApi() as api:
            await api.create_sessions(
                ms_tokens=[SETTINGS.tiktok_ms_token], num_sessions=1, sleep_after=3
            )
            user = api.user(username=handle)
            async with httpx.AsyncClient(follow_redirects=True, timeout=120) as client:
                async for video in user.videos(count=SETTINGS.tiktok_max_videos):
                    vid = video.id
                    dest = out_dir / f"{handle}_{vid}.mp4"
                    if dest.exists():
                        saved.append(dest)
                        continue
                    # download_url = watermark-free CDN link; fall back to play addr
                    data = video.as_dict
                    url = (
                        video.download_url
                        or data.get("video", {}).get("play_addr", {}).get("url_list", [None])[0]
                    )
                    if not url:
                        continue
                    try:
                        resp = await client.get(url)
                        resp.raise_for_status()
                        dest.write_bytes(resp.content)
                        saved.append(dest)
                    except Exception:  # noqa: BLE001 — skip one bad video, keep going
                        continue
        return saved

    return asyncio.run(_run())


def scrape_profile(handle: str, out_dir: Path) -> list[Path]:
    """Download a TikTok profile's videos, no watermark, deduped by ID.

    Tries yt-dlp first; if its TikTok extractor is broken (it periodically
    is), falls back to TikTok-Api when TIKTOK_MS_TOKEN is configured.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        return _scrape_with_ytdlp(handle, out_dir)
    except RuntimeError as exc:
        if SETTINGS.tiktok_scraper == "ytdlp":
            raise
        try:
            return _scrape_with_tiktokapi(handle, out_dir)
        except RuntimeError:
            raise RuntimeError(
                f"yt-dlp failed for @{handle} ({exc}); the TikTok-Api fallback "
                "failed too. Set TIKTOK_MS_TOKEN in .env (see README) and retry."
            ) from exc


def pull_sound(sound_url: str, out_dir: Path) -> Path:
    """Download the audio track from a TikTok sound page (mp3)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        *_yt_dlp(),
        *_base_args(),
        sound_url,
        "-x", "--audio-format", "mp3",
        "--audio-quality", "0",
        "-o", str(out_dir / "%(id)s.%(ext)s"),
        "--no-playlist",
        "--no-warnings",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise RuntimeError(f"yt-dlp sound pull failed: {proc.stderr[-500:]}")
    mp3s = sorted(out_dir.glob("*.mp3"))
    if not mp3s:
        raise RuntimeError("no audio downloaded")
    return mp3s[0]


def export_profile_metadata(handle: str) -> list[dict]:
    """Lightweight: return the list of video IDs for a profile (no download)."""
    handle = _clean_handle(handle)
    url = f"https://www.tiktok.com/@{handle}"
    cmd = [
        *_yt_dlp(),
        *_base_args(),
        url,
        "--flat-playlist", "--print", "json",
        "--no-warnings", "--ignore-errors",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    out = []
    for line in proc.stdout.splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out
