import { Composition } from "remotion";
import { DURATION_P0, MentionCall } from "./joseonbae/MentionCall";
import { DURATION_P1, RoleSurvey } from "./joseonbae/RoleSurvey";
import { DURATION_P2, DeadlineNudge } from "./joseonbae/DeadlineNudge";
import { DURATION_P3, MergeCheck } from "./joseonbae/MergeCheck";

// 조선배 프로토타입 영상: 메인 영상의 '프로토타입 영상 1~3' 자리에 들어갈 27~28초 실제 화면 클립.
const VIDEO = { fps: 30, width: 1920, height: 1080 } as const;

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="p0-mention-call" component={MentionCall} durationInFrames={DURATION_P0} {...VIDEO} />
    <Composition id="p1-role-survey" component={RoleSurvey} durationInFrames={DURATION_P1} {...VIDEO} />
    <Composition id="p2-deadline-nudge" component={DeadlineNudge} durationInFrames={DURATION_P2} {...VIDEO} />
    <Composition id="p3-merge-check" component={MergeCheck} durationInFrames={DURATION_P3} {...VIDEO} />
  </>
);
