import React, { useState } from "react";
import {
  AbsoluteFill,
  Audio,
  interpolate,
  OffthreadVideo,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type { Manifest } from "./types";
import { HookText } from "./HookText";
import { Placeholder } from "./Placeholder";
import { computeTiming, resolveProps } from "./timing";

export const StickerVideo: React.FC<{
  clip: number;
  variant: number;
  manifest: Manifest;
}> = ({ clip: clipIdx, variant: variantIdx, manifest }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const [mediaError, setMediaError] = useState<string | null>(null);

  // Studio-only default props. A real render never carries this flag.
  if (manifest?.placeholder) {
    return (
      <Placeholder message="No clip staged yet — run a pipeline in the dashboard first" />
    );
  }

  const { clip, variant } = resolveProps(manifest, clipIdx, variantIdx, "StickerVideo");

  if (mediaError) {
    throw new Error(`StickerVideo: could not decode ${clip.src} (${mediaError})`);
  }

  const { cutFrame } = computeTiming(clip, fps);
  const startSec = clip.trim.start;
  const startFrame = Math.round(startSec * fps);
  const trimSeconds = clip.trim.end - clip.trim.start;
  const seconds = frame / fps;

  // Sticker punch-in: a visible push as the sticker is revealed.
  const zoom = interpolate(
    seconds,
    [Math.max(0, clip.sticker_visible_by - 0.35), clip.sticker_visible_by],
    [1, 1.18],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const src = clip.src.startsWith("http") ? clip.src : staticFile(clip.src);
  const audioSrc = clip.audio
    ? clip.audio.startsWith("http")
      ? clip.audio
      : staticFile(clip.audio)
    : null;

  const flash = frame >= cutFrame;

  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      {/* Source clip, cut at the last beat (or the end of the window) */}
      <AbsoluteFill style={{ transform: `scale(${zoom})`, overflow: "hidden" }}>
        <OffthreadVideo
          src={src}
          startFrom={startFrame}
          endAt={startFrame + (flash ? cutFrame : Math.round(trimSeconds * fps))}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
          muted={!audioSrc}
          onError={() => setMediaError("media error")}
        />
      </AbsoluteFill>

      {/* Trending audio, cut to the window as well */}
      {audioSrc && (
        <Audio
          src={audioSrc}
          startFrom={startFrame}
          endAt={startFrame + cutFrame}
        />
      )}

      {/* Hook text: position/style come from the manifest, visible from frame 0 */}
      <HookText
        text={variant.text}
        hook={variant.hook}
        emoji={variant.emoji}
        composition="StickerVideo"
      />

      {/* Punchline flash: 5 frames (0.17 s) of near-black + emoji, then the
          composition ends. It cannot outlive `cutFrame + FLASH_FRAMES`. */}
      {flash && (
        <AbsoluteFill
          style={{
            backgroundColor: "rgba(0,0,0,0.92)",
            justifyContent: "center",
            alignItems: "center",
          }}
        >
          <div style={{ fontSize: 190, lineHeight: 1 }}>{variant.emoji}</div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
