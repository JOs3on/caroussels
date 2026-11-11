"""Wikimedia Commons image sourcing with license metadata.

Why Commons: it is free, has a real API, and every file carries a license
record. It is not a lifestyle stock library, so the pipeline is deliberately
source-agnostic: this module is the first adapter, not the only one.

API etiquette (https://www.mediawiki.org/wiki/API:Etiquette):
- descriptive User-Agent with contact information
- serial requests, not parallel bursts
- cache downloaded files locally
"""
from __future__ import annotations

import hashlib
import html
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import requests

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "CarouselPipeline/0.1 (local demo; contact: jose@localhost)"
CACHE_DIR = Path(__file__).resolve().parent.parent / "assets" / "cache"
ALLOW_SHARE_ALIKE = False


@dataclass
class ImageAsset:
    title: str
    page_url: str
    image_url: str
    thumb_url: str
    width: int
    height: int
    license: str
    license_url: str
    artist: str
    credit: str
    description: str

    def asdict(self) -> dict[str, Any]:
        return asdict(self)


def _clean(value: Any) -> str:
    if not value:
        return ""
    return html.unescape(re.sub(r"<[^>]+>", "", str(value))).strip()


def is_reusable(license_name: str, allow_share_alike: bool = ALLOW_SHARE_ALIKE) -> bool:
    """Allow public domain, CC0 and CC BY. Block NC, ND and (by default) SA.

    A cropped/overlaid image is a derivative. CC BY-SA would force the
    derivative under the same license, which is a bad fit for a brand account.
    """
    name = (license_name or "").lower().strip()
    if not name:
        return False
    if "gfdl" in name or "non-free" in name or "fair use" in name:
        return False
    if "nc" in name or "nd" in name:
        return False
    if "sa" in name and not allow_share_alike:
        return False
    return name.startswith("cc0") or "public domain" in name or name.startswith("cc by")


def _get(params: dict[str, str], attempts: int = 5) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = requests.get(
                API,
                params=params,
                headers={"User-Agent": USER_AGENT},
                timeout=40,
            )
            if response.status_code == 429:
                time.sleep(2 + attempt * 2)
                continue
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # noqa: BLE001 - retry transient API/network errors
            last_error = exc
            time.sleep(1 + attempt)
    raise RuntimeError(f"Wikimedia API failed after {attempts} attempts: {last_error}")


def _asset_from_page(page: dict[str, Any]) -> ImageAsset | None:
    info = (page.get("imageinfo") or [{}])[0]
    if not info or info.get("mime") not in {"image/jpeg", "image/png"}:
        return None
    meta = info.get("extmetadata") or {}

    def meta_value(key: str) -> str:
        return _clean((meta.get(key) or {}).get("value", ""))

    return ImageAsset(
        title=page.get("title", ""),
        page_url=info.get("descriptionurl", ""),
        image_url=info.get("url", ""),
        thumb_url=info.get("thumburl", "") or info.get("url", ""),
        width=int(info.get("width") or 0),
        height=int(info.get("height") or 0),
        license=meta_value("LicenseShortName"),
        license_url=meta_value("LicenseUrl"),
        artist=meta_value("Artist"),
        credit=meta_value("Credit"),
        description=meta_value("ImageDescription"),
    )


def get_by_title(title: str) -> ImageAsset | None:
    data = _get(
        {
            "action": "query",
            "format": "json",
            "titles": title,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mime",
            "iiurlwidth": "1600",
        }
    )
    pages = (data.get("query") or {}).get("pages", {})
    for page in pages.values():
        if page.get("title") == title:
            return _asset_from_page(page)
    # MediaWiki may normalize the title (underscores, capitalization). If the
    # pinned title came back under another spelling, use the single result.
    for page in pages.values():
        asset = _asset_from_page(page)
        if asset is not None:
            return asset
    return None


def search(query: str, limit: int = 10) -> list[ImageAsset]:
    data = _get(
        {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": "6",
            "gsrlimit": str(limit),
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mime",
            "iiurlwidth": "1600",
        }
    )
    pages = (data.get("query") or {}).get("pages", {})
    ordered = sorted(pages.values(), key=lambda page: page.get("index", 999))
    assets = [_asset_from_page(page) for page in ordered]
    return [asset for asset in assets if asset is not None]


def resolve(title: str | None = None, query: str | None = None) -> ImageAsset:
    """Return a reusable asset, preferring the pinned title then a search."""
    if title:
        asset = get_by_title(title)
        if asset and is_reusable(asset.license):
            return asset
        if asset:
            print(
                f"[wikimedia] skipping {title}: license {asset.license!r} "
                "is not reusable under the current policy"
            )
    if query:
        for asset in search(query):
            if is_reusable(asset.license):
                return asset
    raise RuntimeError(
        f"No reusable image found (title={title!r}, query={query!r}). "
        "Pin another Commons file or add another source adapter."
    )


def download(asset: ImageAsset) -> Path:
    """Download the 1600px rendition (or original) into a local cache."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    url = asset.thumb_url or asset.image_url
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", asset.title.replace("File:", "")).strip("-")[:60]
    dest = CACHE_DIR / f"{slug}-{digest}.jpg"
    if dest.exists() and dest.stat().st_size > 0:
        return dest

    last_error: Exception | None = None
    for attempt in range(6):
        try:
            response = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=90,
            )
            if response.status_code == 429:
                time.sleep(3 + attempt * 3)
                continue
            response.raise_for_status()
            if not response.headers.get("content-type", "").startswith("image"):
                raise RuntimeError(f"not an image: {response.headers.get('content-type')}")
            dest.write_bytes(response.content)
            return dest
        except Exception as exc:  # noqa: BLE001 - retry transient download errors
            last_error = exc
            time.sleep(2 + attempt * 2)
    raise RuntimeError(f"Could not download {asset.title}: {last_error}")
