"""Central configuration loader.

Reads the project `.env` file (or one given via AIXPT_ENV) and exposes
typed settings. Every pipeline step imports from here so there is a single
source of truth for keys, toggles and paths.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / os.getenv("AIXPT_ENV", ".env"))


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _list(name: str) -> list[str]:
    raw = os.getenv(name, "")
    return [p.strip() for p in raw.split(",") if p.strip()]


@dataclass(frozen=True)
class Settings:
    # LLM
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"))
    # Ordered fallbacks: a busy model returns 503 and the copy step must not
    # silently degrade to the canned hooks because of a transient spike.
    gemini_fallback_models: list[str] = field(
        default_factory=lambda: _list("GEMINI_FALLBACK_MODELS")
        or ["gemini-flash-lite-latest"]
    )
    dashscope_api_key: str = field(default_factory=lambda: os.getenv("DASHSCOPE_API_KEY", ""))
    siliconflow_api_key: str = field(default_factory=lambda: os.getenv("SILICONFLOW_API_KEY", ""))
    siliconflow_model: str = field(default_factory=lambda: os.getenv("SILICONFLOW_MODEL", "Qwen/Qwen3-8B"))

    # TRIBE v2 scoring toggle
    tribev2_enabled: bool = field(default_factory=lambda: _bool("TRIBEV2_ENABLED", False))
    tribev2_mode: str = field(default_factory=lambda: os.getenv("TRIBEV2_MODE", "remote"))
    tribev2_url: str = field(default_factory=lambda: os.getenv("TRIBEV2_URL", "http://127.0.0.1:8787"))
    tribev2_hf_repo: str = field(default_factory=lambda: os.getenv("TRIBEV2_HF_REPO", "facebook/tribev2"))
    tribev2_device: str = field(default_factory=lambda: os.getenv("TRIBEV2_DEVICE", "cuda"))

    # HeliosGen / kie.ai
    kie_api_key: str = field(default_factory=lambda: os.getenv("KIE_API_KEY", ""))
    helios_url: str = field(default_factory=lambda: os.getenv("HELIOS_URL", "http://localhost:3000"))

    # Scraping — TikTok blocks anonymous user-page fetches; give yt-dlp
    # your logged-in browser cookies to get past the anti-bot wall.
    tiktok_cookies_browser: str = field(default_factory=lambda: os.getenv("TIKTOK_COOKIES_BROWSER", ""))
    tiktok_cookies_file: str = field(default_factory=lambda: os.getenv("TIKTOK_COOKIES_FILE", ""))
    # Fallback scraper (TikTok-Api): yt-dlp's TikTok extractor periodically
    # breaks site-wide (yt-dlp issues #17500/#16199). TikTok-Api uses your
    # logged-in ms_token cookie instead. Get it: tiktok.com (logged in) →
    # DevTools → Application → Cookies → ms_token.
    tiktok_ms_token: str = field(default_factory=lambda: os.getenv("TIKTOK_MS_TOKEN", ""))
    tiktok_scraper: str = field(default_factory=lambda: os.getenv("TIKTOK_SCRAPER", "auto"))
    tiktok_max_videos: int = field(default_factory=lambda: int(os.getenv("TIKTOK_MAX_VIDEOS", "20")))

    # Pipeline behavior
    tiktok_profiles: list[str] = field(default_factory=lambda: _list("TIKTOK_PROFILES"))
    video_length: float = field(default_factory=lambda: float(os.getenv("VIDEO_LENGTH", "10")))
    sticker_visible_by: float = field(default_factory=lambda: float(os.getenv("STICKER_VISIBLE_BY", "3")))
    keep_top_k: int = field(default_factory=lambda: int(os.getenv("KEEP_TOP_K", "6")))
    variants_per_clip: int = field(default_factory=lambda: int(os.getenv("VARIANTS_PER_CLIP", "3")))

    # Hook text treatment. The renderer owns the actual look
    # (renderer/src/textStyles.ts); this is the default written into every
    # variant so the dashboard or a hand edit can override it per run.
    text_style: str = field(default_factory=lambda: os.getenv("TEXT_STYLE", "capcut-classic"))
    text_anchor: str = field(default_factory=lambda: os.getenv("TEXT_ANCHOR", "top"))
    text_y_pct: float = field(default_factory=lambda: float(os.getenv("TEXT_Y_PCT", "22")))
    text_size_px: int = field(default_factory=lambda: int(os.getenv("TEXT_SIZE_PX", "132")))

    # Paths
    raw_dir: Path = field(default_factory=lambda: PROJECT_ROOT / os.getenv("RAW_DIR", "data/raw"))
    ready_dir: Path = field(default_factory=lambda: PROJECT_ROOT / os.getenv("READY_DIR", "data/ready-to-post"))
    audio_dir: Path = field(default_factory=lambda: PROJECT_ROOT / os.getenv("AUDIO_DIR", "data/audio"))
    references_dir: Path = field(default_factory=lambda: PROJECT_ROOT / os.getenv("REFERENCES_DIR", "data/references"))

    def text_spec(self) -> dict[str, object]:
        """Default `text` block for a variant (see renderer/src/textStyles.ts)."""
        return {
            "style": self.text_style,
            "anchor": self.text_anchor,
            "y_pct": self.text_y_pct,
            "size_px": self.text_size_px,
        }

    def ensure_dirs(self) -> None:
        for d in (self.raw_dir, self.ready_dir, self.audio_dir, self.references_dir):
            d.mkdir(parents=True, exist_ok=True)


SETTINGS = Settings()
