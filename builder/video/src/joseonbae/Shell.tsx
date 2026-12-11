import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile } from "remotion";
import { easeInOut, prog } from "../kit/anim";
import { FONT } from "../kit/theme";

// Colours from the main video (lavender ground, navy ink, purple 조선배 accent, yellow team tag).
export const J = {
  ground: "#eeeaf7",
  ink: "#16163a",
  purple: "#4b3fb5",
  yellow: "#ffd84d",
  blue: "#1d63d8",
  red: "#e5484d",
  green: "#16a34a",
};

// The app window: a 16:9 card that shows part of a 1920px-wide screenshot.
export const WIN = { x: 200, y: 168, w: 1520, h: 855 };

/** Camera = the screenshot rectangle (x, y, width) shown in the window; height follows the window ratio. */
export type Cam = { x: number; y: number; w: number };
export type CamKey = Cam & { f: number };

export const camAt = (f: number, keys: CamKey[]): Cam => {
  if (f <= keys[0].f) return keys[0];
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i];
    const b = keys[i + 1];
    if (f <= b.f) {
      const p = easeInOut((f - a.f) / Math.max(1, b.f - a.f));
      return { x: a.x + (b.x - a.x) * p, y: a.y + (b.y - a.y) * p, w: a.w + (b.w - a.w) * p };
    }
  }
  return keys[keys.length - 1];
};

/** Screenshot point → frame point under the current camera. */
export const toFrame = (cam: Cam, x: number, y: number) => {
  const s = WIN.w / cam.w;
  return { x: WIN.x + (x - cam.x) * s, y: WIN.y + (y - cam.y) * s };
};

/** Screenshot rect [x, y, w, h] → frame rect. */
export const rectToFrame = (cam: Cam, r: number[]) => {
  const s = WIN.w / cam.w;
  const p = toFrame(cam, r[0], r[1]);
  return { x: p.x, y: p.y, w: r[2] * s, h: r[3] * s };
};

export const center = (r: number[]) => ({ x: r[0] + r[2] / 2, y: r[1] + r[3] / 2 });

export const Stage: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ background: `radial-gradient(1400px 900px at 70% 20%, #f7f5ff 0%, ${J.ground} 60%, #e2dcf3 100%)`, fontFamily: FONT }}>
    {children}
  </AbsoluteFill>
);

/** The window frame with one or more cross-fading screenshots under one camera. */
export const Window: React.FC<{
  cam: Cam;
  layers: { src: string; opacity: number }[];
  children?: React.ReactNode;
}> = ({ cam, layers, children }) => {
  const s = WIN.w / cam.w;
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: WIN.x,
          top: WIN.y,
          width: WIN.w,
          height: WIN.h,
          borderRadius: 22,
          overflow: "hidden",
          background: "#fff",
          boxShadow: "0 30px 80px rgba(40,30,110,.22), 0 0 0 1px rgba(40,30,110,.08)",
        }}
      >
        {layers.map((l, i) =>
          l.opacity <= 0 ? null : (
            <Img
              key={`${i}-${l.src}`}
              src={staticFile(l.src)}
              style={{
                position: "absolute",
                left: -cam.x * s,
                top: -cam.y * s,
                width: 1920 * s,
                opacity: l.opacity,
              }}
            />
          ),
        )}
      </div>
      {children}
    </>
  );
};

/** Cross-fade weights for screenshots that switch at given frames. */
export const sequence = (f: number, shots: { src: string; at: number }[], fade = 8) =>
  shots.map((sh, i) => {
    const next = shots[i + 1];
    const inP = i === 0 ? 1 : prog(f, sh.at, sh.at + fade, (t) => t);
    const outP = next ? prog(f, next.at, next.at + fade, (t) => t) : 0;
    return { src: sh.src, opacity: f < sh.at && i > 0 ? 0 : inP * (1 - outP) };
  });

/** Caption in the main video's style: a team tag and a white label. Swaps text with a short slide. */
export const Caption: React.FC<{ f: number; team: string; steps: { at: number; text: string }[] }> = ({ f, team, steps }) => {
  const idx = steps.reduce((k, s, i) => (f >= s.at ? i : k), 0);
  const step = steps[idx];
  const p = prog(f, step.at, step.at + 10);
  return (
    <div style={{ position: "absolute", left: WIN.x, top: 52, display: "flex", alignItems: "center", gap: 16 }}>
      <div style={{ background: J.yellow, color: J.ink, fontWeight: 800, fontSize: 34, padding: "8px 22px", borderRadius: 999, border: `3px solid ${J.ink}` }}>
        {team}
      </div>
      <div
        style={{
          background: "#fff",
          color: J.ink,
          fontWeight: 700,
          fontSize: 38,
          padding: "12px 26px",
          borderRadius: 14,
          border: `3px solid ${J.ink}`,
          boxShadow: `6px 6px 0 ${J.ink}`,
          opacity: interpolate(p, [0, 1], [0.2, 1]),
          translate: `0px ${interpolate(p, [0, 1], [12, 0])}px`,
        }}
      >
        {step.text}
      </div>
    </div>
  );
};

/** 조선배 badge in the lower right, like the chibi in the main video's placeholder. */
export const Badge: React.FC<{ f: number }> = ({ f }) => {
  const bob = Math.sin(f / 12) * 4;
  return (
    <div style={{ position: "absolute", left: WIN.x + WIN.w - 70, top: WIN.y + WIN.h - 190 + bob, width: 170, height: 170 }}>
      <Img
        src={staticFile("joseonbae-icon.png")}
        style={{ width: 170, height: 170, borderRadius: "50%", border: `6px solid #fff`, boxShadow: "0 14px 34px rgba(40,30,110,.3)" }}
      />
      <div
        style={{
          position: "absolute",
          left: 18,
          top: 150,
          background: J.purple,
          color: "#fff",
          fontWeight: 800,
          fontSize: 22,
          padding: "4px 16px",
          borderRadius: 999,
          whiteSpace: "nowrap",
        }}
      >
        조선배
      </div>
    </div>
  );
};

/** Rounded highlight around a frame rect. */
export const Mark: React.FC<{ r: { x: number; y: number; w: number; h: number }; opacity: number; color?: string; pad?: number; dim?: number }> = ({
  r,
  opacity,
  color = J.purple,
  pad = 10,
  dim = 0.18,
}) =>
  opacity <= 0 ? null : (
    <div
      style={{
        position: "absolute",
        left: r.x - pad,
        top: r.y - pad,
        width: r.w + pad * 2,
        height: r.h + pad * 2,
        border: `5px solid ${color}`,
        borderRadius: 14,
        opacity,
        boxShadow: `0 0 0 9999px rgba(22,22,58,${dim * opacity})`,
        zIndex: 30,
      }}
    />
  );

/** A timed list of highlights: each shows between `from` and `to` (frames) around a screenshot rect. */
export type Beat = { r: number[]; from: number; to: number; color?: string; pad?: number; dim?: number };

export const Marks: React.FC<{ f: number; cam: Cam; beats: Beat[] }> = ({ f, cam, beats }) => (
  <>
    {beats.map((b, i) => (
      <Mark
        key={i}
        r={rectToFrame(cam, b.r)}
        opacity={prog(f, b.from, b.from + 14) * (1 - prog(f, b.to - 12, b.to))}
        color={b.color}
        pad={b.pad}
        dim={b.dim}
      />
    ))}
  </>
);
