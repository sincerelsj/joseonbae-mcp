import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, center, J, Marks, sequence, Stage, toFrame, Window, type Beat, type CamKey } from "./Shell";
import boxes from "../../public/shots/p1/boxes.json";

// 프로토타입 영상 1 — A조: 조선배가 역할 설문으로 업무량을 맞춘다. 20초.
// Real screens from the local 팀방 (가상 4인 팀: 하늘·윤·여름·해솔).
export const DURATION_P1 = 600;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p1/${n}.png`;
const FIELD_STEP = [125, 175, 225, 275]; // each survey answer gets 50 frames
const labelAndField = (k: string) => [B[k][0], B[k][1] - 36, B[k][2], B[k][3] + 36];
const person = (k: string) => [B[k][0], B[k][1] - 30, 640, 84];

const CAM: CamKey[] = [
  { f: 0, x: 380, y: 150, w: 960 },
  { f: 72, x: 380, y: 150, w: 960 },
  { f: 82, x: 0, y: 0, w: 1920 },
  { f: 96, x: 0, y: 0, w: 1920 },
  { f: 106, x: 380, y: 200, w: 960 },
  { f: 118, x: 380, y: 200, w: 960 },
  { f: 128, x: 380, y: 268, w: 960 },
  { f: 322, x: 380, y: 268, w: 960 },
  { f: 334, x: 380, y: 420, w: 960 },
  { f: 380, x: 380, y: 420, w: 960 },
  { f: 390, x: 380, y: 240, w: 1000 },
  { f: 450, x: 380, y: 240, w: 1000 },
  { f: 460, x: 380, y: 200, w: 1150 },
  { f: 600, x: 380, y: 200, w: 1150 },
];

const SHOTS = [
  { src: S("01-room-owner"), at: 0 },
  { src: S("02-room-yoon"), at: 82 },
  { src: S("03-survey-empty"), at: 118 },
  { src: S("04-survey-1"), at: FIELD_STEP[0] + 22 },
  { src: S("04-survey-2"), at: FIELD_STEP[1] + 22 },
  { src: S("04-survey-3"), at: FIELD_STEP[2] + 22 },
  { src: S("04-survey-4"), at: FIELD_STEP[3] + 22 },
  { src: S("05-survey-shared"), at: 330 },
  { src: S("06-roles-owner"), at: 390 },
  { src: S("07-plan-owner"), at: 460 },
  { src: S("08-workload"), at: 496 },
];

const at = (k: string, dx = 0) => ({ x: B[k][0] + (dx || B[k][2] / 2), y: center(B[k]).y });
const PATH = [
  { f: 0, x: 1250, y: 650 },
  { f: 40, x: 1250, y: 650 },
  { f: 62, ...at("owner_roles_btn") },
  { f: 100, ...at("yoon_roles_btn") },
  { f: 112, ...at("yoon_roles_btn") },
  ...FIELD_STEP.flatMap((s, i) => [
    { f: s + 12, ...at(`field${i + 1}`, 140) },
    { f: s + 34, ...at(`field${i + 1}`, 140) },
  ]),
  { f: 312, ...at("share_btn") },
  { f: 330, ...at("share_btn") },
  { f: 470, x: 900, y: 520 },
  { f: 488, ...at("workload_tab") },
  { f: 500, ...at("workload_tab") },
];
const CLICKS = [62, 112, ...FIELD_STEP.map((s) => s + 14), 312, 488];

const BEATS: Beat[] = [
  { r: [B.members_line[0], B.members_line[1], 150, B.members_line[3]], from: 8, to: 40, pad: 8 },
  { r: B.owner_roles_btn, from: 44, to: 72 },
  { r: [B.who_select[0] - 8, B.who_select[1], B.who_select[2] + 16, B.who_select[3]], from: 82, to: 100, color: J.blue },
  ...FIELD_STEP.map((s, i) => ({ r: labelAndField(`field${i + 1}`), from: s, to: s + 48 })),
  { r: [B.shared_line[0], B.shared_line[1] - 26, 480, 84], from: 336, to: 378, color: J.green },
  { r: person("r_yoon"), from: 392, to: 410 },
  { r: person("r_haneul"), from: 406, to: 424 },
  { r: person("r_summer"), from: 420, to: 438 },
  { r: person("r_haesol"), from: 434, to: 450 },
  { r: [B.plan_row1[0] - 4, B.plan_row1[1] - 8, 1040, 220], from: 458, to: 484 },
  { r: [B.w_haneul[0] - 10, B.w_haneul[1] - 6, 280, 240], from: 540, to: 566, color: J.blue },
  { r: [433, 588, 200, 28], from: 568, to: 600, color: J.purple, pad: 8 },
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
  const reveal = prog(f, 506, 540);
  const cursorOn = 1 - prog(f, 330, 340) + prog(f, 462, 470);

  return (
    <Stage>
      <Caption
        f={f}
        team="A조"
        steps={[
          { at: 0, text: "하늘·윤·여름·해솔, 네 명의 팀방" },
          { at: 40, text: "조선배가 팀원마다 역할 설문을 열어요" },
          { at: 78, text: "윤의 화면에서 설문을 작성해요" },
          { at: FIELD_STEP[0], text: "잘해 본 일 → 그림·콘티" },
          { at: FIELD_STEP[1], text: "맡고 싶은 일 → 웹툰 원화" },
          { at: FIELD_STEP[2], text: "부담스러운 일 → 발표" },
          { at: FIELD_STEP[3], text: "쓸 수 있는 시간 → 240분" },
          { at: 326, text: "공유하면 팀에는 요약만 보여요" },
          { at: 384, text: "대표 화면에 네 명의 설문이 모여요" },
          { at: 454, text: "조선배가 업무마다 담당과 마감을 잡아요" },
          { at: 500, text: "가용 시간에 맞춰 업무량을 나눠요" },
          { at: 566, text: "한 사람에게 몰리지 않게 · 최대 27%" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS, 10)}>
        {f >= 496 &&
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
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={Math.min(1, cursorOn) * (1 - prog(f, 500, 508))} />
      <Badge f={f} />
    </Stage>
  );
};
