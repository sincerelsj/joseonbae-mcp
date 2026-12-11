import React from "react";
import { useCurrentFrame } from "remotion";
import { along, prog } from "../kit/anim";
import { Cursor } from "../kit/ui";
import { Badge, Caption, camAt, center, J, Mark, rectToFrame, sequence, Stage, toFrame, Window, type CamKey } from "./Shell";
import boxes from "../../public/shots/p3/boxes.json";

// 프로토타입 영상 3 — C조: 조선배가 팀원들의 중간 결과물을 모아 어긋난 곳을 알려 준다.
// Real screens from the local 팀방 '작업 통합 점검' (가상 4인 팀: 윤 콘티 3번, 여름 편집 7번).
export const DURATION_P3 = 300;

const B = boxes as Record<string, number[]>;
const S = (n: string) => `shots/p3/${n}.png`;
// 09-accepted has a toast at the top that pushes the page down; shift the camera with it.
const SHIFT = B.a_version[1] - B.i_version[1];

const CAM: CamKey[] = [
  { f: 0, x: 400, y: 600, w: 960 },
  { f: 34, x: 400, y: 600, w: 960 },
  { f: 48, x: 400, y: 760, w: 960 },
  { f: 62, x: 400, y: 760, w: 960 },
  { f: 72, x: 380, y: 980, w: 1150 },
  { f: 182, x: 380, y: 980, w: 1150 },
  { f: 194, x: 400, y: 600, w: 960 },
  { f: 271, x: 400, y: 600, w: 960 },
  { f: 272, x: 400, y: 600 + SHIFT, w: 960 },
];

const SHOTS = [
  { src: S("01-yoon-panel"), at: 0 },
  { src: S("02-yoon-share-v1"), at: 22 },
  { src: S("04-summer-share"), at: 66 },
  { src: S("06-yoon-share-v2"), at: 130 },
  { src: S("07-summer-issues"), at: 188 },
  { src: S("09-accepted"), at: 272 },
];

const PATH = [
  { f: 0, x: 1200, y: 1000 },
  { f: 16, ...center(B.p1_share3) },
  { f: 30, x: B["02-yoon-share-v1_summary_field"][0] + 300, y: center(B["02-yoon-share-v1_summary_field"]).y },
  { f: 54, ...center(B["02-yoon-share-v1_submit"]) },
  { f: 92, ...center(B["04-summer-share_sources"]) },
  { f: 116, ...center(B["04-summer-share_submit"]) },
  { f: 140, x: B["06-yoon-share-v2_summary_field"][0] + 300, y: center(B["06-yoon-share-v2_summary_field"]).y },
  { f: 168, ...center(B["06-yoon-share-v2_submit"]) },
  { f: 182, ...center(B["06-yoon-share-v2_submit"]) },
  { f: 250, x: 1100, y: 900 },
  { f: 266, ...center(B.i_accept) },
  { f: 274, ...center(B.i_accept) },
  { f: 292, x: center(B.i_accept).x + 260, y: center(B.i_accept).y + 130 },
];
const CLICKS = [16, 54, 116, 168, 266];

export const MergeCheck: React.FC = () => {
  const f = useCurrentFrame();
  const cam = camAt(f, CAM);
  const keys = PATH.map((k) => {
    const c = camAt(k.f, CAM);
    return { f: k.f, ...toFrame(c, k.x, k.y) };
  });
  const cur = along(f, keys);
  const fromCam = f >= 272 ? { ...cam, y: cam.y - SHIFT } : cam; // marks drawn in 07 coordinates

  const versionMark = prog(f, 200, 208) * (1 - prog(f, 228, 234));
  const durationMark = prog(f, 234, 242) * (1 - prog(f, 256, 262));
  const acceptedMark = prog(f, 278, 286);

  return (
    <Stage>
      <Caption
        f={f}
        team="C조"
        steps={[
          { at: 0, text: "각자 만든 결과물을 조선배에게 공유해요" },
          { at: 64, text: "여름은 콘티 v1을 보고 편집본을 올리고" },
          { at: 128, text: "그사이 윤은 콘티를 v2로 바꿨어요" },
          { at: 190, text: "조선배가 어긋난 곳을 찾아 알려 줘요" },
          { at: 266, text: "조율안을 수락하면 함께 맞춰 가요" },
        ]}
      />
      <Window cam={cam} layers={sequence(f, SHOTS)}>
        <Mark r={rectToFrame(fromCam, [440, 686, 300, 40])} opacity={versionMark} color={J.red} />
        <Mark r={rectToFrame(fromCam, [440, 964, 360, 40])} opacity={durationMark} color={J.red} />
        <Mark r={rectToFrame(cam, [440, B.a_progress[1] - 8, 150, 40])} opacity={acceptedMark} color={J.green} pad={8} />
      </Window>
      <Cursor f={f} x={cur.x} y={cur.y} clicks={CLICKS} color={J.ink} opacity={1 - prog(f, 182, 190) + prog(f, 244, 252)} />
      <Badge f={f} />
    </Stage>
  );
};
