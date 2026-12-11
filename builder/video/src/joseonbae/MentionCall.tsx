import React from "react";
import { useCurrentFrame } from "remotion";
import { Badge, Caption, camAt, J, Marks, sequence, Stage, Window, type Beat, type CamKey } from "./Shell";
import boxes from "../../public/shots/p0/boxes.json";

// 3초 클립 — Slack 팀 채널에서 @joseonbae를 불러 조선배를 맞이하는 장면.
// Real screens: test workspace #agent-study, 2026-12-11 20:10 KST. The sender's real name is blurred at capture.
export const DURATION_P0 = 90;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p0/${n}.png`;

const CAM: CamKey[] = [
  { f: 0, x: 180, y: 80, w: 1740 },
  { f: 10, x: 180, y: 80, w: 1740 },
  { f: 26, x: 560, y: 420, w: 1360 },
  { f: 50, x: 560, y: 420, w: 1360 },
  { f: 64, x: 560, y: 230, w: 1360 },
];

const SHOTS = [
  { src: S("01-empty"), at: 0 },
  { src: S("02-autocomplete"), at: 10 },
  { src: S("03-mention"), at: 38 },
  { src: S("05-reply"), at: 52 },
];

const BEATS: Beat[] = [
  { r: [B.option[0], B.option[1], 330, B.option[3]], from: 12, to: 50, pad: 6 },
  { r: [600, 420, 1300, 430], from: 64, to: 110, color: J.purple, pad: 6 },
];

export const MentionCall: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  return (
    <Stage>
      <Caption
        f={f}
        team="팀 채널"
        steps={[
          { at: 0, text: "@joseonbae 하고 조선배를 불러요" },
          { at: 56, text: "조선배가 바로 답해요" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS, 6)}>
        <Marks f={f} cam={cam} beats={BEATS} />
      </Window>
      <Badge f={f} />
    </Stage>
  );
};
