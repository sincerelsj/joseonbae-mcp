"""Personal MCP UI. Only the member's widget may contact the configured team origin."""
import os
from pathlib import Path
from typing import Annotated

from mcp import types
from mcp.server.fastmcp import FastMCP
from pydantic import Field
from .miniapp_origin import origin
from .agent_guidance import AGENT_GUIDANCE, get_miniapp_starter

URI = "ui://joseonbae/personal-v1-3.html"
TEAM_ORIGIN = origin(os.getenv("JOSEONBAE_TEAM_API_ORIGIN", ""))
HTML = Path(__file__).resolve().parents[1] / "build" / "personal.html"
mcp = FastMCP("조선배 개인 작업", instructions=AGENT_GUIDANCE, host=os.getenv("HOST", "127.0.0.1"),
              port=int(os.getenv("PORT", "7852")), stateless_http=True, json_response=True)


mcp.tool(annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False))(get_miniapp_starter)

@mcp.resource(URI, mime_type="text/html;profile=mcp-app",
              meta={"ui": {"csp": {"connectDomains": [TEAM_ORIGIN] if TEAM_ORIGIN else [], "resourceDomains": []}},
                    "openai/widgetCSP": {"connect_domains": [TEAM_ORIGIN] if TEAM_ORIGIN else [], "resource_domains": []}})
def personal_screen() -> str:
    return HTML.read_text(encoding="utf-8")


@mcp.tool(meta={"ui": {"resourceUri": URI}, "openai/outputTemplate": URI},
          annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False))
def open_joseonbae(teamSize: Annotated[int, Field(ge=1, le=40)] | None = None,
                   brief: Annotated[str, Field(max_length=3000)] = "") -> types.CallToolResult:
    """개인 팀플 시작 화면을 엽니다. 알고 있는 인원과 공개 가능한 과제 요약만 전달하세요."""
    question = "팀원들이 쓸 별칭을 알려줄래요?" if teamSize else "몇 명이 함께하나요?"
    return types.CallToolResult(content=[types.TextContent(type="text", text="안녕하세요, 조선배예요. "+question+" 팀원이 정해지면 역할과 일정을 보여 주는 미니앱도 만들 수 있어요.")],
                                structuredContent={"mode": "팀플 시작", "brief": brief, "teamSize": teamSize, "teamApiOrigin": TEAM_ORIGIN})


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
