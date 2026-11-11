import React, { useEffect, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, staticFile } from "remotion";
import type { TextSpec } from "./textStyles";
import { accentTokenIndex, resolveText } from "./textStyles";

const FONT_FAMILY = '"Anton", "Arial Black", "Helvetica Neue", Arial, sans-serif';

/**
 * Anton ships in renderer/public/fonts so a render is deterministic and works
 * offline. If it can't load we still continue the render with Arial Black
 * rather than failing it over a font.
 */
let fontPromise: Promise<void> | null = null;
function loadDisplayFont(): Promise<void> {
  if (fontPromise) return fontPromise;
  if (typeof document === "undefined" || !("fonts" in document)) {
    fontPromise = Promise.resolve();
    return fontPromise;
  }
  try {
    const face = new FontFace(
      "Anton",
      `url(${staticFile("fonts/Anton-Regular.woff2")}) format("woff2")`,
      { weight: "400" }
    );
    fontPromise = face
      .load()
      .then((loaded) => {
        document.fonts.add(loaded);
      })
      .catch(() => undefined);
  } catch {
    fontPromise = Promise.resolve();
  }
  return fontPromise;
}

/**
 * The hook overlay, shared by both compositions.
 *
 * Visible from frame 0 (the dashboard poster and every thumbnail is frame 0),
 * positioned from the manifest's `text` spec instead of a hardcoded offset.
 */
export const HookText: React.FC<{
  text?: TextSpec;
  hook: string;
  emoji?: string;
  composition: string;
}> = ({ text, hook, emoji, composition }) => {
  const spec = resolveText(text, composition);

  const [handle] = useState(() => delayRender("Loading Anton"));
  useEffect(() => {
    let cancelled = false;
    loadDisplayFont().then(() => {
      if (!cancelled) continueRender(handle);
    });
    return () => {
      cancelled = true;
    };
  }, [handle]);

  const display = spec.uppercase ? hook.toUpperCase() : hook;
  const tokens = display.split(/\s+/).filter(Boolean);
  const accentAt = spec.accent ? accentTokenIndex(tokens) : -1;

  const style = {
    width: `${spec.max_width_pct}%`,
    textAlign: "center",
    fontFamily: FONT_FAMILY,
    fontWeight: 400,
    fontSize: spec.size_px,
    lineHeight: spec.line_height,
    color: "white",
    textWrap: "balance",
    textShadow: spec.plate
      ? "none"
      : "0 6px 0 rgba(0,0,0,0.55), 0 10px 26px rgba(0,0,0,0.65)",
    WebkitTextStrokeWidth: spec.stroke_px ? `${spec.stroke_px}px` : undefined,
    WebkitTextStrokeColor: spec.stroke_px ? "#000" : undefined,
    paintOrder: "stroke fill",
    ...(spec.plate
      ? {
          backgroundColor: "rgba(0,0,0,0.6)",
          borderRadius: 28,
          padding: "28px 36px",
        }
      : {}),
  } as React.CSSProperties;

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: `${spec.y_pct}%`,
          transform: "translateY(-50%)",
          display: "flex",
          justifyContent: "center",
        }}
      >
        <div style={style}>
          {tokens.map((token, i) => (
            <React.Fragment key={`${token}-${i}`}>
              <span style={i === accentAt ? { color: spec.accent ?? undefined } : undefined}>
                {token}
              </span>
              {i < tokens.length - 1 ? " " : null}
            </React.Fragment>
          ))}
          {emoji ? <span> {emoji}</span> : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};
