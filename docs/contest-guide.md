# 공모전 빌더에서 조선배 Agent 만들기

## 공모전에서 시작하기

**설치 없이 팀플을 시작하려면** [PC 시작 폴더](../조선배-시작폴더/시작하기.md)를 복사하거나 [시작 폴더 ZIP](../조선배-시작폴더.zip)을 푼다. 일반 ChatGPT·Claude에 인용문과 과제 공지를 주고 같은 폴더에서 진행할 수 있다. 조선배 앱에서는 **⋯ → 프로젝트 폴더**에서 실제 팀 자료를 ZIP으로 내려받는다. 지원 브라우저의 로컬 미리보기에서는 **PC 폴더에 저장**도 쓸 수 있다. 승인본·초안과 확정 회의를 구분하고, 원본 첨부 대신 앱이 보관한 본문을 내보낸다. 원본 파일은 팀이 받아 둔 사본을 함께 보관한다.

기본 경로에서는 각자가 개인 Claude의 Connectors에서 필요한 앱만 고른다. 조선배는 복사할 작업표와 공지, 개인 점검 일정 파일을 제공한다. 기존에 팀 전용 서버 연동을 따로 구성한 경우에만 대표가 공용 기록 기능을 선택할 수 있다. [계정·연결 준비표](../builder/connections.md)

운영사무국이 안내한 빌더 오픈 시각은 **2026년 12월 4일(금) 14:00 KST**다. 대표 이메일로 초대 메일을 순차 발송한다. 대회가 지원하는 AI 토큰은 팀별 최대 60만 원 상당이며 모델 단가에 따라 사용 가능한 토큰 수가 달라진다. [참가자용 빌더 오픈 공지](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673)

조선배에 사용할 카드와 포트, 외부 MCP 등록, 세션·파일 시험, 릴리즈 호출 예시는 [조선배 빌더 가이드](provider-guide.md)에 정리했다. 각 기능의 원문은 [공급자 가이드 97개 문서 색인](provider-guide-index.md)에서 찾을 수 있다.

기획서의 A~D조를 구현할 때는 [기능별 빌더 통합 계획](../builder/README.md)을 따른다. [Knowledge 문서 10개](../builder/knowledge/)를 한 자료집으로 올리고, [4인 팀 심사 리허설](../builder/acceptance.md)로 운영판을 확인한다.

1. 초대 메일 안내에 따라 비밀번호를 설정한 뒤 대표 계정으로 로그인한다. [공식 빌더](https://builder.be-myagent.ai)
2. **첫 Agent 생성과 배포 → 튜토리얼**을 따라 빌더를 익힌다. 조선배는 **대화형 답변** 템플릿(세션 컨텍스트 포함)에서 시작한다. 작업형 템플릿으로 만들었다면 **세션 작업 공간** 카드를 지운다(#5). Knowledge 검색 도구와 MCP 도구를 추가하고 에이전트 카드의 지시문에 한국어 대화 지침을 넣는다. [대화형 답변 실습](https://docs.be-myagent.ai/provider-guide/flow/templates/chat) · [조선배 지침](../builder-instructions.md)
3. [Git 방식으로 띄운 서버](builder-deploy.md)가 **운영 중**이면 편집기의 MCP 도구로 선택한다. 빌더 외부 서버로 사용자 입력이 전송될 수 있는 검색 노드는 연결하지 않는다. [도구 연결 설정](../builder/운영판-연결과-제출.md)
4. Playground에서 과제 공지를 준 팀에 이미 적힌 조건을 다시 묻지 않는지, PPT 제출만 언급한 팀에는 구두 발표 여부를 확인하는지 시험한다. 발표가 있으면 제안한 구간별 시간의 합도 확인한다.
5. 저장본으로 릴리즈를 만들고 운영자 보안 검수가 끝나면 직접 배포한다. 운영 API의 첫 응답에서 받은 `session_id`를 다음 요청에 보내 대화 기억과 파일 입출력을 시험한다. **릴리즈 운영 엔드포인트**, 기획서 PDF, 5분 이내 시연 영상 링크를 **12월 11일(금) 15:00 KST까지** 제출한다. [릴리즈 배포](https://docs.be-myagent.ai/provider-guide/releases) · [Endpoint 호출](https://docs.be-myagent.ai/provider-guide/testing/endpoints) · [공모전 제출 안내](https://arena.aifactory.space/bemyagent#dev)

빌더 이용·개발·배포 문의는 카카오 고객지원에서, 공모전 운영 문의는 운영사무국에서 받는다. [빌더 고객지원](https://help-bemyagent.kakaoenterprise.com/hc/ko/requests/new) · [운영사무국 이메일](mailto:cs@aifactory.page)

## 대회 빌더 연결

참가자가 공유한 12월 1일 운영팀 답변은 빌더 내부 검수와 외부 MCP 주소 직접 연결을 안내했다. PlayMCP 사전 등록은 필요하지 않다. 12월 4일 공개 공급자 가이드에서 외부 MCP는 도구 목록을 읽으면 **사용 가능**이 되고, 조선배 **Agent 릴리즈는 운영자 보안 검수 후 배포**한다. Git·이미지로 MCP 서버 자체를 빌더에 띄우는 경우에는 그 서버 릴리즈도 검수받는다. 외부 MCP의 응답 시간·크기 공통 상한과 MCP Apps 위젯의 인라인 표시는 공개 문서에서 확인되지 않았다. [MCP 등록 방식](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) · [릴리즈 검수](https://docs.be-myagent.ai/provider-guide/releases) · [조선배 검증 절차](provider-guide.md)

- **도구 주소** · 로컬은 http://127.0.0.1:7841/mcp 이다. 배포 시 공개 도메인에 TLS를 설정하고 같은 /mcp 경로를 전달한다. 배포 서버에는 아래 환경 변수를 설정한 뒤 서버를 시작한다. SQLite 파일은 재배포 후에도 유지되는 디스크에 둔다.
- **인증** · API 키를 쓰면 빌더 인증 헤더 이름은 X-API-Key이다. 키 없이 시험하는 로컬 미리보기는 기본 루프백 주소에서 실행한다. 키를 설정한 배포에서는 헤더를 넣을 수 있는 호스트로 접속한다.
- **대화 지침** · [조선배 빌더 지침](../builder-instructions.md)을 빌더의 에이전트 지침에 붙여 넣는다. 로컬 MCP 호스트도 같은 파일을 사용한다. 도구는 표준 MCP 텍스트와 구조화된 결과를 함께 돌려준다. 위젯을 표시하는 호스트에서는 조선배 화면도 열린다. 대회에 제출할 주소는 빌더가 배포한 에이전트의 운영 엔드포인트이다.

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
