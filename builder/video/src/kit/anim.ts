import { Easing, interpolate } from "remotion";

export const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);
export const backOut = Easing.bezier(0.34, 1.56, 0.64, 1);

/** 0→1 progress between frames a and b (clamped). */
export const prog = (f: number, a: number, b: number, easing = easeOut) =>
  interpolate(f, [a, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

export const mix = (p: number, a: number, b: number) => a + (b - a) * p;

export type Key = { f: number; x: number; y: number };

/** Position along keyframes with a slight arc, like a real hand moving a mouse. */
export const along = (f: number, keys: Key[]) => {
  if (f <= keys[0].f) return { x: keys[0].x, y: keys[0].y };
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i];
    const b = keys[i + 1];
    if (f <= b.f) {
      const p = easeInOut((f - a.f) / (b.f - a.f));
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const d = Math.hypot(dx, dy) || 1;
      const bow = Math.sin(Math.PI * p) * Math.min(50, d * 0.1);
      return { x: a.x + dx * p - (dy / d) * bow, y: a.y + dy * p + (dx / d) * bow };
    }
  }
  const l = keys[keys.length - 1];
  return { x: l.x, y: l.y };
};

/** Linear (non-eased) position — used while dragging a text selection. */
export const linear = (f: number, a: number, b: number) =>
  interpolate(f, [a, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

export type Rect = { x: number; y: number; w: number; h: number };
export const inside = (p: { x: number; y: number }, r: Rect) =>
  p.x >= r.x && p.x <= r.x + r.w && p.y >= r.y && p.y <= r.y + r.h;
