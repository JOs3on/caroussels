/**
 * Text treatments for the hook overlay.
 *
 * One source of truth for the geometry, shared by both compositions. The
 * manifest can override any field per variant, so the dashboard (or a hand
 * edit) can move/resize the text without touching React.
 *
 * Why this exists: the overlay used to be hardcoded to the bottom of the
 * frame (`paddingBottom: 150`), which lands on 84-92% of a 1080x1920 frame —
 * exactly where TikTok draws its own username/caption/music UI. The hook was
 * underneath the platform chrome.
 */

export type TextStyleName = "capcut-classic" | "meme-lowercase" | "plate";
export type TextAnchor = "top" | "center" | "bottom";

export type TextSpec = {
  style?: TextStyleName;
  anchor?: TextAnchor;
  /** Vertical centre of the text block, as % of frame height. */
  y_pct?: number;
  size_px?: number;
  /** Text block width, as % of frame width. */
  max_width_pct?: number;
  uppercase?: boolean;
  /** Black outline thickness. 0 disables the stroke. */
  stroke_px?: number;
  /** Highlight colour for the last word, or null for none. */
  accent?: string | null;
  /** Draw the rounded black card behind the text (the old look). */
  plate?: boolean;
};

export type ResolvedText = {
  style: TextStyleName;
  anchor: TextAnchor;
  y_pct: number;
  size_px: number;
  max_width_pct: number;
  uppercase: boolean;
  stroke_px: number;
  accent: string | null;
  plate: boolean;
  line_height: number;
};

type Preset = Omit<ResolvedText, "style" | "anchor" | "y_pct">;

export const PRESETS: Record<TextStyleName, Preset> = {
  // The CapCut/TikTok hook look: big condensed uppercase, heavy black
  // outline, no box, one accent word.
  "capcut-classic": {
    size_px: 132,
    max_width_pct: 88,
    uppercase: true,
    stroke_px: 12,
    accent: "#FFE93B",
    plate: false,
    line_height: 1.02,
  },
  // Same, but lowercase and unaccented — closer to a "caption the poster
  // wrote" feel.
  "meme-lowercase": {
    size_px: 118,
    max_width_pct: 84,
    uppercase: false,
    stroke_px: 11,
    accent: null,
    plate: false,
    line_height: 1.05,
  },
  // Legacy card look, kept so an old manifest still renders as it did (but
  // higher, where the platform UI can't cover it).
  plate: {
    size_px: 96,
    max_width_pct: 90,
    uppercase: false,
    stroke_px: 0,
    accent: null,
    plate: true,
    line_height: 1.12,
  },
};

export const DEFAULT_TEXT_STYLE: TextStyleName = "capcut-classic";

/** Block centre that a given anchor falls back to when y_pct is omitted. */
const ANCHOR_Y: Record<TextAnchor, number> = { top: 22, center: 50, bottom: 84 };

/**
 * Resolve (preset + overrides) into concrete numbers.
 * Throws on an unknown style or out-of-range geometry so a bad manifest fails
 * the render instead of drawing nothing.
 */
export function resolveText(
  spec: TextSpec | undefined,
  composition: string
): ResolvedText {
  const style = spec?.style ?? DEFAULT_TEXT_STYLE;
  const preset = PRESETS[style];
  if (!preset) {
    throw new Error(
      `${composition}: unknown text style "${style}". Use one of ` +
        `${Object.keys(PRESETS).join(", ")}.`
    );
  }

  const anchor = spec?.anchor ?? "top";
  if (!ANCHOR_Y[anchor]) {
    throw new Error(
      `${composition}: unknown text anchor "${anchor}". Use top, center or bottom.`
    );
  }

  const y = spec?.y_pct ?? ANCHOR_Y[anchor];
  const size = spec?.size_px ?? preset.size_px;
  const width = spec?.max_width_pct ?? preset.max_width_pct;

  if (!Number.isFinite(y) || y < 4 || y > 92) {
    throw new Error(
      `${composition}: text.y_pct must be between 4 and 92 (got ${y}); ` +
        `the outer bands are reserved for the status bar and TikTok's UI.`
    );
  }
  if (!Number.isFinite(size) || size < 40 || size > 220) {
    throw new Error(
      `${composition}: text.size_px must be between 40 and 220 (got ${size}).`
    );
  }
  if (!Number.isFinite(width) || width < 40 || width > 96) {
    throw new Error(
      `${composition}: text.max_width_pct must be between 40 and 96 (got ${width}).`
    );
  }

  return {
    ...preset,
    style,
    anchor,
    y_pct: y,
    size_px: size,
    max_width_pct: width,
    uppercase: spec?.uppercase ?? preset.uppercase,
    stroke_px: spec?.stroke_px ?? preset.stroke_px,
    accent: spec?.accent === undefined ? preset.accent : spec.accent,
    plate: spec?.plate ?? preset.plate,
  };
}

/**
 * Index of the token that gets the accent colour: the last token with a
 * letter in it (so a trailing emoji is skipped). -1 means no accent.
 */
export function accentTokenIndex(tokens: string[]): number {
  for (let i = tokens.length - 1; i >= 0; i -= 1) {
    if (/\p{L}/u.test(tokens[i])) return i;
  }
  return -1;
}
