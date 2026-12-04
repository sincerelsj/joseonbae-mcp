# Be My Agent 공급자 가이드 문서 색인

2026년 12월 4일 기준. 공개 공급자 가이드의 목차와 본문에서 연결되는 고유 문서 97개를 확인했다. 빌더 메뉴에서 보이는 제목을 그대로 사용했다. 조선배에 적용하는 순서와 테스트 시나리오는 [조선배 빌더 가이드](provider-guide.md)에 있다.

## 시작과 워크스페이스 (10)

| 공식 문서 | 이 페이지에서 찾을 내용 |
| --- | --- |
| [공급자 가이드](https://docs.be-myagent.ai/provider-guide) | 공급자 문서의 시작점. 계정 발급부터 운영까지의 순서와 사용자용 가이드로 가는 경로를 찾는다. |
| [계정 생성과 로그인](https://docs.be-myagent.ai/provider-guide/account/login) | 초대 메일의 발신자와 제목, 첫 비밀번호 설정, 만료된 첫 링크 재발송과 기존 계정의 비밀번호 복구를 확인한다. |
| [워크스페이스 생성](https://docs.be-myagent.ai/provider-guide/account) | Agent와 리소스가 속할 작업 공간을 만들고 전환한다. 이름은 생성 때 정하며 이후 소유자가 설명을 수정할 수 있다. |
| [조직 멤버 초대 (IAM)](https://docs.be-myagent.ai/provider-guide/account/iam) | 조직 소유자와 Editor의 권한, 조직 초대 재발송, 워크스페이스 구성원 배정을 확인한다. |
| [공급자 자격 등록](https://docs.be-myagent.ai/provider-guide/account/business-verification) | 사업자 정보와 증빙을 등록하고 보완하는 절차. 공급자 자격 승인이 필요한 메뉴는 Marketplace 관리다. |
| [리소스 등록](https://docs.be-myagent.ai/provider-guide/account/resource-management) | 선택한 워크스페이스에 모델, Knowledge, MCP 서버를 등록해야 같은 워크스페이스의 카드에서 고를 수 있다. |
| [Agent의 구성](https://docs.be-myagent.ai/provider-guide/concepts/how-agents-work) | 사용자 입력부터 최종 응답까지 카드와 포트가 맡는 일을 훑고, 필요한 데이터·모델·도구를 식별한다. |
| [첫 Agent 생성과 배포](https://docs.be-myagent.ai/provider-guide/quickstart) | 모델 확인, 첫 Agent 생성, Playground 시험, 검수와 배포를 순서대로 따라가며 릴리즈를 하나 만드는 입문 실습. |
| [상품 등록과 사용 확인](https://docs.be-myagent.ai/provider-guide/quickstart/publishing) | 빌더에서 상품 정보를 작성한 뒤 이용자 쪽에서 공개된 상품을 찾아 실행하는 과정까지 이어 본다. |
| [튜토리얼](https://docs.be-myagent.ai/provider-guide/tutorials) | 일곱 기본 실습 중 출발점을 고르고, 리소스를 붙이는 확장 실습과 여러 처리 단계를 합친 종합 실습으로 이동한다. |

## 플로우 편집과 리소스 (11)

| 공식 문서 | 이 페이지에서 찾을 내용 |
| --- | --- |
| [Agent 만들기](https://docs.be-myagent.ai/provider-guide/flow) | 편집기에서 Agent를 만드는 과정을 개괄한다. 템플릿 선택, 플로우 연결, 카드 설명을 함께 찾아볼 수 있다. |
| [Agent 생성과 템플릿](https://docs.be-myagent.ai/provider-guide/flow/create-agent) | Agent 이름·Slug·템플릿 등 생성 항목과 Agent 상세 화면을 확인한다. 생성 전에 식별자로 쓸 Slug를 정한다. |
| [플로우 구성과 실행](https://docs.be-myagent.ai/provider-guide/flow/editor) | 카드 배치와 설정, 포트 연결, 저장, Playground 시험 순서. 실행 결과가 이전과 같으면 저장한 버전을 확인한다. |
| [편집기 상세](https://docs.be-myagent.ai/provider-guide/flow/editor/details) | Message·Data·DataFrame·모델·도구 세트 포트를 구별한다. 선이 붙지 않을 때 필요한 변환과 카드 머리 메뉴를 찾는다. |
| [Model Connectors](https://docs.be-myagent.ai/provider-guide/flow/editor/models) | 운영자 제공 모델과 별도 커넥터의 구성법. 다른 카드가 모델 객체를 요구하면 모델 카드의 출력 종류를 바꾼다. |
| [Knowledge](https://docs.be-myagent.ai/provider-guide/flow/editor/knowledge) | 공용 문서를 색인한다. 허용 파일·용량·나중에 변경할 수 있는 설정과 색인 완료 후 검색하는 두 가지 방식을 확인한다. |
| [MCP Server](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) | 외부 서버 URL·인증 헤더 등록과 Git·이미지 자체 배포의 절차를 각각 확인한다. 서버 상태와 도구 목록도 여기서 점검한다. |
| [호출 상세 확인](https://docs.be-myagent.ai/provider-guide/flow/editor/traces) | 실패한 호출을 릴리즈·시각으로 찾고 오류 문구를 확인한다. 증상에 따라 어느 카드의 값과 연결을 점검할지 찾을 수 있다. |
| [플로우 구성 예시](https://docs.be-myagent.ai/provider-guide/flow/examples) | 11개 연결도에 카드 설정과 포트가 함께 나온다. Knowledge, 외부 API, 모델 전환, 다른 Agent 호출의 배선을 재현할 수 있다. |
| [기존 Agent 옮기기 (포팅 안내 MCP)](https://docs.be-myagent.ai/provider-guide/flow/porting) | 기존 코드의 기능을 빌더 카드와 MCP에 대응시키는 공식 읽기 전용 도구. 연결 주소, 키 발급, 지원 유형과 열 가지 도구를 찾는다. |
| [설계 패턴](https://docs.be-myagent.ai/provider-guide/applications/design-patterns) | 고정 조건과 의미 분류, 1회 파일과 검색 색인, 도구 호출과 다중 Agent 등 설계 선택을 실제 연결 예와 비교한다. |

## 템플릿과 종합 실습 (11)

| 공식 문서 | 이 페이지에서 찾을 내용 |
| --- | --- |
| [템플릿별 실습](https://docs.be-myagent.ai/provider-guide/flow/templates) | 생성 창에서 고를 수 있는 일곱 템플릿의 초기 카드 구성을 비교한다. 조선배의 파일 입출력은 작업형에서 출발한다. |
| [빈 Agent](https://docs.be-myagent.ai/provider-guide/flow/templates/empty) | 빈 캔버스에 시작·처리·출력 카드를 직접 배치하는 순서를 연습한다. |
| [대화형 답변 Agent](https://docs.be-myagent.ai/provider-guide/flow/templates/chat) | 세션 컨텍스트를 모델에 연결한다. 앞선 발화를 기억하는지는 운영 API에서 같은 세션으로 두 번 요청해 확인한다. |
| [문서 질의응답 Agent](https://docs.be-myagent.ai/provider-guide/flow/templates/knowledge) | 저장소에서 선택한 문서 본문을 프롬프트에 넣고, 그 파일의 근거로만 질문에 답하게 하는 기본 실습이다. |
| [분류·추출 Agent](https://docs.be-myagent.ai/provider-guide/flow/templates/extract) | 청구서에서 항목을 정해진 형식으로 추출하는 실습. 과제 공지의 날짜·산출물·제출 조건을 구조화할 때 참고한다. |
| [분석·비교 Agent](https://docs.be-myagent.ai/provider-guide/flow/templates/compare) | 복수 대상을 같은 기준으로 조사하고 비교하는 실습. 팀의 주제 후보를 같은 항목으로 평가할 때 참고한다. |
| [외부 작업 Agent](https://docs.be-myagent.ai/provider-guide/flow/templates/external) | 요청에 따라 에이전트가 웹 조회나 계산을 선택하도록 기본 도구를 연결한다. |
| [작업형 Agent (세션 작업 공간)](https://docs.be-myagent.ai/provider-guide/flow/templates/workspace) | 세션별 input/에 받은 파일을 처리해 out/으로 결과물을 돌려준다. 배포 응답의 session_id와 artifacts 확인 방법이 나온다. |
| [Knowledge 질의응답 확장](https://docs.be-myagent.ai/provider-guide/flow/templates/knowledge-search) | 고정 자료를 매번 검색해 프롬프트에 넣는 구성과 에이전트가 필요할 때 검색하는 구성을 비교한다. |
| [외부 MCP 서버 연결](https://docs.be-myagent.ai/provider-guide/flow/templates/external-mcp) | 공개 DeepWiki 서버로 URL 등록부터 도구 선택, Playground 실행까지 연습한다. 조선배 서버도 같은 연결 절차를 쓴다. |
| [출장비 정산 검토 Agent](https://docs.be-myagent.ai/provider-guide/applications/travel-expense-review) | 영수증, 정형 데이터, 규정 검색 결과를 합치는 종합 실습. 출처가 다른 과제 조건을 추출한 뒤 대조하는 설계에 응용할 수 있다. |

## 카드 묶음 둘러보기 (10)

| 공식 문서 | 이 페이지에서 찾을 내용 |
| --- | --- |
| [카드별 설명](https://docs.be-myagent.ai/provider-guide/flow/nodes) | 카드별 입력·출력·설정 설명으로 가는 목차. 편집기에 표시되는 묶음과 카드 이름을 대조할 수 있다. |
| [입력/출력](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/io) | 채팅과 고정 텍스트의 시작·끝 카드 비교. 첨부를 받거나 최종 결과를 대화로 반환할 때 찾는다. |
| [모델/에이전트](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/models) | 모델과 에이전트, 세션 컨텍스트, 하네스, 프롬프트와 외부 도구를 연결하는 카드의 위치를 찾는다. |
| [프롬프트/LLM](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/ai) | 의미 분류, 모델 선택·라우팅, 구조화 출력, 대량 실행, 가드레일, 긴 문서 요약을 비교한다. |
| [데이터 처리](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/data) | 표와 객체에서 필드를 뽑거나 텍스트를 변환한다. 카드 사이에서 형식이 맞지 않을 때 먼저 보는 목록이다. |
| [흐름 제어](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/flow) | 반복, 참·거짓 분기, 이름으로 결과 전달 등 실행 순서를 구성하는 카드 목록. |
| [파일/Knowledge](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/files) | 고정 파일이나 클라우드 저장소, 사용자 세션 파일, Knowledge 검색을 다루는 카드의 역할을 비교한다. |
| [데이터 소스](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/sources) | 모의 데이터와 외부 API, 데이터베이스, 웹 페이지를 가져오는 시작점을 비교한다. |
| [유틸리티](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/utilities) | 계산기와 현재 날짜를 찾는다. 발표 배정 시간의 합과 한국 날짜를 처리할 때 쓸 수 있다. |
| [번들](https://docs.be-myagent.ai/provider-guide/flow/nodes/groups/bundles) | 제공사 28곳의 확장 카드 44개를 모아 둔 목록. 이미 연결할 방법이 있는 외부 서비스인지 먼저 찾아본다. |

## 입출력·모델·에이전트 카드 (14)

| 공식 문서 | 이 페이지에서 찾을 내용 |
| --- | --- |
| [채팅 입력](https://docs.be-myagent.ai/provider-guide/flow/nodes/chat-input) | 요청 메시지와 실행 시 첨부를 함께 전달한다. 한 Agent에 이 시작 카드는 하나만 둘 수 있다. |
| [채팅 출력](https://docs.be-myagent.ai/provider-guide/flow/nodes/chat-output) | 최종 응답을 Playground와 호출 결과로 내보낸다. 200 응답에 본문이 비었을 때 마지막 연결을 확인한다. |
| [텍스트 입력](https://docs.be-myagent.ai/provider-guide/flow/nodes/text-input) | 편집기에 적어 둔 문자열이나 실행 시 받은 텍스트를 다음 카드로 보낸다. 고정 예시를 넣어 재현할 때 편리하다. |
| [텍스트 출력](https://docs.be-myagent.ai/provider-guide/flow/nodes/text-output) | 처리된 텍스트를 실행 결과로 반환한다. 중간 변환 값을 독립적으로 확인할 때도 연결할 수 있다. |
| [모델](https://docs.be-myagent.ai/provider-guide/flow/nodes/language-model) | 시스템 메시지와 입력으로 답을 만들거나, 출력 선택을 바꿔 다른 카드에 모델 객체를 공급한다. |
| [에이전트](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent) | 도구 호출을 지원하는 모델을 고르고 역할·호출 조건을 지시문에 쓴다. 에이전트의 응답 포트를 최종 출력에 잇는다. |
| [프롬프트 템플릿](https://docs.be-myagent.ai/provider-guide/flow/nodes/prompt-template) | 중괄호 변수를 만들고 문서 본문과 질문 등 여러 입력을 하나의 프롬프트로 조립한다. |
| [세션 컨텍스트](https://docs.be-myagent.ai/provider-guide/flow/nodes/message-history) | 이전 대화를 몇 건 불러올지 정한다. 배포된 API의 다음 요청에 같은 session_id를 보내고 기억을 검증한다. |
| [MCP 도구](https://docs.be-myagent.ai/provider-guide/flow/nodes/mcp-tools) | 도구 모드에서 서버 도구를 에이전트에 넘긴다. 선택을 비우면 전체가 전달되며 일반 모드의 응답 포트는 표를 내보낸다. |
| [Agent 호출](https://docs.be-myagent.ai/provider-guide/flow/nodes/run-agent) | 이미 배포한 Agent의 호출 주소와 API 키로 다른 빌더 Agent를 호출한다. 도구 모드로 필요한 때만 부를 수도 있다. |
| [에이전트 하네스](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent-harness) | Agent의 한 요청에 허용할 도구·호출 수·실행 시간, 계획 기록, 스킬과 루프를 설정한다. |
| [에이전트 스킬](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent-skill) | 간헐적으로 쓸 절차를 별도 지침으로 작성해 하네스의 스킬 포트에 연결한다. 발표 준비처럼 조건부 작업에 참고할 카드다. |
| [에이전트 루프](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent-loop) | 하네스에 완료 기준과 최대 라운드를 준다. 결과가 기준에 못 미치면 검토 의견을 넣고 다시 실행한다. |
| [임베딩 모델](https://docs.be-myagent.ai/provider-guide/flow/nodes/embedding-model) | 등록한 임베딩 모델 객체를 벡터 저장소 등에 전달한다. 플랫폼 Knowledge용 임베딩은 리소스를 생성할 때 고른다. |

## 추론·분기·반복 카드 (12)

| 공식 문서 | 이 페이지에서 찾을 내용 |
| --- | --- |
| [구조화 출력](https://docs.be-myagent.ai/provider-guide/flow/nodes/structured-output) | 필드 이름과 형식을 정해 모델이 자료에서 Data를 뽑게 한다. 추출 결과를 가공하거나 파서로 자연어 응답에 연결한다. |
| [긴 문서 요약](https://docs.be-myagent.ai/provider-guide/flow/nodes/long-doc-summary) | 긴 첨부는 조각별 요약을 합치고 기준 이하 문서는 원문을 전달한다. 제출 양식의 수치와 예외는 원문에서 대조한다. |
| [스마트 라우터](https://docs.be-myagent.ai/provider-guide/flow/nodes/smart-router) | 모델이 요청의 의미를 분류해 미리 정한 경로로 보낸다. 문장이 달라도 의도가 같은 요청을 묶을 때 적합하다. |
| [LLM 선택기](https://docs.be-myagent.ai/provider-guide/flow/nodes/llm-selector) | 판정용 모델이 연결된 후보 중 요청에 맞는 모델을 고른다. 정확도·비용 등 선택 기준을 설정한다. |
| [모델 라우터](https://docs.be-myagent.ai/provider-guide/flow/nodes/model-router) | 태그·비용·지연 등 요건으로 모델 후보를 선별하고 실패 시 다음 후보로 보낸다. 예비 모델이 필요할 때 찾는다. |
| [일괄 실행](https://docs.be-myagent.ai/provider-guide/flow/nodes/batch-run) | 표 각 행을 모델에 보내 결과 열을 붙인다. 팀별 자료를 표로 받아 동일 항목을 추출하는 작업에 적용할 수 있다. |
| [가드레일](https://docs.be-myagent.ai/provider-guide/flow/nodes/guardrails) | 입력 문장을 설정한 기준으로 검사하고 통과·차단 출력을 다른 경로에 연결한다. |
| [KakaoCloud 스트림 가드레일](https://docs.be-myagent.ai/provider-guide/flow/nodes/kakaocloud-stream-guardrails) | 출력 중인 스트림을 검사해 위반 시 중단한다. 검사 API 호출 자체가 실패하면 스트림을 계속 전달한다. |
| [조건 분기](https://docs.be-myagent.ai/provider-guide/flow/nodes/if-else) | 텍스트를 지정한 값과 비교해 참·거짓 경로 중 하나로 보낸다. 확인된 발표 유무처럼 명시적인 조건에 맞는다. |
| [반복](https://docs.be-myagent.ai/provider-guide/flow/nodes/loop) | 목록에서 하나씩 꺼내 뒤에 연결한 카드를 실행한 뒤 결과를 모은다. 모델 외의 작업도 각 항목에 적용할 수 있다. |
| [알림 보내기](https://docs.be-myagent.ai/provider-guide/flow/nodes/notify) | 컨텍스트 키에 값을 남기고 필요하면 누적한다. 같은 이름을 쓰는 알림 수신 카드에 값을 전달할 때 쓴다. |
| [알림 수신](https://docs.be-myagent.ai/provider-guide/flow/nodes/listen) | 같은 키의 알림 값을 Data로 받는다. 텍스트 응답에 사용하려면 파서나 유형 변환을 거친다. |

## 자료·저장소·변환 카드 (18)

| 공식 문서 | 이 페이지에서 찾을 내용 |
| --- | --- |
| [세션 작업 공간](https://docs.be-myagent.ai/provider-guide/flow/nodes/session-workspace) | 세션별 파일 읽기·쓰기·내보내기 도구를 에이전트에 연결한다. 배포된 API에서 같은 세션의 파일을 다시 사용할 수 있다. |
| [저장소 파일 불러오기](https://docs.be-myagent.ai/provider-guide/flow/nodes/read-file) | 편집기에 준비한 파일, S3, Google Drive의 파일을 읽는다. 호출할 때마다 사용자가 새로 첨부한 파일의 진입점은 채팅 입력이다. |
| [저장소 파일 쓰기](https://docs.be-myagent.ai/provider-guide/flow/nodes/write-file) | 가공 결과를 KakaoCloud Object Storage·S3·Google Drive 등에 쓰고 경로를 반환한다. 세션 결과 파일을 돌려주는 설계와 구분한다. |
| [Knowledge](https://docs.be-myagent.ai/provider-guide/flow/nodes/knowledge-asset) | 색인을 완료한 Knowledge에서 질문에 맞는 조각을 검색한다. 표를 파서로 보내거나 도구 모드를 켜서 에이전트에 연결한다. |
| [Advanced Managed Search](https://docs.be-myagent.ai/provider-guide/flow/nodes/advanced-managed-search) | 기존 KakaoCloud OpenSearch 인덱스에 질의한다. 결과를 Data나 표로 받거나 에이전트 검색 도구로 노출할 수 있다. |
| [모의 데이터](https://docs.be-myagent.ai/provider-guide/flow/nodes/mock-data) | 외부 연결 전에 Message·Data·DataFrame 시험값을 만들고 뒤 카드의 동작을 재현한다. |
| [API 요청](https://docs.be-myagent.ai/provider-guide/flow/nodes/api-request) | 공인 URL에 HTTP 요청을 보내며 cURL 구성을 사용할 수 있다. 이 카드의 최대 응답 읽기 용량은 100MB다. |
| [SQL 데이터베이스](https://docs.be-myagent.ai/provider-guide/flow/nodes/sql-database) | 데이터베이스 연결과 쿼리가 필요하다. 조회 결과를 표로 받으며 최대 10,000행까지 가져온다. |
| [URL](https://docs.be-myagent.ai/provider-guide/flow/nodes/url) | 공개 웹 페이지를 읽고 지정한 깊이까지 같은 사이트의 링크를 따라간다. 에이전트가 선택적으로 호출하도록 연결할 수 있다. |
| [파서](https://docs.be-myagent.ai/provider-guide/flow/nodes/parser) | Data 또는 DataFrame의 필드를 템플릿에 넣어 텍스트로 변환한다. Knowledge 검색 결과는 {content}로 본문을 꺼낼 수 있다. |
| [유형 변환](https://docs.be-myagent.ai/provider-guide/flow/nodes/type-convert) | Message·Data·DataFrame 사이에서 다음 카드가 받는 타입으로 바꾼다. 두 포트를 바로 잇기 어려울 때 확인한다. |
| [동적 Data 생성](https://docs.be-myagent.ai/provider-guide/flow/nodes/dynamic-create-data) | 필드를 직접 정해 Data 객체를 만든다. 사용자 요청과 고정 설정을 명시적인 키에 담을 수 있다. |
| [Data 작업](https://docs.be-myagent.ai/provider-guide/flow/nodes/data-operations) | 한 객체의 키 선택, 이름 변경, 필터링 등으로 다음 카드가 사용할 필드를 정리한다. |
| [DataFrame 작업](https://docs.be-myagent.ai/provider-guide/flow/nodes/dataframe-operations) | 표의 행을 필터·정렬하거나 열을 추가·삭제한다. 구조화된 자료를 모델로 보내기 전에 정리할 수 있다. |
| [텍스트 분할](https://docs.be-myagent.ai/provider-guide/flow/nodes/split-text) | 청크 크기와 겹침, 구분자를 지정해 텍스트를 나눈다. 각 조각은 결과 표에서 한 행을 차지한다. |
| [텍스트 작업](https://docs.be-myagent.ai/provider-guide/flow/nodes/text-operations) | 문자열 치환·추출·합치기와 표 변환을 제공한다. 여러 출처의 텍스트를 구분자를 두고 합칠 때 쓸 수 있다. |
| [계산기](https://docs.be-myagent.ai/provider-guide/flow/nodes/calculator) | 수식을 계산해 값을 반환한다. 발표 시간을 구간별로 배분한 뒤 총합을 확인하는 도구로도 연결할 수 있다. |
| [현재 날짜](https://docs.be-myagent.ai/provider-guide/flow/nodes/current-date) | 시간대를 지정해 현재 날짜와 시간을 얻는다. 기본은 UTC이므로 ‘이번 주 금요일’을 해석할 때 Asia/Seoul을 고른다. |

## 배포·상품·운영 (11)

| 공식 문서 | 이 페이지에서 찾을 내용 |
| --- | --- |
| [릴리즈 생성과 배포](https://docs.be-myagent.ai/provider-guide/releases) | 저장본을 버전으로 고정하고 보안 검수를 요청한다. 검수 완료 후 배포하며, 반려·배포 실패·배포 중지의 후속 조치를 찾는다. |
| [릴리즈 Endpoint 호출](https://docs.be-myagent.ai/provider-guide/testing/endpoints) | 릴리즈의 완전한 POST 주소와 호출 대상 키를 복사해 시험한다. 인증 오류, 경로 오류, 빈 결과의 원인을 응답별로 확인한다. |
| [마켓플레이스 상품 등록](https://docs.be-myagent.ai/provider-guide/marketplace) | 상품으로 유통할 때의 진입점. 릴리즈 검수, 상품 등록 검수, 실제 공개를 순서대로 이해할 수 있다. |
| [상품 등록 (7단계)](https://docs.be-myagent.ai/provider-guide/marketplace/register-agent) | 릴리즈를 선택하고 기본 정보, 입출력, 상세 설명, 이용·Trial, 데이터, 요금·약관, 최종 확인의 일곱 단계를 진행한다. |
| [상품 검수와 승인](https://docs.be-myagent.ai/provider-guide/marketplace/publish-release) | 상품 등록 검수의 접수·자동 확인·운영 검수·결과를 확인한다. 보완 요청은 검수 현황에서 수정해 다시 낸다. |
| [공개, 정보 수정, 새 버전, 공개 중지](https://docs.be-myagent.ai/provider-guide/marketplace/review-result) | 승인 후 공개, 정보 변경, 버전 교체와 공개 중지를 처리한다. 공개 중지가 승인돼도 운영 자원은 별도로 내린다. |
| [모니터링](https://docs.be-myagent.ai/provider-guide/start/first-agent-operation) | Agent별 최근 호출·토큰·자원·연결 상태와 워크스페이스 전체 자원 사용료를 어디서 확인하는지 설명한다. |
| [사용 신청과 고객 문의](https://docs.be-myagent.ai/provider-guide/start/customer-requests) | 상품 사용 신청을 승인·반려하는 메뉴와 고객 문의에 답하는 메뉴를 구별한다. 접수 알림과 처리 뒤 수정 가능 여부도 확인한다. |
| [문제 해결 (FAQ)](https://docs.be-myagent.ai/provider-guide/qna) | 로그인, 검수, 호출, 공개 등 증상별 문제 해결 진입점. 화면에 나타난 증상으로 관련 절차를 역추적한다. |
| [용어 사전](https://docs.be-myagent.ai/provider-guide/reference/glossary) | 워크스페이스, Agent, 리소스, 릴리즈, 상품처럼 화면별로 뜻이 달라 혼동하기 쉬운 용어를 찾는다. |
| [상태 사전](https://docs.be-myagent.ai/provider-guide/reference/states) | Agent 운영·릴리즈·상품 심사·공개·공급자 자격 등 상태별로 허용된 다음 행동을 대조한다. |
