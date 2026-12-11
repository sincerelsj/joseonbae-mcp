import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, J, Mark, rectToFrame, sequence, Stage, toFrame, Window, type CamKey } from "./Shell";
import boxes from "../../public/shots/p2/boxes.json";

// 프로토타입 영상 2 — B조: 조선배가 마감 전에 나에게 DM을 보내고, 마감 5분 전 채널에 남은 시간을 알린다.
// Real Slack screens: the deployed 조선배 (MCP v1.3.4) in the test workspace, 2026-12-11 18:43~19:10 KST.
// The camera stays on the message pane so the sidebar (real account names) is never shown.
export const DURATION_P2 = 300;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p2/${n}.png`;
const box = (key: string, fallback: number[]) => B[key] ?? fallback;

const START = box("p2-06-start:오늘 정할 한 가지", [670, 900, 700, 34]);
const WARN = box("p2-07-warning:종료까지", [670, 900, 700, 34]);
const DONE = box("p2-08-end:내 업무 완료", [670, 960, 120, 34]);

const CAM: CamKey[] = [
  { f: 0, x: 560, y: 300, w: 1360 },
  { f: 62, x: 560, y: 300, w: 1360 },
  { f: 74, x: 560, y: 330, w: 1360 },
  { f: 150, x: 560, y: 330, w: 1360 },
  { f: 160, x: 560, y: 150, w: 1360 },
  { f: 178, x: 560, y: 150, w: 1360 },
  { f: 190, x: 560, y: Math.max(0, Math.min(509, START[1] - 420)), w: 1360 },
  { f: 208, x: 560, y: Math.max(0, Math.min(509, START[1] - 420)), w: 1360 },
  { f: 218, x: 560, y: Math.max(0, Math.min(509, WARN[1] - 420)), w: 1360 },
  { f: 256, x: 560, y: Math.max(0, Math.min(509, WARN[1] - 420)), w: 1360 },
  { f: 266, x: 560, y: Math.max(0, Math.min(509, DONE[1] - 470)), w: 1360 },
];

const SHOTS = [
  { src: S("p2-01-proposed"), at: 0 },
  { src: S("p2-03-dm"), at: 66 },
  { src: S("p2-04-dm-replied"), at: 132 },
  { src: S("p2-05-agreed"), at: 154 },
  { src: S("p2-06-start"), at: 184 },
  { src: S("p2-07-warning"), at: 212 },
  { src: S("p2-08-end"), at: 258 },
  { src: S("p2-09-done"), at: 276 },
];

const PATH = [
  { f: 0, x: 1500, y: 900 },
  { f: 100, x: 1500, y: 900 },
  { f: 124, x: 790, y: 1036 },
  { f: 140, x: 790, y: 1036 },
  { f: 256, x: 1300, y: DONE[1] + 140 },
  { f: 270, x: DONE[0] + DONE[2] / 2, y: DONE[1] + DONE[3] / 2 },
  { f: 276, x: DONE[0] + DONE[2] / 2, y: DONE[1] + DONE[3] / 2 },
  { f: 292, x: 1500, y: DONE[1] + 200 },
];
const CLICKS = [124, 270];
const FINISHED = box("p2-09-done:완료", [670, 579, 283, 34]);

export const DeadlineNudge: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  const keys = PATH.map((k) => ({ f: k.f, ...toFrame(camAt(k.f, CAM), k.x, k.y) }));
  const cur = along(f, keys);
  const cursorOn = prog(f, 96, 104) * (1 - prog(f, 142, 150)) + prog(f, 250, 258);

  return (
    <Stage>
      <Caption
        f={f}
        team="B조"
        steps={[
          { at: 0, text: "발표 자료 초안 마감을 팀 일정에 올렸어요" },
          { at: 68, text: "응답이 없자 조선배가 나에게만 DM을 보내요" },
          { at: 156, text: "모두 동의하면 일정이 확정돼요" },
          { at: 186, text: "19:00이 되자 채널에 시작을 알려요" },
          { at: 214, text: "마감 5분 전, 남은 시간을 채널에 알려요" },
          { at: 262, text: "끝나면 바로 완료를 표시해요" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS, 4)}>
        <Mark r={rectToFrame(cam, [664, 504, 450, 40])} opacity={prog(f, 22, 30) * (1 - prog(f, 56, 62))} />
        <Mark r={rectToFrame(cam, [664, 790, 1220, 270])} opacity={prog(f, 80, 88) * (1 - prog(f, 116, 122))} color={J.purple} pad={6} />
        <Mark r={rectToFrame(cam, [664, 338, 300, 40])} opacity={prog(f, 162, 170) * (1 - prog(f, 180, 184))} color={J.green} pad={8} />
        <Mark r={rectToFrame(cam, WARN)} opacity={prog(f, 222, 230) * (1 - prog(f, 252, 258))} color={J.red} pad={8} />
        <Mark r={rectToFrame(cam, FINISHED)} opacity={prog(f, 280, 288)} color={J.green} pad={8} />
      </Window>
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={Math.min(1, cursorOn)} />
      <Badge f={f} />
    </Stage>
  );
};
