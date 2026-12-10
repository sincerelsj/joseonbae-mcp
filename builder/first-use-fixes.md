# 조선배 첫 사용자 문제 해결과 배포 순서

2026년 12월 8일 · 로컬 수정본과 운영판 구분

**운영 중인 경로**는 지정된 Slack 한 채널과 Agent v1.1.2의 상담이다. 12월 8일 빌더에서 팀 MCP v1.1.3이 임시 SQLite를 사용하는 것을 확인했다. 아래 PostgreSQL과 Slack 설치 기능은 개발 브랜치에서 검증했다. 실제 운영 DB와 Slack 앱은 변경하지 않았다. 개인용 패키지 1.1.2는 별도로 쓸 수 있다.

## 개인 AI에서 팀으로 돌아오기

사용자가 Slack 질문에서 **개인 AI로 준비**를 누르면 자기 화면에 질문 한 개를 담은 요청문이 보인다. 다른 팀원의 답안이나 접근 키는 넣지 않는다. 기존 버전에서는 팀 질문을 직접 복사한다. 개인 Claude와 ChatGPT 중 원하는 앱에서 생각을 정리한다. 개인 도구의 **브레인스토밍 → 후보 선택 → 이 의견만 복사**로 한 줄만 가져올 수 있다.

Slack **내 의견 남기기**에서 제출한 한 줄이 팀 기록에 들어간다. 대표가 **의견 모으기**를 누르고 후보가 두 개 이상이면 투표를 연다. 각자 누른 표와 분담 수락을 별도로 기록한다. 다음 대화에서는 조선배를 멘션하고 **현황**이나 **내 할 일**을 입력한다. 개인 채팅은 자동으로 읽거나 동기화하지 않는다.

## 학생이 처음 쓰는 순서

| 상황 | 첫 행동 | 확인할 결과 |
| --- | --- | --- |
| 계정이나 초대가 없음 | 개인 패키지에서 `joseonbae-offline.html`을 열고 **4인 영상팀 체험하기**를 누른다. | 가상 투표 → 큰 계획 → 역할 → 7일 일정 → 원화 지연·완료를 직접 선택한다. 실제 표나 팀을 만들지 않는다. |
| 팀 자료만 있음 | 오프라인 **과제 요약**에 BMA 공식 링크를 넣는다. 다른 과제는 필요한 본문을 붙인다. | 링크만 입력하면 12월 7일 확인한 저장본에서 마감과 분량이 표시된다. 사용자의 개인 파일과 요청문에만 반영된다. |
| 조선배가 있는 Slack 팀 | 앱 자동완성에서 `@joseonbae`를 선택하고 `현황`을 보낸다. 연습은 `연습`을 보낸다. | 실제 팀은 각자 본인으로 참여한다. 개인 Claude·ChatGPT 연결은 선택 사항이다. 멘션 본문은 공개된다. |
| 수정본 배포 후 영상팀 새로 시작 | 지정 빈 채널에서 조선배를 멘션하고 공식 링크 한 개만 보낸다. | 먼저 본인에게 출처와 마감·분량이 보인다. **이 채널에서 영상팀 시작** → 양식 확인 → **팀 만들기** 후 각자 참여한다. |
| 수정본 배포 후 기존 팀 | 대표가 같은 링크를 보내 **영상팀 조건 확인**을 연다. | 기존 목표와 산출물은 유지한다. 기존 양식과 다른 날짜를 확인해 수정한 뒤 저장한다. 이미 변경된 초안이나 다른 팀원의 덮어쓰기는 거부한다. |
| 다른 학교의 Slack | 시범 설치 주소를 받았다면 아래 순서로 진행한다. 현재는 오프라인에서 후보와 회의 안건을 준비할 수 있다. | 빌더 운영 Endpoint는 설치 주소로 사용할 수 없다. |

## 공모전 제출과 공개

1. 공모전에서는 빌더에서 실제로 운영 중인 릴리즈의 Endpoint, 기획서 PDF, 시연 영상 링크를 준비한다. 검수 중인 주소나 개인 설치 파일을 운영 Endpoint 칸에 쓰지 않는다. [공모전 운영 공지](https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673)
2. 현재 **Marketplace 관리**가 비활성화되어 있고 공급자 자격 화면에 사업자 정보 승인이 필요하다는 문구가 보였다. 일반 절차는 사업자 자격 승인 → 상품 등록 및 검수 → 공개다. 공모전 계정의 예외는 확인되지 않았다. 이번 제출과 별개로 다룬다. [공급자 자격](https://docs.be-myagent.ai/provider-guide/account/business-verification) · [상품 등록](https://docs.be-myagent.ai/provider-guide/marketplace)
3. 운영 주소는 인증된 프로그램이 호출한다. 401은 키가 없는 요청에서 기대되는 동작이다. 사용자가 채팅하는 공개 화면이 필요하다면 빌더 상품을 공개하거나, 빌더 Agent를 호출하는 전용 사용자 화면을 둔다. 이때 서버가 키를 관리하고 사용자별 접근 권한·세션·사용량을 제한한다. 개인용 HTML에 운영 키를 심지 않는다. [Endpoint 호출](https://docs.be-myagent.ai/provider-guide/testing/endpoints)
4. 12월 11일 15시 제출 전에 기존 운영판을 유지한다. 새 호스팅 MCP는 코드 검수와 배포가 필요하다. 빌더 지시문과 Knowledge의 personal.md·interaction.md도 갱신하고 새로운 Agent 릴리즈에서 연결한다. 새 코드가 기존 검수본에 소급 적용되지 않는다. 새 조합이 통과하면 실제 배포 주소와 상담 대상, 2회 연속 응답을 확인하고 전환한다.

## Slack 팀을 늘리는 두 경우

**같은 워크스페이스 내 추가 채널**은 채널마다 앱을 초대하고 ‘이 채널에서 팀 시작’을 눌러 연다. 초대 카드가 보이지 않으면 `@joseonbae 현황`을 입력한다. 팀은 워크스페이스·채널 조합마다 독립적으로 생성된다. 제출판에서는 `SLACK_EXTRA_CHANNEL_IDS`를 비워 둔다. 기존 `SLACK_CHANNEL_ID`는 빌더에서 만든 프로젝트를 인계할 기본 채널로 유지할 수 있다. 새로운 Slack 팀에는 이 값을 추가하거나 변경할 필요가 없다. 공유·보관 채널이나 그룹 DM은 팀방으로 사용할 수 없다.

**다른 워크스페이스의 직접 설치**는 기본적으로 꺼져 있다. 시범 버전에서는 다음 절차를 지원한다. Slack의 실제 배포 활성화와 두 번째 워크스페이스의 승인은 아직 진행하지 않았다.

1. [시범 앱 설정 예시](slack-pilot-manifest.json)의 예시 도메인을 실제 승인된 도메인으로 교체한다. 기존 시연 앱과 분리한 Slack 앱에 적용한다. 같은 앱의 봇·Socket Mode 토큰과 OAuth 설정을 사용한다. 공개·비공개 채널 정보 조회는 앱 참여 여부와 외부 공유 여부를 검사하는 데 쓴다. 메시지 전체 기록과 파일 읽기 권한은 요청하지 않는다.
2. 설치자는 같은 브라우저에서 `/slack/install`을 열고 Slack에서 대상 워크스페이스와 권한을 확인한다. `/slack/oauth/callback`은 10분 동안 유효한 브라우저 쿠키와 일회용 state를 대조하고 서버에서만 승인 코드를 교환한다. 프록시도 콜백 쿼리 문자열을 기록하지 않게 한다. 워크스페이스별 봇 토큰은 암호화해서 저장한다.
3. 설치자가 팀 채널에 앱을 초대하고 `@joseonbae 채널 연결`을 보낸다. 대표가 `@joseonbae 시작 시연 영상`으로 팀을 열고 팀원은 참여한다. 설치자의 `@joseonbae 채널 해제`는 수신을 중지한다. 외부 공유 채널, 다른 팀의 버튼, 기존 빌더 팀을 옮기는 코드는 차단한다. 앱 삭제나 봇 권한 철회 이벤트가 오면 해당 설치 토큰과 연결 목록을 제거한다. 기존 프로젝트는 보존하므로 탈퇴·삭제 요청은 별도로 처리한다. 외부 팀의 자유 질문에는 공모전용 빌더 키를 쓰지 않는다.
4. 시범 설치에는 Slack의 비목록 배포를 검토한다. 현재 Socket Mode 앱은 Slack Marketplace 공개 목록에 올릴 수 없다. 공개 목록이 필요해지면 서명 검증을 적용한 HTTPS 이벤트 수신 경로로 전환한다. [Slack 배포 유형](https://docs.slack.dev/app-management/distribution/) · [OAuth 설치](https://docs.slack.dev/authentication/installing-with-oauth/) · [Socket Mode 제약](https://docs.slack.dev/apis/events-api/using-socket-mode/)

## 데이터 손실을 막는 순서

운영 중인 파일은 `/tmp/joseonbae/projects.sqlite3`이다. 12월 8일 확인한 릴리즈 상세와 생성 양식에는 영구 디스크, 셸, 운영 DB 백업 기능이 보이지 않았다. 현재 운영 파일의 복사본을 확보한 상태가 아니다. 기존 인스턴스를 중단하거나 교체하기 전에 운영사의 공식 이관 경로를 확보한다. [빌더 MCP 가이드](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp)

1. 운영자에게 지속 볼륨 지원과 기존 SQLite 파일의 안전한 이관 방법을 확인한다. 볼륨을 지원하면 단일 인스턴스로 연결해 `JOSEONBAE_DB`를 그 경로로 지정한다. 경로 변수만 바꾸면 기존 데이터는 이동하지 않는다. 외부 DB가 허용되는 경우 아래 PostgreSQL 이전 절차를 사용한다.
2. 아래 명령은 **DB에 접근 가능한 운영 환경**에서만 실행한다. `JOSEONBAE_DB`가 실제 원본인지 확인한다. 대상은 접근을 제한한 별도 지속 저장소의 새 파일이어야 한다. 날짜별 파일명과 보관 기한을 정하고 디스크 암호화와 운영자 권한을 적용한다. 원시 백업에는 팀 정보와 권한 해시가 들어 있다. 채팅·Git·일반 사용자 ZIP에 넣지 않는다.

~~~text
python -m joseonbae.recovery backup <새-백업.sqlite3>
python -m joseonbae.recovery verify <백업.sqlite3>
python -m joseonbae.recovery restore <백업.sqlite3> <새-복구본.sqlite3>
~~~

3. 새 파일에만 복구한다. 복구 시 미사용 초대와 연동 코드를 무효화하므로 새로 발급한다. 원본과 복구본의 팀 수, 채널 수, 참여자 수, 최신 결정·표·권한을 대조한다. 복구 시점 이후 권한 변경과 탈퇴도 재확인한다. 외부에 배포한 기존 프로젝트 접근 키가 있다면 복구 시 별도로 점검한다.
4. 실제 전환 때는 쓰기를 멈추고 마지막 백업을 다시 만든다. 기존 릴리즈를 복귀 경로로 보존하고 같은 Slack 앱의 이벤트 수신 인스턴스를 중복 실행하지 않는다. 복구본을 확인한 뒤 `JOSEONBAE_REQUIRE_EXISTING_DB=1`을 켜면 파일이 없거나 프로젝트가 비었을 때 새 DB로 조용히 시작하지 않는다. 빈 신규 설치에서 이 옵션을 먼저 켜지 않는다.
5. 성공 기준은 재기동 후 같은 팀원으로 현황을 열어 기존 투표·승인과 계획을 확인하고, 다른 채널에서 조회가 거절되는 것이다. 사용자용 프로젝트 ZIP은 진행 기록 열람에 쓴다. 관리용 DB 복구본은 별도로 보관한다.

## Supabase PostgreSQL에 연결하기

2026년 12월 8일 서울 리전의 무료 조선배 프로젝트에 전용 스키마를 준비했다. Data API를 껐고 8개 테이블에 행 보안을 적용했다. anon과 authenticated에는 스키마 사용 권한이 없다. 실행 계정은 관리자 권한과 행 보안 우회 권한이 없다. 합성 프로젝트 두 개를 같은 트랜잭션에 넣어 다른 팀의 행이 보이지 않는지 확인하고 롤백했다. 운영 기록 이전 전이라 현재 빈 저장소다.

빌더의 **MCP 서버 기본 설정**에 개발 브랜치, `JOSEONBAE_STORAGE=postgres`, `JOSEONBAE_STORE_ID`, 마스킹된 `JOSEONBAE_PG_URL`을 저장했다. 기존 릴리즈와 기본 설정은 별개다. 새 버전에서 실제 인증과 상태 검사를 통과하기 전까지 운영 연결로 표시하지 않는다. Slack 수신 앱은 기존 릴리즈와 중복 실행하지 않는다. 외부 서비스 유료 전환은 별도 결정이다.

### 연결과 검증

- [Supabase Connect](https://supabase.com/docs/guides/database/connecting-to-postgres)의 Session pooler를 사용한다. 호스트명은 해당 프로젝트에서 복사한다. 포트는 5432이고 실행 사용자명은 `jb_runtime.<project-ref>`다. 이 구현은 세션 설정과 트랜잭션 범위의 접근 조건을 사용하며 트랜잭션 풀러의 6543 포트를 거부한다.
- 원격 연결은 `verify-full`로 강제한다. Supabase 풀러에는 [프로젝트의 SSL 설정에서 제공하는 공개 CA](https://supabase.com/docs/guides/database/ssl-enforcement)를 `joseonbae/supabase-root.crt`로 포함했다. 저장한 공개 인증서 파일의 SHA-256은 `700723581420dd1ac98fd7e9ac529f0ef210eadcaf87fc868a3ad7d114c2f3b7`이다. 갱신된 인증서는 새 파일로 검증한다. 인증 실패 시 검증을 낮추지 않는다.
- 새 Supabase 프로젝트를 다시 마련할 때만 `python -m joseonbae.supabase_setup`의 출력을 관리자 SQL 편집기에서 한 번 실행한다. 기존 스키마나 계정이 있으면 중단한다. 처음에는 `jb_runtime`의 로그인이 꺼져 있다. 관리자가 안전한 환경에서 전용 암호를 난수로 발급하고 로그인을 허용한다. 발급한 값은 빌더 MCP 시크릿에만 저장한다. 관리자 암호와 서비스 역할 키는 MCP에 전달하지 않는다. 비밀번호를 SQL 본문이나 셸 명령줄에 넣지 않는다.
- 프로젝트 상태와 버전은 `joseonbae.projects`에 기록한다. 확정 기준과 공유본, 참조 버전, 막힌 점, 당사자별 수락은 프로젝트 상태의 `alignment`에 저장한다. 한 팀의 행을 잠그고 담당자와 기준, 각 작업의 버전을 다시 확인한다. 최근 교체본과 관련 조율 내역은 같은 작업 기준에서 30건까지 보관한다. 팀에는 최신 공유본만 제공한다. 다른 팀의 접근 키와 방 식별자를 신뢰하지 않는다. 행 보안은 서버가 검증한 요청에 범위를 적용한다. DB 자격 증명을 가진 임의의 클라이언트에게는 안전한 권한 경계가 될 수 없으므로 시크릿은 서버 안에서만 사용한다.

### 이미 초기화한 서울 DB에 기존 기록 넣기

현재처럼 빈 스키마가 준비돼 있으면 새 스키마 생성 명령을 다시 실행하지 않는다. 운영 SQLite를 보존하고 쓰기를 멈춘 뒤 검증된 최종 복사본을 확보한다. 암호를 제외한 대상 식별자를 설정하고 별도 관리자 환경에서 아래 두 명령을 실행한다. 기존 DB와 프로젝트 수·채널 수·참여자 수를 대조한다. 이관 도중에는 대상 테이블을 잠근다. 한 행이라도 들어 있거나 식별자가 다르면 중단한다.

~~~text
python -m joseonbae.pg_admin seed-empty --runtime-role jb_runtime --snapshot verified.sqlite3 --store-id <대상_식별자>
python -m joseonbae.pg_admin verify --runtime-role jb_runtime --snapshot verified.sqlite3 --store-id <대상_식별자>
~~~

이후 `JOSEONBAE_REQUIRE_EXISTING_DB=1`을 켜고 새 릴리즈의 시크릿, 외부 PostgreSQL 접속, 상태 검사와 기존 팀 조회를 확인한다. 현재 운영 환경에서 SQLite를 회수할 수 없다면 기존 릴리즈에 쓰기를 이어 가고 빈 DB로 전환하지 않는다.

### 별도 빈 DB에서 이관을 연습할 때

학생은 DB 계정을 만들지 않는다. 팀 MCP가 Slack 워크스페이스와 채널 ID로 프로젝트를 찾고 Slack 사용자 ID로 참여자와 대표의 권한을 확인한다. 이름이 같은 두 프로젝트에도 서로 다른 ID를 부여한다. 계정별 투표, 배정 수락, 상세 일정, 진행 상태와 파일 위치를 기존 프로젝트 상태와 버전 그대로 옮긴다. 영상과 웹툰 원본은 팀이 정한 폴더에 남는다.

1. 운영자가 기존 데이터에 접근할 수 있는 환경에서 위 절차로 복사본을 검증한다. 운영 중인 v1.1.3 이미지에는 새 백업 명령이 없다. 원본을 새 이미지로 교체해서 백업하려고 하면 원본을 잃을 수 있다.
2. 허용된 빈 PostgreSQL DB를 준비한다. 스키마 소유자와 로그인 전용 실행 계정 `jb_runtime`을 분리한다. 실행 계정에는 관리자 권한, 테이블 소유권, BYPASSRLS 또는 소유자 역할을 부여하지 않는다. 관리자 접속 URI는 이전 작업을 실행하는 환경의 `JOSEONBAE_PG_ADMIN_URL` 시크릿으로만 주입한다. 원격 접속은 서버 인증서와 호스트 이름을 확인하며, 신뢰 체인이 필요하면 URI에 `sslrootcert` 경로를 지정한다. [PostgreSQL TLS](https://www.postgresql.org/docs/current/libpq-ssl.html)
3. 테스트 이관을 먼저 실행한다. 실제 전환 때는 쓰기를 멈추고 마지막 복사본을 **새 DB**에 옮긴다. 아래 명령은 원본 SQLite를 읽기 전용으로 열고 프로젝트·권한·채널·구성원·중복방지 기록을 대조한다. 사용 전 초대와 연결 코드는 옮기지 않는다. 대상에 같은 스키마가 있으면 중단한다. 하나라도 불일치하면 새 스키마와 이관을 함께 취소한다.

~~~text
python -m joseonbae.pg_admin migrate --runtime-role jb_runtime --snapshot verified.sqlite3
python -m joseonbae.pg_admin verify --runtime-role jb_runtime --snapshot verified.sqlite3
~~~

4. 두 출력에서 `store_id`와 프로젝트·채널·참여자 수를 대조한다. 기존 팀을 옮길 때 `init`을 사용하지 않는다. 데이터가 전혀 없는 새 서비스만 `python -m joseonbae.pg_admin init --runtime-role jb_runtime`으로 초기화할 수 있다.
5. 실행 계정 URI만 `JOSEONBAE_PG_URL` 시크릿으로 주입한다. `JOSEONBAE_STORAGE=postgres`, `JOSEONBAE_STORE_ID`에 받은 식별자, 기존 팀 이전 시 `JOSEONBAE_REQUIRE_EXISTING_DB=1`을 설정한다. 관리자 URI는 빌더에 넣지 않는다. 식별자 불일치, 저장소 장애, 권한 검사 실패 시 상태 확인은 503을 반환한다. PostgreSQL 모드에서 로컬 파일로 자동 전환하지 않는다.
6. 권한 확인과 [행 수준 보안](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)을 함께 적용한다. 프로젝트별 수정 시 [행 잠금](https://www.postgresql.org/docs/current/explicit-locking.html)을 사용한다. 운영 전 같은 사람의 서로 다른 두 팀, 동시 투표, 기존 분담 수락과 완료 기록, 미등록 팀원 접근 차단을 확인한다.
7. 관리형 DB에서 암호화된 백업과 복구 지점을 구성한다. 독립 DB에서 복구하고 실행 역할과 식별자를 확인한다. 복구 시점 이후 무효화된 초대·연결 코드, 탈퇴·앱 삭제 내역을 운영 재개 전에 다시 반영한다. 전환 뒤 새 쓰기가 있었다면 옛 DB로 즉시 복귀하지 말고 새 변경을 먼저 대조한다.

## 빌더의 입력 한도에 맞춘 두 가지 구성

12월 8일 빌더 생성 양식은 환경 변수 최대 10개, 시크릿 최대 5개를 표시했다. 아래 표는 서로 다른 릴리즈 기준이다. 빌더 Agent의 대화·판단은 계속 빌더에서 수행한다. PostgreSQL에는 팀 상태만 저장한다.

| 릴리즈 | 일반 환경 변수 | 마스킹된 시크릿 |
| --- | --- | --- |
| 기존 팀 이전 | 위 저장소 세 항목, `JOSEONBAE_SLACK_SOCKET`, `SLACK_TEAM_ID`, `SLACK_CHANNEL_ID`, `BMA_AGENT_RUN_URL`, 필요 시 `SLACK_EXTRA_CHANNEL_IDS`까지 8개 | `SLACK_APP_TOKEN`, `SLACK_BOT_TOKEN`, `BMA_AGENT_API_KEY`, `JOSEONBAE_PG_URL` 4개 |
| 별도 설치 시험 | 저장소 세 항목, `JOSEONBAE_SLACK_SOCKET`, `SLACK_TEAM_ID`, `SLACK_CHANNEL_ID`, `JOSEONBAE_SLACK_OAUTH=1`, `JOSEONBAE_PUBLIC_ORIGIN`까지 8개 | 시범 앱의 `SLACK_APP_TOKEN`, `SLACK_BOT_TOKEN`, `JOSEONBAE_PG_URL`, `JOSEONBAE_API_KEY`, `SLACK_OAUTH_CONFIG` 5개 |

시범용 `SLACK_OAUTH_CONFIG`는 `app_id`, `client_id`, `client_secret`, `encryption_key`를 담은 JSON 시크릿 한 개다. 암호화 키는 별도로 생성한 Fernet 키를 비밀 관리자에서 보관한다. 키 교체 시 설치 토큰을 다시 암호화하거나 재설치한다. 실제 값은 채팅·Git·Agent 입력 변수에 넣지 않는다. 시범용 `JOSEONBAE_API_KEY`는 서비스의 MCP 경로 보호용이며 빌더 Agent 호출 키와 구별한다.

예시 도메인으로 배포하지 않는다. 승인된 HTTPS 도메인에서 설치와 콜백 경로만 Slack이 접근할 수 있고 MCP 경로가 인증으로 보호되는지 확인한다. 빌더가 다른 경로에 공개 접근을 제공하지 않으면 설치 기능은 끈다. 기존 Slack 앱과 실제 팀을 이용한 운영 이전은 별개다.

## 검증 결과

12월 8일 로컬에서 전체 자동 시험 83개가 통과했다. Dockerfile로 만든 이미지 안에서도 MCP, PostgreSQL 드라이버, 설치 토큰 암호화 모듈을 불러왔다. 시범 앱은 모의 Slack 이벤트와 실제 임시 PostgreSQL 17을 조합했다. 운영 빌더에서 외부 DB로의 접속과 두 번째 실계정 설치 여부는 이 결과로 판단할 수 없다.

- 가상 네 명이 웹툰을 만들고 시연 영상으로 옮기는 7일 일정에서 개인 답변, 네 표, 역할 수락, 한 건 완료까지 진행했다. SQLite에서 옮긴 뒤 전체 상태와 버전이 같았고 Slack의 진행 관리·세부 일정·내 할 일 조회가 이어졌다.
- 같은 사람이 같은 별칭으로 두 팀에 소속된 경우를 검증했다. 다른 팀의 표와 권한은 섞이지 않았다. 네 명의 동시 투표, 본인 표 변경, 실패한 쓰기 취소, 일회용 코드 폐기, 기존 DB 덮어쓰기 거절과 PostgreSQL의 별도 DB 복원도 확인했다.
- 시범 앱의 잘못된 승인 요청과 재사용, 설치자 외의 채널 지정, 외부 공유 채널, 연결 해제, 앱 삭제, 봇 권한 회수를 시험했다. 미등록 사용자에게 다른 팀원의 답이나 질문을 전달하지 않았다.

재현할 때는 로컬 Docker에서 PostgreSQL 17을 실행할 수 있는 상태로 UI와 개인 패키지를 먼저 빌드한다. 테스트 DB는 임시 컨테이너 하나에만 존재한다.

~~~powershell
npm run build
npm run desktop
$env:JOSEONBAE_TEST_POSTGRES='1'
python -m unittest discover -s tests -p 'test_*.py'
~~~

## 운영사 확인용 문안

> 안녕하세요. 비 마이 에이전트 공모전 전설의_조선배 팀입니다. 빌더 호스팅 MCP v1.1.3을 재배포하기 전에 현재 컨테이너의 SQLite 파일을 보존하거나 안전하게 내보내는 절차를 알고 싶습니다. 호스팅 MCP에서 외부 관리형 PostgreSQL로 TLS 접속할 수 있는지, 일반 HTTPS API만 허용되는지도 알려 주세요. Slack 설치용 HTTPS 경로와 OAuth 콜백만 공개하고 MCP 경로를 인증으로 보호할 수 있는지도 확인 부탁드립니다.

문의는 [빌더 고객지원](https://help-bemyagent.kakaoenterprise.com/hc/ko/requests/new)에 보낼 수 있다. 이 문안은 작성만 했으며 전송하지 않았다.
