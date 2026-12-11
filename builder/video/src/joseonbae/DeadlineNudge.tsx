import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, J, Marks, sequence, Stage, toFrame, Window, type Beat, type CamKey } from "./Shell";
import boxes from "../../public/shots/p2/boxes.json";

// 프로토타입 영상 2 — B조: 조선배가 마감 전에 담당자에게 DM을 보내고, 시작·마감 5분 전·종료를 채널에 알린다. 28초, 네 장면.
// Real Slack screens: the deployed 조선배 (MCP v1.3.4) in the test workspace, 2026-12-11 18:43~19:10 KST.
// The camera stays on the message pane so the sidebar (real account names) is never shown.
export const DURATION_P2 = 840;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p2/${n}.png`;
const box = (key: string, fallback: number[]) => B[key] ?? fallback;

const START = box("p2-07-warning:오늘 정할 한 가지", [670, 482, 617, 75]);
const WARN = box("p2-07-warning:종료까지", [670, 705, 697, 75]);
const END = box("p2-08-end:예정 시간이 끝났어요", [670, 705, 682, 75]);
const DONE = box("p2-08-end:내 업무 완료", [687, 817, 116, 30]);
const FINISHED = box("p2-09-done:완료", [670, 579, 283, 34]);

const CAM: CamKey[] = [
  { f: 0, x: 560, y: 300, w: 1360 },
  { f: 150, x: 560, y: 300, w: 1360 },
  { f: 174, x: 560, y: 330, w: 1360 },
  { f: 380, x: 560, y: 330, w: 1360 },
  { f: 404, x: 560, y: 285, w: 1360 },
];

const SHOTS = [
  { src: S("p2-01-proposed"), at: 0 },
  { src: S("p2-03-dm"), at: 174 },
  { src: S("p2-04-dm-replied"), at: 318 },
  { src: S("p2-07-warning"), at: 404 },
  { src: S("p2-08-end"), at: 620 },
  { src: S("p2-09-done"), at: 736 },
];

const PATH = [
  { f: 0, x: 1500, y: 950 },
  { f: 250, x: 1500, y: 950 },
  { f: 296, x: 790, y: 1036 },
  { f: 330, x: 790, y: 1036 },
  { f: 670, x: 1300, y: DONE[1] + 140 },
  { f: 712, x: DONE[0] + DONE[2] / 2, y: DONE[1] + DONE[3] / 2 },
  { f: 740, x: DONE[0] + DONE[2] / 2, y: DONE[1] + DONE[3] / 2 },
  { f: 770, x: 1500, y: DONE[1] + 200 },
];
const CLICKS = [300, 712];

// At most two boxes per scene, each held for 2~3 seconds.
const BEATS: Beat[] = [
  { r: [664, 488, 460, 40], from: 24, to: 90 },
  { r: [664, 574, 360, 122], from: 92, to: 150, color: J.blue },
  { r: [664, 790, 1220, 270], from: 196, to: 286 },
  { r: [START[0] - 6, START[1], START[2], START[3]], from: 450, to: 520 },
  { r: [WARN[0] - 6, WARN[1], WARN[2], WARN[3]], from: 530, to: 614, color: J.red },
  { r: [END[0] - 6, END[1], END[2], END[3]], from: 630, to: 700 },
  { r: [FINISHED[0], FINISHED[1], FINISHED[2], 200], from: 750, to: 840, color: J.green },
];

export const DeadlineNudge: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  const keys = PATH.map((k) => ({ f: k.f, ...toFrame(camAt(k.f, CAM), k.x, k.y) }));
  const cur = along(f, keys);
  const cursorOn = prog(f, 240, 252) * (1 - prog(f, 340, 352)) + prog(f, 656, 668) * (1 - prog(f, 776, 788));

  return (
    <Stage>
      <Caption
        f={f}
        team="B조"
        steps={[
          { at: 0, text: "대표가 '발표 자료 초안 마감'을 팀 일정에 올려요" },
          { at: 92, text: "18:51까지 응답 부탁 · 담당은 민지" },
          { at: 178, text: "18:51, 조선배가 민지에게만 DM을 보내요" },
          { at: 318, text: "답은 이 DM에만 남아요" },
          { at: 404, text: "민지가 동의해 일정이 확정되면" },
          { at: 450, text: "19:00 시작, 19:05 마감 5분 전을 알려요" },
          { at: 622, text: "19:10, 끝나면 마친 일을 물어요" },
          { at: 738, text: "완료를 누르면 일정이 닫혀요" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS, 14)}>
        <Marks f={f} cam={cam} beats={BEATS} />
      </Window>
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={Math.min(1, cursorOn)} />
      <Badge f={f} />
    </Stage>
  );
};
