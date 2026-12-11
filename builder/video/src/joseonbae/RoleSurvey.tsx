import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, center, J, Mark, rectToFrame, sequence, Stage, toFrame, Window, type CamKey } from "./Shell";
import boxes from "../../public/shots/p1/boxes.json";

// 프로토타입 영상 1 — A조: 조선배가 역할 설문으로 업무량을 맞춘다. Real screens from the local 팀방 (가상 4인 팀).
export const DURATION_P1 = 300;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p1/${n}.png`;

const CAM: CamKey[] = [
  { f: 0, x: 360, y: 120, w: 1000 },
  { f: 34, x: 360, y: 120, w: 1000 },
  { f: 48, x: 380, y: 268, w: 960 },
  { f: 172, x: 380, y: 268, w: 960 },
  { f: 186, x: 380, y: 240, w: 1000 },
  { f: 214, x: 380, y: 240, w: 1000 },
  { f: 226, x: 380, y: 210, w: 1150 },
];

const SHOTS = [
  { src: S("02-room-yoon"), at: 0 },
  { src: S("03-survey-empty"), at: 38 },
  { src: S("04-survey-1"), at: 62 },
  { src: S("04-survey-2"), at: 88 },
  { src: S("04-survey-3"), at: 114 },
  { src: S("04-survey-4"), at: 140 },
  { src: S("05-survey-shared"), at: 166 },
  { src: S("06-roles-owner"), at: 182 },
  { src: S("08-workload"), at: 216 },
];

// Cursor path in screenshot pixels; converted with the camera at each key's frame.
const PATH = [
  { f: 0, ...center([1250, 700, 0, 0]) },
  { f: 26, ...center(B.yoon_roles_btn) },
  { f: 40, ...center(B.yoon_roles_btn) },
  { f: 54, x: B.field1[0] + 120, y: center(B.field1).y },
  { f: 80, x: B.field2[0] + 120, y: center(B.field2).y },
  { f: 106, x: B.field3[0] + 120, y: center(B.field3).y },
  { f: 132, x: B.field4[0] + 120, y: center(B.field4).y },
  { f: 158, ...center(B.share_btn) },
  { f: 175, ...center(B.share_btn) },
];
const CLICKS = [26, 54, 80, 106, 132, 158];

// Workload bars (screenshot pixels): blue fill ends and track end.
const BARS = [
  { y: 383, end: 700 },
  { y: 444, end: 713 },
  { y: 506, end: 700 },
  { y: 567, end: 654 },
];

export const RoleSurvey: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  const keys = PATH.map((k) => ({ f: k.f, ...toFrame(camAt(k.f, CAM), k.x, k.y) }));
  const cur = along(f, keys);
  const s = 1520 / cam.w;

  const reveal = prog(f, 230, 262);
  const barsMark = prog(f, 264, 272) * (1 - prog(f, 284, 290));
  const ratioMark = prog(f, 286, 292);

  return (
    <Stage>
      <Caption
        f={f}
        team="A조"
        steps={[
          { at: 0, text: "조선배가 팀원마다 역할 설문을 열어요" },
          { at: 44, text: "잘하는 일 · 부담되는 일 · 쓸 수 있는 시간" },
          { at: 180, text: "네 명의 설문이 한곳에 모여요" },
          { at: 220, text: "업무가 모두에게 고르게 돌아가요" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS)}>
        {f >= 216 &&
          BARS.map((b) => {
            const left = toFrame(cam, 433 + (b.end - 433) * reveal, b.y);
            const right = toFrame(cam, b.end + 1, b.y);
            return (
              <div
                key={b.y}
                style={{ position: "absolute", left: left.x, top: left.y, width: Math.max(0, right.x - left.x), height: 7 * s, background: "#e7e9ee", borderRadius: 4 }}
              />
            );
          })}
        <Mark r={rectToFrame(cam, [433, 345, 1037, 232])} opacity={barsMark} />
        <Mark r={rectToFrame(cam, [433, 588, 200, 28])} opacity={ratioMark} color={J.blue} pad={8} />
      </Window>
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={1 - prog(f, 176, 186)} />
      <Badge f={f} />
    </Stage>
  );
};
