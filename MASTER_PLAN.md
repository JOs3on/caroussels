# Master Plan — Sticker Content + Account Warmup (Sept 2026)

Goal: max automation, minimal manual time, strong accounts/reach.
Two parallel tracks: **A) car-sticker videos now**, **B) account setup/warmup for carousel scale later**.
EU AI Act / AI Guard (2-step lead gen) = **Track C, planned after A+B are running.**

---

## ⚡ EXECUTION ORDER — do these strictly in sequence

### P0 — Unblock (today, ~45 min, nothing works until this is done)
1. `cp .env.example .env` → fill `GEMINI_API_KEY` (or JEV endpoint).
2. Put ≥3 raw sticker clips in `data/raw/` (door opens → sticker ≤3s → door closes). **#1 blocker.**
3. Pull 1–2 trending sounds (dashboard → Sounds → TikTok URL).
4. `npm run dev` → sticker **dry-run** → real run → verify `data/ready-to-post/sticker/`.

### P1 — First revenue-facing actions (today, ~30 min)
5. Post video #1 manually (caption/hashtags/pinned comment from `outputs.json`, ±jitter).
6. Create 2–3 carousel accounts fully dressed (PFP, LLM bio, link, highlights, state JSON) → start Day-1 warmup behavior.
7. Book a fixed daily 15-min slot: review folder → post → reply comments.

### P2 — This week
8. Run batch #2 once footage/sounds allow (target: 9–15 rendered variants banked).
9. Post 1–2/day sticker videos; keep reply bank organic (never "link in bio").
10. Warmup days 1–7 on Track B accounts (scroll/like/follow only, zero posts).

### P3 — Week 2 (first automations beyond content)
11. Self-host Postiz → draft queue for Track B (publish from device 2–4h later).
12. First Pinterest scrape + Pillow slide assembly for AI-automation niche.
13. Enable TRIBE v2 (VPS or local) → keep top-K before posting.

### P4 — Week 3–4 (scale decisions)
14. Hook performance review: real retention vs TRIBE ranking → retire losing hook families.
15. Track B hits Day 8 → draft-mode posting starts → ramp to 2–3/day.
16. Evaluate prod-FARM-IOS-Core (real iPhones) only if posting load >20 min/day.
17. **Then** plan Track C (EU AI Act → AI Guard 2-step lead gen).

### Explicitly deferred (do not start early)
- Scraped-product pipeline at volume · Hypit/Palmier/OpenShorts integrations · 30-account scale · EU lead-gen detail plan.

---

## 0. Where the details you remembered live (this repo)

| What you referred to | Location |
|---|---|
| Sticker virality formula (hand on door ≈ frame 0, sticker at 2–3s, beat on door-close, ~10s, punchline flash, hook copy, organic "link in bio" replies, pinned comment link, car hashtags) | `instagram-tiktok-carousel-growth-strategy.md` **§11** |
| Full sticker + scraped pipeline plan, TRIBE v2 comparator, orchestration, time budget (~15 min/batch) | `implementation-plan-v2.md` **B, C, D, E, F** |
| Carousel/slideshow growth (Adrian Solarz IG + Alex Nguyen TikTok/Hermes), warmup protocol, draft-mode publishing, 5-format rotation, comment→DM funnel | `instagram-tiktok-carousel-growth-strategy.md` (and older `instagram-carousel-growth-strategy.md`) |
| Identified niches (peptides, ganadería, AI automation, business security/EU, fitness, wellness, crypto) | `niches_list.md` |
| Working implementation of the above | `pipeline/`, `renderer/`, `backend/` (dashboard on :8788), `vps/tribev2_scorer.py` |

**Gap today:** `data/raw/` is empty — the sticker pipeline is coded but has never had footage. Blocking input = your clips.

---

## 1. Framework audit → what we actually use

| Source | What it is | Use in our stack | Verdict |
|---|---|---|---|
| **prod-FARM-IOS-Core** | Real iPhone farm from a Mac: Postgres scheduler, WDA/Appium, **built-in TikTok workflows**, live control, never-post-twice guard | End-state **publishing + warmup** on real devices (X consensus: emulators/cloud phones get flagged; real devices are the moat) | **Adopt for Track B phase 2+** (needs real iPhones + Xcode setup) |
| **@aibloodmoon X** | "You don't need Manus/expensive agents for virtual phones" — lists open alternatives (prod-FARM, Zennodroid, DeviceFarm, GeeLark…) | Confirms: don't pay for agent+phone SaaS; open source farm is enough | Reference only |
| **@Voxyz_ai X** (Alex Nguyen) | 30 TikTok accounts solo: Hermes → hooks/images/8-slide carousels/captions → **Postiz drafts** → **iPhone farm publishes from real device** → nightly analytics feedback; **Pinterest photos beat AI-gen 2.3×** | This **is** Track B's blueprint (already written into our strategy §5) | **Adopt as-is** |
| **monid.ai / hypit** | Agent skill: find top TikToks in niche (real view counts) → **clone structure** (shot order, caption timing, B-roll) as an editable workflow → render ~$0.14/4s; one prepaid key, 1,700 tools | (1) **Hook/structure research** for stickers + carousels; (2) optional cheap UGC-style variants later; alternative to stitching many API keys | **Adopt for research step**; rendering stays Remotion (own footage) |
| **mutonby/openshorts** | Open-source: long→short clips, **AI Shorts UGC pipeline**, MCP/REST/webhooks, auto-publish (Upload-Post), local LLM option | (1) **Scraped-product / repurpose** alternative to our yt-dlp path; (2) MCP for agent-driven clip+publish; (3) UGC ads if stickers need face content | **Optional Track A+** (scraped volume play) |
| **palmier-io/palmier-pro** | macOS AI video editor **with MCP** — agents edit the timeline; import media, generative video in-timeline | One-off agent-assisted edits: drop viral sound, fine-tune a winner, punch-ups batch Remotion can't express | **Complement**, not core (batch = Remotion) |
| **TRIBE v2** (vendored) | Neural-attention ranking of variants | Keep top-K before posting; calibrate vs real retention weekly | **In pipeline already** (`TRIBEV2_ENABLED`) |
| **Postiz** (self-host) | Draft upload/schedule IG + TikTok APIs | Queue drafts; **never direct-publish on accounts <30 days** — publish from device 2–4h later | **Track B core** |
| **JEV** (you mentioned) | Not found in repo/links — if it's your LLM router/proxy, wire it where `.env` expects `GEMINI_API_KEY` / OpenAI-compatible base | Confirm name before wiring | **Open question** |

---

## 2. End-state architecture (what "automated" means here)

```
                    ┌─────────────────────────────────────────────────┐
                    │  ORCHESTRATOR (local Mac / later VPS)           │
                    │  n8n or cron + existing pipeline CLI            │
                    └─────────────────────────────────────────────────┘
  TRACK A (video)                 TRACK B (carousels)                 TRACK C (later)
  ───────────────                 ───────────────────                 ───────────────
  raw clips → data/raw/           Pinterest scrape (free)             EU AI Act topics
  moments (scene+whisper+LLM)     Pillow/sharp 8-slide assembly       2-step lead gen
  hooks (LLM: Gemini/Hermes)      hooks/captions (LLM batch)          → AI Guard funnel
  sound pull (yt-dlp) + librosa   Postiz → DRAFT                      (plan after A+B)
  Remotion batch render           device publishes 2–4h later
  TRIBE v2 top-K                  warmup Appium/iPhone farm
  ready-to-post/ + captions       night: pull analytics → tune hooks
        │                                   │
        └──────────── HUMAN: 10–15 min/day ─┘
              review folder → post (manual now) → reply comments in-app
```

**Human time target:** ≤20 min/day once running. Everything except review, posting, and sales DMs is machine work.

---

## 3. Track A — Sticker content (start creating today)

### A0. Preconditions (today, ~30 min)
1. `cp .env.example .env` → set `GEMINI_API_KEY` (or JEV proxy if that's the router).
2. Drop **first raw clips** into `data/raw/` (need: door-open moment, sticker visible ≤3s, door-close near end). Even 3–5 phone clips unblock a full batch.
3. Pull 1–2 trending sounds: dashboard → **Sounds** tab → TikTok sound URL (auto-BPM).
4. `npm run dev` → dry-run sticker pipeline on the dashboard.

### A1. Production loop (automated)
Per shoot (or per scraped batch):

| Step | Runs on | Human? |
|---|---|---|
| Candidate 10s windows (door-open → sticker ≤3s) | moments.py + Gemini | no |
| N hooks + captions + car hashtags + organic reply templates | hooks.py | no (optional hook-editor gate = roadmap v3) |
| Beat grid on sound | librosa | no |
| Batch render clip×hooks (9:16, punch-in, beat cut, overlay, flash) | Remotion | no |
| Rank variants, keep top-K | TRIBE v2 (VPS or local) | no |
| Review `data/ready-to-post/sticker/` | **you** | **~5–10 min** |
| Post + reply to "where buy" comments | **you, phone** | **~5 min** (until farm) |

Math: 10 clips × 3 hooks = **30 videos ≈ 2–4 weeks** of 1–2 posts/day per platform.

### A2. Posting playbook (from §11 — non-negotiable)
- Caption: creative, car-specific hashtags (`#m3`, `#tesla`, `#bmw` + `#warningsticker` `#cartok` `#funny` `#meme` `#fyp`).
- Never reply literal "link in bio" → organic variants ("haha full story up top 😂"); pin store link (GIF where supported) as first comment.
- ±90 min jitter on post times; morning/evening windows from strategy §6.

### A3. Scale options (choose later, not today)
- **Scraped pipeline** (implementation-plan C): yt-dlp profiles → mirror/crop/speed/audio-replace → TRIBE vs reference. Volume play, rotate fast, retire flops.
- **OpenShorts MCP** as alternate engine for scraped/UGC (`process_video` → `publish_clip`).
- **Hypit** to clone a proven sticker-video structure when hooks plateau ($0.14/clip renders).
- **Palmier MCP** for agent touch-ups on winners (add different viral sound, re-time flash).

### A4. TribeV2 before posting?
Yes — as **pre-post ranker**, not oracle: keep top-K, then calibrate with real retention over 2–4 weeks (implementation-plan D). Enable when GPU/VPS ready; skip with toggle for speed early on.

---

## 4. Track B — Accounts & warmup (start setup today, posts in ~1–3 weeks)

### B1. Today (setup only, ~1–2 h once)
Per account (start with **2–3**, not 30):
- [ ] Unique email; IG **Creator** / TikTok **Creator**; category set before first post.
- [ ] PFP (Pinterest-aesthetic or consistent face), bio via LLM (`niche` + `value_prop` + `CTA`), link-in-bio live day 1 (one Bio.link per niche cluster).
- [ ] IG: 5–8 story highlights before any posts.
- [ ] Account state JSON (`day`, `sessions_today`, `platform`).
- [ ] Isolation checklist (strategy §9): unique IP story, no shared device fingerprints — **decide proxy plan** (Webshare free 10 vs home Wi-Fi for 2–3 accounts only).

### B2. Warmup (automated after day 1 setup)
| Days | Behavior | Engine |
|---|---|---|
| 1–7 | Feed scroll 10–15 min × 2–3/day, like/save/follow in niche; **zero posts** | Appium+AVD (free, strategy §3) **or** manual on phone if you skip bots |
| 8–14 | 1 post/day as **draft**, publish from device 2–4h later | Postiz draft + manual publish |
| 15–30 | 2–3/day, jittered windows | Postiz schedule → device publish |
| 30+ / farm ready | Full cadence; publishing moves to **prod-FARM-IOS-Core** real iPhones | Farm scheduler |

**Recommendation:** for 2–3 accounts, **manual warmup on your phone is fine** (lowest ban risk). Build Appium/farm only when scaling past ~5 accounts — matching the X thread: real devices beat emulators for publishing; emulators mainly for cheap warmup if jittered well.

### B3. Content engine for Track B (carousels)
Already specified: 5-format rotation, 8–9 slides IG / 7–10 TT, Pinterest images (**2.3× vs AI-gen per Nguyen**), Pillow assembly = **zero tokens**, Hermes only for hooks/captions/bio.
Cadence once warm: IG 21/week, TT ramp to 3/day — production time 25–45 min/carousel **automated**; batch 20/week in one sitting.

**Niche order for first accounts (from `niches_list.md`):**
1. **AI Automation** (CAN-US-MEX) — highest synergy with your brands
2. **Business security / EU AI Act** (Europe) — warms Track C audience for AI Guard
3. One consumer niche as test (Fitness or Wellness) — proves pipeline outside B2B

Peptides / Ganadería / Crypto: queue after first two accounts show signal (they need more careful compliance/country handling).

---

## 5. What is automated vs you (steady state)

| Automated (set and forget) | Semi (you trigger) | Manual (you, by choice) |
|---|---|---|
| Moment finding, hooks, captions, hashtags, beat sync, batch render, TRIBE ranking, Pinterest pull, slide assembly, draft queue, warmup sessions, nightly analytics pull | Drop raw clips; pull new sounds; approve hook table (v3); launch batch | Post from phone (until farm), reply "where buy" comments, sales DMs, niche/brand voice decisions |

---

## 6. Sequenced timeline

### Week 0 (now → Sunday)
- **A:** env + footage in `data/raw/` + sounds → dry-run → **first batch of ~9–15 renders** → post 1/day starting immediately (accounts can be new-but-active for stickers; strict warmup applies to *net-new* carousel accounts).
- **B:** create 2–3 accounts fully dressed (B1), start Day-1 warmup behavior, install nothing heavy yet.
- Decide: JEV wiring, proxy policy, whether tribev2 VPS is worth it this month.

### Week 1–2
- A: 2nd shoot or scraped batch; daily post+reply (~15 min); enable TRIBE when VPS ready.
- B: through warmup Day 7; draft-mode starts Day 8; build first Pinterest pools for AI-automation niche.

### Week 3–4
- A: hook performance review (retention vs TRIBE); retire losing hook families.
- B: full carousel cadence; Postiz live; evaluate prod-FARM-IOS-Core if posting load hurts.
- **Then** plan Track C: EU AI Act carousel series → 2-step lead gen (comment keyword → DM value → soft pitch AI Guard) using §7 funnel mechanics.

### Month 2+
- Scale accounts only if Week 3–4 unit economics work (reach per hour invested).
- Optional: OpenShorts scraped volume, Hypit structure clones, Palmier agent edits.

---

## 7. Risks & mitigations

| Risk | Mitigation |
|---|---|
| No footage → pipeline idle | **#1 blocker — shoot today**, even 3 clips |
| New-account shadowban | Draft-mode discipline; no API direct-publish <30d; jitter |
| Emulator/cloud-phone flags | Publishing = real device/manual; AVD only for warmup if at all |
| Duplicate-content detection (scraped) | Audio replace + mirror/crop/speed; treat as rotation play; prefer own footage |
| "link in bio" suppression | Organic reply bank (LLM generates 5 variants/post) + pinned comment |
| Token sprawl across niches | Pre-check scripts; `no_agent` image assembly; batch LLM calls (strategy §10) |
| TRIBE ≠ retention | Treat as proxy; weekly calibration loop |

---

## 8. Today's checklist (executable)

- [ ] Fill `.env` (Gemini or JEV endpoint)
- [ ] Put ≥3 raw sticker clips in `data/raw/`
- [ ] `npm run dev` → dry-run → real run → inspect `data/ready-to-post/sticker/`
- [ ] Post video #1 manually (caption/hashtags/pinned comment from `outputs.json`)
- [ ] Create Track B accounts (2–3): bio (LLM), PFP, link, highlights; save state JSONs
- [ ] Schedule 15-min daily slot: review folder → post → reply comments
- [ ] (Optional) self-host Postiz + first Pinterest scrape job
- [ ] (Optional) start `prod-FARM-IOS-Core` setup only if iPhones already available
- [ ] Defer: EU AI Act lead-gen detail plan, scraped-product full launch, farm at 30-account scale
