# Slack에서 조선배를 로컬로 시험하기

조선배 MCP 서버는 Slack **Socket Mode**로 동작한다. 서버가 Slack에 먼저 웹소켓을 열고 멘션·버튼 이벤트를 받는다. 공개 URL이 필요 없어서 내 PC에서 띄운 서버로 실제 Slack을 시험할 수 있다. Windows와 macOS 모두 같은 순서다. Python을 부르는 이름만 Windows `py`, macOS·Linux `python3`로 다르다.

[캡처로 본 실제 동작 (#3)](https://github.com/sincerelsj/joseonbae-mcp/issues/3) · [캡처 원본](../builder/qa/slack/)

## 1. 시험용 Slack 워크스페이스와 채널

1. https://slack.com/get-started#/createnew 에서 무료 워크스페이스를 만든다.
2. 시험할 채널을 하나 만든다. 봇 초대는 서버를 켠 뒤에 한다. 서버가 꺼져 있으면 초대 이벤트를 받지 못한다.

## 2. Slack 앱 만들기

1. https://api.slack.com/apps → **Create New App** → **From scratch → Paste a manifest** → 워크스페이스 선택.
2. JSON으로 [builder/slack-manifest.json](../builder/slack-manifest.json) 내용을 붙여 넣고 **Create**를 누른다. 오른쪽 "With a coding agent" 안내는 쓰지 않는다.
3. **Basic Information → App-Level Tokens → Generate Token and Scopes**에서 scope `connections:write`로 앱 토큰(`xapp-`)을 만든다. 복사는 **Copy** 버튼으로 한다. 드래그로 선택하면 앞 글자가 빠지기 쉽다.
4. **Install App → Install to Workspace → 허용** 후 **Bot User OAuth Token**(`xoxb-`)을 복사한다.
5. **Settings → Socket Mode**가 켜져 있는지 본다. manifest에서 켜지지만 꺼져 있으면 이벤트가 오지 않는다.

## 3. `.env` 만들기

저장소 루트의 [.env.example](../.env.example)을 `.env`로 복사해 채운다. `.env`는 git에 올라가지 않는다. 토큰을 채팅·문서·이슈에 붙여 넣지 않는다.

```
JOSEONBAE_SLACK_SOCKET=1
SLACK_APP_TOKEN=xapp-...
SLACK_BOT_TOKEN=xoxb-...
SLACK_TEAM_ID=T...
SLACK_CHANNEL_ID=C...
```

- **Team ID·Channel ID**: 브라우저로 Slack 채널을 열면 주소가 `app.slack.com/client/<Team ID>/<Channel ID>`다. `T`로 시작하면 Team ID, `C`(공개)·`G`(비공개)로 시작하면 Channel ID다. `D`로 시작하는 값은 DM이라 쓸 수 없다.
- **워크스페이스 로그인 주소**: 왼쪽 위 워크스페이스 이름을 누르면 `○○○.slack.com`이 보인다.
- 빌더 상담까지 보려면 `BMA_AGENT_RUN_URL`(릴리즈 호출 주소, `/agent/v1/run`으로 끝남)과 `BMA_AGENT_API_KEY`를 넣는다. 없으면 자유 질문에는 "빌더 대화 연결을 준비 중이에요"가 나오고 나머지 명령은 동작한다.

## 4. 서버 켜기

로컬 Python으로 켤 때:

```bash
python3 scripts/dev.py serve
```

`.env`에서 읽은 **키 이름만** 출력한다. 제출판과 같은 Docker 이미지로 켤 때:

```bash
docker build -t joseonbae-mcp:dev .
```

```bash
docker run --rm --env-file .env -p 127.0.0.1:18000:8000 joseonbae-mcp:dev
```

**같은 Slack 앱으로는 서버를 하나만 켠다.** 서버는 Slack이 알려 주는 연결 수(`num_connections`)를 보고, 이미 다른 서버가 붙어 있으면 이벤트를 받지 않고 20~60초마다 다시 확인한다. 앞의 서버를 끄면 기다리던 서버가 넘겨받는다(#6). 그래도 팀 기록은 서버마다 따로 저장되므로 시험이 끝나면 쓰지 않는 서버를 끈다.

연결 확인은 MCP 도구 `slack_team_status`로 한다. `connected: true`, `stage: connected`면 된다.

## 5. Slack에서 부르기

| 보낼 것 | 기대 결과 |
| --- | --- |
| 채널에서 `/invite @joseonbae` | 봇이 "이 채널에서 팀을 시작할까요?" 카드를 올린다 |
| `@joseonbae 연습` | 4인 영상팀 연습 카드(실제 팀에 저장하지 않음) |
| `@joseonbae 도움말` | 나에게만 보이는 사용법 |
| `@joseonbae 시작 <팀 이름>` | 팀 시작 카드와 참여하기·자료·진행 상황·목표와 기간·첫 질문 버튼 |
| **참여하기** 버튼 | 이름 입력창 → "○○ 님이 참여했어요" |
| `@joseonbae 현황` | 팀이 없으면 팀 시작 안내, 있으면 팀 이름·목표·팀원과 다음 단계 버튼 |
| `@joseonbae 자료 https://github.com/<소유자>/<저장소>` | 공개 저장소의 폴더·파일 구성으로 본 역할 후보 카드. 비공개·없는 저장소는 북마크로 보관 |
| `@joseonbae 대화 정리` | 읽어 둔 채널 대화로 만든 결정 후보·미결·담당 후보와 회의록 작성·분담 초안 버튼(확정 아님) |
| `@joseonbae 대화 읽기 끄기` / `켜기` | 대화 읽기 중지(읽어 둔 대화 삭제) / 다시 켜기(팀 대표) |
| `@joseonbae <자유 질문>` | 빌더 상담 결과. 상담 주소가 없으면 준비 중 안내 |

알아 둘 점:
- **멘션은 자동완성에서 골라야 한다.** `@joseon`까지 치고 목록의 `joseonbae APP`을 고른다. `@조선`으로는 자동완성에 나오지 않는다. Slack이 앱 이름이 아니라 봇 표시 이름(`joseonbae`)으로 찾기 때문이다. 고르지 않고 글자만 보내면 멘션으로 전달되지 않는다.
- 팀을 시작한 채널에서는 조선배가 **채널 대화를 읽어 둔다**(#10). `@joseonbae 대화 정리`로 결정 후보·미결·담당 후보를 보고, 확정은 버튼으로 한다. 끄기는 `@joseonbae 대화 읽기 끄기`(누구나, 읽어 둔 대화도 지움), 켜기는 `@joseonbae 대화 읽기 켜기`(팀 대표).
- 대화 읽기에는 Slack 권한 `channels:history`·`groups:history`와 이벤트 `message.channels`·`message.groups`가 필요하다. 이전 manifest로 만든 앱은 **App Manifest에서 갱신한 뒤 Reinstall to Workspace**를 해야 한다.
- 스레드 안에서 부르면 그 스레드에 답한다.
- 팀 기록은 서버의 SQLite에 저장된다. 컨테이너를 새로 만들면 기록이 비어서 같은 채널에서 팀을 다시 시작할 수 있다(#7).

## 문제가 생기면

| 증상 | 확인할 것 |
| --- | --- |
| 멘션해도 반응이 없다 | 서버가 켜져 있는지, `slack_team_status`가 `connected`인지, 멘션을 자동완성에서 골랐는지, 봇이 채널에 있는지 |
| `stage`가 `bot_auth_failed` | `SLACK_BOT_TOKEN`이 `xoxb-`로 시작하는지, 앱을 워크스페이스에 설치했는지 |
| `stage`가 `socket_connect_failed` | `SLACK_APP_TOKEN`이 `xapp-`로 시작하고 `connections:write` 권한인지, Socket Mode가 켜져 있는지 |
| `stage`가 `workspace_mismatch` | `SLACK_TEAM_ID`가 봇을 설치한 워크스페이스의 `T…`인지 |
| `stage`가 `other_instance_connected` | 같은 앱에 다른 서버(로컬·컨테이너·빌더 배포본)가 이미 붙어 있다. `slack_connections`가 그 수를 포함한다. 쓰지 않는 서버를 끄면 1분 안에 넘겨받는다 |
| 기록이 사라지거나 다른 팀 기록이 보인다 | 다른 서버가 응답했을 수 있다. 같은 앱으로 켜 둔 서버가 하나뿐인지 |
