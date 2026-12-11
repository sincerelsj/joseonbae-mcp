# 조선배 MCP 서버를 내 PC에서 띄우기

이 저장소의 `joseonbae/` 폴더가 MCP 서버 전체다. Python MCP SDK의 FastMCP로 만들었고, Streamable HTTP로 `http://127.0.0.1:7841/mcp`에서 도구 51개를 제공한다. 따로 떼어낼 필요 없이 저장소를 받아서 바로 실행하면 된다.

빌더에 배포하는 방법은 [README](README.md#카카오-빌더에서-git으로-도구-서버-띄우기)를 본다. 이 문서는 개인 PC에서 띄워 Claude Code 같은 MCP 클라이언트에 연결하는 방법만 다룬다.

## 0. 저장소 받기

저장소가 비공개라서 GitHub에서 Collaborator 초대를 먼저 받아야 한다. 빌더에서 돌리는 것과 같은 `release` 브랜치를 받는다.

```bash
git clone --branch release https://github.com/sincerelsj/joseonbae-mcp.git
cd joseonbae-mcp
```

## 1-A. Docker로 실행하기 (권장)

Docker만 있으면 된다. Python과 Node.js를 따로 설치하지 않아도 화면(위젯)까지 한 번에 빌드된다.

```bash
docker build --target runtime -t joseonbae-mcp .
docker run -d --name joseonbae -p 127.0.0.1:7841:8000 -v joseonbae-data:/var/lib/joseonbae joseonbae-mcp
```

- `--target runtime`을 빼면 빌더 제출용 단계가 빌드되어 기록이 컨테이너 안 `/tmp`에 저장된다. 컨테이너를 지우면 기록도 사라진다.
- 팀 기록은 Docker 볼륨 `joseonbae-data`에 남는다. 컨테이너를 지우고 다시 만들어도 유지된다.
- 끄기 `docker stop joseonbae` · 다시 켜기 `docker start joseonbae`

## 1-B. Python으로 바로 실행하기

Python 3.11 이상이 필요하다. 화면(위젯·미리보기)까지 쓰려면 Node.js 22 이상도 필요하다.

macOS·Linux

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
npm ci && npm run build        # 화면이 필요할 때만
.venv/bin/python -m joseonbae.server
```

Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
npm.cmd ci; npm.cmd run build  # 화면이 필요할 때만
.venv\Scripts\python -m joseonbae.server
```

- `npm run build`를 건너뛰어도 MCP 도구는 모두 동작한다. 이 경우 `/health`가 `"ok": false`를 돌려주고, 미리보기 화면에는 빌드 안내 문구가 나온다.
- 팀 기록은 실행한 폴더 기준 `data/projects.sqlite3`에 저장된다. Git에는 올라가지 않는다.
- 끄기는 `Ctrl+C`이다.
- 테스트까지 돌릴 개발자라면 `python3 scripts/dev.py setup` 후 `python3 scripts/dev.py serve`를 쓴다. 테스트용 Chromium까지 설치하므로 더 오래 걸린다.

## 2. 켜졌는지 확인하기

```bash
curl http://127.0.0.1:7841/health
# {"ok":true,"started_at":"..."}
```

브라우저에서 http://127.0.0.1:7841/ 를 열면 조선배 미리보기 화면이 나온다.

## 3. MCP 클라이언트에 연결하기

서버를 켠 상태에서 연결한다. 주소는 모두 `http://127.0.0.1:7841/mcp`이다.

### Claude Code

```bash
claude mcp add --transport http joseonbae http://127.0.0.1:7841/mcp
```

Claude Code를 다시 열고 `/mcp`에서 `joseonbae`가 connected인지 본다. 팀원과 같은 설정을 공유하려면 `--scope project`를 붙인다. 그러면 저장소에 `.mcp.json`이 생긴다.

### Cursor

`~/.cursor/mcp.json` 또는 프로젝트의 `.cursor/mcp.json`

```json
{
  "mcpServers": {
    "joseonbae": { "url": "http://127.0.0.1:7841/mcp" }
  }
}
```

### VS Code (Copilot Chat)

프로젝트의 `.vscode/mcp.json`

```json
{
  "servers": {
    "joseonbae": { "type": "http", "url": "http://127.0.0.1:7841/mcp" }
  }
}
```

### Claude Desktop

Claude Desktop의 설정 파일은 stdio 서버만 받는다. [mcp-remote](https://www.npmjs.com/package/mcp-remote)로 HTTP 서버를 이어 준다. Node.js가 필요하다. **설정 → 개발자 → 설정 편집**으로 `claude_desktop_config.json`을 열어 아래를 넣고 앱을 다시 시작한다.

```json
{
  "mcpServers": {
    "joseonbae": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://127.0.0.1:7841/mcp"]
    }
  }
}
```

**설정 → 커넥터 → 커스텀 커넥터 추가**는 Anthropic 서버에서 접속하는 방식이라 `127.0.0.1` 주소로는 연결되지 않는다.

### MCPJam으로 도구 시험하기

```bash
npm run chat
```

### 대화 지침 함께 쓰기

도구만 연결해도 동작하지만, [builder-instructions.md](builder-instructions.md)를 클라이언트의 프로젝트 지침(Claude Code는 `CLAUDE.md`)에 넣으면 빌더의 조선배와 같은 순서로 대화한다.

첫 메시지 예시

> 조선배, 팀플 시작하자. 민지는 조사, 준호는 디자인을 맡고 싶고 나는 발표를 할게. 안내문은 지금 줄 수 있어. 읽고 빠진 것만 물어봐 줘.

## 4. 설정 바꾸기 (선택)

환경 변수로 바꾼다. Python 실행이면 저장소 루트에 `.env`를 만들고 `python3 scripts/dev.py serve`로 켜면 자동으로 읽는다([.env.example](.env.example) 참고). Docker는 `docker run`에 `-e 이름=값`을 붙인다.

| 변수 | 기본값 | 용도 |
| --- | --- | --- |
| `PORT` | `7841` (Docker 안은 `8000`) | 포트가 이미 쓰이고 있을 때 바꾼다. 클라이언트 주소도 같이 바꾼다. |
| `HOST` | `127.0.0.1` (Docker 안은 `0.0.0.0`) | 수신 주소 |
| `JOSEONBAE_DB` | `data/projects.sqlite3` | SQLite 파일 위치 |
| `JOSEONBAE_API_KEY` | 없음 | 지정하면 `/mcp` 요청에 `X-API-Key` 헤더가 필요하다. Claude Code는 `--header "X-API-Key: <키>"`를 붙여 등록한다. |
| `JOSEONBAE_PUBLIC_ORIGIN` | 없음 | `127.0.0.1`·`localhost`가 아닌 주소(사내 IP, 도메인)로 접속할 때 그 주소를 넣는다. 넣지 않으면 요청이 거부된다. |

Slack 연동은 [Slack 로컬 시험 절차](docs/slack-local-test.md)를 따른다.

## 문제 해결

- **포트 7841이 이미 사용 중** · 다른 조선배 서버가 켜져 있는지 확인하거나 `PORT=7842`처럼 바꾼다. Docker는 `-p 127.0.0.1:7842:8000`으로 바꾼다.
- **다른 기기에서 접속하면 거부됨** · `JOSEONBAE_PUBLIC_ORIGIN`에 접속 주소를 넣고, Python 실행이면 `HOST=0.0.0.0`도 지정한다. 같은 네트워크에 노출되므로 `JOSEONBAE_API_KEY`를 함께 설정한다.
- **Windows에서 `py`가 없음** · `python`으로 바꿔 쓴다. PowerShell에서 `npm`이 막히면 `npm.cmd`를 쓴다.
