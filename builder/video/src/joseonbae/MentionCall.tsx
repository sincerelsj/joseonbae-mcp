import React from "react";
import { useCurrentFrame } from "remotion";
import { Badge, Caption, camAt, J, Marks, sequence, Stage, Window, type Beat, type CamKey } from "./Shell";
import boxes from "../../public/shots/p0b/boxes.json";

// 3초 클립 — Slack 팀 채팅방(#팀플-a조)에 조선배를 초대하는 장면만 보여 준다.
// Real screens: test workspace, 2026-12-11 20:18 KST. Slack's own system line
// "joseonbae was added to #팀플-a조 by …" is the focus; the inviter's real name is blurred at capture.
export const DURATION_P0 = 90;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p0b/${n}.png`;
const ADDED = [655, B.joined[1] + 12, 720, 40];

const CAM: CamKey[] = [
  { f: 0, x: 180, y: 60, w: 1740 },
  { f: 8, x: 180, y: 60, w: 1740 },
  { f: 24, x: 560, y: 420, w: 1360 },
  { f: 46, x: 560, y: 420, w: 1360 },
  { f: 62, x: 520, y: ADDED[1] - 250, w: 1100 },
];

const SHOTS = [
  { src: S("01-channel"), at: 0 },
  { src: S("02-autocomplete"), at: 6 },
  { src: S("03-command"), at: 34 },
  { src: S("05-joined"), at: 48 },
];

const BEATS: Beat[] = [
  { r: B.option, from: 12, to: 40, pad: 6 },
  { r: ADDED, from: 58, to: 120, color: J.purple, pad: 10, dim: 0.55 },
];

export const MentionCall: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  return (
    <Stage>
      <Caption
        f={f}
        team="팀 채팅방"
        steps={[
          { at: 0, text: "/invite @joseonbae" },
          { at: 52, text: "조선배가 팀 채팅방에 초대됐어요" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS, 6)}>
        <Marks f={f} cam={cam} beats={BEATS} />
      </Window>
      <Badge f={f} />
    </Stage>
  );
};
