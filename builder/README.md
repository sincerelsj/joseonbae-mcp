# 조선배 빌더 통합 계획

**현행 설정**은 [운영판과 Slack 팀방](운영판-연결과-제출.md)을 따른다. Agent v1.1.2에서는 팀 연동을 Slack으로 제한했다. 빌더에서 호스팅한 조선배 MCP의 40개 도구를 선택했다. 아래 다른 외부 서비스 연결은 과거 검토 기록이다.

**2026년 12월 8일 결정**　공모전 메신저는 Slack만 구현한다. 이번 버전은 빌더 Agent와 같은 빌더에 배포할 MCP에서 팀 기록과 Slack 연결을 담당한다. Slack 실연은 대상 채널에서 실제 동작이 확인된 범위로 한정한다. 카카오톡은 [제휴 후 개발 순서](kakao-group-playbook.md)와 [홍보 영상·기획서 예시](../docs/kakao-preview.md)로 분리한다.

**기본 사용 경로**　빌더 대화 안에서 회의·역할·계획·제출을 완결한다. 개인 Claude가 필요하면 [개인 사용 가이드](knowledge/personal.md)에서 선택한 작업의 요청문만 넘긴다. 개인 계정의 연결·예약은 본인의 Claude에서 확인한다. 개인용 확장을 빌더에 등록하지 않는다.

**목표**　처음 만난 네 학생이 일주일 뒤 발표를 준비한다. 빌더 대화에서 공지를 건네면 조선배가 빠진 조건을 묻고, 팀은 주제 투표를 마친 뒤 각자 담당 업무·첫 기한·중간 검토일을 확인한다. D-3에 조사와 결론이 어긋나거나 한 사람에게 취합이 몰리면 근거와 수정안을 보여 주고 당사자에게 결정을 돌려준다. 카카오톡 제휴를 기다리는 첫 버전의 접점은 빌더 대화와 운영 API다. 원 기획서는 팀 작업 폴더의 `조선배_기획자료`에, 개발 계획은 `joseonbae_plan.md`에 보관한다. [4인 시연 절차](acceptance.md)

~~~mermaid
flowchart LR
    Team["팀원별 대화·첨부"] --> Agent["빌더 에이전트"]
    Session["세션 컨텍스트·작업 공간"] --- Agent
    Agent -->|운영 방법 검색| Knowledge["팀 운영 Knowledge"]
    Agent -->|팀 권한으로 호출| MCP["조선배 MCP"]
    MCP --> State["팀 DB · 투표·분담·승인"]
    MCP -. 팀이 연결한 경우 .-> Slack["지정한 Slack 채널"]
    MCP --> Folder["작업표·회의록·ICS·프로젝트 ZIP"]
    Agent --> Chat["채팅 출력"]
    Chat -->|학생이 검토하고 복사| Personal["본인 Claude 또는 Desktop"]
    Personal -->|직접 승인| Apps["개인 커넥터 · Scheduled"]
    Offline["로컬 HTML · 회의록과 아이디어"] -->|선택한 요청문만| Personal
    MCP -. 지원 호스트 .-> UI["MCP Apps 화면"]
~~~

## 빌더에 준비할 것

학생의 개인 앱 사용 순서와 참가 대표의 서버 준비 사항을 [계정·연결 준비표](connections.md)에 구분했다.

| 빌더 리소스 | 넣을 것 | 연결과 역할 |
| --- | --- | --- |
| Model Connectors | 같은 워크스페이스의 도구 호출 지원 대화 모델과 한국어 검색을 시험할 임베딩 모델 | 대화 모델은 에이전트 카드, 임베딩 모델은 Knowledge 생성 화면에서 선택한다. 실제 제공 모델명과 토큰 사용량은 참가팀 계정에서 기록한다. |
| Knowledge **조선배 팀 운영 가이드** | [업로드용 MD 10개](knowledge/)만 한 자료집으로 등록 | 편집기의 Knowledge 카드에서 자료집을 선택하고 **도구 모드**를 켠다. 조선배가 방법을 물을 때 검색한다. 개인 설문·과제·팀 키는 이 자료집에 넣지 않는다. |
| MCP Server **조선배 팀 프로젝트** | [비공개 저장소의 Git 소스 빌드 설정](../README.md#카카오-빌더에서-git으로-도구-서버-띄우기) | 빌더 내부에서 검수·배포 후 `운영 중`이 되면 MCP 도구 카드에서 선택한다. 사용 도구는 40개다. |
| 작업형 템플릿 | **채팅 입력**, **세션 작업 공간**, **에이전트**, **채팅 출력** | 4개 기본 카드에 **세션 컨텍스트**, **Knowledge**, **MCP 도구**를 더한다. 운영 파일과 대화 기억은 서로 다른 포트다. |
| 에이전트 지시문 | [붙여 넣을 한국어 지침](../builder-instructions.md) | 팀 공지에 적힌 사실, 검색한 운영 방법, 팀원 의사와 승인 기록을 구별한다. 새 팀의 `member_review_required`를 켜고 당사자별 세션에서만 표·설문·수락을 기록한다. |

**캔버스 연결표**

| 출력 | 입력 | 연결 확인 |
| --- | --- | --- |
| 채팅 입력 · 채팅 메시지 | 에이전트 · 입력 | “4명이 일주일 뒤 발표해”에 과제 자료와 빠진 조건만 묻는다. |
| 세션 컨텍스트 · 세션 컨텍스트 | 에이전트 · 세션 컨텍스트 | 운영 API 두 번째 요청에 첫 응답의 `session_id`를 보낸다. |
| 세션 작업 공간 · 도구 세트 | 에이전트 · 도구 | 운영 API의 `input/` 파일을 읽고 요청한 결과 파일을 `out/`에 쓴다. |
| Knowledge · 도구 세트 | 에이전트 · 도구 | “취합도 업무시간에 넣어?”에서 역할 가이드의 실무·관리 시간 구분을 찾는다. |
| MCP 도구 · 도구 세트 | 에이전트 · 도구 | 실제 프로젝트 키로 도구를 호출하고 새로 조회해 같은 상태를 확인한다. |
| 에이전트 · 응답 | 채팅 출력 · 입력 | 인라인 위젯 지원 여부와 관계없이 근거·상태·다음 선택이 텍스트로 보인다. |

계정에 도구 호출을 지원하는 운영자 제공 Sonnet 계열이 있으면 첫 대화 모델 후보로 쓴다. 같은 한국어 입력에서 도구 선택·근거 인용·토큰 수를 확인하고 실제 모델 ID를 기록한다. 처음에는 모델 하나로 시험해 어떤 지시문이나 검색 결과가 행동을 바꿨는지 볼 수 있게 한다. 팀원 수락 모드는 빌더용 지시문이 새 팀 생성 때 켠다. 로컬 단독 미리보기에서는 첫 초안 전에 직접 선택할 수 있고, 이 모드로 초안을 만든 뒤에는 대표가 수락 요건을 해제할 수 없다. [공모전 모델 지원 안내](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673) · [빌더 모델 선택](https://docs.be-myagent.ai/provider-guide/flow/editor/models)

Knowledge 업로드 후 `처리 완료`를 기다린다. 초기 실험은 문단 자동 분할과 기본 유사도 0.20에서 시작하고, 검색 결과 수는 3개로 시험한다. 이 수치는 프로젝트의 출발 설정이다. 질문마다 기대 문서가 상위 결과에 있는지 기록한 뒤 선택한다. 임베딩·분할 설정을 바꿔야 하면 새 자료집에서 같은 질문을 비교한다. 네이티브 검색 근거가 없거나 Knowledge가 없는 개발 호스트에서만 `read_team_guide`가 같은 원문을 읽는다. 로컬 읽기 성공과 빌더 검색 적중은 따로 기록한다. [Knowledge 리소스](https://docs.be-myagent.ai/provider-guide/flow/editor/knowledge) · [Knowledge 카드](https://docs.be-myagent.ai/provider-guide/flow/nodes/knowledge-asset) · [외부 MCP 연결](https://docs.be-myagent.ai/provider-guide/flow/templates/external-mcp)

## 기능별로 무엇을 쓸지

PC만 쓰는 팀은 [시작 폴더](../조선배-시작폴더/시작하기.md)와 운영 가이드를 일반 채팅에서 사용한다. 빌더 팀의 자료는 `export_project_folder`로 ZIP·파일 목록·본문을 꺼낸다. `add_reference_link`는 연결된 Drive 파일을 읽고, `confirm_team_meeting`은 외부 서비스 없이 회의를 확정한다. 대표가 `configure_connections`에서 켜면 승인한 계획과 확정 회의를 각각 Notion·Google Calendar에 자동 기록한다. 산출물은 `record_deliverable`에 공유 URL과 폴더 내 파일명 중 하나를 기록한다. [사용할 계정과 확인 순서](connections.md)

| 기획 기능 | 빌더 모델·Knowledge가 맡는 일 | MCP·커넥터가 실제로 하는 일 | 완료 판정 |
| --- | --- | --- | --- |
| 시작·팀 참여·권한 | 채팅에서 기존 팀 여부 확인, 개인별 참여 안내 | `create_project`, `get_project`, `issue_invite`, `join_project`. 팀별 SQLite와 1회용 초대 코드 | 다른 팀의 키로 접근할 수 없고 대표가 학생을 대신해 투표할 수 없다. |
| 과제 접수·조건 확인 | 채팅·첨부에서 목적·기간·결과물·제출 양식을 읽고 빠진 항목만 질문 | `add_reference`, `read_reference`, `update_brief`. 지정한 Drive 파일은 `import_drive_reference`로 읽는다. | 구두 발표일과 제출일을 따로 저장한다. 수정 공지가 다르면 두 자료명과 현재 값을 보여 주고 팀이 선택한다. |
| 조장 선정 | 자원 의사 확인, [발상·투표](knowledge/brainstorming.md)로 합의 방식 제시 | `start_poll` → `cast_vote` → `finalize_poll` → 후보 본인의 `accept_leadership`. 단독 자원은 후보와 ‘다시 논의’ 중 선택 | 동률은 재협의, 추천과 수락은 별도. 팀 동의에 따른 자동 추첨은 후속 기능이다. |
| 브레인스토밍·주제 확정 | 각자 발상 후 합치고, 과제 목표·가용 자료·기간 기준으로 비교 | `add_idea`로 후보 보관, 투표·`extend_poll`로 응답 시한과 연장 처리. 주제 투표 마감 시 선정 주제 저장 | 중복 투표로 표수가 늘지 않고, 동률·무응답·시한 연장으로 승자를 만들어 내지 않는다. |
| 자료 조사 지원 | [자료 조사 안내](knowledge/research.md)에 따라 공통 질문에 맞는 자료원·검색어와 자료를 읽을 때 확인할 점을 제시 | Knowledge 또는 `read_team_guide("research")`. 팀이 고른 자료는 요청 시 `add_reference`로 등록한다. 일반 웹 주소만 등록하면 북마크로 보관한다. | 팀원이 출처를 열어 자신의 주장에 쓸 근거 한 문장을 찾고, 학교에서 직접 확인할 질문을 정한다. |
| 역할군·부담·재분담 | [역할 가이드](knowledge/roles.md)로 실무·운영 시간을 나누고, 희망·가용 시간과 충돌하는 분담의 대안 제시 | 개인의 `set_role_preferences`, `draft_plan`의 실무·관리 분, `review_assignment`로 버전별 수락·조정, `approve_plan`으로 대표 확정 | 수정 전 수락으로 새 버전을 승인할 수 없다. 누락된 예상 시간이 있으면 전체 부담 비율은 미정이다. |
| 킥오프·업무 보드 | 시작일·마감·제출처에서 담당, 내부 기한과 중간 검토일을 역산 | `approve_plan`으로 팀에 저장한다. 자동 기록이 켜져 있으면 Notion 승인본도 생성한다. 꺼져 있을 때 일회성 내보내기는 `sync_notion`을 쓴다. | 승인 버전과 Notion에 생성한 하위 페이지 링크가 일치한다. |
| 일정·회의 협의 | [일정 가이드](knowledge/schedule.md)로 구두 발표와 제출을 구분하고 공통 시간이 없으면 다른 주·비동기 검토를 제안 | `set_availability` → `find_meeting_slots` → `confirm_team_meeting`. 자동 기록을 켜면 확정과 함께 Google 일정에 등록한다. 꺼져 있을 때 Google로 한 번 내보내려면 `book_team_meeting`을 쓴다. | 전원 공통 후보를 확정한 뒤 팀 일정 한 건과 ICS를 확인한다. Google 기록을 사용한 경우 기존 이벤트 링크를 확인한다. |
| 회의 운영·회의록 | [회의 가이드](knowledge/meetings.md)로 안건과 시간 배분, 결정·제안·미결·담당·기한 구분 | 팀 확인 후 `record_meeting`. 후속 업무는 초안에 붙고 별도 승인 뒤 계획에 반영 | 회의에서 말만 나온 아이디어가 확정 업무로 들어가지 않는다. |
| 진행 상태·미응답·알림 | [참여 가이드](knowledge/participation.md)로 합의한 시한·기록 확인, ‘선택·연장·도움’ 안내. 개인 사유 노출과 자동 재배정 방지 | `get_project`의 현재 표수·시한·가용 응답·업무 상태, `set_task_status`. 일정 파일에는 선택한 D-1 알림 | 확인 대기 사유와 다음 행동만 표시. 개인 DM·카카오 발송·백그라운드 리마인더는 후속 연동이다. |
| 중간 원문 대조 | [중간 검토](knowledge/review.md)로 공통 질문·목차와 초안 둘의 근거·결론 대조. 인용 위치와 수정 선택지 제시 | 합의문과 초안을 팀 자료로 `add_reference`, `read_reference`. 작성자가 확인한 수정 사유는 `record_meeting` | 실제 원문을 두 곳에서 짧게 인용하고 작성자 확인 전에는 파일·결론을 덮어쓰지 않는다. 의미 판단은 빌더 모델 시험 대상이다. |
| 발표·제출 점검 | 구두 발표 여부·청중·시간 확인, 구간별 메시지와 연습 제안 | `draft_plan`이 발표자와 초 단위 합 검증. `record_deliverable`과 `get_project`의 점검표로 요구 형식·남은 업무·링크 대조 | PPT 제출만이면 구두 여부 확인. 8분이면 합계 480초. 링크 기록과 최종 제출 접수를 구별한다. |
| 인라인 UI·텍스트 | [화면 양식](knowledge/interaction.md)으로 어떤 화면·선택·상태를 보여줄지 결정 | 공식 MCP Apps SDK, `ui://joseonbae/project-room-v1.html`, 기존 React 화면. 텍스트 호스트에서는 표·문장과 같은 도구 사용 | 화면이 없어도 참여·투표·분담·승인을 마친다. 실제 빌더 인라인 렌더링은 계정 시험 후 표시한다. |

## 연결과 인증

학생의 로그인은 개인 앱에서 끝난다. 아래 표에서 조선배 서버에 Google·Notion을 연결하는 항목은 기존 공용 설정을 유지하는 팀에만 적용한다.

| 연결 | 자격 증명을 두는 곳 | 확인하는 방법과 실패 시 동작 |
| --- | --- | --- |
| 운영 API → 빌더 | 빌더에서 발급한 **조선배 호출 대상** 키. 비밀 값은 호출 환경에만 둔다. | 실제 릴리즈의 POST URL을 복사해 `x-api-key`로 호출한다. `session_id`는 사람별 대화·파일의 연속성, `project_key`는 프로젝트 접근 권한이다. 팀원끼리 대표 키를 돌려 쓰지 않는다. |
| 빌더 → 조선배 MCP | MCP 서버의 `JOSEONBAE_API_KEY`와 빌더 외부 MCP 인증 헤더 `X-API-Key`. 서버에는 `JOSEONBAE_PUBLIC_ORIGIN`, 지속 디스크 `JOSEONBAE_DB` | 공인 HTTPS `/mcp`에서 발견된 도구를 확인하고 읽기, 팀원 쓰기, 대표 승인 순으로 시험한다. 로컬 테스트는 임시 DB를 사용한다. |
| 조선배 → Google Drive·Calendar | 서버의 `GOOGLE_TEAM_PROJECT`, 사용자 승인 OAuth `GOOGLE_USER_CREDENTIALS`, 일정은 `GOOGLE_TEAM_CALENDAR` | Drive는 명시한 파일의 `read_file_content`, Calendar는 `create_event`와 불확실한 전송의 `list_events` 확인을 쓴다. 팀마다 권한을 따로 묶고, 현재 한 서버의 Google 설정은 지정된 한 프로젝트에 적용된다. 미연결 시 파일·본문 또는 시간 후보·ICS로 진행한다. |
| 조선배 → Notion | 서버의 `NOTION_TEAM_PROJECT`, `NOTION_PARENT_ID`, `NOTION_TOKEN`. 지정된 팀의 상위 페이지에 내부 연결 권한 부여 | 이전 승인 버전의 페이지 존재와 쓰기 결과를 확인한다. 타임아웃은 확인 필요로 두고, 승인 뒤 페이지 생성과 링크 수신까지 성공한 경우만 외부 기록 완료다. 미연결 시 승인본·Markdown 제공. |

Google·Notion을 빌더에 다시 독립 등록하면 팀 권한·승인 확인을 건너뛸 수 있으므로, 이 구성의 외부 쓰기는 조선배의 검증된 도구를 통해 실행한다. Drive·Calendar는 Google의 기존 MCP를, Notion은 현재 구현된 공식 REST 경로를 재사용한다. Google Docs 별도 쓰기, Notion 양방향 데이터베이스·회의록 동기화는 범위와 권한을 확보한 뒤 검토한다. [Google Workspace 설정](https://developers.google.com/workspace/guides/configure-mcp-servers) · [Calendar 도구](https://developers.google.com/workspace/calendar/api/v3/reference/mcp/tools_list/create_event) · [Drive 도구](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/read_file_content) · [Notion 내부 연결](https://developers.notion.com/guides/connections-and-tokens/internal-connections)

Google 시험 계정은 팀이 지정한 파일을 읽을 수 있는지 먼저 확인한다. 앱에 선택·공유된 파일은 `drive.file`, 팀이 허용한 기존 자료 읽기는 `drive.readonly`가 `read_file_content`의 허용 범위다. 일정의 `create_event`와 `list_events`에는 `calendar.events` 범위를 사용할 수 있다. Notion은 부모 페이지에 내부 연결을 공유하고 자식 블록 읽기와 페이지 작성을 위한 콘텐츠 읽기·추가 권한을 확인한다. [Drive 허용 범위](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/read_file_content) · [Calendar 이벤트 생성](https://developers.google.com/workspace/calendar/api/v3/reference/mcp/tools_list/create_event) · [Calendar 이벤트 조회](https://developers.google.com/workspace/calendar/api/v3/reference/mcp/tools_list/list_events) · [Notion 연결 권한](https://developers.notion.com/guides/connections-and-tokens/internal-connections)

## 작업 순서와 근거

| 순서·목표 | 작업 | 검증 결과로 남길 것 |
| --- | --- | --- |
| 1 · 로컬 준비 | 이 저장소의 Knowledge와 지시문, 기존 MCP·UI에 시한 있는 투표·개인 설문·시간 합산·당사자 검토를 연결한다. | 임시 DB에서 4인의 투표, 8분 발표, 분담 수정·재승인, 서로 다른 팀 권한을 시험한다. [테스트](../tests/) |
| 2 · 워크스페이스 접근 직후 | 모델·임베딩 선택, 10개 MD 업로드, 작업형 캔버스 배선, 외부 MCP 등록. 위의 도구 노출 범위를 핵심 시연부터 넓힌다. | Knowledge만, MCP만, 두 기능 함께 순으로 시험해 실제 검색 문서명과 실제 실행한 도구를 남긴다. |
| 3 · 첫 운영판, 12월 5~6일 목표 | 저장본으로 릴리즈를 만들어 보안 검수를 조기에 요청한다. 승인 후 배포해 API로 세션 2회와 파일 `artifacts`를 확인한다. | 릴리즈 버전, 호출 시각, 도구 동작, 위젯·텍스트 결과. 검수 소요 시간은 운영팀에 달려 있다. |
| 4 · 12월 7~9일 목표 | 외부 계정이 없는 조원과 개인 Claude를 쓰는 조원이 각각 회의자료·아이디어·점검 일정을 준비한다. | 로컬 기록과 요청문, 개인 앱의 승인 및 실제 작업 결과를 구분한다. 개인 계정 자료가 빌더나 다른 팀에 전달되지 않는지 확인한다. |
| 5 · 12월 10일 목표 | 운영 Endpoint로 [심사 시나리오](acceptance.md)를 반복하고, 실제 모델명·호출 횟수·결과 파일을 고정한다. | 재현 가능한 입력·기대 결과 3개, 시연 영상 5분 이내, 외부 코드·데이터·도구와 개선 내용에 대한 별도 PDF 증빙 준비. |
| 6 · 12월 11일 15:00 KST 전 | 기획(제안)서 PDF·시연 영상 링크·운영 Endpoint를 공모전 페이지에 제출한다. | 제출 체크와 재현용 권한을 확인한다. 비밀번호·키·토큰은 기획서·영상·자료집에 넣지 않는다. |

공모전 양식의 1·2번은 A~D조의 문제와 행동 변화, 3번은 위 기능표와 실제 선택한 모델·MCP, 4번은 운영 Endpoint 사용 순서, 5번은 입력·기대 결과 세 쌍으로 채운다. 외부 구현 증빙에는 MCP Python SDK, Apps SDK, Google MCP와 Notion REST, 파일 파서·ICS 라이브러리, 운영 자료의 출처와 조선배가 작성한 부분을 나누어 기록한다. 기획서에 나온 가상 사례로 수행한 로컬 재현과 실제 학생 대상 효과 측정은 별도로 기록한다. [공식 제출 안내](https://arena.aifactory.space/bemyagent) · [빌더 배포·API 가이드](../docs/provider-guide.md)

## 첫 운영판 다음에 연결할 기능

| 기능 | 사용할 수단과 작업 순서 | 추가 완료 기준 |
| --- | --- | --- |
| 합의 추첨을 통한 조장 추천 | 조선배 MCP에 후보별 참여 의사와 팀의 방식 합의를 기록하고, 같은 요청에는 같은 결과를 돌려주는 추첨을 추가한다. 현재는 단독 자원 의견 확인과 경선을 쓸 수 있다. | 동의한 명단 안에서 한 번만 추천하고, 당사자 수락 전에는 조장으로 확정하지 않는다. |
| 합의한 시간의 개별 알림 | 팀별 수신 동의·채널·조용한 시간대·응답 시한을 먼저 저장한다. 채널 승인을 받은 뒤 예약 실행에서 최신 상태를 다시 읽고 미응답 건만 전달하도록 설계한다. | 이미 응답한 팀원과 거절한 팀원은 제외한다. 연장하면 이전 알림을 취소하고 같은 건의 재시도로 중복 발송되지 않는다. 현재는 안내문과 선택형 ICS 알림을 쓴다. |
| 카카오톡 방에서 직접 상호작용 | 제휴와 허용 범위 확인 뒤 Kakao Bot API 이벤트를 빌더의 운영 Endpoint와 연결한다. 메신저 사용자와 팀원 참여 키를 개별 동의로 연결한다. Slack 공지는 조선배 MCP의 별도 미리보기와 전송 도구를 사용한다. | 승인된 시험방에서 초대·멘션·응답만 처리하고, 다른 방의 자료나 권한이 넘어가지 않는지 확인한다. |
| 여러 팀의 외부 워크스페이스·제출물 검증 | 팀별 OAuth 자격 참조, 철회·보존 기한을 정한 뒤 Drive 조회 범위를 확장한다. Notion 데이터베이스까지 쓸 경우 현재 승인본 페이지와 버전·상태의 원본을 정한다. | 한 팀의 연결을 철회해도 다른 팀에는 영향이 없고, 권한 취소·중복 요청·삭제한 링크가 실제 점검 결과에 반영된다. |
