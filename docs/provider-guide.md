# 조선배를 위한 Be My Agent 빌더 가이드

2026년 12월 4일 기준. 공모전 작품을 만드는 곳은 **Be My Agent 빌더**다. 조선배의 한국어 대화와 도구 선택은 빌더의 에이전트 카드에 맡기고, 팀별 자료·담당자·승인 상태는 기존 조선배 MCP 서버에 보관한다. 카카오톡 제휴를 기다리는 동안에도 이 흐름을 제작할 수 있다. MCPJam은 로컬 위젯을 시험할 때 선택해서 쓴다. [공식 빌더](https://builder.be-myagent.ai) · [공모전 공지](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673) · [기존 코드 포팅 원칙](https://docs.be-myagent.ai/provider-guide/flow/porting)

공개 공급자 가이드에서 목차와 본문 링크로 도달하는 **97개 문서**를 읽었다. 카드 하나의 용도나 원문을 다시 찾을 때는 [전체 문서 색인](provider-guide-index.md)을 이용한다. 아래의 메뉴와 동작은 공급자 가이드 기준이고, 조선배에 고른 템플릿·도구·시험 입력은 이 프로젝트의 적용안이다. [공급자 가이드](https://docs.be-myagent.ai/provider-guide)

[초대 메일](#초대-메일과-첫-접속) · [카드 연결표](#빌더에서-조선배-조립하기) · [MCP 등록과 검수](#도구-서버-등록과-검수) · [운영 API 시험](#playground와-운영-endpoint에서-검증하기) · [공모전 제출](#릴리즈와-공모전-제출)

아래 작업형 기본 구성에 팀 운영 Knowledge를 추가한 [조선배 통합 계획과 최종 카드 연결표](../builder/README.md)에 기획서 사례별 도구와 업로드할 파일이 있다.

## 초대 메일과 첫 접속

- 대표 이메일로 초대가 순차 발송된다. 공식 발신자는 `noreply@be-myagent.ai`, 최초 대표 계정 메일 제목은 **[Be My Agent] 계정 발급 및 비밀번호 설정 안내**다. 조직 소유자가 나중에 팀 개발자를 초대한 경우에는 **조직 초대 안내**로 온다. 최초 메일을 못 받았거나 링크가 만료됐고 비밀번호를 정한 적도 없으면, 대표 계정은 운영자에게 첫 메일 재발송을 요청한다. 조직에 초대된 개발자는 소유자가 IAM에서 재발송할 수 있다. 비밀번호 재설정은 첫 설정을 끝낸 계정용이다. [계정 생성과 로그인](https://docs.be-myagent.ai/provider-guide/account/login) · [빌더 고객지원](https://help-bemyagent.kakaoenterprise.com/hc/ko/requests/new)
- 빌더는 발급된 조직 이메일·비밀번호로 접속한다. 로그인 후 상단에서 워크스페이스를 고른다. 운영자가 발급한 첫 계정은 조직 소유자다. 소유자가 함께 제작할 개발자를 조직에 초대하고 워크스페이스 멤버로 추가하면 Editor로 작업할 수 있다. 학생 팀원과 희망 역할은 조선배에서 관리한다. [조직 멤버 초대](https://docs.be-myagent.ai/provider-guide/account/iam) · [워크스페이스 생성](https://docs.be-myagent.ai/provider-guide/account)
- 같은 워크스페이스의 **리소스 → Model Connectors**에서 운영자 제공 모델을 확인한다. 에이전트에는 도구 호출을 지원하는 모델을 고른다. 다른 제공자나 자체 모델 키가 필요할 때만 커넥터를 추가한다. 공급자 사업자 자격 승인은 Marketplace 관리 메뉴를 여는 절차다. Agent 제작·리소스 등록·릴리즈 준비는 그 전에도 가능하다. [모델 연결](https://docs.be-myagent.ai/provider-guide/flow/editor/models) · [공급자 자격](https://docs.be-myagent.ai/provider-guide/account/business-verification)
- 첫 사용 순서는 운영사무국이 안내한 **첫 Agent 생성과 배포 → 튜토리얼**이다. 조선배를 만들 때는 **Agent 빌더 → Agent 생성 → 작업형 (세션 작업 공간)**을 고른다. 호출 주소에 들어가는 Agent Slug는 나중에 바꿀 수 없으므로 생성할 때 정한다. [첫 Agent](https://docs.be-myagent.ai/provider-guide/quickstart) · [튜토리얼](https://docs.be-myagent.ai/provider-guide/tutorials) · [Agent 생성 항목](https://docs.be-myagent.ai/provider-guide/flow/create-agent)

## 빌더에서 조선배 조립하기

작업형 템플릿에는 **채팅 입력, 세션 작업 공간, 에이전트, 채팅 출력**과 연결선이 들어 있다. 여기에 **세션 컨텍스트**와 **MCP 도구**를 추가한다. 에이전트 카드의 **지시문**에 저장소의 한국어 지침을 넣고, 파일을 처리할 때는 `input/`를 읽고 요청한 결과 파일을 `out/`에 쓰도록 적는다. 편집기 상단에서 **저장**한 뒤 Playground를 연다. Playground는 마지막 저장본을 실행한다. [조선배 대화 지침](../builder-instructions.md) · [작업형 실습](https://docs.be-myagent.ai/provider-guide/flow/templates/workspace) · [편집 순서](https://docs.be-myagent.ai/provider-guide/flow/editor)

| 출발 카드와 출력 | 도착 카드와 입력 | 조선배에서 하는 일 |
| --- | --- | --- |
| 채팅 입력 · 채팅 메시지 | 에이전트 · 입력 | 팀원의 메시지와 이번 요청의 첨부를 전달한다. |
| 세션 작업 공간 · 도구 세트 | 에이전트 · 도구 | 배포 후 첨부 안내문을 다시 읽고 역할표 같은 결과 파일을 돌려준다. |
| 세션 컨텍스트 · 세션 컨텍스트 | 에이전트 · 세션 컨텍스트 | 같은 API 세션의 앞선 대화에서 희망 역할이나 발표 시간을 이어받는다. |
| MCP 도구 · 도구 세트 | 에이전트 · 도구 | 자료 등록, 프로젝트 조건 저장, 역할·발표 초안 제안과 승인에 기존 도구를 쓴다. |
| 에이전트 · 응답 | 채팅 출력 · 입력 | 참가자와 API 호출자에게 답변을 전달한다. |

카드 사이에서 선이 안 붙으면 포트에 마우스를 올려 형식을 본다. **도구 세트**와 **모델 객체**에는 전용 입력이 있다. Data·DataFrame을 텍스트에 넣을 때는 **파서**를, 객체 유형을 바꿀 때는 **유형 변환**을 쓴다. 예를 들어 Knowledge 검색 결과 표에서 `{content}`로 본문을 꺼내야 프롬프트 템플릿에 넣을 수 있다. [편집기 상세](https://docs.be-myagent.ai/provider-guide/flow/editor/details) · [에이전트 카드](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent) · [Knowledge 연결 실습](https://docs.be-myagent.ai/provider-guide/flow/templates/knowledge-search)

## 도구 서버 등록과 검수

12월 1일 운영팀 Q&A는 개인이 만든 원격 MCP를 빌더의 도구로 쓸 수 있고, 공개 HTTPS·Streamable HTTP 주소와 무인증 또는 헤더 인증을 지원하며 PlayMCP 사전 등록이 필요 없다고 안내했다. 12월 4일 공개 공급자 가이드는 **외부 서버 연결**, **빌더에 서버 직접 배포**, **Agent 릴리즈 배포** 각각에 필요한 절차를 다음과 같이 설명한다. [MCP Server 등록 방식](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) · [Agent 릴리즈 검수](https://docs.be-myagent.ai/provider-guide/releases)

| 대상 | 실제 절차 | 사용할 수 있는 시점 |
| --- | --- | --- |
| 이미 운영 중인 조선배 MCP | **리소스 → MCP Server → MCP Server 생성 → 외부 MCP 연결**. 서버 이름, 공개 HTTPS의 `/mcp` 전체 URL, 필요 시 인증 헤더를 입력한다. | 빌더가 원격 도구 목록을 읽고 **사용 가능**을 표시하면 편집기에서 고를 수 있다. 가이드상 외부 연결 자체에는 별도 릴리즈가 없다. |
| 빌더 인프라에 직접 띄우는 MCP | Dockerfile이 든 Git 저장소·ref 또는 레지스트리 이미지, 컨테이너 포트와 필요한 시크릿을 넣고 릴리즈를 생성한다. | 해당 서버의 검수 후 **배포하기 → 운영 중**이 되어야 한다. 빌더 자원 사용료와 MCP 상품 등록은 이 방식에 적용된다. |
| 조선배 Agent | 편집기의 저장본으로 Agent 릴리즈를 만들고 운영자 보안 검수를 받는다. | **검수 완료 → 배포하기 → 운영 중**이 되어야 공모전 제출에 사용할 릴리즈 Endpoint가 열린다. |

문서 간 상태 표기에는 차이가 있다. 일반 릴리즈 문서는 연결한 MCP가 `운영 중`이어야 한다고 설명하고, 외부 MCP 전용 문서에서 정상 연결의 상태명은 `사용 가능`이다. 조선배를 연결하면 도구 목록 조회·실제 호출뿐 아니라 그 상태에서 Agent 릴리즈 생성까지 통과하는지 확인한다. [릴리즈 생성 조건](https://docs.be-myagent.ai/provider-guide/releases) · [외부 MCP 연결 상태](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp)

로컬의 `http://127.0.0.1:7841/mcp`는 개발용이다. 외부 연결에는 공개 도메인의 `/mcp`를 입력하고, `JOSEONBAE_API_KEY`를 설정한 서버에는 같은 값을 `X-API-Key` 헤더로 등록한다. 외부 인증 헤더는 10개까지 등록할 수 있고 저장 후 값을 다시 볼 수 없다. `에러`라면 공인 주소 도달 여부, 경로, TLS, 헤더 이름·값을 확인한다. SQLite는 재배포 후에도 남는 디스크에 두어야 승인된 팀 계획이 유지된다. [로컬 서버 설정](contest-guide.md#대회-빌더-연결) · [외부 서버 등록](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp)

`MCP 도구` 카드에서 조선배 서버를 선택하고 **도구 모드**를 켠다. `도구 세트` 출력을 에이전트의 `도구` 입력에 잇고, 지시문에 어떤 요청에서 어떤 도구를 쓸지 적는다. 체크를 하나도 하지 않으면 모든 도구가 전달된다. 첫 시험은 `create_project`, `get_project`, `add_reference`, `read_reference`, `update_brief`, `draft_plan`, `approve_plan`을 골라 진행할 수 있다. 일반 모드의 `응답` 포트는 단독 실행 결과를 표로 돌려준다. 이 연결을 연습할 때는 가이드의 공개 DeepWiki 서버 예제가 있다. [MCP 도구 카드](https://docs.be-myagent.ai/provider-guide/flow/nodes/mcp-tools) · [외부 MCP 실습](https://docs.be-myagent.ai/provider-guide/flow/templates/external-mcp) · [조선배 도구 정의](../joseonbae/server.py)

## 자료와 대화를 어디에 둘지

| 가져올 자료나 기억 | 사용할 기능 | 이유와 범위 |
| --- | --- | --- |
| 이번 질문에 딸려 온 과제 공지나 평가표 | 채팅 입력의 첨부, 내용을 읽는 모델·에이전트 | 한 번 읽고 답하는 입력이다. Playground에서도 읽을 수 있는 형식·모델 조합으로 시험할 수 있다. [채팅 입력](https://docs.be-myagent.ai/provider-guide/flow/nodes/chat-input) |
| 한 팀이 이어서 다룰 파일, 역할표 내보내기 | 세션 작업 공간 | 운영 API의 같은 `session_id`에서 `input/`를 다시 읽는다. `out/`에 저장한 결과물은 응답의 `artifacts`에서 확인한다. [세션 작업 공간](https://docs.be-myagent.ai/provider-guide/flow/nodes/session-workspace) |
| “아까 정한 발표자” 같은 대화 맥락 | 세션 컨텍스트 | 불러올 메시지 수를 정하고 같은 `session_id`를 다음 요청에 보낸다. 화면에서 여러 줄의 채팅이 보이는 것과 서버가 기록을 저장하는 것은 구별한다. [세션 컨텍스트](https://docs.be-myagent.ai/provider-guide/flow/nodes/message-history) |
| 팀원 여럿이 확인할 확정 마감·분담·승인본 | 조선배 MCP와 기존 프로젝트 저장소 | `project_key`가 허용하는 프로젝트·역할 범위로 읽고 쓴다. 다른 브라우저·대화 세션에서도 팀원이 자기 참여 권한으로 같은 계획을 확인한다. [대화 지침](../builder-instructions.md) · [프로젝트 저장소](../joseonbae/store.py) |
| 운영자가 여러 대화에서 공통 제공할 작성 규칙 | 리소스의 Knowledge와 검색 카드 | 색인이 끝난 뒤 관련 문단만 검색한다. 항상 검색하려면 검색 결과를 파서로 연결하고, 필요할 때만 검색하려면 도구 모드로 붙인다. [Knowledge 등록](https://docs.be-myagent.ai/provider-guide/flow/editor/knowledge) · [검색 카드](https://docs.be-myagent.ai/provider-guide/flow/nodes/knowledge-asset) |
| 편집기에 미리 올린 고정 문서나 저장소 파일 | 저장소 파일 불러오기 | 운영자가 파일을 선택해 플로우에 고정한다. 문서 질의응답 기본 실습이 이 방식이다. [파일 불러오기](https://docs.be-myagent.ai/provider-guide/flow/nodes/read-file) · [문서 질의응답 실습](https://docs.be-myagent.ai/provider-guide/flow/templates/knowledge) |

Knowledge를 만들면 임베딩 모델과 문서 분할·유사도 설정이 고정된다. TXT·MD·HTML·PDF·DOCX·CSV·JSON·코드 파일이 안내된 형식이고, 파일을 추가한 뒤 **처리 완료** 상태에서 검색한다. 조선배에 직접 올리는 경로는 PDF·DOCX·PPTX·HWPX·TXT·MD용 파서를 갖추고 있다. 팀이 HWPX 과제 공지를 주면 이 경로에서 본문 추출을 확인하고, 일반 URL만 주면 현재 구현은 북마크로 보관하므로 파일이나 본문을 요청한다. [Knowledge 생성 조건](https://docs.be-myagent.ai/provider-guide/flow/editor/knowledge) · [조선배 파일 처리](../joseonbae/references.py) · [자료 수집 지침](../builder-instructions.md)

자료 한도를 볼 때는 어느 기능의 숫자인지 확인한다. Knowledge는 한 자료집당 100개 파일·총 500MB, 개별 파일 50MB까지다. 이 프로젝트에서 조선배 MCP에 직접 등록하는 파일은 개당 3MiB, 저장 본문은 자료당 32,000자다. `API 요청` 카드의 응답 읽기 한도 100MB는 일반 HTTP 카드에 적용된다. 공개 공급자 문서에서는 **외부 MCP 도구 호출에 일괄 적용되는 시간 제한과 최대 응답 바이트**를 확인할 수 없었다. [Knowledge 제한](https://docs.be-myagent.ai/provider-guide/flow/editor/knowledge) · [API 요청 카드](https://docs.be-myagent.ai/provider-guide/flow/nodes/api-request) · [조선배 파일 처리](../joseonbae/references.py)

## 팀원부터 발표안까지의 대화

| 학생이 하는 말·행동 | 조선배가 할 일 | 활용할 기능 |
| --- | --- | --- |
| “민지는 조사, 준호는 디자인이야.” | 한 문장 안에서 이미 준 이름과 역할을 저장한다. 과제 공지·강의계획서·평가표가 있는지 한 번 묻는다. | `create_project` 또는 `get_project`, `update_brief` |
| 자료를 첨부한다. | 제출물, 형식, 날짜, 평가 조건을 자료 이름과 함께 보여 준다. 공지와 평가표가 다르면 두 근거를 보여 주고 어느 조건을 따를지 묻는다. | 채팅 입력 또는 세션 작업 공간, `add_reference`, `read_reference` |
| “안내문은 없어.” | 목적, 시작·마감, 산출물 종류, 제출 양식, 남은 팀원·희망 역할 중 빠진 것만 한 번에 한두 개 묻는다. PPT 제출만 명시된 경우 구두 발표가 있는지 확인한다. | `reference_status`에 `none`, `intake.next`, `update_brief` |
| “PDF 보고서랑 8분 발표가 필요해.” | 목적과 팀원 희망을 반영해 담당자·기한·산출물을 제안한다. 발표 청중을 확인하고 구간별 핵심 메시지·발표자·배정 시간을 제안한다. 구간 합계는 8분이어야 한다. | 에이전트의 지시문, `draft_plan`의 `tasks`·`slides` |
| “발표 순서만 바꿔 줘.” 이후 “이대로 확정해.” | 수정 요청 때는 초안을 갱신한다. 대표가 명시적으로 승인했을 때 그 초안을 확정하고, 이후 조회에서 같은 승인본이 보이는지 확인한다. | `draft_plan`, `approve_plan`, `get_project` |

이 흐름은 기존 대화 지침과 도구를 그대로 활용한다. 평가표에서 항목을 반복적으로 추출할 필요가 생기면 빌더의 **구조화 출력**, 공통 문서에서 근거를 찾아야 하면 **Knowledge 검색**, 후보 주제를 같은 기준으로 비교하려면 **분석·비교** 실습을 적용할 수 있다. GitHub 저장소의 문서 조회가 과제에서 실제로 필요할 때는 외부 MCP 실습의 DeepWiki가 재사용 예다. [조선배 지침](../builder-instructions.md) · [구조화 출력](https://docs.be-myagent.ai/provider-guide/flow/nodes/structured-output) · [분석·비교](https://docs.be-myagent.ai/provider-guide/flow/templates/compare) · [설계 패턴](https://docs.be-myagent.ai/provider-guide/applications/design-patterns)

## Playground와 운영 Endpoint에서 검증하기

| 확인할 동작 | Playground | 배포한 릴리즈 API |
| --- | --- | --- |
| 한 번의 질문, 지시문, MCP 도구 선택·결과 | 저장한 플로우로 시험한다. 모델이 어떤 도구 결과를 답변에 반영했는지 확인한다. | 같은 입력으로 결과를 비교하고 최근 호출에서 시각·상태·걸린 시간을 확인한다. |
| 첨부 문서를 한 번 읽고 조건 추출 | 채팅 입력의 첨부를 지원하는 모델·카드로 시험한다. | 실제 사용자 파일 형식으로 조건·출처·누락 질문을 확인한다. |
| 다음 요청에서 이전 발화를 기억 | 편집기·Playground·Marketplace 화면 실행은 세션 컨텍스트에 대화를 저장하거나 여기서 이전 대화를 불러오지 않는다. | 세션 컨텍스트를 연결하고 첫 응답의 `session_id`를 다음 요청에 보낸다. |
| 같은 세션의 파일 재사용, 결과 파일 반환 | 위 세 화면에서는 세션 작업 공간 도구 없이 실행된다. | 첫 요청의 `input/` 파일을 이어 읽고 `out/`에 쓴 결과가 응답의 `artifacts`에 있는지 확인한다. |

파일 첨부는 **배포된 릴리즈 화면이 제공하는 호출 예시**를 우선 따른다. 안내된 예시에 첨부 방식이 없으면 안내문 본문을 `input_value`에 넣어 추출 로직을 먼저 시험할 수 있다. 이 방법으로 검증되는 것은 본문 추출까지다. 파일 첨부와 결과물 다운로드는 실제 파일로 별도 확인한다. [채팅 입력](https://docs.be-myagent.ai/provider-guide/flow/nodes/chat-input) · [작업형 테스트와 결과 파일](https://docs.be-myagent.ai/provider-guide/flow/templates/workspace) · [세션 기억 테스트](https://docs.be-myagent.ai/provider-guide/flow/nodes/message-history)

`Agent 빌더 → 조선배 → 릴리즈 → 공개 릴리즈 Endpoint`에서 `/agent/v1/run`까지 들어간 **호출 주소(POST)**를 복사한다. `설정 → API 키`에서는 호출 대상에 조선배를 지정해 빌더 키를 발급한다. 빌더가 외부 MCP에 보내는 서버 키와, 클라이언트가 빌더 릴리즈를 호출하는 키는 발급처와 용도가 다르다. 아래는 두 값을 각각 환경 변수 `BMA_JOSEONBAE_RUN_URL`과 `BMA_JOSEONBAE_RELEASE_KEY`에 넣었다고 가정한 PowerShell 예시다. 실제 키는 생성 창에서 한 번만 복사할 수 있다. [릴리즈 Endpoint 호출](https://docs.be-myagent.ai/provider-guide/testing/endpoints)

~~~powershell
$callUrl = $env:BMA_JOSEONBAE_RUN_URL
$headers = @{ 'x-api-key' = $env:BMA_JOSEONBAE_RELEASE_KEY }
$requestOptions = @{
    Uri = $callUrl
    Headers = $headers
    Method = 'Post'
    ContentType = 'application/json; charset=utf-8'
}
$firstBody = @{
    input_value = '민지는 조사, 준호는 디자인을 맡고 싶어. 안내문은 없어.'
    input_type = 'chat'
    output_type = 'chat'
} | ConvertTo-Json -Compress
$first = Invoke-RestMethod @requestOptions -Body ([Text.Encoding]::UTF8.GetBytes($firstBody))
if (-not $first.session_id) {
    throw '첫 응답에서 session_id를 찾을 수 없습니다. 운영 Endpoint와 세션 카드 연결을 확인하세요.'
}
$first.outputs[0].outputs[0].results.message.text

$secondBody = @{
    input_value = '아까 디자인을 희망한 팀원은 누구였지?'
    input_type = 'chat'
    output_type = 'chat'
    session_id = $first.session_id
} | ConvertTo-Json -Compress
$second = Invoke-RestMethod @requestOptions -Body ([Text.Encoding]::UTF8.GetBytes($secondBody))
$second.outputs[0].outputs[0].results.message.text
~~~

**조선배 시연의 통과 기준**

1. 평가표에 이미 적힌 마감·양식을 다시 묻지 않는다. 팀원이 “평가표랑 공지의 마감이 달라”라고 하면 두 자료의 근거를 보여 주고 어느 날짜를 따를지 확인한다.
2. 자료 없이 “PPT만 제출”이라고 하면 구두 발표가 있는지 한 번 확인한다. “파일만 내면 돼”라는 답에는 발표자나 발표 시간을 요구하지 않는다. “8분 발표도 있어”라면 구간 합계 8분인 발표안을 제시한다.
3. 같은 세션의 두 번째 요청에서 준호가 디자인을 희망했다는 답이 나온다. 이어서 `session_id`와 프로젝트 키를 생략한 새 대화에 같은 질문을 보낸다. 별도 팀에는 준호의 이름이나 이전 팀의 자료가 나타나지 않아야 한다.
4. 승인 전 수정 후 해당 초안을 명시적으로 승인한다. 팀 권한으로 다시 조회해 담당자와 마감이 실제로 저장됐는지 확인한다. 파일 반환이 필요하면 결과 파일을 열어 내려받은 역할표와 승인본이 일치하는지 본다.
5. 대화 안에서 React 위젯이 뜨는지, 뜬다면 자료 추가·수정이 빌더 호스트를 통해 동작하는지 실제로 시험한다. 공개 가이드 97개에서 MCP Apps의 `ui://` 리소스나 인라인 HTML 표시를 보장하는 설명은 찾지 못했다. 화면을 표시하지 않는 호스트에서도 `채팅 출력`에 질문·분담안·승인 결과가 전달되도록 설계한다. [조선배 위젯 연결 코드](../joseonbae/server.py) · [채팅 출력 카드](https://docs.be-myagent.ai/provider-guide/flow/nodes/chat-output)

## 기존 코드를 옮길 때 쓰는 공식 MCP

빌더 운영사가 제공하는 **포팅 안내 MCP**는 개발자가 코딩 도구에 연결해 “이 기능은 어느 빌더 카드로 옮길까?”를 묻는 읽기 전용 서비스다. 리소스 목록에서는 조선배가 실제로 호출할 업무용 MCP를 고른다. 포팅 안내의 결과물은 **카드·설정값·연결 목록**이며, 이 목록을 보고 제작자가 편집기에 배치한다. 전체 소스를 보내지 않고 검색어·함수명·import 이름이나 카드 이름을 조회한다. [기존 Agent 옮기기](https://docs.be-myagent.ai/provider-guide/flow/porting)

- 초대 후 워크스페이스의 `설정 → API 키 → 키 용도 → 포팅 안내`에서 전용 키를 발급한다. 먼저 만들어 둔 Agent가 없어도 된다. 코딩 도구에 Streamable HTTP 서버 `https://agentflow-porting.mcp.be-myagent.ai/mcp`와 `x-api-key` 또는 `Authorization: Bearer` 헤더를 설정한다. 기본 만료 기간은 30일이며 90일·1년도 선택할 수 있다.
- LangGraph는 `langgraph`, CrewAI 같은 다중 Agent는 `multi_agent`, 모델 SDK 직접 호출은 `model_sdk`, 로컬 Langflow는 `langflow`다. 현재 조선배처럼 이미 MCP 서버가 있는 프로젝트에서는 다음 표의 규격·카드 조회부터 쓸 수 있다.

| 알고 싶은 것 | 공식 도구 |
| --- | --- |
| 연결 여부와 가이드 기준일, 포팅 원칙과 유형별 절차 | `check_connection`, `get_porting_overview`, `get_porting_steps` |
| 기존 코드가 옮겨갈 위치, 지원되지 않는 기능, MCP 서버 요건 | `find_mapping_rules`, `list_missing_features`, `get_mcp_server_spec` |
| 사용 가능한 카드 종류, 개별 카드 입력·출력·도구 모드 | `list_node_categories`, `list_nodes`, `get_node` |
| 가져올 Langflow 구성 요소의 이름이 빌더에 존재하는지 | `check_imported_nodes`. 한 번에 이름 50개까지 조회하며 내부 코드 호환성은 별도로 확인한다. |

조선배에서 처음 조회할 항목은 `세션 컨텍스트`와 `MCP 도구`의 포트, 외부 MCP 도구 호출 한도, MCP Apps 화면 지원 여부다. 포팅 안내에서 답을 얻지 못한 한도는 실제 응답 시간·크기를 기록해 고객지원에 확인한다. 특정 호출 한 번이 성공한 값을 플랫폼의 최대 한도로 기록하지 않는다. [포팅 안내 MCP 원문](https://docs.be-myagent.ai/provider-guide/flow/porting) · [빌더 고객지원](https://help-bemyagent.kakaoenterprise.com/hc/ko/requests/new)

## 릴리즈와 공모전 제출

1. Playground에서 확인한 플로우를 저장하고 `릴리즈 → 릴리즈 생성`에서 기준 저장본·구성을 확인한다. 버전, 변경 내용, 인스턴스당 자원과 수량을 정한다. 최초 버전 예시는 `v1.0`이며 버전 이름을 재사용할 수 없다. 가이드상 최소 사양은 1 vCPU·2GB, 기본 인스턴스는 1개다. 외부 MCP가 연결 가능 상태인지도 확인한다. [릴리즈 생성과 배포](https://docs.be-myagent.ai/provider-guide/releases)
2. 새 릴리즈마다 운영자 보안 검수를 받는다. 릴리즈 탭에서 `검수 중 → 검수 완료`를 확인하고 **배포하기**를 눌러 `운영 중`까지 확인한다. 검수 완료 알림과 고정 처리 시간은 안내되지 않았다. 반려되면 사유에 따라 플로우를 고쳐 새 버전을 만들고, 배포 실패면 다시 배포한 뒤 반복 실패 시 자원 구성을 점검한다. 편집기를 고쳐도 기존 운영 버전은 고정돼 있다. [릴리즈 상태와 조치](https://docs.be-myagent.ai/provider-guide/releases) · [상태 사전](https://docs.be-myagent.ai/provider-guide/reference/states)
3. 발급된 운영 Endpoint를 호출해 응답과 최근 호출 기록을 확인한다. **2026년 12월 11일(금) 15:00 KST까지** 공모전 페이지에 빌더의 운영 Endpoint, 기획(제안)서 PDF, 5분 이내 시연 영상 링크를 제출한다. 로컬 미리보기와 원격 도구 서버는 개발·연동 주소다. 공모전 공지에 제시된 제출 경로는 빌더 릴리즈이며 Marketplace 상품 공개는 별도의 유통 절차다. [빌더 오픈 공지](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673) · [공모전 제출 안내](https://arena.aifactory.space/bemyagent#dev) · [운영 호출](https://docs.be-myagent.ai/provider-guide/testing/endpoints)
4. 공모전 토큰 지원은 팀별 최대 60만 원 상당이며 모델 단가에 따라 사용 가능한 토큰 수가 달라진다. 일반 공급자 가이드는 운영 자원에 대해 배포 시점부터 중지까지 시간당 비용이 붙는다고 안내한다. 워크스페이스 **모니터링**에서 자원 사용료를, Agent의 **모니터링**에서 호출·토큰을 확인한다. 공모전 참가팀의 인프라 비용 지원 범위는 공개 공지에서 확인되지 않았다. [공모전 토큰 안내](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673) · [모니터링](https://docs.be-myagent.ai/provider-guide/start/first-agent-operation)

## 장애와 상품 운영 찾아보기

| 증상 | 먼저 볼 곳 |
| --- | --- |
| `401` / `403 scope_denied` | `401`은 호출 키·헤더·만료·폐기, `403`은 유효한 키의 호출 대상에 조선배가 포함됐는지 확인한다. |
| `404` / `200`인데 답변이 비어 있음 | `404`는 주소의 `/agent/v1/run` 누락·중복과 릴리즈의 운영 상태, 빈 성공 응답은 마지막 카드와 채팅 출력 사이의 선을 본다. |
| `500` / 답변에 MCP 결과가 없음 | 해당 시각·릴리즈의 최근 호출 오류를 열고 모델 커넥터와 MCP 리소스·인증을 확인한다. 오류가 없는데 도구를 건너뛰면 도구 모드와 지시문을 점검한다. |
| 최근 호출이나 통계가 안 보임 | Playground 실행은 운영 기록에 남지 않는다. 릴리즈·조회 기간을 맞추고 최근 호출을 먼저 본다. 집계치 반영은 한 시간 이상 늦을 수 있다. |

오류 보고에는 Agent 이름, 릴리즈 버전, 호출 시각·출처, 오류 문구, 민감정보를 뺀 시험 입력을 남기면 된다. [호출 오류별 점검](https://docs.be-myagent.ai/provider-guide/testing/endpoints) · [호출 상세 확인](https://docs.be-myagent.ai/provider-guide/flow/editor/traces) · [운영 모니터링](https://docs.be-myagent.ai/provider-guide/start/first-agent-operation) · [FAQ](https://docs.be-myagent.ai/provider-guide/qna)

나중에 Marketplace에 상품을 내기로 하면 공급자 자격 승인 후 릴리즈를 골라 기본 정보·입출력·상세 설명·이용 및 Trial·데이터·요금 및 약관·제출 전 확인을 채운다. 상품 등록 검수를 요청하면 검수를 마친 미배포 릴리즈는 자동 배포될 수 있다. 상품 심사가 승인돼도 **공개하기**는 별도 동작이다. 공개 중지에는 운영자 승인이 필요하고, 공개 중지 뒤에도 릴리즈 배포를 중지할 때까지 자원 사용료가 이어진다. 공개 후에는 사용 신청 처리와 고객 문의 답변도 각각의 메뉴에서 관리한다. [상품 등록 7단계](https://docs.be-myagent.ai/provider-guide/marketplace/register-agent) · [상품 검수](https://docs.be-myagent.ai/provider-guide/marketplace/publish-release) · [공개와 버전 변경](https://docs.be-myagent.ai/provider-guide/marketplace/review-result) · [사용 신청과 고객 문의](https://docs.be-myagent.ai/provider-guide/start/customer-requests)
