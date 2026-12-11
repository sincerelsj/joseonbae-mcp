import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, J, Marks, sequence, Stage, toFrame, Window, type Beat, type CamKey } from "./Shell";
import boxes from "../../public/shots/p2/boxes.json";

// 프로토타입 영상 2 — B조: 조선배가 마감 전에 담당자에게 DM을 보내고, 시작·마감 5분 전·종료를 채널에 알린다. 20초.
// Real Slack screens: the deployed 조선배 (MCP v1.3.4) in the test workspace, 2026-12-11 18:43~19:10 KST.
// The camera stays on the message pane so the sidebar (real account names) is never shown.
export const DURATION_P2 = 600;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p2/${n}.png`;
const box = (key: string, fallback: number[]) => B[key] ?? fallback;

const START = box("p2-06-start:오늘 정할 한 가지", [670, 705, 617, 75]);
const WARN = box("p2-07-warning:종료까지", [670, 705, 697, 75]);
const END = box("p2-08-end:예정 시간이 끝났어요", [670, 705, 682, 75]);
const DONE = box("p2-08-end:내 업무 완료", [687, 817, 116, 30]);
const FINISHED = box("p2-09-done:완료", [670, 579, 283, 34]);

// Card lines in p2-01-proposed (y of each 42px line) and p2-05-agreed.
const line = (y: number, w: number) => [664, y - 13, w, 38];

const CAM: CamKey[] = [
  { f: 0, x: 560, y: 300, w: 1360 },
  { f: 130, x: 560, y: 300, w: 1360 },
  { f: 142, x: 560, y: 330, w: 1360 },
  { f: 260, x: 560, y: 330, w: 1360 },
  { f: 272, x: 560, y: 300, w: 1360 },
  { f: 300, x: 560, y: 300, w: 1360 },
  { f: 310, x: 560, y: 150, w: 1360 },
  { f: 350, x: 560, y: 150, w: 1360 },
  { f: 362, x: 560, y: 285, w: 1360 },
  { f: 600, x: 560, y: 285, w: 1360 },
];

const SHOTS = [
  { src: S("p2-01-proposed"), at: 0 },
  { src: S("p2-03-dm"), at: 142 },
  { src: S("p2-04-dm-replied"), at: 222 },
  { src: S("p2-01-proposed"), at: 272 },
  { src: S("p2-05-agreed"), at: 310 },
  { src: S("p2-06-start"), at: 362 },
  { src: S("p2-07-warning"), at: 414 },
  { src: S("p2-08-end"), at: 478 },
  { src: S("p2-09-done"), at: 548 },
];

const PATH = [
  { f: 0, x: 1500, y: 950 },
  { f: 176, x: 1500, y: 950 },
  { f: 204, x: 790, y: 1036 },
  { f: 220, x: 790, y: 1036 },
  { f: 266, x: 1300, y: 900 },
  { f: 294, x: 777, y: 750 },
  { f: 304, x: 777, y: 750 },
  { f: 520, x: 1300, y: DONE[1] + 140 },
  { f: 538, x: DONE[0] + DONE[2] / 2, y: DONE[1] + DONE[3] / 2 },
  { f: 552, x: DONE[0] + DONE[2] / 2, y: DONE[1] + DONE[3] / 2 },
  { f: 572, x: 1500, y: DONE[1] + 200 },
];
const CLICKS = [204, 294, 538];

const BEATS: Beat[] = [
  { r: line(430, 330), from: 8, to: 46 },
  { r: line(472, 400), from: 46, to: 76 },
  { r: line(514, 450), from: 76, to: 104 },
  { r: [664, 594, 300, 82], from: 104, to: 130, color: J.blue },
  { r: [664, 552, 160, 40], from: 112, to: 130, color: J.red },
  { r: [664, 836, 260, 40], from: 144, to: 172 },
  { r: [664, 878, 1220, 96], from: 172, to: 200 },
  { r: [664, 976, 620, 40], from: 226, to: 258, color: J.green },
  { r: [664, 338, 330, 40], from: 312, to: 336, color: J.green },
  { r: [664, 464, 160, 40], from: 326, to: 350, color: J.green },
  { r: [START[0] - 6, START[1], START[2], START[3]], from: 362, to: 410 },
  { r: [WARN[0] - 6, WARN[1], WARN[2], WARN[3]], from: 422, to: 474, color: J.red },
  { r: [END[0] - 6, END[1], END[2], END[3]], from: 486, to: 528 },
  { r: FINISHED, from: 556, to: 600, color: J.green },
  { r: [670, 744, 220, 36], from: 568, to: 600, color: J.green, pad: 6 },
];

export const DeadlineNudge: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  const keys = PATH.map((k) => ({ f: k.f, ...toFrame(camAt(k.f, CAM), k.x, k.y) }));
  const cur = along(f, keys);
  const cursorOn = prog(f, 172, 180) * (1 - prog(f, 306, 314)) + prog(f, 512, 520) * (1 - prog(f, 574, 582));

  return (
    <Stage>
      <Caption
        f={f}
        team="B조"
        steps={[
          { at: 0, text: "대표가 '발표 자료 초안 마감'을 팀 일정에 올려요" },
          { at: 46, text: "19:00~19:10, 담당은 민지" },
          { at: 76, text: "시작·마감 5분 전·종료 때 채널에 알려 줘요" },
          { at: 104, text: "18:51까지 응답 부탁 · 아직 동의 0명" },
          { at: 136, text: "18:51, 조선배가 민지에게만 DM을 보내요" },
          { at: 172, text: "시간이 맞는지, 도움이 필요한지 물어요" },
          { at: 224, text: "답은 이 DM에만 남아요" },
          { at: 266, text: "민지가 팀 일정에 동의하면" },
          { at: 306, text: "일정이 확정돼요 · 동의 1/1명" },
          { at: 356, text: "19:00, 시작을 채널에 알려요" },
          { at: 416, text: "19:05, 마감 5분 전 남은 시간을 알려요" },
          { at: 480, text: "19:10, 끝나면 마친 일을 물어요" },
          { at: 540, text: "민지가 완료를 누르면 일정이 닫혀요" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS, 5)}>
        <Marks f={f} cam={cam} beats={BEATS} />
      </Window>
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={Math.min(1, cursorOn)} />
      <Badge f={f} />
    </Stage>
  );
};
