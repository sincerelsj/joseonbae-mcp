import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

export const FONT = "Pretendard";

export const fontsReady = Promise.all(
  (
    [
      ["Regular", "400"],
      ["Medium", "500"],
      ["SemiBold", "600"],
      ["Bold", "700"],
      ["ExtraBold", "800"],
    ] as const
  ).map(([name, weight]) =>
    loadFont({ family: FONT, url: staticFile(`fonts/Pretendard-${name}.woff2`), weight }),
  ),
);

// Mirrors frontend/tailwind.config.ts + review_bridge.py outline colors.
export const C = {
  brand: "#1763ff",
  ink: "#0f1b2d",
  slate: "#475569",
  muted: "#64748b",
  line: "#e3e8f0",
  bg: "#f7f9fc",
  side: "#f1f5fb",
  hover: "#2563eb",
  amber: "#f59e0b",
  green: "#10b981",
  jiwon: "#8b5cf6",
  sumin: "#10b981",
  hyunwoo: "#f97316",
};
