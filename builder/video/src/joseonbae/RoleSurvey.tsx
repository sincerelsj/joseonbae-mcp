import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, center, J, Marks, sequence, Stage, toFrame, Window, type Beat, type CamKey } from "./Shell";
import boxes from "../../public/shots/p1/boxes.json";

// 프로토타입 영상 1 — A조: 조선배가 역할 설문으로 업무량을 맞춘다. 27초, 네 장면.
// Real screens from the local 팀방 (가상 4인 팀: 하늘·윤·여름·해솔).
export const DURATION_P1 = 810;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p1/${n}.png`;
const FIELD_AT = [130, 190, 250, 310]; // a click per answer, 2초 간격

const CAM: CamKey[] = [
  { f: 0, x: 380, y: 150, w: 960 },
  { f: 96, x: 380, y: 150, w: 960 },
  { f: 120, x: 380, y: 268, w: 960 },
  { f: 420, x: 380, y: 268, w: 960 },
  { f: 444, x: 380, y: 240, w: 1000 },
  { f: 590, x: 380, y: 240, w: 1000 },
  { f: 614, x: 380, y: 200, w: 1150 },
];

const SHOTS = [
  { src: S("01-room-owner"), at: 0 },
  { src: S("03-survey-empty"), at: 120 },
  ...FIELD_AT.map((f, i) => ({ src: S(`04-survey-${i + 1}`), at: f + 20 })),
  { src: S("06-roles-owner"), at: 444 },
  { src: S("08-workload"), at: 614 },
];

const at = (k: string, dx?: number) => ({ x: dx === undefined ? center(B[k]).x : B[k][0] + dx, y: center(B[k]).y });
const PATH = [
  { f: 0, x: 1250, y: 650 },
  { f: 50, x: 1250, y: 650 },
  { f: 84, ...at("owner_roles_btn") },
  { f: 104, ...at("owner_roles_btn") },
  ...FIELD_AT.flatMap((f, i) => [
    { f: f - 4, ...at(`field${i + 1}`, 140) },
    { f: f + 30, ...at(`field${i + 1}`, 140) },
  ]),
  { f: 380, ...at("share_btn") },
  { f: 410, ...at("share_btn") },
];
const CLICKS = [84, ...FIELD_AT, 380];

// At most two boxes per scene, each held for 2~3 seconds.
const BEATS: Beat[] = [
  { r: B.owner_roles_btn, from: 40, to: 112 },
  { r: [433, 340, 660, 400], from: 470, to: 584 },
  { r: [B.w_haneul[0] - 10, B.w_haneul[1] - 6, 280, 240], from: 690, to: 760, color: J.blue },
  { r: [433, 588, 200, 28], from: 764, to: 810, color: J.purple, pad: 8 },
];

// Workload bars (screenshot pixels): blue fill ends.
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
  const reveal = prog(f, 630, 680);

  return (
    <Stage>
      <Caption
        f={f}
        team="A조"
        steps={[
          { at: 0, text: "조선배가 팀원마다 역할 설문을 열어요" },
          { at: 120, text: "잘하는 일 · 부담되는 일 · 쓸 수 있는 시간" },
          { at: 444, text: "대표 화면에 네 명의 설문이 모여요" },
          { at: 614, text: "가용 시간에 맞춰 업무량을 나눠요" },
          { at: 760, text: "한 사람에게 몰리지 않게 · 최대 27%" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS, 14)}>
        {f >= 614 &&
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
        <Marks f={f} cam={cam} beats={BEATS} />
      </Window>
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={1 - prog(f, 412, 424)} />
      <Badge f={f} />
    </Stage>
  );
};
