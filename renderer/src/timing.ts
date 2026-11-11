import type { Clip, Manifest, Variant } from "./types";

export const FPS = 30;
/** Hard cap for the edited cut (10 s), in frames. */
export const MAX_FRAMES = 10 * FPS;
/** Punchline flash length: 5 frames = 0.17 s. It must stay a *flash*. */
export const FLASH_FRAMES = 5;

export type Timing = {
  /** Frames of source footage in the window. */
  trimFrames: number;
  /** Frame at which the punchline flash starts (the cut). */
  cutFrame: number;
  /** Total composition length = the flash is the last thing on screen. */
  durationInFrames: number;
};

/**
 * Single source of truth for the edit length.
 *
 * The composition used to take its length from `trim` while the cut came from
 * the beat grid, so the two never met: `cutToBlack` switched on at the last
 * beat and stayed on until a much longer composition ended (3 s of black).
 * Now the video is cut at `cutFrame` and the composition ends `FLASH_FRAMES`
 * later, so the flash is bounded by construction.
 */
export function computeTiming(
  clip: Pick<Clip, "trim" | "beats">,
  fps: number
): Timing {
  const trimSeconds = clip.trim.end - clip.trim.start;
  const trimFrames = Math.max(1, Math.round(trimSeconds * fps));

  const beats = (clip.beats ?? []).filter((b) => Number.isFinite(b) && b >= 0);
  const lastBeat = beats.length ? beats[beats.length - 1] : null;

  // Only honour the beat grid when the track actually runs to the end of the
  // picture. A track that stops mid-clip (e.g. a 7 s sound under 9.8 s of
  // footage) would otherwise chop real footage off the edit.
  const beatCut =
    lastBeat !== null && lastBeat >= trimSeconds - 0.6
      ? Math.round(lastBeat * fps)
      : trimFrames;

  const cutFrame = Math.min(
    Math.max(1, beatCut),
    trimFrames,
    MAX_FRAMES - FLASH_FRAMES
  );

  return { trimFrames, cutFrame, durationInFrames: cutFrame + FLASH_FRAMES };
}

/**
 * Resolve + validate render props. Throws so a bad manifest fails the render
 * with the offending index instead of quietly drawing an empty overlay (or the
 * Placeholder) and exiting 0.
 */
export function resolveProps(
  manifest: Manifest,
  clipIdx: number,
  variantIdx: number,
  composition: string
): { clip: Clip; variant: Variant } {
  const fail = (message: string): never => {
    throw new Error(
      `${composition}: ${message}. Render props must be ` +
        `{"clip": <index>, "variant": <index>, "manifest": <manifest object>}.`
    );
  };

  if (!manifest || !Array.isArray(manifest.clips) || manifest.clips.length === 0) {
    return fail(`manifest has no clips (got ${JSON.stringify(manifest)?.slice(0, 120)})`);
  }

  const clip = manifest.clips[clipIdx];
  if (!clip) {
    return fail(`clip index ${clipIdx} is out of range (${manifest.clips.length} clips)`);
  }

  if (!clip.src || typeof clip.src !== "string") {
    return fail(`clip ${clipIdx} has no "src"`);
  }

  const start = clip.trim?.start;
  const end = clip.trim?.end;
  if (
    !Number.isFinite(start) ||
    !Number.isFinite(end) ||
    (end as number) <= (start as number)
  ) {
    return fail(`clip ${clipIdx} has invalid trim ${JSON.stringify(clip.trim)}`);
  }

  const variant = clip.variants?.[variantIdx];
  if (!variant) {
    return fail(
      `variant index ${variantIdx} is out of range for clip ${clipIdx} ` +
        `(${clip.variants?.length ?? 0} variants)`
    );
  }

  if (typeof variant.hook !== "string" || variant.hook.trim() === "") {
    return fail(`clip ${clipIdx} variant ${variantIdx} has an empty "hook"`);
  }

  return { clip, variant };
}
