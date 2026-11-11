# AIXPT Content Pipeline

AI-autonomous short-form video pipeline for the AIXPT dropshipping stores
(funny warning stickers = own footage; second product = scraped rework).

```
pipeline/       Python orchestrator (CLI + steps)
renderer/       Remotion project (programmatic video editing)
backend/        FastAPI + dashboard UI (connect everything)
vps/            TRIBE v2 remote scorer (deploy on GPU VPS)
docs/           plans & strategy
vendor/         third-party repos (gitignored; see scripts/pull_vendor.sh)
data/           raw/, ready-to-post/, audio/, references/ (gitignored)
```

## Quick start

```bash
# 1. env
cp .env.example .env        # fill GEMINI_API_KEY (+ TIKTOK_PROFILES for scraped)
#    For scraped profiles also set TIKTOK_MS_TOKEN (see “Scraping” below).

# 2. install everything (python deps + remotion renderer) — one command
npm run setup

# 3. (optional) TRIBE v2 — set TRIBEV2_ENABLED=true, TRIBEV2_MODE=remote
#    and point TRIBEV2_URL at a VPS running vps/tribev2_scorer.py

# 4. start everything — one command
npm run dev
#    dashboard → http://localhost:8788   (upload, run pipelines, sounds, outputs)
#    studio    → http://localhost:3001   (Remotion timeline editor)

# CLI alternative (no dashboard):
python -m pipeline.pipeline --product sticker          # first clip in data/raw
python -m pipeline.pipeline --product sticker --dry    # plan only
python -m pipeline.pipeline --product scraped --profiles @handle1,@handle2
```

## Dashboard

`http://localhost:8788` — drag-and-drop upload, run sticker/scraped pipelines
with live logs (WebSocket), TRIBE v2 toggle, Sounds tab (upload tracks +
pull any TikTok sound by URL, auto-BPM), Outputs tab with inline previews
and "mark posted". Remotion Studio link at `http://localhost:3001`
(`cd renderer && npx remotion studio`).

## How it works (sticker)

1. **moments** — PySceneDetect + faster-whisper + Gemini propose ~10s windows
   (start at door-open frame, sticker visible by 2–3s).
2. **hooks** — Gemini writes N hook variants + captions + car hashtags → JSON
   manifest for Remotion. The model is shown a frame of the clip at
   `STICKER_VISIBLE_BY`, because hooks written blind read like shop copy.
   Each variant carries a `text` block so the overlay is reproducible.
3. **audio** — librosa detects beats in the trending track (pull with
   `yt-dlp` via `pipeline.steps.scrape.pull_sound`); beats land in manifest.
4. **render** — Remotion renders clip × variant batch (9:16, beat-synced cut,
   sticker punch-in, text overlay). Every render is verified before it counts:
   the manifest is rejected up front on an empty hook/emoji, and each mp4 is
   checked for size, length, hook glyphs at frame 0 and mid-clip, and the
   0.17 s punchline flash — a failing file is deleted and the job errors.
   Measurements land in `data/ready-to-post/<product>/verify.json`, the exact
   props used in `_props/`.
5. **tribev2** — if enabled, score each render (remote VPS or local) and keep
   top-K. If disabled, pass through.
6. **output** — `data/ready-to-post/sticker/` + `manifest.json`.

Scraped product: profile scrape (no watermark) → mirror + crop + text-box
hook overlay in Remotion → TRIBE v2 vs reference → ready-to-post.

## Hook text (CapCut style)

The overlay is not hardcoded in the composition. Every variant carries:

```json
"text": {"style": "capcut-classic", "anchor": "top", "y_pct": 22, "size_px": 132}
```

`renderer/src/textStyles.ts` owns the presets:

| style | look |
|---|---|
| `capcut-classic` | uppercase, Anton, 132px, 12px black stroke + shadow, last word in yellow, 2–3 lines |
| `meme-lowercase` | same without uppercase/accent, 118px |
| `plate` | the old rounded black card, 96px, moved up |

`y_pct` is the centre of the text block as a percentage of frame height.
The default is 22%, because the old bottom placement (84–92%) sits exactly
under TikTok's username/caption/music UI. The dashboard's Sticker tab has
the style/anchor/y/size fields and sends them with the run; `TEXT_STYLE`,
`TEXT_ANCHOR`, `TEXT_Y_PCT`, `TEXT_SIZE_PX` set the CLI defaults.

The gate reads `text` from the manifest and looks for the hook glyphs in that
band (`verify.json` records `hook_band`), so moving the text does not need a
second hardcoded region.

Bundle note: Anton ships at `renderer/public/fonts/Anton-Regular.woff2`, so a
render works offline. If it cannot load, the overlay falls back to Arial Black
instead of failing the render.

## Scraping (TikTok)

TikTok fights scrapers, so the scrape step has two layers:

1. **yt-dlp** — primary. Downloads straight from the watermark-free CDN.
   Set `TIKTOK_COOKIES_BROWSER=chrome` (or `TIKTOK_COOKIES_FILE=...`) so it
   passes your logged-in browser cookies past the anti-bot wall.
2. **TikTok-Api fallback** — yt-dlp's TikTok extractor periodically breaks
   site-wide (open upstream issues, e.g. “Unable to extract secondary user
   ID”). When it does, the pipeline automatically falls back to TikTok-Api,
   which uses your `ms_token` cookie. Get it: log into tiktok.com in Chrome
   → DevTools (F12) → Application → Cookies → https://www.tiktok.com →
   copy the `ms_token` value → paste into `TIKTOK_MS_TOKEN` in `.env`.
   `TIKTOK_SCRAPER=auto` tries yt-dlp first, falls back automatically;
   `TIKTOK_SCRAPER=ytdlp` forces yt-dlp only. `TIKTOK_MAX_VIDEOS` caps the
   fallback download count per profile.

`npm run setup` installs TikTok-Api + the Playwright Chromium browser
needed for it.

## Toggles & costs

| Piece | Cost | Toggle |
|---|---|---|
| LLM (hooks/captions/moments) | Gemini free tier / low cost | `GEMINI_API_KEY`, `GEMINI_MODEL` |
| Video editing | free (Remotion, local) | — |
| Scraping | free (yt-dlp, with TikTok-Api fallback) | `TIKTOK_PROFILES`, `TIKTOK_MS_TOKEN` |
| TRIBE v2 scoring | free SW + GPU (VPS or local) | `TRIBEV2_ENABLED`, `TRIBEV2_MODE` |
| Dashboard | free (FastAPI) | — |

## Layout notes

- `vendor/` is gitignored: re-pull with `bash scripts/pull_vendor.sh`.
- `.env` is gitignored: `cp .env.example .env` on every new machine.
- The dashboard's TRIBE v2 switch persists to `.env` so toggles survive
  restarts.
