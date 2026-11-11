import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";

export const Placeholder: React.FC<{ message: string }> = ({ message }) => {
  const frame = useCurrentFrame();
  const pulse = 1 + Math.sin(frame / 20) * 0.02;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0f1117",
        justifyContent: "center",
        alignItems: "center",
        fontFamily: "Arial, sans-serif",
      }}
    >
      <div style={{ textAlign: "center", transform: `scale(${pulse})` }}>
        <div style={{ fontSize: 90 }}>🎬</div>
        <div
          style={{
            marginTop: 30,
            fontSize: 34,
            fontWeight: 700,
            color: "#e8eaf0",
            maxWidth: "70%",
            textAlign: "center",
          }}
        >
          {message}
        </div>
        <div style={{ marginTop: 16, fontSize: 22, color: "#8b93a7" }}>
          Render once via the dashboard, then come back to edit here
        </div>
      </div>
    </AbsoluteFill>
  );
};
