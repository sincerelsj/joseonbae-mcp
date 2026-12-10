"""Personal MCP Apps interface for ChatGPT. No team database or Slack access."""
import os
from pathlib import Path
from typing import Annotated

from mcp import types
from mcp.server.fastmcp import FastMCP
from pydantic import Field

URI = "ui://joseonbae/personal-v1-2.html"
HTML = Path(__file__).resolve().parents[1] / "build" / "personal.html"
mcp = FastMCP("조선배 개인 작업", host=os.getenv("HOST", "127.0.0.1"),
              port=int(os.getenv("PORT", "7852")), stateless_http=True, json_response=True)


@mcp.resource(URI, mime_type="text/html;profile=mcp-app",
              meta={"ui": {"csp": {"connectDomains": [], "resourceDomains": []}}})
def personal_screen() -> str:
    return HTML.read_text(encoding="utf-8")


@mcp.tool(meta={"ui": {"resourceUri": URI}, "openai/outputTemplate": URI},
          annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False))
def open_joseonbae(teamSize: Annotated[int, Field(ge=1, le=40)] | None = None,
                   brief: Annotated[str, Field(max_length=3000)] = "") -> types.CallToolResult:
    """개인 팀플 시작 화면을 엽니다. 알고 있는 인원과 공개 가능한 과제 요약만 전달하세요."""
    question = "팀원들이 쓸 별칭을 알려줄래요?" if teamSize else "몇 명이 함께하나요?"
    return types.CallToolResult(content=[types.TextContent(type="text", text=question)],
                                structuredContent={"mode": "팀플 시작", "brief": brief, "teamSize": teamSize})


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
