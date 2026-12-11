import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, center, J, Marks, sequence, Stage, toFrame, Window, type Beat, type CamKey } from "./Shell";
import boxes from "../../public/shots/p3/boxes.json";

// 프로토타입 영상 3 — C조: 조선배가 팀원들의 중간 결과물을 모아 어긋난 곳을 알려 준다. 28초, 네 장면.
// Real screens from the local 팀방 '작업 통합 점검' (가상 4인 팀: 윤 콘티 3번, 여름 편집 7번).
export const DURATION_P3 = 840;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p3/${n}.png`;
// The shot after accepting has a toast at the top that pushes the page down.
const SHIFT = B.a_version[1] - B.i_version[1];
const F1 = "02-yoon-share-v1";
const F2 = "04-summer-share";
const F3 = "06-yoon-share-v2";

const CAM: CamKey[] = [
  { f: 0, x: 400, y: 600, w: 960 },
  { f: 74, x: 400, y: 600, w: 960 },
  { f: 98, x: 400, y: 720, w: 960 },
  { f: 196, x: 400, y: 720, w: 960 },
  { f: 220, x: 380, y: 940, w: 1150 },
  { f: 590, x: 380, y: 980, w: 1150 },
  { f: 614, x: 400, y: 600, w: 960 },
  { f: 791, x: 400, y: 600, w: 960 },
  { f: 792, x: 400, y: 600 + SHIFT, w: 960 },
];

const SHOTS = [
  { src: S("01-yoon-panel"), at: 0 },
  { src: S(F1), at: 70 },
  { src: S(F2), at: 220 },
  { src: S(F3), at: 440 },
  { src: S("07-summer-issues"), at: 614 },
  { src: S("09-accepted"), at: 792 },
];

const at = (k: string, dx?: number) => ({ x: dx === undefined ? center(B[k]).x : B[k][0] + dx, y: center(B[k]).y });
const PATH = [
  { f: 0, x: 1200, y: 1000 },
  { f: 30, x: 1200, y: 1000 },
  { f: 62, ...at("p1_share3", 260) },
  { f: 110, ...at(`${F1}_summary_field`, 300) },
  { f: 176, ...at(`${F1}_submit`) },
  { f: 200, ...at(`${F1}_submit`) },
  { f: 260, ...at(`${F2}_seconds`, 120) },
  { f: 330, ...at(`${F2}_sources`, 120) },
  { f: 412, ...at(`${F2}_submit`) },
  { f: 436, ...at(`${F2}_submit`) },
  { f: 480, ...at(`${F3}_summary_field`, 300) },
  { f: 566, ...at(`${F3}_submit`) },
  { f: 590, ...at(`${F3}_submit`) },
  { f: 750, x: 1100, y: 900 },
  { f: 784, ...at("i_accept") },
  { f: 796, ...at("i_accept") },
  { f: 820, x: center(B.i_accept).x + 260, y: center(B.i_accept).y + 130 },
];
const CLICKS = [62, 176, 412, 566, 784];

// At most two boxes per scene, each held for 2~3 seconds. Issue boxes use 07 coordinates.
const BEATS: Beat[] = [
  { r: [B[`${F2}_seconds`][0], B[`${F2}_seconds`][1] - 34, 420, B[`${F2}_sources`][1] - B[`${F2}_seconds`][1] + B[`${F2}_sources`][3] + 60], from: 290, to: 400 },
  { r: [440, 686, 650, 96], from: 640, to: 712, color: J.red },
  { r: [440, 964, 650, 70], from: 716, to: 780, color: J.red },
  { r: [440, B.a_progress[1] - SHIFT - 8, 150, 40], from: 800, to: 840, color: J.green, pad: 8 },
];

export const MergeCheck: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  const keys = PATH.map((k) => ({ f: k.f, ...toFrame(camAt(k.f, CAM), k.x, k.y) }));
  const cur = along(f, keys);
  const markCam = f >= 792 ? { ...cam, y: cam.y - SHIFT } : cam;
  const cursorOn = 1 - prog(f, 600, 612) + prog(f, 740, 752);

  return (
    <Stage>
      <Caption
        f={f}
        team="C조"
        steps={[
          { at: 0, text: "각자 만든 결과물을 조선배에게 공유해요" },
          { at: 70, text: "윤: 3번 웹툰 콘티 v1을 공유" },
          { at: 222, text: "여름: 콘티 v1을 보고 만든 편집본 (320초)" },
          { at: 442, text: "그사이 윤은 콘티를 v2로 고쳐 다시 공유" },
          { at: 616, text: "조선배가 어긋난 곳 2건을 찾아요" },
          { at: 640, text: "7번 편집본이 옛 콘티(v1) 기준이에요" },
          { at: 716, text: "320초 영상은 제출 조건 5분을 넘어요" },
          { at: 784, text: "조율안을 수락하면 함께 맞춰 가요" },
        ]}
      />
      {/* The accepted screen only differs by the toast and the count, so cut to it instead of fading. */}
      <Window cam={cam} layers={sequence(f, SHOTS, 14).map((l) => (f >= 792 ? { ...l, opacity: l.src.includes("09-accepted") ? 1 : 0 } : l))}>
        <Marks f={f} cam={f >= 614 ? markCam : cam} beats={BEATS} />
      </Window>
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={Math.max(0, Math.min(1, cursorOn))} />
      <Badge f={f} />
    </Stage>
  );
};
