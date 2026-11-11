import type { TextSpec } from "./textStyles";

export type Variant = {
  hook: string;
  emoji: string;
  caption: string;
  hashtags: string[];
  /** Overlay treatment; the pipeline writes a preset name + defaults. */
  text?: TextSpec;
};

export type Clip = {
  src: string;
  trim: { start: number; end: number };
  sticker_visible_by: number;
  beats: number[];
  audio: string;
  mirror?: boolean;
  crop_watermark?: boolean;
  variants: Variant[];
};

export type Manifest = {
  clips: Clip[];
  /** Studio-only default props marker; real pipeline manifests never set it. */
  placeholder?: boolean;
};
