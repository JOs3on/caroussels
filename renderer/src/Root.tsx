import React from "react";
import { Composition } from "remotion";
import { StickerVideo } from "./StickerVideo";
import { ScrapedVideo } from "./ScrapedVideo";
import type { Manifest } from "./types";
import { computeTiming, FPS, MAX_FRAMES, resolveProps } from "./timing";

function durationFromProps(
  props: {
    clip: number;
    variant: number;
    manifest: Manifest;
  },
  withFlash: boolean
): number {
  // Studio-only default props: show the Placeholder at a neutral length.
  if (!props?.manifest || props.manifest.placeholder) return MAX_FRAMES;
  // Throws with the offending index when the props don't match the manifest,
  // so a bad render fails instead of shipping a Placeholder / empty overlay.
  const { clip } = resolveProps(props.manifest, props.clip, props.variant, "Root");
  const timing = computeTiming(clip, FPS);
  // Only the sticker edit ends on the punchline flash.
  return withFlash ? timing.durationInFrames : timing.cutFrame;
}

// No src: the placeholder is shown until a real render stages files into
// renderer/public/input/ (or you pass a manifest via props in Studio).
const EMPTY_MANIFEST: Manifest = {
  placeholder: true,
  clips: [
    {
      src: "",
      trim: { start: 0, end: 10 },
      sticker_visible_by: 3,
      beats: [],
      audio: "",
      variants: [
        {
          hook: "Run a pipeline first — clips are staged here after rendering",
          emoji: "🎬",
          caption: "",
          hashtags: [],
        },
      ],
    },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="StickerVideo"
        component={StickerVideo}
        durationInFrames={MAX_FRAMES}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={{ clip: 0, variant: 0, manifest: EMPTY_MANIFEST }}
        calculateMetadata={({ props }) => ({
          durationInFrames: durationFromProps(props, true),
        })}
      />
      <Composition
        id="ScrapedVideo"
        component={ScrapedVideo}
        durationInFrames={MAX_FRAMES}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={{ clip: 0, variant: 0, manifest: EMPTY_MANIFEST }}
        calculateMetadata={({ props }) => ({
          durationInFrames: durationFromProps(props, false),
        })}
      />
    </>
  );
};
