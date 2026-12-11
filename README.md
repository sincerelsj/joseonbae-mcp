# 조선배 팀 프로젝트

조선배는 대학생 팀플을 돕는 에이전트다. 팀플 안내문을 읽고 팀원에게 빠진 조건을 물은 뒤 역할·일정·발표 계획을 제안하고, 회의 결정과 담당 업무를 이어 간다. 공모전 [비 마이 에이전트](https://arena.aifactory.space/bemyagent)의 빌더에서 Agent로 배포하고, 이 저장소의 MCP 서버가 Agent가 호출하는 팀 기록·역할 분담·일정 도구를 제공한다. 팀은 Slack 채널에서 `@joseonbae`를 불러 사용한다.

전체 구조는 [아키텍처 문서](docs/architecture.html)에 그림으로 정리했다.

## 바로 시작하기

| 하고 싶은 일 | 문서 |
| --- | --- |
| 내 PC에서 MCP 서버를 띄워 Claude Code·Cursor 등에 연결 | [내 PC에서 MCP 서버 띄우기](docs/local-mcp.md) |
| Slack에서 `@joseonbae`를 불러 써 보기 | [Slack 로컬 시험 절차](docs/slack-local-test.md) |
| 설치 없이 ChatGPT·Claude로 팀플 시작 | [PC 시작 폴더](조선배-시작폴더/시작하기.md) · [ZIP](조선배-시작폴더.zip) |
| 브라우저 미리보기와 4인 팀 예시 둘러보기 | [기능과 체험 방법](docs/features.md) |
| 코드 수정과 테스트 | [개발 환경과 테스트](docs/development.md) |

## 문서 색인

### 사용 안내

- [기능과 체험 방법](docs/features.md) · 미니앱, 팀 작업 맞추기, PC 미리보기, 팀이 사용하는 순서
- [내 Claude와 조선배 사용법](builder/knowledge/personal.md) · 개인 AI에서 팀 맥락을 가져오고 돌려주는 방법
- [Claude·ChatGPT에서 팀에 가져갈 내용](builder/팀-공유-양식.md) · 개인 AI 대화에 붙여 넣는 양식
- [팀 미니앱 만들기](miniapp/README.md) · 팀 DB를 읽는 내 앱과 API 양식
- [개인용 묶음 시작하기](desktop/quickstart.md) · 오프라인 HTML과 로컬 확장
- [선택 연동](docs/integrations.md) · Slack 공지, Google Drive·Calendar, Notion

### 빌더 배포와 운영

- [빌더에 MCP 서버 배포하고 운영하기](docs/builder-deploy.md) · Git 소스 빌드, 재배포 시 기록 소실, 모니터링 숫자 읽기
- [공모전 빌더에서 조선배 Agent 만들기](docs/contest-guide.md) · 공모전 일정, Agent 구성, 외부 MCP 연결
- [운영판과 Slack 팀방](builder/운영판-연결과-제출.md) · 현행 운영 구성과 도구 연결
- [제출판 데이터 처리](builder/submission-data.md) · 검수 요청에 적은 저장 방식
- [계정·연결 준비표](builder/connections.md)
- [빌더 지시문](builder-instructions.md) · [Knowledge 문서 10개](builder/knowledge/)
- [조선배를 위한 빌더 가이드](docs/provider-guide.md) · [공급자 가이드 97개 문서 색인](docs/provider-guide-index.md)

### 설계

- [아키텍처](docs/architecture.html) · Slack 명령·상담·빌더 대화가 MCP 서버와 Agent를 지나는 경로
- [제출 설계와 빌더 등록](builder/제출-설계.md)
- [빌더 통합 계획](builder/README.md) · 기획서 A~D조 기능별 구현 계획
- [프로젝트 운영과 배포](builder/프로젝트-흐름과-배포.md) · 팀의 단계별로 조선배가 돕는 일
- [개인 메모리·공유 메모리와 Slack 운영](builder/팀-메모리와-Slack-운영.md)
- [첫 사용자 문제 해결과 배포 순서](builder/first-use-fixes.md)
- [팀 공유 데이터 스키마](builder/team-share.v1.schema.json) · [Slack 앱 매니페스트](builder/slack-manifest.json)

### 검증 기록

- [빌더 연결·심사 리허설](builder/acceptance.md) · 4인 영상팀 QA 재현 순서
- [첫 사용자 QA](builder/qa/first-use/README.md) · [Slack 캡처](builder/qa/slack/)

### 기획과 조사

- [카톡방에 초대한다면](builder/kakao-group-playbook.md) · 제휴 후 카카오톡 개발 방향
- [기획서와 영상용 예고 장면](docs/kakao-preview.md)
- [팀플 기능별 공개 스킬 조사](docs/team-skill-research.md)

## 저장소 구조

```text
joseonbae/        MCP 서버 (FastMCP, Streamable HTTP /mcp)
ui/               채팅 위젯·미리보기 화면 소스 → npm run build → build/
miniapp/          팀 미니앱 정적 파일과 API 명세
desktop/          개인용 묶음(로컬 확장, 오프라인 HTML)
builder/          빌더 지시문용 Knowledge, 운영·설계 문서, QA 캡처
docs/             사용·배포·개발 문서
scripts/dev.py    준비·빌드·테스트·실행을 한 번에
tests/            unittest (실제 MCP 연결과 브라우저 위젯 포함)
조선배-시작폴더/    설치 없이 쓰는 팀플 폴더
```

## 브랜치

- `dev` · 작업 기준. 이슈 단위 수정을 쌓는다.
- `release` · `dev`에서 내보낼 시점을 옮겨 온다. push하면 Windows·macOS·Linux CI가 돌고, **빌더 MCP 서버가 이 브랜치를 빌드한다.**
- `main` · 12월 7일 판. 검증을 마친 `dev`를 병합해 안정판으로 쓴다.

자세한 배포 순서는 [빌더에 MCP 서버 배포하고 운영하기](docs/builder-deploy.md)를 본다.
