import { ImageResponse } from "next/og";

export const runtime = "edge";
export const alt = "DubLoop — From trending topics to playable games";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "72px 80px",
          backgroundColor: "#0B0D0E",
          backgroundImage:
            "radial-gradient(circle at 85% 20%, rgba(200, 255, 62, 0.10), transparent 45%), radial-gradient(circle at 15% 85%, rgba(94, 234, 212, 0.08), transparent 45%)",
          color: "#F2F5F7",
          fontFamily: "system-ui, -apple-system, sans-serif",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          <div
            style={{
              width: 52,
              height: 52,
              borderRadius: 14,
              border: "2px solid #2C353D",
              background: "#121619",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 28,
              fontWeight: 800,
              color: "#C8FF3E",
            }}
          >
            D
          </div>
          <span style={{ fontSize: 32, fontWeight: 700, letterSpacing: -0.5 }}>DubLoop</span>
          <span
            style={{
              marginLeft: 12,
              fontSize: 16,
              color: "#5EEAD4",
              border: "1px solid rgba(94, 234, 212, 0.35)",
              borderRadius: 999,
              padding: "6px 14px",
            }}
          >
            Closed-Loop AI Game Engine
          </span>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          <div style={{ fontSize: 64, fontWeight: 800, lineHeight: 1.08, letterSpacing: -1.5 }}>
            <div>From trending topics to playable games.</div>
            <div style={{ color: "#C8FF3E" }}>Every session makes the next game better.</div>
          </div>
          <div style={{ fontSize: 26, color: "#A8B3BD", maxWidth: 920 }}>
            Discover emerging topics, generate verified interactive games, gate quality before
            publication, and adapt strategies from player feedback.
          </div>
        </div>

        <div style={{ display: "flex", gap: 32, fontSize: 18, color: "#8A96A1" }}>
          <span>Trivia · True/False · Word Sprint · Concept Match</span>
          <span>·</span>
          <span>Evidence-Grounded Evaluation</span>
          <span>·</span>
          <span>Thompson Sampling</span>
        </div>
      </div>
    ),
    { ...size },
  );
}
