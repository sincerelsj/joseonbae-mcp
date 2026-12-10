"""Entrypoint for the Be My Agent hosted competition release."""
import os
import re


DATABASE = "/tmp/joseonbae/projects.sqlite3"
EXCLUDED_TOOLS = ("sync_notion", "import_drive_reference", "configure_connections", "book_team_meeting")


def validate_settings(env):
    if (env.get("JOSEONBAE_STORAGE", "sqlite") != "sqlite"
            or env.get("JOSEONBAE_DB", DATABASE) != DATABASE
            or "JOSEONBAE_STORE_ID" in env
            or any(key.startswith("JOSEONBAE_PG_") for key in env)):
        raise RuntimeError("제출판은 빌더 내부 SQLite만 지원합니다. 외부 DB 설정을 제거하세요.")
    if (any(key.startswith(("NOTION_", "GOOGLE_TEAM_", "GOOGLE_MCP_")) for key in env)
            or "GOOGLE_USER_CREDENTIALS" in env or env.get("SLACK_EXTRA_CHANNEL_IDS")):
        raise RuntimeError("제출판에서 지원하지 않는 외부 연동 설정이 있습니다.")
    if (env.get("JOSEONBAE_SLACK_OAUTH") == "1") != bool(env.get("SLACK_OAUTH_CONFIG")):
        raise RuntimeError("Slack 설치 설정과 활성화 상태를 함께 확인하세요.")
    endpoint = env.get("BMA_AGENT_RUN_URL")
    if endpoint and not re.fullmatch(r"https://[a-z0-9-]+\.agent\.be-myagent\.ai/agent/v1/run", endpoint):
        raise RuntimeError("Slack 상담은 빌더 운영 주소만 사용할 수 있습니다.")


def main():
    validate_settings(os.environ)
    os.environ["JOSEONBAE_DB"] = DATABASE
    from . import server, store
    if os.getenv("JOSEONBAE_SLACK_OAUTH") == "1":
        from .slack_oauth import settings
        settings()
    for tool in EXCLUDED_TOOLS:
        server.mcp.remove_tool(tool)
    store.db().close()
    server.uvicorn.run(server.app, host=os.getenv("HOST", "0.0.0.0"),
                       port=int(os.getenv("PORT", "8000")), access_log=False)


if __name__ == "__main__":
    os.umask(0o077)
    main()
