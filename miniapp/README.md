# 조선배 팀 미니앱 만들기

Claude나 GPT에서 화면을 자유롭게 만들고, 조선배 팀 MCP가 사용하는 같은 프로젝트 DB에서 목표·분담·일정·회의 결정을 읽습니다. 내 앱에서 공유한 아이디어와 내 업무 상태는 팀방과 다른 팀원의 앱에 반영됩니다. 대화 원문과 개인 일정은 각자의 개인 메모리에 둡니다.

## 팀원으로 시작

1. 조선배가 있는 Slack 채널에서 ‘참여’로 내 별칭을 등록합니다. ‘@조선배 개인 메모리 연결 → 내 개인 연결 코드’를 누릅니다. Slack 없이 시작한 팀은 대표가 조선배 팀방의 ‘팀원·역할 → 개인 메모리와 웹 미니앱 연결’에서 대상 팀원의 코드를 발급해 개인적으로 전달합니다.
2. 팀 대표가 안내한 팀 서버의 `/miniapp/`를 엽니다. 공개 팀 코드와 본인의 개인 연결 코드를 입력합니다. 앱마다 새 개인 연결 코드를 사용합니다. 개인 연결 코드는 10분간 한 번, 앱 연결은 30일간 유효합니다. 새 코드를 발급받으면 본인의 미사용 코드가 교체됩니다.
3. ‘업무’에서 내 담당 항목의 상태를 저장하거나, ‘작업 요약 공유’에서 팀원이 볼 문장을 확인하고 전송합니다. ‘개요’에서 계획이 확정되기 전에도 아이디어를 제안할 수 있습니다. 다른 팀원이 ‘새로고침’을 누르면 같은 기록을 확인합니다.
4. 내 앱의 ‘팀 연결 → 이 앱 연결 해제’로 접근을 끝냅니다. 대표는 팀방에서 연결 목록을 확인하고 개별 해제, 팀 코드 교체, 연결 중지·재개를 할 수 있습니다. 교체와 중지는 기존 앱 연결과 미사용 개인 코드를 모두 해제합니다. 팀원 제거도 해당 팀원의 앱 접근을 해제합니다.

## 내가 쓰는 AI에서

개인 MCP 화면의 ‘팀 기록 저장 · 이어가기 → 공유 메모리 · 내 팀 연결’을 선택합니다. 화면에 개인 연결 코드를 직접 입력합니다. 팀 서비스가 지정된 버전은 채팅 안에서 팀 기록을 읽고, 내가 확인한 항목을 팀 DB에 씁니다. 채팅 도구의 인수에는 코드를 넣지 않습니다. 팀 서버가 설정되지 않은 경우에는 팀 대표에게 받은 주소에서 웹 미니앱을 엽니다. 오프라인 화면은 주소를 안내합니다.

Claude Desktop 확장 설정의 ‘팀 서버 주소’와 원격 개인 MCP의 환경 변수 `JOSEONBAE_TEAM_API_ORIGIN`에는 팀 API를 실제 제공하는 서버의 출처(예: HTTPS 스킴과 호스트)만 지정합니다. 팀 서비스의 `JOSEONBAE_PUBLIC_ORIGIN`은 팀원에게 안내할 동일 서비스의 공개 출처입니다. 호스트 샌드박스가 허용한 출처만 위젯 내부에서 연결됩니다. [MCP Apps 출처 설정](https://github.com/modelcontextprotocol/ext-apps/blob/main/docs/csp-cors.md)

## Claude나 GPT에 건넬 요청문

> 첨부한 openapi.json과 client.js를 사용해 우리 팀의 프로젝트 미니앱을 만들어 줘. 첫 화면에서 팀 목표와 내 다음 업무를 보여 주고, 업무·일정·회의록은 필요할 때 열게 해 줘. 팀 코드와 개인 연결 코드는 사용자가 앱의 입력란에 직접 넣게 해 줘. 공유할 내용은 전송 전에 보여 줘. 내 업무만 수정하고, 팀의 목표 판이나 업무 버전이 달라지면 새로 읽은 뒤 다시 확인을 받아 줘. 초안·개인 일정·인증 정보는 대화나 공유 DB에 자동으로 넣지 마. HTML 미리보기의 네트워크가 제한되면 독립 브라우저에서 실행할 수 있게 해 줘.

ZIP의 index.html, app.js, style.css, client.js는 실제 데모 소스입니다. 정적 웹 서버에서 그대로 제공하거나 수정할 수 있습니다. ZIP을 푼 폴더에서 `python -m http.server 8090 --bind 127.0.0.1`을 실행하고 `http://127.0.0.1:8090/`을 엽니다. ‘연결할 팀 서버’에는 **팀의 API 주소**를 넣습니다. 로컬 저장소 전체가 있다면 `python -m joseonbae.miniapp_demo`로 예시 DB를 열고 `http://127.0.0.1:7864/`에서 영상팀을 체험할 수 있습니다. 예시 DB는 데모 프로세스를 종료하면 지워집니다.

## API v1

기준 경로는 팀 서버의 `/api/v1/teams/{team_code}`입니다. 요청·응답 필드와 오류 형식은 동봉한 openapi.json 또는 팀 서버의 `/miniapp/openapi.json`을 따릅니다.

| 동작 | 메서드와 하위 경로 | 권한·결과 |
| --- | --- | --- |
| 개인 연결 | POST /connections | pairing_code, app_name을 보내 access_token, scope, expires_at(Unix 초)을 한 번 받습니다. |
| 팀 기록 | GET (기준 경로) | goal, members, tasks, meetings(최근 3건), agenda, issues, revision, basis, plan_id를 읽습니다. |
| 내 업무 상태 | PATCH /tasks/{task_id} | expected_revision, plan_id, status를 보내 확정한 본인 업무를 갱신합니다. |
| 작업 요약 | POST /updates | expected_revision, basis, task_id, version, summary와 선택적인 참고판·도움 요청을 보냅니다. 첫 공유의 version은 0입니다. |
| 아이디어 | POST /ideas | expected_revision, idea를 보냅니다. 아이디어는 60자 이내입니다. |
| 내 회의 가능 시간 | PUT /availability | expected_revision과 내가 선택한 windows 전체를 보냅니다. start·end는 시간대 포함 ISO 8601입니다. 빈 목록은 가능한 시간 없음이라는 응답입니다. 팀에는 30분 공통 후보가 보입니다. |
| 연결 해제 | DELETE /connections/current | 해당 앱에 발급된 연결을 즉시 폐기합니다. |

연결 교환 이후에는 `Authorization: Bearer <개인 앱 토큰>`을 보냅니다. `read`는 조회와 해제, `contribute`는 조회에 더해 아이디어 제출, 자기 업무의 상태 및 결과 공유, 본인의 회의 가능 시간 응답이 가능합니다. 오류 401은 재연결, 403은 권한 확인, 409는 최신 상태 조회 후 재확인, 422는 입력 수정으로 처리합니다. 성공한 쓰기는 `{"saved":true}`를 반환합니다. 이어서 GET으로 새 revision을 받습니다. 응답이 끊기면 먼저 다시 조회해 저장 여부를 확인합니다.

```js
import { TeamClient } from "./client.js";
const app = new TeamClient(teamServerOrigin, teamCode);
await app.connect(codeFromPrivateInput, "내 팀 보드");
const team = await app.read();
const task = team.tasks.find(t => t.mine);
if (userConfirmed && task && team.plan_id && team.scope === "contribute") {
  await app.shareWork(team, task, selectedSummary);
}
```

SDK는 기본적으로 토큰을 메모리에 보관합니다. 팀 서버의 웹 미니앱은 현재 탭에서 새로고침을 지원합니다. 개인 기기에서는 ‘내 기기에서 30일간 팀 연결 기억’을 선택해 다음 방문에도 이어갈 수 있습니다. 공용 PC에서는 선택하지 마세요. 앱 연결 해제와 만료 시 접근이 종료됩니다. 개인 AI 위젯을 새 채팅에서 다시 연결할 때는 새 개인 코드를 받습니다. 개인 기록에 담은 팀 코드와 웹 주소는 다음 대화에도 가져갈 수 있습니다. 링크로 공유할 수 있는 값은 팀 코드뿐입니다. API는 인증 쿠키를 읽지 않습니다. 앱이 다른 출처일 때도 명시적인 Bearer 헤더로 연결합니다. 신뢰하는 앱에서만 연결을 승인하세요.
