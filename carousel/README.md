# Carousel pipeline

Generates a ready-to-post Instagram carousel (1080×1350, 8–9 slides) from a
JSON plan: copy, image sourcing, license filtering, Pillow composition, caption,
hashtags, credits and a local preview.

This is separate from the video pipeline in `pipeline/`. It reuses the same
`.env` and Python environment, but it does not render video or publish anything.

## Quick start

```bash
python3 -m carousel.generate carousel/plans/quebec-classiques.json
open data/carousels/classiques-quebecois-plus-equilibre/preview.html
```

Output:

```
data/carousels/<slug>/
  slide-01.jpg … slide-09.jpg   1080×1350 JPEG, under 1 MB each
  caption.txt                   caption + hashtags
  first-comment.txt             engagement / DM prompt
  hashtags.txt
  lead-magnet.md                the DM resource, if the plan has one
  credits.json                  author, license, license URL, source page
  manifest.json                 the exact plan + generated file list
  preview.html                  local review page
  contact-sheet.jpg             3×3 overview
```

## Plan schema

The plan is the seam where an LLM can plug in. A plan currently looks like:

```json
{
  "slug": "classiques-quebecois-plus-equilibre",
  "language": "fr-CA",
  "format": "ranked-list",
  "caption": "…",
  "hashtags": ["#recettesquebecoises"],
  "first_comment": "…",
  "lead_magnet": "# …",
  "slides": [
    {
      "layout": "hook",
      "image": {
        "title": "File:Poutine from Windsor, ON.jpg",
        "query": "poutine incategory:CC-Zero",
        "focus": [0.5, 0.5]
      },
      "kicker": "LES CLASSIQUES QUÉBÉCOIS",
      "title": "5 classiques québécois… version plus équilibrée",
      "subtitle": "Sans les supprimer.",
      "footer": "Glisse pour la suite"
    }
  ]
}
```

Layouts: `hook`, `statement`, `item`, `recap`, `cta`.

- `title` is pinned by Commons file name when possible. `query` is the fallback.
- `focus` is `[x, y]` in 0–1 for the crop (0.5 = center).
- `item` slides use `number`, `title`, `tag`, `body`.
- `cta` slides use `pill`.

## Image licensing

`carousel/sources/wikimedia.py` only accepts:

- Public domain
- CC0
- CC BY (attribution)
- CC BY-SA only if `ALLOW_SHARE_ALIKE = True` (off by default)

It rejects NC, ND, GFDL and non-free files. A cropped/overlaid image is a
derivative, so CC BY-SA would force the derivative under the same license —
a bad fit for a brand account.

Every generated carousel writes `credits.json` with author, license, license
URL and source page. CC BY images also need attribution in the post itself;
the demo keeps a compact credit line at the end of the caption.

## Autonomy roadmap

1. **Now** — plan JSON is hand-authored; the renderer is deterministic.
2. **Next** — add `carousel/plan_from_topic.py`: one Gemini call writes the
   plan from a topic + format + language, then `generate.py` renders it.
3. **Then** — add a `pinterest` source adapter behind the same
   `resolve()`/`download()` interface. Commons stays the legal fallback.
4. **Publishing** — manual from the phone during the first 30 days. After
   warmup, a publisher adapter can call the Instagram Graph API:
   create one container per slide with `is_carousel_item=true`, create a
   `CAROUSEL` container with `children=<ids>`, then `media_publish`.
   Images must be on a public HTTPS URL.

## French-CA copy rules used here

- One language per account; French first for a Quebec audience.
- Short lines, no nutrition claims (“plus de fibres”, not “brûle la graisse”).
- CTA is a comment keyword + save prompt, not a sales link.
- The lead magnet is the detailed list already shown in the carousel, so the
  promise is fulfillable without a separate product.

## Manual posting checklist

1. Review `preview.html` and every slide at full size.
2. Check that text does not collide with the platform UI or the subject.
3. Post the 9 slides in order, 4:5, same caption.
4. Put the first comment immediately after posting.
5. Reply to comments manually (the account is new; no automation yet).
6. Log the post time, format and first-hour saves/comments in a sheet.

## Claire photo carousel

Build the French eight-slide test from the project root. The two original Gemini downloads and the two private B-roll sheets must be present at the paths in the brief. The renderer reads those assets locally and never submits a generation request. Use Python with Pillow, Playwright and installed Chrome for the review test. The Mac version uses Georgia Italic and falls back to the bundled Poppins Medium on systems without that font.

```sh
python3 -m carousel.photo_deck carousel/plans/claire-premiere-visite.json
python3 scripts/check_swipe_preview.py
open -a "Google Chrome" data/carousels/claire-premiere-visite/index.html
```

The brief accepts a local file per slide or a sheet key with a one-based tile number in a 3 × 2 grid, read left to right. These pilot tiles are smaller than the final 1080 × 1350 export and are enlarged. For sharper photos use separate full-resolution backgrounds. Hard line breaks in the brief control the typography. Rebuild after editing the copy.

The local ZIP contains the same eight JPEGs as the preview, its HTML and avatar, the brief, caption, credits and alternate text. Extract it before opening the preview. Swipe or use the arrows or dots. There is no autoplay, tracking or network activity. Heart and bookmark are local visual toggles only. The assets and finished posts remain outside Git.
