"""Delegate Workspace operations to Google's published MCP servers."""
import asyncio
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from .references import reference
from .store import room
from .workflow import KST, meeting_options, stable_id


DRIVE = "https://drivemcp.googleapis.com/mcp/v1"
CALENDAR = "https://calendarmcp.googleapis.com/mcp/v1"


def enabled(pid):
    return (os.getenv("GOOGLE_TEAM_PROJECT") == pid and
            bool(os.getenv("GOOGLE_USER_CREDENTIALS") or os.getenv("GOOGLE_MCP_ACCESS_TOKEN")))


def capabilities(pid):
    flags = {"drive_enabled": False, "calendar_enabled": False}
    if not enabled(pid):
        return flags
    scopes = None
    path = os.getenv("GOOGLE_USER_CREDENTIALS")
    if path:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("type") != "authorized_user":
                return flags
            scopes = data.get("scopes") or data.get("scope")
        except (OSError, ValueError):
            return flags
    if isinstance(scopes, str):
        scopes = scopes.split()
    if scopes is not None and (not isinstance(scopes, list) or not all(isinstance(item, str) for item in scopes)):
        return flags
    granted = {scope.rsplit("/", 1)[-1] for scope in scopes or []}
    return {"drive_enabled": not granted or bool(granted & {"drive", "drive.file", "drive.readonly"}),
            "calendar_enabled": bool(os.getenv("GOOGLE_TEAM_CALENDAR")) and
            (not granted or bool(granted & {"calendar", "calendar.events"}))}


def drive_file_id(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in {"drive.google.com", "docs.google.com"}:
        return None
    match = re.fullmatch(r"/(?:file|document|spreadsheets|presentation)/(?:u/\d+/)?d/([\w-]{5,200})(?:/.*)?", parts.path, re.ASCII)
    if match:
        return match.group(1)
    file_id = parse_qs(parts.query).get("id", [""])[0]
    return file_id if parts.path == "/open" and re.fullmatch(r"[\w-]{5,200}", file_id, re.ASCII) else None


def token():
    path = os.getenv("GOOGLE_USER_CREDENTIALS")
    if not path:
        return os.environ["GOOGLE_MCP_ACCESS_TOKEN"]
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("type") != "authorized_user":
        raise ValueError("이 팀에서는 Google 연결을 쓸 수 없어요. 내 Claude에서 Google을 선택하거나 파일로 진행하세요.")
    credentials = Credentials.from_authorized_user_info(data)
    if not credentials.valid:
        credentials.refresh(Request())
    return credentials.token


async def remote_tool(endpoint, name, args):
    """Use MCP discovery and tools/call; provider secrets never enter tool results."""
    try:
        async with asyncio.timeout(25):
            bearer = await asyncio.to_thread(token)
            headers = {"Authorization": "Bearer " + bearer}
            async with streamablehttp_client(endpoint, headers=headers, timeout=12) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    page = await session.list_tools()
                    while name not in {tool.name for tool in page.tools}:
                        if not page.nextCursor:
                            raise ValueError("연결한 계정에 필요한 도구가 없습니다.")
                        page = await session.list_tools(cursor=page.nextCursor)
                    reply = await session.call_tool(name, args)
                    if reply.isError:
                        raise ValueError("Google MCP 도구가 요청을 처리하지 못했습니다.")
                    if reply.structuredContent:
                        return reply.structuredContent
                    for item in reply.content:
                        if item.type == "text":
                            try:
                                value = json.loads(item.text)
                            except ValueError:
                                continue
                            if isinstance(value, dict):
                                return value
    except Exception:
        raise ValueError("Google MCP 응답을 확인하지 못했습니다. 사용자 OAuth, API 사용 설정과 문서·캘린더 권한을 확인해 주세요.") from None
    raise ValueError("Google MCP가 예상한 구조의 결과를 반환하지 않았습니다.")


async def import_drive(key, file_id, title):
    with room(key) as r:
        r.owner()
        if not capabilities(r.pid)["drive_enabled"]:
            raise ValueError("공용 Drive 연결이 없어요. 자료를 직접 첨부하거나 내 Claude에서 해당 파일만 선택하세요.")
    if not re.fullmatch(r"[\w-]{5,200}", file_id, re.ASCII):
        raise ValueError("Google Drive 공유 URL에서 파일 ID만 입력해 주세요.")
    value = await remote_tool(DRIVE, "read_file_content", {"fileId": file_id, "includeComments": False})
    text = value.get("fileContent")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("이 파일에서 본문을 읽을 수 없습니다. 파일을 업로드하거나 본문을 붙여 주세요.")
    ref = reference(title or "Google Drive 자료", text=text)
    ref["source_url"] = "https://drive.google.com/open?id=" + file_id
    with room(key, write=True) as r:
        if not any(x["id"] == ref["id"] for x in r.state["references"]):
            if len(r.state["references"]) >= 30:
                raise ValueError("프로젝트의 참고 자료가 30개입니다.")
            r.state["references"].append(ref)
        r.state["brief"]["reference_status"] = "provided"


async def existing_event(calendar, marker, start, end):
    args = {"calendarId": calendar, "fullText": marker, "pageSize": 10,
            "startTime": start[:19], "endTime": end[:19], "timeZone": "Asia/Seoul"}
    while True:
        page = await remote_tool(CALENDAR, "list_events", args)
        for event in page.get("events", []):
            if event.get("status") != "cancelled" and event.get("description") == "조선배 회의 " + marker:
                return event
        if not page.get("nextPageToken"):
            return None
        args["pageToken"] = page["nextPageToken"]


async def book(key, start, duration, retry_if_missing=False):
    calendar = os.getenv("GOOGLE_TEAM_CALENDAR")
    with room(key, write=True) as r:
        r.owner()
        if not capabilities(r.pid)["calendar_enabled"]:
            raise ValueError("공용 캘린더가 없어요. 프로젝트 폴더에서 일정 파일을 받거나 내 Claude에서 개인 일정을 준비하세요.")
        if start.tzinfo is None:
            raise ValueError("확정할 시각에 시간대를 포함해 주세요.")
        at = start.astimezone(KST).isoformat()
        marker = stable_id([r.pid, calendar, at, duration])
        existing = r.state.setdefault("bookings", {}).get(marker)
        if existing:
            if existing["status"] == "confirmed":
                return
            if existing.get("busy_until", 0) > time.time():
                raise ValueError("이 후보를 캘린더와 동기화하고 있습니다. 잠시 후 다시 확인해 주세요.")
        slot = next((slot for slot in meeting_options(r.state, duration)["slots"] if slot["start"] == at), None)
        if not existing and not slot:
            raise ValueError("아직 전원이 가능한 회의 후보가 아닙니다.")
        title = (r.state["brief"].get("title") or "팀플") + " 회의"
        until = (existing or slot)["end"]
        r.state["bookings"][marker] = {"status":"pending", "busy_until":time.time() + 90, "start":at,
                                      "end":until, "duration":duration, "url":""}
    try:
        event = await existing_event(calendar, marker, at, until) if existing else None
        if not event:
            if existing and not retry_if_missing:
                raise ValueError("팀 캘린더에서 해당 일정을 찾지 못했습니다. 확인 후 일정 다시 만들기를 선택해 주세요.")
            if not slot:
                raise ValueError("팀원의 가능 시간이 바뀌었습니다. 새 회의 후보를 선택해 주세요.")
            args = {"calendarId": calendar, "summary": title, "timeZone": "Asia/Seoul",
                    "startTime": at[:19], "endTime": until[:19],
                    "description": "조선배 회의 " + marker, "notificationLevel": "NONE"}
            event = await remote_tool(CALENDAR, "create_event", args)
            event = event.get("event", event)
        if not event.get("id") or not event.get("htmlLink", "").startswith("https://"):
            raise ValueError("생성된 일정의 링크를 확인할 수 없습니다.")
    except Exception:
        with room(key, write=True) as r:
            r.state["bookings"][marker].update(status="needs_review", busy_until=0)
        raise
    with room(key, write=True) as r:
        r.state["bookings"][marker].update(status="confirmed", busy_until=0, url=event["htmlLink"])
