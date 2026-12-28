# Gemini website image generation

**Decision.** Use the dedicated Chrome profile and the Gemini website. Keep the existing Data_pipeline research job working. Do not call Gemini's paid image API, switch providers, post to social accounts or start the entire catalogue.

## Standalone pilot results

The single-shot runner in [scripts/gemini_shot.py](../scripts/gemini_shot.py) imports the adjacent Data_pipeline worker in its own process. It requires Python 3.11+, Pillow, the sibling worker dependencies, local references and a signed-in dedicated Chrome profile. Set `DATA_PIPELINE_DIR` for a different checkout. Stop the research worker before running. A shared service endpoint remains future work.

- CL-001 used the changing-room reference. The attachment filename was absent in image mode, so preflight now checks the loaded thumbnail dimensions, single attachment, mode and exact prompt. The first download was recovered from the existing conversation through the image's More options menu.
- CL-003 used the same primary in a fresh chat. Image creation, download and validation completed without intervention. Both JPEGs measured 1790 × 2240. The bedroom scene and black outfit differ clearly from the locker room shot. Both are pending creative review.
- Two sends total. Both replays found the original files by digest and sent nothing. No carousel, caption, publishing or other persona was tested. The render step should fit each original to 1080 × 1350 with a minimal center crop and check headline placement at phone width.

From the project root, substitute a single pilot ID for CL-001 when selecting another shot.

```sh
# Inspect cache or preview the job locally
python3 scripts/gemini_shot.py CL-001
# Allow at most one submission for a new job
python3 scripts/gemini_shot.py CL-001 --live --max-submissions 1
# Retrieve an already submitted job with a saved conversation, without sending
python3 scripts/gemini_shot.py CL-001 --resume
```

The private ledger is in `data/gemini-web/jobs.sqlite3`. Each reviewed download records its relative path, digest, dimensions and crop flag. A pending job without a conversation locator requires manual reconciliation. Keep browser profiles outside version control, including in the sibling checkout. No image approval or batch processing is automatic.

## Initial preflight

A read-only check using the sibling worker confirmed sign-in, the composer and upload menu after manual Google login. It did not test the image tool, attach a file, submit a prompt or download a result. Sign-in can expire.

Claire and Noémie each have 300 shots under `data/personas/<persona>/`. Each manifest combines three locations, ten outfits and ten poses. There are six pilot shots, 24 reserve shots and 270 catalogue shots per person. All start unselected. The CSVs describe possible shots. Only an explicit list of shot IDs may authorize a run. Maya has two private references and no CSVs yet. Keep her out of runs until her template and pilot have been reviewed.

Run the offline check from the repository root with `python3 scripts/check_gemini_catalogues.py`. Add `--local` on the production machine to check the original images. A fresh checkout contains the text configuration only. Restore the exact primary and comparison originals privately using the paths in each template. Never substitute a test output for a missing original.

## Implementation order

1. **Local runner in Caroussels.** Read CSV with a multiline-aware parser. Default to a dry run that prints the selected IDs, reference filenames, output stems and number of new submissions. Require an explicit live option, exact shot IDs and a maximum submission count. Reject unknown, repeated, cross-persona or out-of-budget requests before opening Chrome. Resolve paths under the expected persona directory and verify the primary image bytes, MIME type and worker size limit. Preserve the assembled prompt verbatim. Attach only the primary image. The second original is for visual review.
2. **One browser owner in Data_pipeline.** Extend the sibling `gemini_automation.py` with a separate loopback-only image job. Reuse the existing lifespan, browser, composer lock, fresh tab, sign-in check, attachment and readiness helpers. Keep the research endpoint and its JSON parser independent. Use one absolute profile path across launches. If another process owns Chrome, connect through the running worker or stop with a clear error. Never delete its lock. If signed out, pause for manual login in visible Chrome and recheck before continuing.
3. **Discover the live image controls.** In a fresh chat inspect the actual image creation menu and download labels in the active language. Verify the selected mode, one attached filename, prompt and enabled send button. If required controls are absent, stop before sending. Record a pending submission locally before clicking once. Use a separate image deadline, initially 180 seconds, independent of the research timeout.
4. **Retrieve the original.** Observe only the new assistant response in this tab. Ignore the user's attachment thumbnail, older results and unrelated images. Wait for a completed image with an original download action. Bind the download event before clicking, isolate the job directory and wait for completion. Return the actual image bytes to the local runner with detected type. Never accept a screenshot, a preview URL, a partial file or a text reply as success. Close the job tab and release the lock even on failure.
5. **Validate and store.** Decode fully, apply EXIF orientation for measurement and reject HTML, corrupt bytes or an unchanged reference. Preserve the original. Flag any shot requiring a crop or lacking 1080 × 1350 usable pixels for review. Store under the manifest output stem with a version suffix and detected extension. Use atomic writes and never replace an approved file. Keep job state, previews and receipts under ignored local data. No images, login data or browser traces in Git.
6. **Review and reuse.** Show a contact sheet with both originals, shot IDs and results. Review face, hair, build, hands, mirror geometry, outfit, environment and room for text. Only approved images may enter the renderer. Map slide numbers to approved versions, render at 1080 × 1350 and inspect at phone width. Changing slide text alone must require zero new Gemini submissions.

## Recovery and duplicate prevention

Use a local SQLite ledger keyed by persona, shot ID, exact prompt digest, original file digest and generation settings. Record timestamps, attempts, status, output digest, dimensions and review notes. Track actual submissions separately from successful downloads. A cache hit requires a valid matching file. A changed request creates a new version. Keep tracked CSVs unchanged during runs.

- Retry a transient pre-send failure once in a fresh tab. Pause for sign-in, unavailable features, quota limits or refusals.
- After a send or an ambiguous click, never automatically resubmit. Mark the job uncertain, retain its private conversation locator when available and reconcile the existing reply first. Retry a failed download from that reply. If recovery is impossible, require an explicit new attempt.
- On restart, skip valid completed items, surface uncertain jobs and resume only unsent selections. A missing approved file requires recovery or review.

## Test sequence and release criteria

| Stage | Action | Pass condition |
|---|---|---|
| Offline catalogue | Validate both catalogues and local paths. Exercise missing references, mixed identities, duplicate IDs and stale prompts with temporary fixtures. | 600 unique combinations across two personas. Invalid input fails before browser startup. |
| Simulated browser | Test signed-out, delayed attachment, replaced composer, absent image mode, text-only reply, multiple images, quota, timeout, interrupted download and invalid bytes. | No false success, leaked tab, second send or partial final file. Existing research tests still pass. |
| Restart and concurrency | Queue research and image jobs together. Kill the image job before and after send, then after download. Replay a completed job. | One active composer, uncertain sends held for reconciliation, zero duplicate submissions and no overwritten assets. |
| Live preflight | Confirm account, image tool and attachment controls. Stage one original without sending, then discard the draft. | Correct tool, one primary attachment and unchanged prompt. No submission. |
| First live shot | Submit CL-001 alone and inspect the downloaded original against Claire's two originals. | One valid original, correct identity, framing and receipt. Stop for review before expanding. |
| Scene transfer | Submit CL-003 in a fresh chat using the same primary. Compare the bedroom with the changing room. Replay both IDs from cache. | Two visually consistent shots in different settings. Replay sends nothing. |
| Second persona | Repeat with NO-001 and NO-003. Compare hair, headband and accessories against Noémie’s originals. | No Claire features or files carried over. Each result belongs to the correct persona. |
| Pilot completion | If both pairs pass, run remaining pilot IDs 002, 004, 005 and 006 for each persona. Render one two-image proof and change its headline. | At most 12 initial submissions total across both personas, including the first four. Correct slide order and zero new submissions on the text edit. |

Stop at the first failed live stage. Record approval count, failure reasons, elapsed time per approved shot and any quota messages. Investigate repeated defects before opening the reserve batch. The initial pilot excludes paid upgrades, retries beyond the cap and automatic publication.
