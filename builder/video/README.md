# 조선배 프로토타입 영상

메인 영상(`joseonbae.mp4`)의 "프로토타입 영상 1~3" 자리에 들어갈 27~28초짜리 실제 화면 클립입니다. 장면은 영상마다 네 개, 강조 박스는 장면당 두 개 이하로 2~3초씩 보여 줍니다.
alpha-agent-v3의 `tools/release-gif`(릴리스 소개 GIF 스킬)의 Remotion 뼈대와 `src/kit`(커서·애니메이션)를 그대로 가져와 만들었습니다.
화면은 모두 실제 실행 캡처입니다. 그림으로 다시 그리지 않고, 캡처 위에 카메라 줌·커서·강조만 얹었습니다.

| 자리 | 컴포지션 | 장면 | 캡처 출처 |
| --- | --- | --- | --- |
| 호출 장면 (3초) | `p0-mention-call` | 팀 채널 #agent-study에서 `@jos` 자동완성으로 조선배(캐릭터 아이콘)를 골라 부르고, 조선배가 사용법으로 바로 답함 | 빌더에 배포한 MCP v1.3.4, 시험 Slack (2026-12-11 20:10). 보낸 사람 실명은 캡처할 때 흐리게 처리 |
| 프로토타입 영상 1 (A조) | `p1-role-survey` | 역할 설문(잘해 본 일·맡고 싶은 일·부담스러운 업무·가용 시간) → 네 명 설문 모음 → 팀원별 예상 업무량(최대 27%) | 로컬 팀방, 가상 4인 팀(하늘·윤·여름·해솔) |
| 프로토타입 영상 2 (B조) | `p2-deadline-nudge` | 팀 일정 '발표 자료 초안 마감' → 응답이 없자 조선배가 개인 DM → 확정 → 19:00 시작·19:05 종료 5분 전·19:10 종료 알림 → 내 업무 완료 | 빌더에 배포한 MCP v1.3.4가 시험 Slack에서 실제로 보낸 메시지 (2026-12-11 18:43~19:10) |
| 프로토타입 영상 3 (C조) | `p3-merge-check` | 윤이 콘티 v1 공유 → 여름이 v1 기준 편집본(320초) 공유 → 윤이 v2로 수정 → 조선배가 "7번은 3번 v1 기준" "320초로 5분 초과"를 짚음 → 조율안 수락 | 로컬 팀방 '작업 통합 점검' |

## 완성본

`final/prototype-0-mention-call.mp4`(3초), `final/prototype-1-role-survey.mp4`, `final/prototype-2-deadline-nudge.mp4`, `final/prototype-3-merge-check.mp4` (1920×1080·30fps, 영상1 27초·영상2 28초·영상3 28초)

## 만들기

```bash
npm ci
scripts/render.sh p1-role-survey      # out/p1-role-survey.mp4 (1920×1080·30fps) + 720px GIF
scripts/render.sh p2-deadline-nudge
scripts/render.sh p3-merge-check
npx remotion studio                   # 미리보기
```

- 캡처는 `public/shots/p1|p2|p3/`에 있고, 커서와 강조 위치는 같은 폴더의 `boxes.json`(캡처할 때 잰 실제 요소 위치)을 씁니다.
- 영상 1·3 캡처는 로컬 서버(`JOSEONBAE_SLACK_SOCKET=0 python3 scripts/dev.py serve`)의 "4인 영상팀으로 팀방 체험"을 Playwright로 실행해 1920×1080으로 찍었습니다.
- 영상 2는 Slack 사이드바의 실제 계정 이름이 나오지 않도록 메시지 영역만 보여 줍니다.
- 자막은 메인 영상의 말풍선 스타일(조 이름 태그 + 흰 상자)을 따랐습니다. `out/`은 커밋하지 않습니다.
