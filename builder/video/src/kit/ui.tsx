import React from "react";
import { interpolate } from "remotion";
import { C, FONT } from "./theme";
import { prog, type Rect } from "./anim";

export const abs = (x: number, y: number, w?: number, h?: number): React.CSSProperties => ({
  position: "absolute",
  left: x,
  top: y,
  ...(w === undefined ? {} : { width: w }),
  ...(h === undefined ? {} : { height: h }),
});

const pressScale = (f: number, clicks: number[]) =>
  clicks.reduce(
    (s, c) => s * interpolate(f, [c - 3, c, c + 4], [1, 0.8, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
    1,
  );

/** Mouse cursor; teammates get a colored arrow and a name tag. */
export const Cursor: React.FC<{
  f: number;
  x: number;
  y: number;
  clicks?: number[];
  color?: string;
  label?: string;
  opacity?: number;
}> = ({ f, x, y, clicks = [], color = C.ink, label, opacity = 1 }) => {
  const s = pressScale(f, clicks);
  return (
    <div style={{ ...abs(x, y), opacity, zIndex: 50 }}>
      {clicks.map((c) => {
        const p = prog(f, c, c + 14);
        if (f < c || f > c + 14) return null;
        return (
          <div
            key={c}
            style={{
              ...abs(-28 * p - 4, -28 * p - 4, 56 * p + 8, 56 * p + 8),
              borderRadius: "50%",
              border: `3px solid ${color}`,
              opacity: 0.5 * (1 - p),
            }}
          />
        );
      })}
      <svg width={34} height={40} viewBox="0 0 24 30" style={{ position: "absolute", left: -3, top: -2, scale: String(s), transformOrigin: "3px 2px", filter: "drop-shadow(0 3px 6px rgba(15,27,45,.35))" }}>
        <path d="M2 2 L2 24 L8 18.5 L12 27.5 L15.6 26 L11.8 17 L19.5 17 Z" fill={color} stroke="#fff" strokeWidth={1.8} strokeLinejoin="round" />
      </svg>
      {label && (
        <div
          style={{
            ...abs(26, 34),
            background: color,
            color: "#fff",
            fontFamily: FONT,
            fontSize: 17,
            fontWeight: 600,
            padding: "4px 12px",
            borderRadius: 999,
            whiteSpace: "nowrap",
            boxShadow: "0 4px 12px rgba(15,27,45,.2)",
          }}
        >
          {label}
        </div>
      )}
    </div>
  );
};

export const Avatar: React.FC<{ name: string; color: string; size?: number; style?: React.CSSProperties }> = ({ name, color, size = 40, style }) => (
  <div
    style={{
      width: size,
      height: size,
      borderRadius: "50%",
      background: color,
      color: "#fff",
      border: "3px solid #fff",
      boxSizing: "border-box",
      display: "grid",
      placeItems: "center",
      fontFamily: FONT,
      fontSize: size * 0.36,
      fontWeight: 700,
      ...style,
    }}
  >
    {name}
  </div>
);

/** Comment-mode outline around a picked/hovered element (matches review_bridge.py). */
export const Outline: React.FC<{ r: Rect; kind: "hover" | "pinned" | "done"; opacity?: number }> = ({ r, kind, opacity = 1 }) => {
  const style =
    kind === "hover"
      ? `3px solid ${C.hover}`
      : kind === "pinned"
        ? `3px dashed ${C.amber}`
        : `4px solid ${C.green}`;
  return (
    <div
      style={{
        ...abs(r.x - 6, r.y - 6, r.w + 12, r.h + 12),
        border: style,
        borderRadius: 10,
        opacity,
        background: kind === "done" ? "rgba(16,185,129,.08)" : undefined,
        zIndex: 20,
      }}
    />
  );
};

export const Pin: React.FC<{ n: number; x: number; y: number; scale?: number; opacity?: number }> = ({ n, x, y, scale = 1, opacity = 1 }) => (
  <div
    style={{
      ...abs(x - 18, y - 18, 36, 36),
      borderRadius: "50%",
      background: C.amber,
      color: C.ink,
      display: "grid",
      placeItems: "center",
      fontFamily: FONT,
      fontWeight: 800,
      fontSize: 19,
      scale: String(scale),
      opacity,
      boxShadow: "0 4px 14px rgba(245,158,11,.45)",
      border: "2px solid #fff",
      zIndex: 30,
    }}
  >
    {n}
  </div>
);

/** Floating comment bubble with a typed body. */
export const Bubble: React.FC<{
  f: number;
  x: number;
  y: number;
  from: number;
  to: number;
  who: string;
  color: string;
  body: string;
  quote?: string;
  origin: string;
}> = ({ f, x, y, from, to, who, color, body, quote, origin }) => {
  if (f < from || f > to) return null;
  const inP = prog(f, from, from + 6);
  const outP = prog(f, to - 6, to);
  const shown = Math.round(body.length * prog(f, from + 3, from + 13, (t) => t));
  return (
    <div
      style={{
        ...abs(x, y, 320),
        background: "#fff",
        borderRadius: 16,
        boxShadow: "0 18px 40px rgba(15,27,45,.18)",
        border: `1px solid ${C.line}`,
        padding: "14px 16px",
        boxSizing: "border-box",
        fontFamily: FONT,
        opacity: inP * (1 - outP),
        scale: String((0.85 + 0.15 * inP) * (1 - 0.6 * outP)),
        transformOrigin: origin,
        zIndex: 40,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
        <Avatar name={who.includes(" ") ? who.split(" ").map((w) => w[0]).join("") : who.slice(1)} color={color} size={30} style={{ border: "none" }} />
        <b style={{ fontSize: 18, color: C.ink }}>{who}</b>
        <span style={{ fontSize: 15, color: C.muted }}>방금</span>
      </div>
      {quote && (
        <div style={{ borderLeft: `3px solid ${C.amber}`, paddingLeft: 10, fontSize: 16, color: C.muted, marginBottom: 6 }}>{quote}</div>
      )}
      <div style={{ fontSize: 21, fontWeight: 500, color: C.ink, minHeight: 28 }}>
        {body.slice(0, shown)}
      </div>
    </div>
  );
};

export const Btn: React.FC<{
  x: number;
  y: number;
  w: number;
  h?: number;
  variant?: "primary" | "outline" | "amber" | "amberOutline" | "success";
  children: React.ReactNode;
  scale?: number;
  opacity?: number;
}> = ({ x, y, w, h = 48, variant = "outline", children, scale = 1, opacity = 1 }) => {
  const v: Record<string, React.CSSProperties> = {
    primary: { background: C.ink, color: "#fff", border: `1px solid ${C.ink}` },
    outline: { background: "#fff", color: C.brand, border: `1px solid ${C.line}` },
    amber: { background: C.amber, color: C.ink, border: `1px solid ${C.amber}` },
    amberOutline: { background: "#fff", color: C.ink, border: `2px solid ${C.amber}` },
    success: { background: "#ecfdf5", color: "#047857", border: "1px solid #a7f3d0" },
  };
  return (
    <div
      style={{
        ...abs(x, y, w, h),
        ...v[variant],
        borderRadius: 12,
        boxSizing: "border-box",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        gap: 8,
        fontFamily: FONT,
        fontSize: 19,
        fontWeight: 600,
        whiteSpace: "nowrap",
        scale: String(scale),
        opacity,
        boxShadow: "0 1px 2px rgba(15,27,45,.06)",
      }}
    >
      {children}
    </div>
  );
};
