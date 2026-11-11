# Instagram & TikTok Carousel/Slideshow Growth Strategy
**Sources:** Adrian Solarz (Instagram, 0→43k in 1 week) + Alex Nguyen (TikTok Slideshow Automation via Hermes)
**Last Updated:** September 2026

---

## Platform Overview

| Dimension | Instagram | TikTok |
|---|---|---|
| **Content Format** | Carousel (multi-slide, 4:5 portrait) | Slideshow (multi-image, auto-advancing) |
| **Key Algorithm Signal** | Saves, DM shares, comments | Completion rate, shares, re-watches |
| **Second Chance Mechanic** | Yes — re-serves from Slide 2 | No direct equivalent; FYP re-serves based on engagement |
| **Publishing Method** | Draft → publish from device via IG app | Draft → publish from device via TikTok app |
| **Scheduler Tool** | Self-hosted Postiz (Instagram Graph API) | Self-hosted Postiz (TikTok API) |
| **Image Ratio** | 1080×1350px (4:5 portrait) | 1080×1920px (9:16 portrait) or 1080×1350px |
| **Slide Count** | 8–9 slides | 7–10 slides |

---

## 1. Strategy Context: Why Carousels/Slideshows Over Video

The conventional wisdom in 2026 is that short-form video (Reels/TikTok video) drives the most cold discovery reach. Both articles argue this is outdated or incomplete:

**Instagram:** Carousels produce higher save rates, higher DM share volumes, and more substantive comment engagement — the three signals Instagram's algorithm weights most heavily. The Second Chance Mechanic re-serves carousels to viewers who scrolled past, leading with Slide 2 or 3. A Reel gets 1 chance; a carousel gets 2–3.

**TikTok:** Slideshows sit in a lower-competition surface. Most creators chase video; slideshows face less saturation. Text-on-image slides drive higher comment volume because readers feel compelled to respond to points they disagree with or relate to.

**Shared production advantage:** 8 slides via image generation/sourcing take roughly the same time as rendering one video clip. Marginal cost per carousel is a fraction of the cost per reel or TikTok video.

---

## 2. Account Setup Before Launch

Every account — IG or TikTok — goes through a structured setup phase *before* the first post goes live.

### Profile Foundation (Both Platforms)

- **Profile photo:** Pinterest-sourced image matching the content aesthetic (lifestyle, aesthetics, food, travel) OR `ThisPersonDoesNotExist.com` for creator-style accounts requiring a consistent face
- **Bio copy:** LLM-generated (Hermes) via a parameterized prompt (`niche`, `value_prop`, `CTA`) — one-shot per account, output as JSON for the n8n workflow to consume
- **Link in bio:** Active from Day 1 — one Bio.link (free) or Cloudflare Page per niche cluster, not per account
- **Highlights (Instagram only):** 5–8 manually created story highlight covers built before any posts go live — covers made in Canva Free tier or sourced from Pinterest

### Instagram-Specific
- Profile completeness is an algorithm signal during the first week — complete profiles get pushed harder than empty profiles even when content quality is identical
- Bio must establish value proposition within the character limit — specific enough that visitors understand the account within 3 seconds

### TikTok-Specific
- Category selection during setup matters — choose the category matching your content before the first post
- "Creator" account type preferred over "Personal" for access to analytics and the Creator Marketplace

---

## 3. Account Warmup Protocol

### Toolstack (Both Platforms)
- **Android Studio Command Line Tools** (free) — headless AVD (Android Virtual Device) creation on VPS, no GUI required
- **Appium 2.x + UIAutomator2 driver** (free, open source) — drives the emulator
- **Appium Python Client** (free) — warmup behavior scripts, triggered by Hermes cron jobs
- **Proxy per account** — Webshare.io free tier (10 proxies) or VPS provider IP rotation; each account must browse through a distinct IP

### VPS RAM Budget
Each headless AVD running Instagram or TikTok needs ~2–2.5GB RAM. On an 8GB VPS: **3 concurrent warmup accounts** maximum. Stagger account creation by 3–5 days to avoid simultaneous warmup load.

### Warmup Schedule

| Day Range | Actions | Notes |
|---|---|---|
| **1–7** | Scroll feed 10–15 min/session, 2–3 sessions/day; like 3–5 posts; save 1–2 posts; follow 10–15 accounts | No posts. Establishes interest graph before first content goes out |
| **8–14** | 1 carousel/slideshow per day, uploaded as draft, published manually from device 2–4h after draft creation | Draft-mode publishing avoids new-account shadow ban risk |
| **15–30** | 2–3 posts/day, randomized publish times ±90 min from target window | Hermes cron + Postiz handles scheduling |
| **30+** | Full pipeline cadence | All automation active |

### Appium Behavior Script (Critical Details)
- Randomize swipe speed and pause duration between scrolls
- Vary scroll distances — never the same pixel offset twice in a row
- Add jitter to all taps: `time.sleep(random.uniform(1.2, 3.8))`
- Occasionally mistype a search query and correct it
- Shut down AVD between sessions to recover RAM — restart before next session via Hermes cron
- **Static timing is the #1 bot detection vector** — all intervals must be randomized

### Hermes Cron Warmup Skill
Write an `instagram-warmup` (or `tiktok-warmup`) Hermes skill that:
1. Reads account state from a JSON file (day number, session count today, platform)
2. Starts the correct AVD
3. Runs the Appium session
4. Logs session and increments counters
5. Shuts down AVD after session
6. After Day 7, transitions to `publish-draft` flow automatically

---

## 4. Carousel/Slideshow Production System

### Content Formats — 5-Format Rotation (Both Platforms)

| Format | Description | Primary Metric |
|---|---|---|
| **Hear Me Out** | Contrarian/surprising statement, defended across slides | Comment volume |
| **Non-Negotiables** | Lists standards or rules that resonate with audience identity | Save rate (IG) / Re-watch (TT) |
| **Green Flags** | Positive signals the audience can use to evaluate situations | DM share volume (IG) / Share (TT) |
| **Ranked List** | 5–7 items in reverse order, strongest revealed last | Swipe/slide completion |
| **Before and After** | Transformation journey detailed across slides | Balanced engagement |

Rotating across 5 formats prevents saturation — running 1 format across all carousels plateaus engagement.

### Slide Architecture

**Instagram (8–9 slides):**
- **Slide 1 — The Hook:** Specific enough the target viewer feels personally addressed
- **Slide 2 — Alternative Hook:** Must work standalone — Instagram re-serves carousels from Slide 2 to viewers who scrolled past Slide 1
- **Slides 3–8 — Narrative Build:** Each slide carries a single specific point with supporting visual
- **Slide 9 — The Close:** CTA or final narrative landing; positions the comment-to-DM funnel trigger

**TikTok (7–10 slides):**
- **Slide 1 — The Hook:** First 1.5 seconds determines swipe-away rate; text must be readable at a glance
- **Slides 2–N — Narrative Build:** Auto-advance means each slide must stand alone; no "continued from previous"
- **Final Slide — CTA:** Drive comments (comment-baiting outperforms follow-baiting on TikTok) or profile visit

### Image Sourcing (Both Platforms)

**Primary approach: Pinterest scraping pipeline**
- n8n HTTP node or Python script scrapes Pinterest by keyword matching the content topic
- Images filtered for resolution (minimum 1080px on shortest side), aesthetic consistency, and absence of visible text/watermarks
- Stored per-account in a curated image pool organized by format type

**Why Pinterest over AI generation:**
- Authentic aesthetic outperforms AI-gen for save rates in non-tech niches
- Zero token cost
- Higher visual variety across the 5-format rotation

### Slide Assembly (Programmatic — No Canva Required)

Assembly runs entirely on VPS using **Pillow** (Python) or **sharp** (Node.js):

1. Load Pinterest-sourced image
2. Resize/crop to target dimensions (1080×1350 IG, 1080×1920 TT)
3. Apply semi-transparent dark gradient bar in bottom third (readability for text overlay)
4. Render slide copy (hook, point, CTA) in chosen font at specified size/position
5. Export as JPEG or PNG ready for upload

**Key advantage:** The `no_agent` / deterministic mode — no LLM call, no token spend for the composition step. Hermes only touches hook generation and caption writing.

### Technical Specs

| Spec | Instagram | TikTok |
|---|---|---|
| **Dimensions** | 1080×1350px (4:5) | 1080×1920px (9:16) |
| **All slides same ratio** | Yes — prevents IG cropping | Yes — prevents TT letterboxing |
| **Text placement** | Bottom third, semi-transparent gradient | Center or bottom third, high-contrast background |
| **Production time** | 30–45 min/carousel (automated) | 25–40 min/slideshow (automated) |

---

## 5. Automation Pipeline

### Full Stack (Both Platforms)

| Component | Tool | Cost |
|---|---|---|
| **Hook + slide copy generation** | Hermes (your free API keys) | Free |
| **Pinterest image scraping** | Python / n8n HTTP node | Free |
| **Slide assembly** | Pillow / sharp on VPS | Free |
| **Caption writing** | Hermes | Free |
| **Draft upload + scheduling** | Self-hosted Postiz (Docker on VPS) | Free |
| **Comment-to-DM monitoring** | n8n keyword webhook | Free |
| **Analytics tracking** | n8n + Google Sheets | Free |
| **Account warmup** | Appium + Android AVD on VPS | Free |
| **Proxy per account** | Webshare.io free tier | Free (10 proxies) |

### n8n Automation Coverage

**What n8n handles:**
- Pinterest scrape → image pool management
- Analytics collection (save rate, share rate, completion rate per format)
- Comment keyword monitoring → DM trigger
- Engagement response (templated/varied replies)
- Posting schedule enforcement (morning/evening windows with ±90 min jitter)

**What Hermes handles:**
- Hook research and generation (per format type)
- Bio copy generation (one-shot per new account)
- Caption writing (per carousel)
- Warmup session orchestration (cron-driven Appium triggers)
- Pre-check script: skips LLM calls when no new content needed (~40% token savings across multiple accounts)

**What requires human input:**
- Strategy/niche selection and overall brand voice
- Quality review of assembled carousels before batch scheduling
- DM sales conversations beyond the initial automated sequence
- Platform policy monitoring and pipeline adaptation

### Draft-Mode Publishing Discipline
Both IG and TikTok: **never direct-publish from API on new accounts**. Always:
1. Upload via Postiz as a draft (uses platform API `UPLOAD` method)
2. Wait 2–4 hours
3. Publish manually from the device (AVD or real phone) via the native app

This mirrors human creator behavior and avoids new-account shadow ban risk.

---

## 6. Posting Schedule & Velocity

### Instagram

| Days | Carousels/Day | Rationale |
|---|---|----|
| 1–3 | 2/day | Build initial engagement signals |
| 4–5 | 3/day | Algorithmic trust accumulated |
| 6–7 | 3/day | Prioritize strongest-performing formats |

**Total: 21 carousels across 7 days.** Optimal windows: 6:30–8:00 AM and 8:00–10:30 PM (target audience time zone).

### TikTok

| Days | Slideshows/Day | Rationale |
|---|---|---|
| 1–3 | 1–2/day | Lower aggression on new accounts |
| 4–7 | 2–3/day | Build momentum as account ages |
| 8–14 | 3/day | Full velocity once engagement baseline is established |

**Optimal windows (TikTok):** 7:00–9:00 AM, 12:00–2:00 PM, 7:00–9:00 PM.

**Shared rule:** ±90 min jitter on all publish times — robotic exact-interval posting is a bot-score signal on both platforms.

---

## 7. Comment-to-DM Funnel (Instagram)

### CTA Structure
> *"Comment [keyword] below if you want the specific [resource], and I'll send it to your DMs."*

The keyword stack varies by carousel format, combined with a substantive prompt that produces longer comments alongside the keyword trigger, generating both a funnel trigger (the keyword) and an algorithm signal (the substantive comment, weighted more heavily than keyword-only drops).

### DM Sequence (3 Stages — Automated via n8n)
1. **Immediate response** delivering the promised resource → builds trust
2. **Follow-up question** qualifying the lead's specific situation
3. **Relevant offer** matched to qualification, with low-pressure framing

### TikTok Comment Strategy
TikTok comment-baiting outperforms follow-baiting. Preferred CTA:
> *"Comment [word] if this applies to you."*

High comment volume on TikTok triggers FYP re-amplification, functioning similarly to IG's save-rate compound effect. Automated comment reply (n8n → TikTok API) keeps threads active.

---

## 8. What Drives Growth: Compounding Factors

### Instagram
1. **Save Rate Compound Effect:** Carousels with strong save rates continue distributing days after posting — a Day 2 carousel still generates impressions on Day 6
2. **Second Chance Distribution Stacking:** Multiple carousels triggering the Slide 2 re-serve mechanic produce distribution spikes stacked on top of original reach
3. **Cross-Carousel Pattern Recognition:** Viewers who encounter 2–3 carousels from the account across the week convert to follows at higher rates on the 3rd or 4th exposure

### TikTok
1. **Completion Rate Signal:** Slides that are read fully (high completion) trigger FYP re-amplification — each slide must deliver on the hook's promise
2. **Comment Volume Loop:** High comment count → FYP boost → more comments → continued amplification
3. **Cross-Slideshow Familiarity:** Same mechanic as IG — repeat exposure across the FYP builds follow conversion rate

---

## 9. Account Isolation Checklist (Multi-Account)

For each new account:
- [ ] Unique AVD with distinct device fingerprint (serial number, model string, screen density)
- [ ] Dedicated proxy/IP (never share an IP across two accounts)
- [ ] Separate Google account for Play Store (burner Gmail)
- [ ] Fresh IG/TikTok account email (not reused)
- [ ] Account state JSON file initialized (day: 0, sessions_today: 0, platform: "ig" | "tt")
- [ ] 7-day warmup completed before first post
- [ ] Profile fully built (PFP, bio, link, highlights if IG) before warmup Day 1

---

## 10. Key Principles

- **Volume is the differentiator.** 21 carousels/week on IG (or 21 slideshows/week on TT) requires an automated production pipeline — manual creation at that scale isn't feasible
- **Format rotation prevents saturation.** The 5-format rotation keeps content fresh and engagement signals varied
- **Draft-mode discipline protects accounts.** Never skip the draft → manual publish step on accounts under 30 days old
- **Every warmup session must be jittered.** Static timing is the primary detection vector for both platforms
- **Profile foundation matters.** Empty profiles convert profile visits to follows at meaningfully lower rates — build the full profile before warmup Day 1, not after
- **Token frugality compounds.** Pre-check scripts, `no_agent` slide assembly, and batched LLM calls keep Hermes API costs near zero across multiple accounts simultaneously

---

## 11. The Sticker Video Viral Formula (Funny Warning Stickers)

> Applied to short-form Reels/TikTok videos for the funny warning sticker store. This is a **video** formula layered on top of the carousel/slideshow strategy above — same accounts, same funnels, different content format. The product is the sticker, **not** the car and **not** the intro.

### The Formula (Non-Negotiable)

| Rule | Spec | Why |
|---|---|---|
| **Cut the intro** | Start the edit at/near the frame where the hand opens the door — never 4s earlier walking to the car | Every wasted second before the product is a swipe-away risk. The sticker is the product; the walk-up is not |
| **Sticker fast** | Sticker must be visible by **second 2–3** | Matches the hook window: viewers decide in the first ~2s. If the product isn't there, the video is about something else |
| **Beat-synced cut** | The audio beat lands **on the door closing** | Auditory punctuation — the door slam on the beat makes the moment feel intentional and rewatchable |
| **10s hard cap** | Each video ≈ 10 seconds when edited | Short enough to loop and rewatch; long enough for the setup→sticker→punchline arc |
| **Punchline flash** | Black frame + emoji flash on the last beat before the cut | Instant rewatch hook — viewers scroll back to see what they missed |

### Copywriting Text Overlays (Variations)

Generate **N hook variants per clip** (LLM) and A/B them across posts. Pattern: deadpan meme-literate line, max ~6 words, ending with a question or emoji.

- "Why it's important to follow the warning labels on your car 😅"
- "BMW drivers… are you serious? 💀"
- "This sticker said what now?? 🚨"
- Emoji line flashes on the beat-synced punchline (💀 😅 🚨)

### Engagement Rules (TikTok)

- **Never reply "link in bio"** — it reads as promotional and can get the reply hidden. Reply organically: *"haha no way it's real — full story up top 😂"* and steer naturally toward the bio.
- **Link in the comments:** post the bio link in the first/pinned comment (GIF where supported).
- **Creative caption + car-specific hashtags:** tag the car the video features (e.g., `#m3`, `#tesla`, `#bmw`) alongside `#warningsticker`, `#cartok`, `#funny`, `#meme`, `#fyp`. The car tag reaches the exact owner community that buys the sticker.
- **The video is the main point** — captions/hashtags support it, they don't carry it.
- Posting and comment replies are done **manually on the phone** (simpler, avoids detection).

### Volume & Batch Logic

One shoot → one batch of clips → **clip count × hook variants = a month of posts**:

- 10 clips × 3 hooks = 30 finished videos (rendered unattended by the pipeline)
- Post 1–2/day per platform on the same cadence/windows as sections 5–6 (±90 min jitter)
- Same comment→DM / comment-bait mechanics as section 7, but the CTA leads to the store bio

### How This Maps to the Pipeline

The pipeline in `implementation-plan-v2.md` implements this exactly: moments step picks windows starting at the door-open frame with the sticker visible by 2–3s, librosa beat times drive the door-close cut, the Remotion template renders 9:16 variants with hook overlays and the punchline flash, and TRIBE v2 ranks variants before you post.
