# 개발 환경과 테스트

## 로컬 개발 서버

코드를 고치거나 테스트할 때의 준비 방법이다. 서버만 띄워 MCP 클라이언트에 연결하려면 [내 PC에서 MCP 서버 띄우기](local-mcp.md)가 더 간단하다.

Python 3.11 이상과 Node.js 22 이상이 필요하다. Windows·macOS·Linux 모두 [`scripts/dev.py`](../scripts/dev.py) 하나로 준비·빌드·테스트·실행한다. OS별로 다른 것은 Python을 부르는 이름뿐이다.

| 작업 | Windows (PowerShell) | macOS·Linux (터미널) |
| --- | --- | --- |
| 처음 한 번 준비 (`.venv`, 패키지, Chromium, 빌드) | `py scripts/dev.py setup` | `python3 scripts/dev.py setup` |
| 로컬 서버 실행 | `py scripts/dev.py serve` | `python3 scripts/dev.py serve` |
| 다시 빌드 | `py scripts/dev.py build` | `python3 scripts/dev.py build` |

Windows에서 `py`가 없으면 `python`으로 바꿔 쓴다. Linux에서 Chromium 시스템 패키지가 없으면 `setup --browser-deps`를 붙인다. 가상 환경의 Python은 Windows에서 `.venv\Scripts\python.exe`, macOS·Linux에서 `.venv/bin/python`이다.

**Slack에서 시험하려면** 시험용 워크스페이스와 Slack 앱을 만들고 `.env`에 토큰을 넣은 뒤 `serve`로 켠다. 내 PC의 서버로도 실제 Slack 멘션을 받는다. [Slack 로컬 시험 절차](slack-local-test.md)

**화면만 바로 사용하려면** [조선배 미리보기](http://127.0.0.1:7841/)를 연다. 파일 업로드, 역할 수정, 발표 초안 승인, 투표가 실제 프로젝트에 저장된다. 지난 프로젝트는 같은 브라우저의 첫 화면에서 다시 열 수 있다.

**선택 사항 · MCPJam으로 채팅 위젯 테스트**. 로컬 위젯을 점검할 때만 서버를 켠 채 다른 PowerShell에서 아래 명령을 실행한다. Windows PowerShell에서 `npm`이 막히면 `npm.cmd`를 쓴다. MCPJam이 브라우저에 전용 링크를 연다. 로그인 후 Playground에서 테스트 모델과 joseonbae 서버를 선택한다. [MCPJam 공식 저장소](https://github.com/MCPJam/inspector)

~~~bash
npm run chat
~~~

첫 메시지 예시

> 조선배, 팀플 시작하자. 민지는 조사, 준호는 디자인을 맡고 싶고 나는 발표를 할게. 안내문은 지금 줄 수 있어. 읽고 빠진 것만 물어봐 줘.

자료가 없을 때는 “안내문은 없어. 봄이랑 달이 팀원이고 12월 18일까지 교내 다회용컵 사용을 조사해. PDF 보고서와 8분 발표가 필요해”처럼 한 번에 말해도 된다. 공개 HTTPS 주소가 있으면 지원되는 ChatGPT 계정의 개발자 모드에서도 같은 서버를 연결할 수 있다. [ChatGPT 연결 안내](https://developers.openai.com/plugins/deploy/connect-chatgpt)

## 재사용한 구현과 검증

통신과 위젯 연결에는 [공식 MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk), [TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk), [MCP Apps SDK](https://github.com/modelcontextprotocol/ext-apps)를 사용한다. 문서 본문은 [pypdf](https://github.com/py-pdf/pypdf), [python-docx](https://github.com/python-openxml/python-docx), [python-pptx](https://github.com/scanny/python-pptx), [defusedxml](https://github.com/tiran/defusedxml)을 사용해 읽는다. 일정 파일 생성은 [ics](https://github.com/adamgibbons/ics)가 담당한다. 이 저장소에는 팀별 권한, 질문 순서, 제출 조건 검증과 역할 배분을 구현했다.

| 테스트 | Windows (PowerShell) | macOS·Linux (터미널) |
| --- | --- | --- |
| 빌드 후 전체 테스트 | `py scripts/dev.py test` | `python3 scripts/dev.py test` |
| 일부만 (이름에 `slack`이 든 테스트) | `py scripts/dev.py test -k slack` | `python3 scripts/dev.py test -k slack` |
| Postgres 테스트 포함 (Docker 필요) | `py scripts/dev.py test --postgres` | `python3 scripts/dev.py test --postgres` |

`test`는 위젯·미리보기와 개인용 묶음(`npm run desktop`과 같은 산출물)을 먼저 빌드한다. 개인용 묶음이 없으면 브라우저·확장 테스트가 실패한다. Postgres 테스트는 기본으로 건너뛰며 `--postgres`를 주면 Docker로 임시 `postgres:17` 컨테이너를 띄웠다가 지운다. `release` 브랜치에 push하면 GitHub Actions가 Windows·macOS·Linux에서 같은 명령으로 테스트한다. Actions 탭에서 수동으로도 실행할 수 있다. [워크플로](../.github/workflows/test.yml)

배포 이미지는 Docker로 확인한다. `docker build -t joseonbae-mcp:local .`로 빌드하면 제출판(`python -m joseonbae.submission`)이 기본 명령이 된다. `docker run --rm -p 127.0.0.1:18000:8000 joseonbae-mcp:local`로 띄운 뒤 `http://127.0.0.1:18000/health`가 `{"ok":true}`인지 본다.

테스트는 임시 데이터베이스에서 실제 MCP 연결과 브라우저 위젯을 실행한다. 개인용 확장은 묶음의 stdio 서버와 MCP Apps SDK 호스트에서, 오프라인 HTML은 네트워크를 끈 브라우저에서 검사한다. 기존 팀 공용 Google·Notion·Slack 호출에는 모의 응답을 쓴다. 개인 Claude의 로그인과 실제 예약·전송은 사용자가 직접 확인한다.
