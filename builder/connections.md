# 조선배 계정·연결 준비표

12월 10일 검수 보완에 따른 제출판은 [내부 저장 및 지정 Slack 전송 구성](submission-data.md)을 따릅니다.

**12월 8일 적용 범위**는 [Slack 팀방 한 곳](운영판-연결과-제출.md)이다. 아래의 Notion과 Google 공용 연결은 이전 검토 기록이며 현행 Agent 도구 선택에서 제외했다. 팀원 개인 계정을 서버에 등록하지 않는다.

## 학생이 사용하는 기본 경로

[개인용 안내](knowledge/personal.md)에서 필요한 한 가지만 고른다. 외부 앱 설정은 0개로 시작한다. 새 팀에 서버 시크릿이나 프로젝트 식별자를 요구하지 않는다.

| 환경 | 시작 방법 | 실제로 실행되는 곳 |
| --- | --- | --- |
| PC만 사용 | 개인용 묶음의 joseonbae-offline.html을 열고 회의 메모·아이디어를 입력한다. | 브라우저에서 직접 편집하고 요청문 또는 일정 파일로 저장한다. |
| 기본 Claude | 빌더의 답변 또는 프로젝트의 **⋯ → 개인 도구**에서 골라 복사한다. | 본인 Claude 대화에 넣고 회의자료, 아이디어 비교표, 아티팩트를 만든다. |
| Claude Desktop | 개인용 묶음의 joseonbae.mcpb를 한 번 설치한다. | 지원되는 대화에 MCP Apps 화면을 열고 사용자가 요청을 전달한다. |
| 개인 앱과 반복 작업 | 본인 Claude의 Connectors에서 필요한 앱만 선택한다. 반복 작업은 Scheduled에서 확정한다. | 본인 계정에 허용된 작업만 실행한다. 빌더에서는 개인 앱 연결 여부를 알 수 없다. |

아래 서버 설정 표는 기존 공용 연결을 보유한 배포본을 유지보수할 때만 참조한다. 학생용 흐름과 개인 Claude에서는 사용하지 않는다.

## 12월 7일 개발본에서 확인한 연결

| 기능 | 현재 범위 | 실제 사용 전 확인 |
| --- | --- | --- |
| 대화와 검색 | 기본 Claude Sonnet과 Qwen 임베딩으로 10개 문서를 검색한다. GPT 추가는 보류했다. | [Model Connectors](https://docs.be-myagent.ai/provider-guide/flow/editor/models)에서 키를 넣는 모델은 워크스페이스 단위다. 개인 키를 채팅에 입력하지 않는다. |
| 공식 기술 문서·코드 샘플 | [Microsoft Learn](https://learn.microsoft.com/en-us/training/support/mcp)의 검색·본문·코드 예제 3개를 에이전트의 도구 포트에 연결했다. | 공개 기술 키워드로 검색한다. Office 문서 검색과 PPTX 파일 생성은 별도 작업이다. |
| 공개 저장소 | [DeepWiki](https://docs.devin.ai/work-with-devin/deepwiki-mcp)의 read_wiki_structure와 read_wiki_contents를 연결했다. | 공개 GitHub 저장소명만 사용한다. 미색인 저장소는 원문과 라이선스를 직접 확인한다. 코드 푸시·비공개 저장소 접근 권한은 부여하지 않는다. |
| 일정·길이 | 빌더 기본 현재 날짜와 계산기를 연결했다. | Asia/Seoul의 오늘을 먼저 확인한다. 각 작업의 의존 순서와 발표·영상 합계를 검산한다. |
| 개인 외부 계정 | Notion·Slack·Drive·Calendar를 학생 본인의 Claude에서 선택한다. | 권한이 없으면 표·공지 초안·파일·ICS로 계속한다. |

### 부록 · 기존 공용 Slack 연동 유지보수

1. 관리자는 [Slack 앱 설정](https://api.slack.com/apps)에서 팀 앱에 봇 권한 [chat:write](https://docs.slack.dev/reference/methods/chat.postMessage/)를 부여하고 해당 워크스페이스에 설치한다. 공지할 채널에만 앱을 초대한다. 채널 정보에서 채널 ID를 확인한다.
2. 빌더의 **조선배 팀 프로젝트 MCP 서버**에서 시크릿에 `SLACK_BOT_TOKEN`, 환경 변수에 `SLACK_TEAM_PROJECT`와 `SLACK_CHANNEL_ID`를 지정한다. 첫 번째 ID는 조선배 프로젝트 ID, 두 번째는 Slack 채널 ID다. DM과 임의 채널 입력은 받지 않는다. Notion은 `NOTION_TOKEN`을 시크릿에, `NOTION_PARENT_ID`와 `NOTION_TEAM_PROJECT`를 환경 변수에 설정한다. [Notion 페이지 생성](https://developers.notion.com/reference/post-page)과 [빌더 MCP 설정](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp)을 참고한다.
3. 새 설정과 도구가 포함된 MCP 릴리즈가 운영 중이면 Agent 편집기의 MCP 도구 카드에서 필요한 도구를 선택해 연결한다. 서버 설정이 바뀌면 기존에 검수한 릴리즈에 자동으로 적용됐다고 가정하지 않는다.
4. 대표가 계획을 승인하고 **Slack 공지 미리보기**에서 채널 ID와 보낼 본문을 읽는다. `preview_slack`은 전송하지 않는다. 대표가 같은 전송을 명시적으로 승인한 경우 `send_slack`이 10분간 유효한 일회용 확인값을 사용한다. 내용 변경·채널 변경·시간 초과 시 다시 미리 본다. 결과가 불분명하면 채널을 먼저 확인한다. 같은 내용의 자동 재전송은 없다.
5. Notion은 승인본당 하위 페이지 한 장을 만들고 당시의 목표·기준·작업 상태를 적는다. 계속 동기화된다고 안내하지 않는다. 입력이 없으면 같은 화면에서 작업표와 복사용 공지, 프로젝트 폴더에서 ICS를 받는다. 키를 지시문·지식 문서·채팅·Git에 넣지 않는다.

### 기존 설정 가이드

2026년 12월 4일 기준. 대표 계정으로 빌더에 접속해 조선배 MCP를 Git 소스 빌드로 띄운다. 이미 운영 중인 서버가 있으면 공개 HTTPS 주소로 연결할 수 있다. 이 도구로 과제 접수부터 투표, 역할 수락, 발표 계획, 제출 점검까지 시연한다. 원 기획의 킥오프 결과물을 Notion 페이지로 보여 줄 때 Notion을 연결한다. Drive 원문 가져오기와 Google Calendar 직접 등록은 각각 선택할 수 있다. [Git 빌드 입력값](../docs/builder-deploy.md) · [공모전 빌더 공지](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673)

## 누가 무엇을 준비하나

**학생이 혼자 시작할 때 필요한 연결은 0개다.** [PC 시작 폴더](../조선배-시작폴더/시작하기.md)를 복사해 일반 대화 앱에서 쓴다. 공모전의 빌더 운영판에서는 팀의 자료·표·수락을 공유하고 ‘프로젝트 폴더’에서 같은 구조로 내려받는다. [설치 없는 시작 ZIP](../조선배-시작폴더.zip)

| 용도 | 직접 준비할 사람과 항목 | 연결 위치와 완료 기준 |
| --- | --- | --- |
| **출품 필수 · Be My Agent 빌더** | 참가 대표가 등록한 이메일로 초대를 받아 첫 비밀번호를 설정한다. 함께 제작할 개발자가 있으면 조직과 워크스페이스에 초대한다. | 해당 워크스페이스에서 Agent를 만들 수 있어야 한다. 첫 초대를 계속 받지 못하면 빌더 고객지원에 재발송을 요청한다. [로그인 안내](https://docs.be-myagent.ai/provider-guide/account/login) · [빌더 고객지원](https://help-bemyagent.kakaoenterprise.com/hc/ko/requests/new) |
| **조선배 필수 · 자체 MCP** | Git 빌드는 저장소 읽기 토큰을 준비한다. 외부 연결을 택하면 운영 중인 HTTPS `/mcp` 주소와 필요한 인증 헤더를 준비한다. 두 방식 모두 SQLite 파일을 유지할 공간이 필요하다. | 빌더 **리소스 → MCP Server → MCP Server 생성**에서 방식을 선택한다. 자체 빌드는 검수·배포 후 **운영 중**, 외부 연결은 **사용 가능** 상태에서 팀 생성·재조회를 확인한다. [MCP 등록 가이드](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) |
| **대화·Knowledge · 빌더 안에서 설정** | 제작자가 같은 워크스페이스에서 도구 호출 지원 대화 모델과 한국어 문서를 검색할 임베딩 모델을 확인한다. 운영자 제공 모델을 쓸 때 개인 GPT·Claude API 키나 별도 벡터 DB 계정은 필요 없다. 자체 모델을 선택할 때만 해당 제공자의 자격 증명을 준비한다. | 대화 모델을 에이전트 카드에 지정하고, 임베딩으로 [운영 문서 10개](knowledge/)를 색인한다. **처리 완료** 후 Knowledge를 도구 모드로 연결하고 실제 질문에서 근거 문단을 확인한다. [모델](https://docs.be-myagent.ai/provider-guide/flow/editor/models) · [Knowledge](https://docs.be-myagent.ai/provider-guide/flow/editor/knowledge) |
| **Notion 승인본 · 기획서의 킥오프 시연** | Notion 워크스페이스 **소유자**가 내부 연결을 만들고, 연결에 시연용 상위 페이지의 읽기·콘텐츠 추가 권한을 준다. | 조선배 서버가 Notion 공식 REST API로 승인 버전의 하위 페이지를 만든다. 같은 승인본을 다시 요청하면 한 페이지여야 한다. 미연결 시 승인본 조회와 계획 Markdown을 제공한다. [Notion 내부 연결](https://developers.notion.com/guides/connections-and-tokens/internal-connections) |
| **Drive 원문 가져오기 · 선택** | Google 계정 소유자가 시험할 문서를 열 수 있어야 한다. Cloud 프로젝트를 설정할 권한자와 협력해 해당 OAuth 앱에 읽기를 승인한다. | 조선배 서버에서 Google Drive MCP를 호출한다. 대표가 지정한 파일 ID의 본문 한 구절까지 확인한다. 미연결 시 파일 첨부·본문 붙여넣기를 사용한다. 일반 링크만 주면 북마크로 보관한다. [Drive 도구](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/read_file_content) |
| **Calendar 일정 등록 · 선택** | Drive와 같은 Google 계정·Cloud 프로젝트를 쓸 수 있다. 팀 캘린더 ID, 해당 계정의 일정 쓰기 권한, OAuth 일정 범위가 필요하다. Calendar만 선택해도 된다. | 팀원이 입력한 가능 시간으로 공통 후보를 먼저 계산한다. 대표가 확정하면 조선배 서버가 Google Calendar MCP로 한 건을 등록한다. 미연결 시 후보표와 캘린더 파일(ICS)을 사용한다. [Calendar 도구](https://developers.google.com/workspace/calendar/api/v3/reference/mcp/tools_list/create_event) |
| **팀원 참여 · 별도 서비스 가입 없음** | 조선배의 팀 대표가 팀원 이름별 일회용 초대 코드를 발급한다. 각 팀원은 자기 세션에서 자기 코드로 참여한다. | 팀원은 개인 프로젝트 키로 희망 역할·표·가능 시간·분담 수락을 기록한다. 빌더 제작자 권한이나 팀원별 Google·Notion 로그인을 요구하지 않는다. [팀 권한 구현](../joseonbae/store.py) |

첫 운영판은 빌더 대화와 배포 API를 사용한다. 카카오톡 방 초대·개별 메시지는 제휴 이후 단계다. 비공개 GitHub 저장소의 읽기 권한은 빌더가 소스를 가져올 때 사용한다. 학생 팀원은 조선배 초대 코드로 참여한다. MCPJam은 위젯 개발 시험에 쓸 수 있다. [공모전 주제](https://aifactory.space/ko/competitions/9323) · [운영팀 Q&A 정리](../docs/provider-guide.md) · [포팅 안내](https://docs.be-myagent.ai/provider-guide/flow/porting)

## 서버 운영자에게 필요한 설정

| 설정 위치 | 값의 출처와 적용 범위 |
| --- | --- |
| **조선배 호스트** | `JOSEONBAE_PUBLIC_ORIGIN`에는 `https://mcp.example.org`처럼 경로를 뺀 공개 주소를, `JOSEONBAE_API_KEY`에는 운영자가 생성한 서버용 비밀 키를, `JOSEONBAE_DB`에는 지속 디스크의 SQLite 파일 경로를 넣는다. 빌더에는 `https://mcp.example.org/mcp`처럼 전체 주소와 같은 서버 키를 넣는다. 배포본에 지시문, Knowledge 원문과 빌드한 위젯을 포함한다. [서버 설정](../docs/contest-guide.md#대회-빌더-연결) |
| **Notion을 선택한 서버** | `NOTION_TOKEN`은 내부 연결의 API 토큰, `NOTION_PARENT_ID`는 그 연결에 공유한 상위 페이지 ID다. `NOTION_TEAM_PROJECT`에는 이 연결을 쓸 **조선배의** `project_id`를 넣는다. [Notion 구현](../joseonbae/notion.py) |
| **Google을 선택한 서버** | `GOOGLE_USER_CREDENTIALS`는 사용자가 OAuth에 동의한 뒤 발급된 `authorized_user` JSON **파일의 경로**다. 클라이언트 ID를 만들 때 받은 설정 파일은 동의 과정에 쓴다. `GOOGLE_TEAM_PROJECT`는 **조선배의** `project_id`, `GOOGLE_TEAM_CALENDAR`는 일정 등록을 선택할 때만 넣는 캘린더 ID다. `GOOGLE_MCP_ACCESS_TOKEN`은 단기 시험용 대안이다. [Google 구현](../joseonbae/workspace.py) |
| **빌더 운영 API를 호출하는 환경** | 제작자가 **설정 → API 키**에서 호출 대상을 조선배로 지정해 발급한다. 심사 호출에는 빌더가 제공한 `/agent/v1/run`까지의 POST 주소와 이 키를 쓴다. 키는 서버 측 호출 환경에 보관한다. [릴리즈 Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints) |

시연 팀을 먼저 생성하면 `get_project`의 구조화 결과에서 `project_id`를 얻을 수 있다. 현재 Google·Notion·Slack은 서비스별로 서버 한 대에서 지정한 조선배 프로젝트 한 곳에 연결된다. 심사자가 새 팀을 만들면 기본 협업 기능을 쓰고, 외부 기록까지 재현할 때는 해당 권한이 설정된 시연 팀에서 진행한다. 여러 팀이 각자 외부 계정을 연결하는 버전에는 팀별 자격 증명 저장·철회가 추가로 필요하다. [팀 상태와 접근 권한](../joseonbae/store.py)

### 외부 계정에서 할 일

1. **Notion** — 소유자가 개발자 포털에서 시연용 워크스페이스를 선택해 API 토큰 방식의 내부 연결을 만든다. 콘텐츠 읽기·추가를 허용하고 **Content access**에서 상위 페이지를 지정한다. 대표가 확정한 역할표를 내보낸 뒤 하위 페이지에서 담당자·기한·체크박스를 확인한다. 동기화 방향은 조선배 승인본에서 Notion으로 한 방향이다. [내부 연결 생성·페이지 접근](https://developers.notion.com/guides/connections-and-tokens/internal-connections)
2. **Google** — Cloud 프로젝트에서 사용할 제품 API와 그 제품의 MCP 서비스를 모두 켠다. **Google Auth Platform → Clients**에서 AI 에이전트용 OAuth 클라이언트로 설정하고, 문서·캘린더에 접근할 Google 사용자가 필요한 범위에 동의한다. Drive는 앱에 선택·공유된 파일이면 `drive.file`, 허용된 기존 자료를 읽어야 하면 `drive.readonly`를 검토한다. 일정 생성·조회에는 `calendar.events`를 쓸 수 있다. 두 기능을 쓸 때 한 계정으로 두 범위를 함께 승인할 수 있다. 조직 정책이 앱을 제한하면 Google 관리자에게 허용 여부를 확인한다. [Google MCP 설정](https://developers.google.com/workspace/guides/configure-mcp-servers) · [사용자 자격 파일 만들기](https://docs.cloud.google.com/docs/authentication/set-up-adc-local-dev-environment) · [Drive 읽기](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/read_file_content) · [일정 조회](https://developers.google.com/workspace/calendar/api/v3/reference/mcp/tools_list/list_events)
3. **Google 실계정 검증** — 도구 목록은 로그인 전에도 조회할 수 있다. 조선배는 사용자 자격 파일에 기록된 OAuth 범위를 읽어 Drive와 Calendar를 따로 표시한다. 범위 정보가 없는 자격 파일이나 단기 토큰에서는 설정된 기능을 후보로 표시하므로 지정한 문서의 본문·일정의 링크를 받아 실제 접근 권한을 확인한다. [Google 연결 구현](../joseonbae/workspace.py) · [Google MCP 설정과 오류 진단](https://developers.google.com/workspace/guides/configure-mcp-servers)

현재 조선배 클라이언트에는 Google의 추가 확인 양식(`elicitation`)을 사용자에게 전달하는 처리가 없다. 대상·정책상 그 승인이 필요하면 사용자의 선택을 전달하는 흐름을 구현한 뒤 다시 시험한다. 그 전에는 첨부와 ICS로 시연할 수 있다. 외부 사용자용 OAuth 앱을 **Testing**으로 두면 이 범위의 갱신 토큰은 7일 후 만료되므로, 심사 때 사용할 자격의 유효기간도 확인한다. [Google 사용자 승인](https://developers.google.com/workspace/guides/mcp-elicitation) · [Google 토큰 만료 조건](https://developers.google.com/identity/protocols/oauth2#expiration)

## 팀 대화와 도구의 역할

대표가 **⋯ → 프로젝트 폴더 → 팀이 확정하면 자동 기록**을 한 번 선택하면 이후 계획 승인과 회의 확정에 연결된 서비스를 사용한다. 일회성 기록 버튼도 사용할 수 있다. Drive 링크 읽기는 해당 자료를 등록하는 시점에 시도한다. Google·Notion에 쓰지 못해도 내부 승인본과 팀 회의는 유지된다. 비공개 외부 링크를 직접 열 팀원에게는 해당 서비스의 열람 권한이 필요하다.

폴더에 담긴 ICS에는 확정한 회의·현재 기한이 들어간다. 개인 알림을 원하면 ICS의 하루 전 알림을 선택하거나 앱의 예약 기능에 날짜를 담은 요청문을 전달한다. ChatGPT는 계정에 예약 기능이 제공된 경우 대화에서 예약을 요청할 수 있다. Claude에서는 Cowork의 예약 기능을 사용할 수 있다. 등록 여부는 각각의 앱에서 확인한다. [ChatGPT 예약](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) · [Claude Cowork 예약](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork)

| 팀이 하는 일 | 설계와 실제 저장 위치 |
| --- | --- |
| 안내문 접수, 빠진 조건 확인 | 빌더의 대화형 답변 템플릿에서 채팅 입력 → 에이전트 → 채팅 출력을 연결한다. 공지·파일은 Slack 업로드나 MCP 자료 도구로 받아 읽고 목적·기간·산출물·양식·팀원·희망 역할 중 빠진 것만 묻는다. 발표가 있으면 청중·시간·구간별 담당·리허설까지 제안한다. 확인한 조건은 조선배 MCP가 프로젝트에 저장한다. |
| 회의 운영, 역할 제안, 브레인스토밍, 자료 조사, 일정·참여 저조 대응 | 모델은 공용 Knowledge에서 운영 방법을 찾는다. 팀별 공지·초안·희망 역할·투표는 해당 프로젝트에서 조회한다. 응답 시한이 지나면 선택·연장·도움을 제시하고, 재배정에는 당사자 의사를 확인한다. 회의법이나 연구 자료원 안내에 외부 플랫폼 계정은 필요 없다. |
| 투표, 역할 조정, 회의록, 발표·제출 점검 | 조선배 MCP가 투표와 가능 시간을 집계하고, 버전별 수락·대표 승인·담당·기한·산출물을 SQLite에 보관한다. 세션은 사람마다 분리한다. `session_id`는 대화와 파일을 이어 주고, 각 사람의 `project_key`가 팀 행동 권한을 정한다. |
| 화면과 외부 기록 | 호스트가 지원하면 공식 MCP Apps 위젯을 띄운다. 텍스트에서도 동일한 도구로 결정·수락할 수 있다. 개발자 Playground는 제작 점검에 쓰고 실제 팀별 대화와 첨부는 배포 API에서 검증한다. 웹에서 학생이 접속하는 화면을 제공할 때는 서버가 빌더 호출 키를 보관한다. Google·Notion 호출은 조선배의 팀 권한과 대표 확인을 거친다. |

카드별 포트, 기획서 사례별 도구명과 자료는 [전체 통합 설계](README.md), 빌더에 넣을 문구는 [에이전트 지시문](../builder-instructions.md), 가상 팀원 네 명의 입력과 기대 결과는 [심사 리허설](acceptance.md)에서 확인한다.

## 연결 완료를 판정하는 순서

1. **대표 계정과 서버 주소** — 대표가 워크스페이스를 열고, 서버 운영자가 공개 `/mcp` 주소와 지속 디스크를 확인한다. 서버 키는 호스트와 빌더 인증 헤더에 직접 설정한다. 계정 비밀번호·키·OAuth 파일은 채팅, 제안서, 시연 영상에 싣지 않는다.
2. **기본판** — 외부 서비스 없이 자료가 있는 팀과 없는 팀을 각각 시작한다. 다른 세션의 네 팀원이 투표하고 현재 버전의 분담을 검토한 뒤 대표가 승인한다. Knowledge 검색 근거, 8분 발표안의 합계 480초, 위젯과 텍스트 각각의 동작을 확인한다.
3. **릴리즈** — 저장본으로 에이전트 릴리즈를 만들어 운영자 검수를 받고, **검수 완료 → 배포하기 → 운영 중**을 확인한다. 운영 API로 같은 세션에서 두 번째 메시지·첨부·결과 파일까지 시험한다. 공모전에 제출하는 주소는 이 빌더 운영 Endpoint다. 마감은 **12월 11일(금) 15:00 KST**다. [릴리즈 검수와 배포](https://docs.be-myagent.ai/provider-guide/releases) · [공모전 공지](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673)
4. **선택한 외부 기능** — 시연 팀에서 Drive 자료 한 건의 본문, Google 일정 한 건의 링크, Notion 승인본 한 건의 페이지 중 선택한 것을 실제로 확인한다. 같은 쓰기를 다시 요청해도 외부 기록이 한 건인지, 다른 팀의 요청은 거절되는지 확인한다. 현재 저장소의 Google·Notion 시험은 모의 응답을 사용한다. 참가팀 빌더의 모델 제공 상태·인라인 표시·운영 배포·외부 계정 권한은 실제 접속 후 결과를 기록한다. [연동 시험](../tests/test_projects.py) · [운영판 점검표](acceptance.md)
