# Frontend Plan — AIXPT Pipeline Dashboard

Goal: one local page where you can upload footage, run both products, flip
the TRIBE v2 toggle, manage sounds, and review what's ready to post — without
touching the terminal.

## Shipped (v2 — this repo)

`backend/main.py` (FastAPI) + `backend/static/index.html` (vanilla JS, no
build step). Served at `http://localhost:8788`.

### Tabs

| Tab | What it does |
|---|---|
| **Library** | Drag-and-drop video upload → `data/raw/` + ffmpeg thumbnail; raw clip grid with badges (moments ✓ / manifest ✓); live job list |
| **Sticker** | Clip path + length + sticker-visible-by + variants config → Run / Dry-run → **live job log over WebSocket**; Remotion Studio link |
| **Scraped** | TikTok handles → Run / Dry-run → live log; **TRIBE v2 toggle** (persists to `.env`) |
| **Sounds** | Audio library with auto-BPM (librosa); upload tracks; **pull any TikTok sound by URL** (yt-dlp → exact mp3) as a background job; saved sounds per product |
| **Outputs** | Ready-to-post videos with inline `<video>` preview per product; **✓ posted** moves them to `posted/` |
| **Settings** | Redacted `.env` view (keys masked) |

### Job system
- `POST /api/run/*` returns `{job_id}` immediately; the pipeline runs in a
  background thread with stdout captured into the job log.
- `WS /ws/jobs/{job_id}` streams log lines live; `GET /api/jobs` lists all
  jobs (status, error, log tail).

### API surface (all JSON unless noted)
```
GET    /api/health                  POST   /api/upload            (multipart video)
GET    /api/raw                     POST   /api/settings/tribev2
GET    /api/settings                POST   /api/run/sticker       {clip?, dry?}
GET    /api/jobs                    POST   /api/run/scraped       {profiles?, dry?}
WS     /ws/jobs/{job_id}            POST   /api/sounds/upload     (multipart audio)
GET    /api/sounds                  POST   /api/sounds/tiktok     {url, product}
GET    /api/outputs                 POST   /api/sounds/saved      {product, url, label}
                                    POST   /api/outputs/posted    {product, name}
GET    /media/thumb/{name} · /media/video/{product}/{name} · /media/raw/{name}
```

### Renderer changes (v2)
- `render.py` now **stages** clips + audio into `renderer/public/input/`
  (Remotion can't read absolute paths) and renders **every clip × variant**
  via `npx remotion render <comp> <out> --props=<file>`.
- Compositions use `OffthreadVideo` `startFrom`/`endAt` for frame-accurate
  trimming, and `calculateMetadata` for dynamic duration from the manifest
  trim. `outputs.json` maps each file → clip/variant/hook/caption/hashtags.

## Roadmap (v3)

1. **Hook editor** — before rendering, show Gemini's variants as an editable
   table (add/remove hooks), then render. Human quality gate.
2. **Render config panel** — write length/visible-by/variants/keep-top-k to
   `.env` from the UI (currently shown but not persisted).
3. **Video preview in Sticker/Scraped tabs** — raw clips preview inline before
   running.
4. **Studio round-trip** — after a render, "Edit in Studio" opens Remotion
   Studio preloaded with that manifest's props (needs a studio-side manifest
   loader).
5. **Posting checklist** — each ready video shows caption + hashtags +
   pinned-comment text + "mark posted" (copy already lives in `outputs.json`).
6. **React upgrade** — migrate to a Vite React app in `frontend/` hitting the
   same API if the vanilla page outgrows itself.

## Flow diagram

```
 browser (dashboard)
   │  drop video → POST /api/upload → data/raw/ + thumbnail
   │  POST /api/run/sticker {clip}
   ▼
 FastAPI ──► background job (thread)
               ├─ moments (scenedetect + whisper + Gemini)
               ├─ hooks  (Gemini → manifest JSON)
               ├─ audio  (librosa beats; audio from Sounds tab)
               ├─ Remotion CLI (renderer/, staged public/input) → out/
               └─ TRIBE v2? (toggle)
                    ├─ yes → POST videos → VPS scorer → rank → keep top-K
                    └─ no  → pass through
               ▼
          data/ready-to-post/sticker/  ← Outputs tab (preview + copy)
   ▲
   └── WS /ws/jobs/{id} streams every print() live to the UI
```

## Decisions locked in

- **No paid infra for the dashboard**: runs on your machine (or the VPS
  later), FastAPI free, static UI free.
- **TRIBE v2 is a runtime flag, not a code path fork**: `TRIBEV2_ENABLED`
  in `.env`, toggled from the dashboard; `rank_and_filter()` no-ops when off.
- **Remote scoring by default**: `TRIBEV2_MODE=remote` calls
  `vps/tribev2_scorer.py`; local mode exists for machines with the model.
- **Secret hygiene**: `/api/settings` redacts keys; `.env` is gitignored.
