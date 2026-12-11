import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, center, J, Marks, sequence, Stage, toFrame, Window, type Beat, type CamKey } from "./Shell";
import boxes from "../../public/shots/p3/boxes.json";

// 프로토타입 영상 3 — C조: 조선배가 팀원들의 중간 결과물을 모아 어긋난 곳을 알려 준다. 20초.
// Real screens from the local 팀방 '작업 통합 점검' (가상 4인 팀: 윤 콘티 3번, 여름 편집 7번).
export const DURATION_P3 = 600;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p3/${n}.png`;
// Shots taken right after sharing have a toast at the top that pushes the page down.
const SHIFT = B.a_version[1] - B.i_version[1];
const F1 = "02-yoon-share-v1";
const F2 = "04-summer-share";
const F3 = "06-yoon-share-v2";

const CAM: CamKey[] = [
  { f: 0, x: 400, y: 580, w: 960 },
  { f: 70, x: 400, y: 580, w: 960 },
  { f: 82, x: 400, y: 640, w: 960 },
  { f: 128, x: 400, y: 640, w: 960 },
  { f: 140, x: 400, y: 800, w: 960 },
  { f: 170, x: 400, y: 800, w: 960 },
  { f: 178, x: 400, y: 600 + SHIFT, w: 960 },
  { f: 214, x: 400, y: 600 + SHIFT, w: 960 },
  { f: 224, x: 380, y: 940, w: 1150 },
  { f: 326, x: 380, y: 940, w: 1150 },
  { f: 334, x: 400, y: 600 + SHIFT, w: 960 },
  { f: 380, x: 400, y: 600 + SHIFT, w: 960 },
  { f: 390, x: 380, y: 980, w: 1150 },
  { f: 446, x: 380, y: 980, w: 1150 },
  { f: 456, x: 400, y: 600, w: 960 },
  { f: 551, x: 400, y: 600, w: 960 },
  { f: 552, x: 400, y: 600 + SHIFT, w: 960 },
];

const SHOTS = [
  { src: S("01-yoon-panel"), at: 0 },
  { src: S(F1), at: 82 },
  { src: S("03-yoon-shared"), at: 178 },
  { src: S(F2), at: 224 },
  { src: S("05-summer-shared"), at: 334 },
  { src: S(F3), at: 390 },
  { src: S("07-summer-issues"), at: 456 },
  { src: S("09-accepted"), at: 552 },
];

const at = (k: string, dx?: number) => ({ x: dx === undefined ? center(B[k]).x : B[k][0] + dx, y: center(B[k]).y });
const PATH = [
  { f: 0, x: 1200, y: 1000 },
  { f: 50, x: 1200, y: 1000 },
  { f: 70, ...at("p1_share3", 260) },
  { f: 92, ...at(`${F1}_summary_field`, 300) },
  { f: 132, ...at(`${F1}_submit`) },
  { f: 160, ...at(`${F1}_submit`) },
  { f: 240, ...at(`${F2}_summary_field`, 300) },
  { f: 270, ...at(`${F2}_seconds`, 120) },
  { f: 292, ...at(`${F2}_sources`, 120) },
  { f: 318, ...at(`${F2}_submit`) },
  { f: 326, ...at(`${F2}_submit`) },
  { f: 400, ...at(`${F3}_summary_field`, 300) },
  { f: 436, ...at(`${F3}_submit`) },
  { f: 446, ...at(`${F3}_submit`) },
  { f: 524, x: 1100, y: 900 },
  { f: 544, ...at("i_accept") },
  { f: 552, ...at("i_accept") },
  { f: 572, x: center(B.i_accept).x + 260, y: center(B.i_accept).y + 130 },
];
const CLICKS = [70, 132, 318, 436, 544];

const toast = (r: number[]) => [r[0], r[1] + SHIFT, r[2], r[3]];
const BEATS: Beat[] = [
  { r: [B.p1_summary[0], B.p1_summary[1], 420, B.p1_summary[3]], from: 10, to: 56, pad: 8 },
  { r: [B[`${F1}_summary_field`][0], B[`${F1}_summary_field`][1] - 34, B[`${F1}_summary_field`][2], B[`${F1}_summary_field`][3] + 34], from: 92, to: 128 },
  { r: toast([B.p1_summary[0], B.p1_summary[1], 420, B.p1_summary[3]]), from: 180, to: 214, color: J.green, pad: 8 },
  { r: [B[`${F2}_summary_field`][0], B[`${F2}_summary_field`][1] - 34, B[`${F2}_summary_field`][2], B[`${F2}_summary_field`][3] + 34], from: 228, to: 262 },
  { r: [B[`${F2}_seconds`][0], B[`${F2}_seconds`][1] - 34, 400, B[`${F2}_seconds`][3] + 34], from: 262, to: 288 },
  { r: [B[`${F2}_sources`][0], B[`${F2}_sources`][1] - 34, 400, B[`${F2}_sources`][3] + 60], from: 286, to: 316 },
  { r: [B.s5_duration[0], B.s5_duration[1] - 4, 360, 36], from: 338, to: 380, color: J.red, pad: 8 },
  { r: [B[`${F3}_summary_field`][0], B[`${F3}_summary_field`][1] - 34, B[`${F3}_summary_field`][2], B[`${F3}_summary_field`][3] + 34], from: 392, to: 432 },
  { r: [B.i_summary[0], B.i_summary[1], 420, B.i_summary[3]], from: 458, to: 478, pad: 8 },
  { r: [440, 686, 300, 40], from: 478, to: 506, color: J.red },
  { r: [440, 738, 650, 40], from: 494, to: 512 },
  { r: [440, 964, 360, 40], from: 512, to: 538, color: J.red },
  { r: [440, B.a_progress[1] - SHIFT - 8, 150, 40], from: 562, to: 600, color: J.green, pad: 8 },
];

export const MergeCheck: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  const keys = PATH.map((k) => ({ f: k.f, ...toFrame(camAt(k.f, CAM), k.x, k.y) }));
  const cur = along(f, keys);
  // Issue marks are drawn in 07 coordinates; after the accept toast the page (and camera) shifts.
  const markCam = f >= 552 ? { ...cam, y: cam.y - SHIFT } : cam;
  const cursorOn = 1 - prog(f, 160, 168) + prog(f, 226, 234) - prog(f, 446, 454) + prog(f, 516, 524);

  return (
    <Stage>
      <Caption
        f={f}
        team="C조"
        steps={[
          { at: 0, text: "각자 맡은 작업을 조선배의 통합 점검에 공유해요" },
          { at: 72, text: "윤: 3번 웹툰 콘티 v1을 공유" },
          { at: 176, text: "담당자 4명 중 1명이 공유했어요" },
          { at: 222, text: "여름: 콘티 v1을 보고 만든 7번 편집본" },
          { at: 262, text: "영상 길이 320초" },
          { at: 286, text: "참고한 버전: 3번 v1" },
          { at: 332, text: "조선배가 바로 '제출 조건 5분 초과'를 알려요" },
          { at: 388, text: "그사이 윤은 콘티를 v2로 고쳐 다시 공유" },
          { at: 454, text: "조선배가 어긋난 곳 2건을 찾아요" },
          { at: 478, text: "7번 편집본이 옛 콘티(v1) 기준이에요" },
          { at: 512, text: "320초 영상도 5분을 넘어요" },
          { at: 540, text: "여름이 조율안을 수락 · 윤의 확인을 기다려요" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS, 8)}>
        <Marks f={f} cam={f >= 452 ? markCam : cam} beats={BEATS} />
      </Window>
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={Math.max(0, Math.min(1, cursorOn))} />
      <Badge f={f} />
    </Stage>
  );
};
