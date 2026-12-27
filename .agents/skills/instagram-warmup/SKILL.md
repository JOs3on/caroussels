---
name: instagram-warmup
description: Guide manual Instagram onboarding and research sessions on the USB-connected Android phone. Inspect the current Instagram screen and visible Reels metadata with Android UI elements, and summarize findings for the account launch.
---

# Instagram Warmup

Use for three guided Instagram warmup sessions on distinct days. Read the account brief for the handle, broad niche, audience and language. The Québec gym pilot is Claire. The user creates the account, completes onboarding, and signs in. Confirm the intended handle before making profile edits. Keep login details, PINs, verification prompts, and contact access with the user.

## Device check

From the Caroussels root, run `adb devices -l` and confirm the approved USB device is listed as `device`. With Instagram visible, run:

```sh
data/android-control/.venv/bin/python .agents/skills/instagram-warmup/scripts/inspect_instagram.py
```

The inspector uses the existing `uiautomator2` environment. Use `scrcpy --select-usb --no-audio` for a live view when the user needs the mirror. The script examines only Instagram nodes and returns the navigation controls, candidate caption and author elements, and Reel controls that Android exposes on the current screen.

## Inspect Reels efficiently

1. Start on the verified account. Use the named **Reels** tab or its resource ID if the user has handed over navigation. If signup, login, or a permissions dialog is in view, wait for the user to handle it.
2. Read one settled Reel screen at a time and let the user advance the feed during guided research. Prefer resource IDs and accessibility labels over screen coordinates. Use the caption and title when present. Controls and engagement counts describe the UI, while missing text leaves a Reel unclassified.
3. For the first short sample, record whether the author, caption, and controls were exposed. Tag the visible topic as in niche, adjacent, unrelated or unclear. Gym clothes, gym bags, general lifting and equipment can all be useful to Claire’s audience. If a Reel’s hook only appears in the video, use a selected live view or screenshot when its content matters. Skip routine per-Reel screenshots.
4. For optional Gemini Decision 1 evaluation, first try it offline on a small, reviewed batch of public caption snippets. Compare its relevance labels with simple text rules and human judgments. Give it the same four topic choices as the human reviewer. Keep model scores advisory and keep account actions under the user’s control.

On the S21+ build we tested, `clips_tab` opens Reels and `clips_author_username` identifies the creator. Read the descendants of `clips_caption_component` because the actual caption may have no resource ID. The collapsed text can be incomplete. Open the caption only for a promising Reel and read the expanded text before classifying it. Start with a niche search such as `gym débutante` when the general feed has little usable content.

## Plan each session from the audience’s interests

Ask what this person would type while casually browsing. Pick two or three searches in the audience’s language across the main activity and a related interest. For Claire try « conseils pour commencer au gym », « idées de tenues de gym » or « quoi mettre dans mon sac de gym ». For a car-decoration account try “how can I make my car look better?” and “funny car decorations”. These are warmup inputs. A copywriting run gets its own brief and evidence.

1. Day 1: verify the handle and explore the broad activity. Day 2: explore an adjacent interest and open profiles whose recent posts repeatedly fit the audience. Day 3: revisit a relevant topic and note what the feed now shows. A suggested pilot window is 15 minutes per day. Record actual start/end and stop at the deadline.
2. Mark candidate posts **Like — pending** with a link or identifiable reference and why that post fits. Mark selected creators **Follow — pending** with their handle and why their broader catalogue fits. A candidate list is the deliverable until the owner asks to carry out those actions. There is no quota.
3. Log the platform, handle, date, queries, a few observed topics, relevance labels and pending actions. Keep the raw UI tree in memory. Timing and feed observations support session reporting. Evaluate audience reach separately after publication.

For TikTok, reuse this session outline on the correct native account and keep its own log. The bundled Android inspector only handles Instagram. Use native navigation for a TikTok pilot and verify TikTok-specific controls before relying on element reads. Monid is an external research source. A search there does not browse the logged-in account. For transferable navigation and account checks, see the [BuildOS Instagram skill](https://github.com/Wolverine971/buildos-platform/blob/main/.claude/skills/instagram/SKILL.md).
