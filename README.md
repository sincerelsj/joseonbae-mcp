# 조선배 팀 프로젝트

**내 PC에서 MCP 서버 띄우기** · 저장소를 받아 Docker 또는 Python으로 켜고 Claude Code·Cursor·VS Code·Claude Desktop에 연결한다. [로컬 실행 안내](LOCAL_MCP.md)

**팀 미니앱 개발판** — Slack의 ‘개인 메모리 연결’ 또는 팀방의 ‘개인 메모리와 웹 미니앱 연결’에서 팀 코드와 내 1회용 코드를 받습니다. 팀 서버의 `/miniapp/`에서 실제 팀 DB의 목표·업무·일정·최근 회의를 열 수 있습니다. 로컬 4인 영상팀 데모는 `python -m joseonbae.miniapp_demo`로 시작합니다. [내 앱 제작 안내와 API 양식](miniapp/README.md)

**Supabase PostgreSQL 개발판**　빌더의 MCP 서버 기본 설정은 서울의 조선배 전용 DB를 가리킨다. 기존 Slack 운영 릴리즈는 SQLite를 사용한다. 운영 변경 전에 [기존 기록 이전과 검증](builder/first-use-fixes.md)을 마친다. 개인 패키지를 쓰거나 로컬에서 연습할 때는 Supabase 가입이 필요 없다.

**팀 작업을 맞추려면**　분담을 확정한 뒤 Slack에서 `@joseonbae 통합 점검`을 연다. ‘내 AI 맥락’에서 필요한 내용만 개인 AI에 가져간다. 본인 업무의 ‘작업 공유’에서 요약과 참고한 버전을 선택한다. 참고한 원화가 바뀌면 영상 작업과 연결해 조율안을 보여 준다. 다른 안을 내면 양쪽이 다시 확인한다. 실제 수정본을 공유해야 버전 차이가 해소된다. 개인 AI 대화에 자동으로 접속하지 않는다. 새 버튼은 개발판에서 검증한 기능이다.

**지정한 Slack 채널에서 자동완성으로 `@joseonbae`를 고르고 `연습`을 보내면 된다.** 12월 8일 빌더에 배포한 MCP v1.1.3으로 브레인스토밍, 큰 계획, 역할, 세부 일정, 진행 관리를 확인했다. 실제 팀은 `@joseonbae 현황`을 사용한다. 기록은 운영 인스턴스의 임시 SQLite 파일에 저장되므로 교체 전에 내보낸다. Slack에서 사용자가 예약한 멘션의 전송과 답변을 확인했다. 조선배가 마감 공지를 자동 예약하는 기능은 아직 없다. [운영판과 Slack 팀방](builder/운영판-연결과-제출.md) · [검증 기록](builder/acceptance.md) · [제휴 후 카카오톡 개발 방향](builder/kakao-group-playbook.md) · [기획서와 영상용 예고 장면](docs/kakao-preview.md)

**PC에서 미리 체험하기**　로컬 서버를 시작하고 **4인 영상팀으로 팀방 체험**을 누르거나 주소 끝에 `/#together`를 붙인다. 위쪽에서 가상 팀원으로 전환해 답하고 대표로 돌아와 투표를 연다. 기존 완성 예시 `/#example`과 달리 후보, 개인 응답, 회의 가능 시간은 비워 둔다. 시연용 주간 분담은 수정 가능한 초안이다.

실제 팀은 **새 팀방 만들기 → 별칭 입력 → 팀원 초대**에서 한 사람씩 1회용 코드를 발급한다. 팀원이 같은 서버의 `/#join`에서 본인 코드로 들어오면 열린 질문과 투표가 보인다. 접속 키를 URL에 넣지 않는다. 팀방은 보이는 동안 5초마다 새 응답을 확인한다. 지금 열려 있는 질문 하나에 답하고, 팀에 보여 줄 참고 메모를 붙여 넣거나 TXT·MD·CSV에서 읽을 수 있다. 공지와 투표 안내문은 직접 복사해 전달하며, 투표 알림 파일은 개인 캘린더에 추가해야 한다.

`127.0.0.1`은 같은 PC 전용이다. 다른 기기는 동일한 서버에 접근해야 한다. API 키로 보호한 빌더용 MCP를 브라우저에 직접 노출하거나 팀원에게 서버 키를 전달하지 않는다. 공개용 웹은 사용자 인증·접근 제어가 있는 호스트에 연결해야 한다. 카톡 자동 초대, 기본 투표 조회와 메시지 예약 발송은 이 시연에 포함하지 않는다.

[카톡방 진행안과 A~D조 검증 기준](builder/kakao-group-playbook.md) · [팀플 26개 기능별 공개 스킬 조사](docs/team-skill-research.md)

[4인 영상팀 QA 재현 순서](builder/acceptance.md) · 예시의 오른쪽 위에서 가상 팀원을 바꿔 투표와 역할 조정을 직접 해 볼 수 있다. **팀 활동 → 진행 점검**에서 팀 공지, 첫 주제 확정과 업무 시작, 중간 수정과 최종 불일치, 희망 업무 반영을 함께 확인한다. **팀원·역할 → AI에게 초안 맡기기**에서 자막과 대본을 준비한다. 현재 로컬 개발본에서 시험할 수 있다.

**[내 Claude와 조선배 사용법](builder/knowledge/personal.md)** · 계정 없이 브라우저에서 회의와 아이디어를 정리하고 개인 점검용 ICS를 받는다. 프로젝트 오른쪽 위 **⋯ → 개인 도구**에서 작업별 요청문을 복사할 수도 있다. 본인 Claude에서만 필요한 서비스에 로그인한다. 공모전 에이전트는 빌더에서 동작하며 개인 앱은 선택 사항이다.

개인용 묶음은 Node.js와 Python이 있는 개발 PC에서 `npm ci` 후 `npm run desktop`으로 만든다. `build/joseonbae-personal.zip`에 안내서, 오프라인 HTML과 서명하지 않은 로컬 확장 `joseonbae.mcpb`가 담긴다. [확장 소스](desktop/server.mjs)는 stdio로 화면을 여는 도구 하나만 제공한다. 개인 앱에 API 키를 넣거나 빌더 운영 Endpoint를 등록할 필요가 없다.

**개발 브랜치에서 체험하기** · 로컬 미리보기 첫 화면의 **4인 팀 예시로 둘러보기**를 누르면 [비 마이 에이전트 공모전](https://arena.aifactory.space/bemyagent)의 조선배 시연 영상 제작 예시가 열린다. 첫 화면에 공식 링크를 넣거나 공모전명과 연도가 표시된 요강 PDF를 한 개 올려도 된다. 네 명이 첫날 아이디어를 모은 뒤 시나리오, 웹툰 콘티와 원화, 실제 화면 녹화, 편집과 검수를 나눠 맡는다. **7일 일정**에서 하루 전 알림이 들어 있는 캘린더 파일을 받고, **웹툰·영상**에서 여섯 장면의 콘티, 촬영 대본, SRT 자막을 확인한다. 공모전의 영상 제한은 5분이고 예시 편집 목표는 3분이다. 기존 팀의 바로가기는 유지한다.

운영판은 기본 Claude, 팀 운영 가이드 10개, 하네스 스킬 10개, 날짜·계산기와 빌더에 호스팅한 조선배 MCP를 사용한다. 세션 작업 공간 카드는 넣지 않는다. 운영 API로 파일을 주고받는 기능인데 조선배는 쓰지 않고, API 키당 동시 세션 2개 한도에 걸려 Slack 상담이 막힌다(#5). 외부 문서 검색 노드는 검수 과정에서 제외했다. [계정별 연결과 권한](builder/connections.md)과 [시연 순서](builder/acceptance.md)를 참고한다.

조선배는 팀플 안내문을 읽고 팀원에게 빠진 조건을 물은 뒤 역할·일정·발표 계획을 제안한다. 공모전에서는 대회가 제공하는 에이전트 빌더에서 대화 지침을 설정하고 조선배를 제작·배포한다. 이 저장소의 MCP 서버는 빌더가 호출할 자료 읽기, 역할 분담, 일정 저장 도구를 제공한다.

**구조 한눈에 보기** · Slack 명령·상담·빌더 대화가 MCP 서버와 빌더 Agent를 어떻게 지나는지 [아키텍처 문서](docs/architecture.html)에 정리했다.

## 카카오 빌더에서 Git으로 도구 서버 띄우기

참가 대표 계정으로 빌더에 로그인한 뒤 **리소스 → MCP Server → MCP Server 생성 → Git 소스 빌드**를 고른다. 이 방식에서는 빌더가 서버를 실행하며 개인 PC는 꺼도 된다. [공식 MCP 등록 가이드](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp)

| 빌더 입력란 | 조선배에 넣을 값 |
| --- | --- |
| 이름 / Slug | 조선배 팀 프로젝트 / `joseonbae-mcp` (워크스페이스에서 사용 가능할 때) |
| Git URL | `https://github.com/sincerelsj/joseonbae-mcp.git` |
| 브랜치/ref | `release` · 릴리즈 내용에 배포한 커밋 해시를 적는다. 이전 운영 MCP v1.1.1 원본은 `54f7ec6` |
| Dockerfile 경로 / 컨테이너 포트 | `Dockerfile` / `8000` |
| 저장소 인증 토큰 | 사용자 GitHub의 fine-grained PAT를 이 비공개 저장소 하나에만 허용하고 `Contents: Read-only`로 설정해 빌더의 이 칸에 입력한다. [GitHub 토큰 발급 안내](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) |

**브랜치 역할** · `dev`는 작업 기준이다. 이슈 단위로 고친 내용을 여기에 쌓는다. `release`는 `dev`에서 내보낼 시점을 옮겨 오는 브랜치로, push할 때만 OS별 CI가 돌고 **빌더 MCP 서버가 이 브랜치를 빌드한다**(`git push origin dev:release` → CI 통과 확인 → 빌더에서 MCP 릴리즈 생성). `main`은 12월 7일 판에 머물러 있고, 검증을 마친 `dev`를 병합해 안정판으로 쓴다. `codex/*`는 이전 실험과 배포 기록으로만 보관한다.

1. 서버를 생성한 뒤 **서버 상세 → 릴리즈 생성 → 검수 완료 → 배포하기**를 진행한다. **자원 수는 반드시 1이다.** 인스턴스마다 SQLite 파일이 따로 있어서 2 이상이면 팀 기록이 인스턴스별로 갈라진다. Slack은 같은 앱에 연결된 서버가 이미 있으면 뒤에 뜬 서버가 이벤트를 받지 않고 `other_instance_connected`로 기다리지만(#6), 빌더 Agent의 MCP 도구 호출이 어느 인스턴스로 갈지는 막을 수 없다. 배포 확인 창에서 표시하는 사용료를 확인한다. 컨테이너의 도구 경로는 `/mcp`, 상태 확인 경로는 `/health`다.
2. 빌더 운영본에서는 `JOSEONBAE_DB=/tmp/joseonbae/projects.sqlite3`로 설정한다. 기본 경로에서는 저장에 실패했다. 임시 저장이므로 인스턴스를 한 개로 유지하고 교체나 재시작 전 팀 자료를 내보낸다. 장기 운영 전에는 플랫폼에서 허용한 영속 저장소와 복원 방법을 검증한다.
3. MCP가 **운영 중**이면 조선배 Agent의 **MCP 도구** 카드에서 서버를 골라 **도구 세트 → 에이전트의 도구**에 잇는다. [지시문](builder-instructions.md)과 [Knowledge 10개](builder/knowledge)를 연결하고 Playground에서 시험한다. 같은 시험 프로젝트가 서버 재시작 후에도 열리는지 본다.
4. Agent를 저장하고 **Agent 릴리즈 생성 → 검수 완료 → 배포하기**를 누른다. 운영 중인 Agent 릴리즈의 Endpoint 영역에서 기본 주소와 호출 예시의 전체 POST 주소를 확인한다. 최신 제출 폼에 제시된 형식을 따른다. [릴리즈 배포](https://docs.be-myagent.ai/provider-guide/releases) · [운영 Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints)

### MCP를 다시 배포하면 팀 기록이 사라진다

빌더 MCP는 팀 기록을 컨테이너 안의 SQLite(`/tmp/joseonbae/projects.sqlite3`)에 둔다. 외부 DB는 검수에서 반려됐고(v1.2.4), 영구 볼륨은 공개 문서에 없다(#8 문의). 그래서 **새 MCP 릴리즈 배포, 배포 중지 후 재시작, 컨테이너 교체** 때 아래가 모두 사라진다. 모니터링 기준 최근 7일 인스턴스 재시작은 0회였다.

- 팀 기록(목표, 회의, 투표, 역할, 일정, 자료)
- 팀원 접근 키(`project_key`)와 초대 코드. 기존 키는 "접근할 수 없는 프로젝트"가 된다
- Slack 채널과 팀의 연결, Slack 사용자와 팀원의 연결. 채널에서 다시 "이 채널에서 팀을 시작할까요?"가 나온다

**확인 방법**: MCP 도구 `slack_team_status`의 `server_started_at`(서버 시작 시각, UTC)과 `projects`(이 서버가 가진 팀 수)를 본다. 시작 시각이 바뀌고 팀 수가 0이면 기록이 초기화된 것이다. 인증 없는 `/health`에는 시작 시각만 나온다.

**운영 절차**
1. 심사·시연 기간에는 MCP를 다시 배포하지 않는다. 코드 수정은 `dev`에 쌓아 두고 기간이 끝난 뒤 한 번에 배포한다.
2. 꼭 배포해야 하면 그 전에 각 팀 대표가 `export_project_folder`(zip)로 팀 자료를 내려받는다. 이 ZIP은 열람용이고 팀을 되살리지는 못한다.
3. 배포 뒤 `slack_team_status`에서 `projects`가 0인지 확인하고, 시연 팀은 새로 만든다. Slack 채널에서는 `@joseonbae 시작 <팀 이름>`으로 다시 열고, 팀원은 **참여하기**를 다시 누른다. 빌더 대화의 새 `project_key`는 팀원에게 다시 전달한다.
4. 기존 릴리즈와 새 릴리즈가 잠깐 함께 떠 있어도 Slack은 먼저 붙은 쪽만 이벤트를 받는다(#6). 기존 릴리즈를 중지하면 새 릴리즈가 넘겨받는다.

### 빌더 모니터링 숫자 읽는 법

MCP 서버 **모니터링** 탭의 호출 성공률은 실제 사용만 반영하지 않는다(#12).

- **릴리즈 직후 안전성 검사**가 도구마다 잘못된 입력으로 한 번씩 호출한다. 이 호출이 "도구 오류"로 한꺼번에 잡힌다. v1.3.2에서는 47개 중 43개가 14:18 한 분에 실패해 성공률이 32.9%로 보였다. 이벤트 이력의 "안전성 검사" 시각과 겹치는 호출은 빼고 본다.
- **`server/discover` 요청 오류**는 빌더가 연결할 때마다 먼저 보내는 MCP 2026-07-28 사양의 요청이다. 지금 쓰는 MCP Python SDK 1.30에는 없어서 오류로 남지만, 바로 뒤의 `initialize`·`tools/list`가 성공하므로 동작에는 영향이 없다. SDK 2.x로 올리면 처리할 수 있다.
- 실사용 오류는 호출 기록에서 `tools/call · <도구>`가 "도구 오류"인 행을 시각별로 보고, 같은 시각의 Playground·Slack 사용과 대조한다.

## 공모전에서 시작하기

**설치 없이 팀플을 시작하려면** [PC 시작 폴더](조선배-시작폴더/시작하기.md)를 복사하거나 [시작 폴더 ZIP](조선배-시작폴더.zip)을 푼다. 일반 ChatGPT·Claude에 인용문과 과제 공지를 주고 같은 폴더에서 진행할 수 있다. 조선배 앱에서는 **⋯ → 프로젝트 폴더**에서 실제 팀 자료를 ZIP으로 내려받는다. 지원 브라우저의 로컬 미리보기에서는 **PC 폴더에 저장**도 쓸 수 있다. 승인본·초안과 확정 회의를 구분하고, 원본 첨부 대신 앱이 보관한 본문을 내보낸다. 원본 파일은 팀이 받아 둔 사본을 함께 보관한다.

기본 경로에서는 각자가 개인 Claude의 Connectors에서 필요한 앱만 고른다. 조선배는 복사할 작업표와 공지, 개인 점검 일정 파일을 제공한다. 기존에 팀 전용 서버 연동을 따로 구성한 경우에만 대표가 공용 기록 기능을 선택할 수 있다. [계정·연결 준비표](builder/connections.md)

운영사무국이 안내한 빌더 오픈 시각은 **2026년 12월 4일(금) 14:00 KST**다. 대표 이메일로 초대 메일을 순차 발송한다. 대회가 지원하는 AI 토큰은 팀별 최대 60만 원 상당이며 모델 단가에 따라 사용 가능한 토큰 수가 달라진다. [참가자용 빌더 오픈 공지](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673)

조선배에 사용할 카드와 포트, 외부 MCP 등록, 세션·파일 시험, 릴리즈 호출 예시는 [조선배 빌더 가이드](docs/provider-guide.md)에 정리했다. 각 기능의 원문은 [공급자 가이드 97개 문서 색인](docs/provider-guide-index.md)에서 찾을 수 있다.

기획서의 A~D조를 구현할 때는 [기능별 빌더 통합 계획](builder/README.md)을 따른다. [Knowledge 문서 10개](builder/knowledge/)를 한 자료집으로 올리고, [4인 팀 심사 리허설](builder/acceptance.md)로 운영판을 확인한다.

1. 초대 메일 안내에 따라 비밀번호를 설정한 뒤 대표 계정으로 로그인한다. [공식 빌더](https://builder.be-myagent.ai)
2. **첫 Agent 생성과 배포 → 튜토리얼**을 따라 빌더를 익힌다. 조선배는 **대화형 답변** 템플릿(세션 컨텍스트 포함)에서 시작한다. 작업형 템플릿으로 만들었다면 **세션 작업 공간** 카드를 지운다(#5). Knowledge 검색 도구와 MCP 도구를 추가하고 에이전트 카드의 지시문에 한국어 대화 지침을 넣는다. [대화형 답변 실습](https://docs.be-myagent.ai/provider-guide/flow/templates/chat) · [조선배 지침](builder-instructions.md)
3. 위 Git 방식으로 띄운 서버가 **운영 중**이면 편집기의 MCP 도구로 선택한다. 빌더 외부 서버로 사용자 입력이 전송될 수 있는 검색 노드는 연결하지 않는다. [도구 연결 설정](builder/운영판-연결과-제출.md)
4. Playground에서 과제 공지를 준 팀에 이미 적힌 조건을 다시 묻지 않는지, PPT 제출만 언급한 팀에는 구두 발표 여부를 확인하는지 시험한다. 발표가 있으면 제안한 구간별 시간의 합도 확인한다.
5. 저장본으로 릴리즈를 만들고 운영자 보안 검수가 끝나면 직접 배포한다. 운영 API의 첫 응답에서 받은 `session_id`를 다음 요청에 보내 대화 기억과 파일 입출력을 시험한다. **릴리즈 운영 엔드포인트**, 기획서 PDF, 5분 이내 시연 영상 링크를 **12월 11일(금) 15:00 KST까지** 제출한다. [릴리즈 배포](https://docs.be-myagent.ai/provider-guide/releases) · [Endpoint 호출](https://docs.be-myagent.ai/provider-guide/testing/endpoints) · [공모전 제출 안내](https://arena.aifactory.space/bemyagent#dev)

빌더 이용·개발·배포 문의는 카카오 고객지원에서, 공모전 운영 문의는 운영사무국에서 받는다. [빌더 고객지원](https://help-bemyagent.kakaoenterprise.com/hc/ko/requests/new) · [운영사무국 이메일](mailto:cs@aifactory.page)

## 로컬 도구 서버 실행하기

Python 3.11 이상과 Node.js 22 이상이 필요하다. Windows·macOS·Linux 모두 [`scripts/dev.py`](scripts/dev.py) 하나로 준비·빌드·테스트·실행한다. OS별로 다른 것은 Python을 부르는 이름뿐이다.

| 작업 | Windows (PowerShell) | macOS·Linux (터미널) |
| --- | --- | --- |
| 처음 한 번 준비 (`.venv`, 패키지, Chromium, 빌드) | `py scripts/dev.py setup` | `python3 scripts/dev.py setup` |
| 로컬 서버 실행 | `py scripts/dev.py serve` | `python3 scripts/dev.py serve` |
| 다시 빌드 | `py scripts/dev.py build` | `python3 scripts/dev.py build` |

Windows에서 `py`가 없으면 `python`으로 바꿔 쓴다. Linux에서 Chromium 시스템 패키지가 없으면 `setup --browser-deps`를 붙인다. 가상 환경의 Python은 Windows에서 `.venv\Scripts\python.exe`, macOS·Linux에서 `.venv/bin/python`이다.

**Slack에서 시험하려면** 시험용 워크스페이스와 Slack 앱을 만들고 `.env`에 토큰을 넣은 뒤 `serve`로 켠다. 내 PC의 서버로도 실제 Slack 멘션을 받는다. [Slack 로컬 시험 절차](docs/slack-local-test.md)

**화면만 바로 사용하려면** [조선배 미리보기](http://127.0.0.1:7841/)를 연다. 파일 업로드, 역할 수정, 발표 초안 승인, 투표가 실제 프로젝트에 저장된다. 지난 프로젝트는 같은 브라우저의 첫 화면에서 다시 열 수 있다.

**선택 사항 · MCPJam으로 채팅 위젯 테스트**. 로컬 위젯을 점검할 때만 서버를 켠 채 다른 PowerShell에서 아래 명령을 실행한다. Windows PowerShell에서 `npm`이 막히면 `npm.cmd`를 쓴다. MCPJam이 브라우저에 전용 링크를 연다. 로그인 후 Playground에서 테스트 모델과 joseonbae 서버를 선택한다. [MCPJam 공식 저장소](https://github.com/MCPJam/inspector)

~~~bash
npm run chat
~~~

첫 메시지 예시

> 조선배, 팀플 시작하자. 민지는 조사, 준호는 디자인을 맡고 싶고 나는 발표를 할게. 안내문은 지금 줄 수 있어. 읽고 빠진 것만 물어봐 줘.

자료가 없을 때는 “안내문은 없어. 봄이랑 달이 팀원이고 12월 18일까지 교내 다회용컵 사용을 조사해. PDF 보고서와 8분 발표가 필요해”처럼 한 번에 말해도 된다. 공개 HTTPS 주소가 있으면 지원되는 ChatGPT 계정의 개발자 모드에서도 같은 서버를 연결할 수 있다. [ChatGPT 연결 안내](https://developers.openai.com/plugins/deploy/connect-chatgpt)

## 팀이 사용하는 순서

1. **과제 확인** · PDF, DOCX, PPTX, HWPX, TXT, MD 파일이나 안내문 본문을 받는다. 자료에서 찾은 조건은 대표가 확인해야 반영된다. 일반 URL은 북마크로 보관한다. 텍스트가 없는 스캔은 OCR을 거친 본문이 필요하다. 파일은 개당 3 MiB, 저장하는 본문은 자료당 32,000자까지다.
2. **필요한 질문** · 팀원과 희망 역할, 프로젝트 이름과 목적, 시작일·마감일, 산출물과 제출 양식 중 빠진 항목을 묻는다. PPT 제출만 명시된 과제는 구두 발표가 있는지 확인한다.
3. **초안 검토** · 담당자·기한·예상 결과물이 있는 계획을 제안한다. 발표가 있으면 시간과 청중을 받고 구간별 내용·발표자·리허설을 제안한다. 발표 시간을 모르면 5분을 가정했다고 표시한다. 대표가 수정하고 승인하면 팀원들이 진행 상태를 바꿀 수 있다.
4. **팀원 참여** · 대표가 팀 활동에서 이름별 1회용 초대 코드를 발급한다. 팀원은 자신의 브라우저에서 코드로 참여해 아이디어, 투표와 가능 시간을 기록한다. 조장 추천은 당사자가 수락할 때 확정한다. 팀원들이 같은 프로젝트에 접속하려면 모두 접근할 수 있는 서버 주소가 필요하다.
5. **제출 준비** · 회의 결정, 담당 업무 상태, 산출물별 최종 링크와 제출 형식을 확인한다. 승인한 역할표는 Markdown으로, 팀의 마감·공통 회의 후보는 캘린더 파일로 받을 수 있다. 마감 하루 전 알림은 내려받을 때 선택한다.

## 대회 빌더 연결

참가자가 공유한 12월 1일 운영팀 답변은 빌더 내부 검수와 외부 MCP 주소 직접 연결을 안내했다. PlayMCP 사전 등록은 필요하지 않다. 12월 4일 공개 공급자 가이드에서 외부 MCP는 도구 목록을 읽으면 **사용 가능**이 되고, 조선배 **Agent 릴리즈는 운영자 보안 검수 후 배포**한다. Git·이미지로 MCP 서버 자체를 빌더에 띄우는 경우에는 그 서버 릴리즈도 검수받는다. 외부 MCP의 응답 시간·크기 공통 상한과 MCP Apps 위젯의 인라인 표시는 공개 문서에서 확인되지 않았다. [MCP 등록 방식](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) · [릴리즈 검수](https://docs.be-myagent.ai/provider-guide/releases) · [조선배 검증 절차](docs/provider-guide.md)

- **도구 주소** · 로컬은 http://127.0.0.1:7841/mcp 이다. 배포 시 공개 도메인에 TLS를 설정하고 같은 /mcp 경로를 전달한다. 배포 서버에는 아래 환경 변수를 설정한 뒤 서버를 시작한다. SQLite 파일은 재배포 후에도 유지되는 디스크에 둔다.
- **인증** · API 키를 쓰면 빌더 인증 헤더 이름은 X-API-Key이다. 키 없이 시험하는 로컬 미리보기는 기본 루프백 주소에서 실행한다. 키를 설정한 배포에서는 헤더를 넣을 수 있는 호스트로 접속한다.
- **대화 지침** · [조선배 빌더 지침](builder-instructions.md)을 빌더의 에이전트 지침에 붙여 넣는다. 로컬 MCP 호스트도 같은 파일을 사용한다. 도구는 표준 MCP 텍스트와 구조화된 결과를 함께 돌려준다. 위젯을 표시하는 호스트에서는 조선배 화면도 열린다. 대회에 제출할 주소는 빌더가 배포한 에이전트의 운영 엔드포인트이다.

~~~powershell
# Windows PowerShell
$env:JOSEONBAE_PUBLIC_ORIGIN = 'https://your-domain.example'
$env:JOSEONBAE_API_KEY = '<빌더와 공유할 서버 키>'
$env:JOSEONBAE_DB = 'D:\joseonbae-data\projects.sqlite3'
~~~

~~~bash
# macOS·Linux
export JOSEONBAE_PUBLIC_ORIGIN='https://your-domain.example'
export JOSEONBAE_API_KEY='<빌더와 공유할 서버 키>'
export JOSEONBAE_DB="$HOME/joseonbae-data/projects.sqlite3"
~~~

기본 실행 주소는 127.0.0.1:7841이다. 리버스 프록시가 같은 호스트에 있으면 그대로 사용한다. 컨테이너에서 수신 주소나 포트를 바꿀 때는 HOST와 PORT를 지정한다. 상태 점검 주소는 /health이다.

## 선택 연동

프로젝트 정보 하단에서 연결용 프로젝트 ID를 확인할 수 있다. 프로젝트마다 접근 키를 따로 발급하며, 외부 계정은 서버 설정에 지정한 프로젝트에서만 사용한다. 현재 서버 한 개가 연결할 수 있는 외부 계정은 서비스별 한 팀이다.

| 기능 | 사용한 기존 도구 | 필요한 설정 |
| --- | --- | --- |
| 팀 채널 공지 | Slack Web API · chat.postMessage | SLACK_TEAM_PROJECT와 SLACK_CHANNEL_ID를 지정한다. SLACK_BOT_TOKEN은 서버 시크릿에만 넣는다. 대표가 채널과 내용을 보고 전송을 확인해야 한다. |
| 제출물 준비 | python-pptx, Markdown, SRT, Python unittest | 외부 계정이 없어도 제작 파일 ZIP을 받는다. 영상은 컷과 자막, 개발은 시작 코드와 테스트가 제공된다. |
| Google Drive 문서 읽기 | Google의 read_file_content MCP 도구 | GOOGLE_TEAM_PROJECT에 프로젝트 ID, GOOGLE_USER_CREDENTIALS에 사용자가 승인한 OAuth authorized_user JSON 파일 경로를 설정한다. 단기 테스트는 GOOGLE_MCP_ACCESS_TOKEN도 지원한다. |
| Google Calendar 회의 확정 | Google의 create_event, list_events MCP 도구 | 같은 OAuth 설정과 GOOGLE_TEAM_CALENDAR에 쓰기 권한이 있는 캘린더 ID가 필요하다. 전원 공통 후보를 대표가 확정하면 등록한다. |
| Notion에 승인본 기록 | Notion 공식 REST API의 하위 블록 조회와 페이지 생성 | NOTION_TEAM_PROJECT, NOTION_TOKEN, NOTION_PARENT_ID를 설정한다. 대상 상위 페이지를 내부 연결에 공유하고 읽기·콘텐츠 추가 권한을 부여한다. |

Google Cloud 프로젝트에서 사용할 Workspace API와 MCP 서비스를 활성화하고 해당 도구가 요구하는 사용자 OAuth 범위를 승인한다. 자격 증명은 서버 환경이나 별도 파일에서 읽는다. [Google Workspace MCP 설정](https://developers.google.com/workspace/guides/configure-mcp-servers) · [Drive 도구](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/read_file_content) · [Calendar 도구](https://developers.google.com/workspace/calendar/api/v3/reference/mcp/tools_list/create_event) · [Notion 연결](https://developers.notion.com/guides/connections-and-tokens/internal-connections)

## 재사용한 구현과 검증

통신과 위젯 연결에는 [공식 MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk), [TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk), [MCP Apps SDK](https://github.com/modelcontextprotocol/ext-apps)를 사용한다. 문서 본문은 [pypdf](https://github.com/py-pdf/pypdf), [python-docx](https://github.com/python-openxml/python-docx), [python-pptx](https://github.com/scanny/python-pptx), [defusedxml](https://github.com/tiran/defusedxml)을 사용해 읽는다. 일정 파일 생성은 [ics](https://github.com/adamgibbons/ics)가 담당한다. 이 저장소에는 팀별 권한, 질문 순서, 제출 조건 검증과 역할 배분을 구현했다.

| 테스트 | Windows (PowerShell) | macOS·Linux (터미널) |
| --- | --- | --- |
| 빌드 후 전체 테스트 | `py scripts/dev.py test` | `python3 scripts/dev.py test` |
| 일부만 (이름에 `slack`이 든 테스트) | `py scripts/dev.py test -k slack` | `python3 scripts/dev.py test -k slack` |
| Postgres 테스트 포함 (Docker 필요) | `py scripts/dev.py test --postgres` | `python3 scripts/dev.py test --postgres` |

`test`는 위젯·미리보기와 개인용 묶음(`npm run desktop`과 같은 산출물)을 먼저 빌드한다. 개인용 묶음이 없으면 브라우저·확장 테스트가 실패한다. Postgres 테스트는 기본으로 건너뛰며 `--postgres`를 주면 Docker로 임시 `postgres:17` 컨테이너를 띄웠다가 지운다. `release` 브랜치에 push하면 GitHub Actions가 Windows·macOS·Linux에서 같은 명령으로 테스트한다. Actions 탭에서 수동으로도 실행할 수 있다. [워크플로](.github/workflows/test.yml)

배포 이미지는 Docker로 확인한다. `docker build -t joseonbae-mcp:local .`로 빌드하면 제출판(`python -m joseonbae.submission`)이 기본 명령이 된다. `docker run --rm -p 127.0.0.1:18000:8000 joseonbae-mcp:local`로 띄운 뒤 `http://127.0.0.1:18000/health`가 `{"ok":true}`인지 본다.

테스트는 임시 데이터베이스에서 실제 MCP 연결과 브라우저 위젯을 실행한다. 개인용 확장은 묶음의 stdio 서버와 MCP Apps SDK 호스트에서, 오프라인 HTML은 네트워크를 끈 브라우저에서 검사한다. 기존 팀 공용 Google·Notion·Slack 호출에는 모의 응답을 쓴다. 개인 Claude의 로그인과 실제 예약·전송은 사용자가 직접 확인한다.
