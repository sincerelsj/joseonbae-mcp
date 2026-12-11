# 빌더에 MCP 서버 배포하고 운영하기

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
3. MCP가 **운영 중**이면 조선배 Agent의 **MCP 도구** 카드에서 서버를 골라 **도구 세트 → 에이전트의 도구**에 잇는다. [지시문](../builder-instructions.md)과 [Knowledge 10개](../builder/knowledge)를 연결하고 Playground에서 시험한다. 같은 시험 프로젝트가 서버 재시작 후에도 열리는지 본다.
4. Agent를 저장하고 **Agent 릴리즈 생성 → 검수 완료 → 배포하기**를 누른다. 운영 중인 Agent 릴리즈의 Endpoint 영역에서 기본 주소와 호출 예시의 전체 POST 주소를 확인한다. 최신 제출 폼에 제시된 형식을 따른다. [릴리즈 배포](https://docs.be-myagent.ai/provider-guide/releases) · [운영 Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints)

## MCP를 다시 배포하면 팀 기록이 사라진다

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

## 빌더 모니터링 숫자 읽는 법

MCP 서버 **모니터링** 탭의 호출 성공률은 실제 사용만 반영하지 않는다(#12).

- **릴리즈 직후 안전성 검사**가 도구마다 잘못된 입력으로 한 번씩 호출한다. 이 호출이 "도구 오류"로 한꺼번에 잡힌다. v1.3.2에서는 47개 중 43개가 14:18 한 분에 실패해 성공률이 32.9%로 보였다. 이벤트 이력의 "안전성 검사" 시각과 겹치는 호출은 빼고 본다.
- **`server/discover` 요청 오류**는 빌더가 연결할 때마다 먼저 보내는 MCP 2026-07-28 사양의 요청이다. 지금 쓰는 MCP Python SDK 1.30에는 없어서 오류로 남지만, 바로 뒤의 `initialize`·`tools/list`가 성공하므로 동작에는 영향이 없다. SDK 2.x로 올리면 처리할 수 있다.
- 실사용 오류는 호출 기록에서 `tools/call · <도구>`가 "도구 오류"인 행을 시각별로 보고, 같은 시각의 Playground·Slack 사용과 대조한다.
