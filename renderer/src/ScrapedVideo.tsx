import React, { useState } from "react";
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
  staticFile,
  useVideoConfig,
} from "remotion";
import type { Manifest } from "./types";
import { HookText } from "./HookText";
import { Placeholder } from "./Placeholder";
import { computeTiming, resolveProps } from "./timing";

export const ScrapedVideo: React.FC<{
  clip: number;
  variant: number;
  manifest: Manifest;
}> = ({ clip: clipIdx, variant: variantIdx, manifest }) => {
  const { fps } = useVideoConfig();
  const [mediaError, setMediaError] = useState<string | null>(null);

  if (manifest?.placeholder) {
    return (
      <Placeholder message="No reference staged yet — run the scraped pipeline first" />
    );
  }

  const { clip, variant } = resolveProps(manifest, clipIdx, variantIdx, "ScrapedVideo");

  if (mediaError) {
    throw new Error(`ScrapedVideo: could not decode ${clip.src} (${mediaError})`);
  }

  const { cutFrame } = computeTiming(clip, fps);
  const startFrame = Math.round(clip.trim.start * fps);

  const src = clip.src.startsWith("http") ? clip.src : staticFile(clip.src);
  const audioSrc = clip.audio
    ? clip.audio.startsWith("http")
      ? clip.audio
      : staticFile(clip.audio)
    : null;

  const transform = [
    clip.mirror ? "scaleX(-1)" : "",
    clip.crop_watermark ? "scale(1.08)" : "", // reframe pushes watermark out of frame
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <OffthreadVideo
          src={src}
          startFrom={startFrame}
          endAt={startFrame + cutFrame}
          style={{ width: "100%", height: "100%", objectFit: "cover", transform }}
          muted={!audioSrc}
          onError={() => setMediaError("media error")}
        />
      </AbsoluteFill>

      {audioSrc && (
        <Audio src={audioSrc} startFrom={startFrame} endAt={startFrame + cutFrame} />
      )}

      {/* Hook overlay: position/style come from the manifest, frame 0 onward */}
      <HookText
        text={variant.text}
        hook={variant.hook}
        emoji={variant.emoji}
        composition="ScrapedVideo"
      />
    </AbsoluteFill>
  );
};
