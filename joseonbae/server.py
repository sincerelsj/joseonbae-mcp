from __future__ import annotations

import hmac
import os
import sys
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from typing import Annotated, Literal, get_args
from urllib.parse import urlsplit
from uuid import uuid4

import uvicorn
from mcp import types
from .tool_boundary import ProjectMCP, data_only
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import HTMLResponse, JSONResponse, Response

from . import github_repo, notion, slack, store, workspace, video_example, team_check
from . import slack_room, slack_socket, alignment, team_access, miniapp_api
from .production import Scene, production_files
from .references import preview_reference, public_link, reference
from .workflow import (KST, Brief, Long, Name, RolePreferences, Short, Slide, Task, Window, approve,
                       assignment_members, build_plan, meeting_options, merge_brief, names, preference_conflicts,
                       refresh_decision, save_draft, stable_id)


ROOT = Path(__file__).resolve().parents[1]
# Shown in status so a redeploy, which starts from an empty SQLite file, is easy to notice.
STARTED_AT = datetime.now(timezone.utc).isoformat(timespec="seconds")
WIDGET = "ui://joseonbae/project-room-v1.html"
MIME = "text/html;profile=mcp-app"
GuideTopic = Literal["meetings", "roles", "brainstorming", "schedule", "participation", "research", "review", "interaction", "production", "personal"]
REOPEN_NOMINATIONS = "후보 다시 논의"
GUIDE_TOPICS = ("meetings(회의) roles(역할) brainstorming(발상) schedule(일정) participation(미응답) research(자료 조사) "
                "review(검토) interaction(UI) production(산출물) personal(내 Claude·계정 없는 사용법) 중 하나")
GUIDE_ALIASES = {alias: topic for topic, names in {
    "meetings": ("meeting", "회의", "미팅", "kickoff", "첫 회의"),
    "roles": ("role", "역할", "분담"),
    "brainstorming": ("brainstorm", "발상", "브레인스토밍", "아이디어", "idea", "ideas"),
    "schedule": ("schedules", "일정", "마감", "calendar"),
    "participation": ("미응답", "참여", "잠수"),
    "research": ("자료 조사", "자료조사", "조사"),
    "review": ("reviews", "검토", "리뷰"),
    "interaction": ("ui", "화면", "미니앱"),
    "production": ("산출물", "제작"),
    "personal": ("내 claude", "개인", "계정 없는 사용법"),
}.items() for alias in names}
INSTRUCTIONS = "팀별 목표, 회의록, 업무와 일정 관리. intake.next는 팀의 다음 확인 항목입니다."

hosts = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
origins = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"]
public_origin = os.getenv("JOSEONBAE_PUBLIC_ORIGIN", "").rstrip("/")
if public_origin:
    hosts.append(urlsplit(public_origin).netloc)
    origins.append(public_origin)
from .agent_guidance import AGENT_GUIDANCE, get_miniapp_starter, next_action

mcp = ProjectMCP("조선배", instructions=INSTRUCTIONS+" "+AGENT_GUIDANCE, stateless_http=True, json_response=True,
              transport_security=TransportSecuritySettings(allowed_hosts=hosts, allowed_origins=origins))


def tool(*, read=False, external=False, widget=True):
    metadata = {"ui": {"resourceUri": WIDGET}, "openai/outputTemplate": WIDGET} if widget else {}
    return mcp.tool(meta=metadata, annotations=types.ToolAnnotations(readOnlyHint=read,
                    destructiveHint=False, openWorldHint=external), structured_output=False)


mcp.tool(annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False))(get_miniapp_starter)

def result(key, notice="", *, show_notice=False):
    v = data_only(store.view(key))
    if show_notice:
        v["connection_notice"] = notice
    b = v["brief"]
    lines = [notice, b.get("title") or "새 팀 프로젝트", "도구 호출용 project_key=" + key,
             "접속 권한 · " + v["actor"] + (" (대표)" if v["access"] == "owner" else " (팀원)"),
             "팀원: " + ", ".join(m["name"] + (" (" + m["role"] + ")" if m.get("role") else "") for m in b["members"])]
    for label, field in [("목적","purpose"), ("시작","start_date"), ("제출 마감","due_date"), ("구두 발표일","presentation_date"), ("제출 형식","submission_format"), ("평가 기준","requirements")]:
        if b.get(field):
            if field == "presentation_date" and not v["presentation"]:
                continue
            lines.append(f"{label}: {b[field]}")
    if b.get("due_time"):
        lines.append("제출 시각(한국) · " + b["due_time"])
    if b.get("team_size"):
        lines.append(f"명단 등록 · {len(b['members'])}/{b['team_size']}명")
    lines.extend(f"팀 추가 조건 · {k} · {val}" for k, val in b.get("details", {}).items())
    for field, conflict in v["date_conflicts"].items():
        label = {"start_date": "시작일", "due_date": "제출 마감일", "presentation_date": "구두 발표일"}[field]
        options = " / ".join(f"{value} ({', '.join(sources)})" for value, sources in conflict["sources"].items())
        lines.append(f"{label} 자료 대조 · 현재 {conflict['current'] or '미정'} · {options}")
    if b["deliverables"]:
        lines.append("산출물: " + ", ".join(b["deliverables"]))
    for field, label in (("target_user", "사용 대상"), ("success_criteria", "성공 기준"), ("video_seconds", "영상 길이(초)")):
        if b.get(field):
            lines.append(f"{label} · {b[field]}")
    production = v["production"]
    if production["items"]:
        lines.append(f"제작 {production['phase']} · 한국 날짜 {production['today']} · 기한 지난 업무 {production['late']}건")
        lines.extend(f"{i['name']} · {i['tool']} · {i['check']}" for i in production["items"])
    if v["references"]:
        lines.append("자료: " + ", ".join(ref["name"] + " (" + ref["id"] + ")" for ref in v["references"]))
    if item := v.get("team_question"):
        lines.append("팀 질문 · " + item["question"] + (" (마감)" if item["closed"] else " (진행 중)"))
        if item["context"]:
            lines.append("팀이 제공한 참고 자료 · " + item["context"])
        lines.extend(f"팀원 답변 · {who} — {reply}" for who, reply in item["answers"].items())
    if v["ideas"]:
        lines.append("아이디어: " + " / ".join(v["ideas"]))
    if v["topic"]:
        lines.append("합의한 주제: " + v["topic"])
    stats = v["team_check"]
    if b.get("leader"):
        lines.append("수락한 조장 · " + b["leader"])
    for field, label in (("topic_seconds", "첫 주제 확정"), ("start_seconds", "첫 업무 진행 중 기록")):
        if stats[field] is not None:
            lines.append(f"과제 등록부터 {label}까지 {stats[field]}초")
    if stats["checkpoints"]:
        cp = stats["checkpoints"]
        lines.append(f"{cp['basis']} {cp['target']} 기준 제안 · 초안 {cp['draft']} · 중간 검토 {cp['review']}")
    if stats["outline"]:
        lines.append("공통 질문 · " + stats["outline"]["question"] + " / 목차 · " + " → ".join(stats["outline"]["sections"]))
        lines.append(f"중간 수정 {stats['mid_fixed']}건 · 최종 최초 발견 {stats['final_new']}건")
        for item in stats["checks"][-3:]:
            lines.append(f"검토 {item['id']} · {item['section']} · {item['status']} · {item['issue']} · {item.get('revision','')}")
    pref = stats["preferred"]
    if pref["answered"]:
        lines.append(f"희망 업무를 맡았다고 직접 답한 인원 {pref['yes']}/{pref['answered']}명 · 전체 {pref['team']}명")
    for name, entry in stats["changes"].items():
        lines.append(f"조정 요청 · {name} · {entry['note']} · {entry['outcome']}")
    for poll in v["polls"][-3:]:
        due = poll.get("closes_at") or "미지정"
        state = "마감" if poll["closed"] else "시한 종료" if poll["expired"] else "진행 중"
        outcome = REOPEN_NOMINATIONS if poll.get("reopen_nominations") else poll.get("winner") or "미확정"
        lines.append(f"투표 {poll['id']} · {poll['title']} · {state} · {poll['counts']} · 응답 시한 {due} · 결과 {outcome}")
    for name, survey in v["preferences"].items():
        capacity = survey.get("available_minutes")
        minutes = f"{capacity}분" if capacity is not None else "미정"
        lines.append(f"공유한 역할 설문 · {name} · 강점 {survey['strengths']} / 희망 {survey['preferred']} / 부담 {survey['avoid']} / 프로젝트 가용 {minutes}")
    plan = v["draft"] or v["plan"]
    if plan:
        lines.append(("승인 전 초안 " if v["draft"] else "승인한 계획 ") + plan["id"])
        lines.extend(f"{t.get('id','·')} {t['title']} — {t['owner']} / {t['due']} {t.get('due_time','')} / {t.get('status','제안')}"
                     + (f" · 완료 기준 {t['done_when']}" if t.get("done_when") else "") for t in plan["tasks"])
        lines.extend(f"발표 {s['title']} — {s['speaker']} {s['seconds']}초 · {s['point']}" for s in plan["slides"])
        if plan["timing_assumed"]:
            lines.append("발표 시간이 미정이어서 5분을 가정한 초안입니다.")
        if v["draft"]:
            if v["preference_conflicts"]:
                lines.append("가용 시간·발표 의사와 분담이 다른 팀원 · " + ", ".join(v["preference_conflicts"]))
            for name in v["assignment_members"]:
                feedback = plan.get("reviews", {}).get(name, {})
                lines.append(f"분담 검토 · {name} · {feedback.get('decision', '미응답')} {feedback.get('note', '')}")
        for row in v["workload"]["members"]:
            lines.append(f"입력된 예상 시간 · {row['name']} · 실무 {row['work_minutes']}분 / 조율 {row['coordination_minutes']}분 / 추정 미완료 업무 {row['unestimated_tasks']}건")
        if v["workload"]["max_share_percent"] is not None:
            lines.append(f"팀 예상 작업시간 중 한 사람의 최대 비율 {v['workload']['max_share_percent']}%")
    for item in v["checklist"]["items"]:
        lines.append(f"제출 점검 · {item['name']} · {item['evidence'] or item['local_path'] or '최종 파일·링크 미등록'}")
    if v["minutes"]:
        lines.append("최근 회의 결정 · " + " / ".join(v["minutes"][-1]["decisions"]))
        last = v["minutes"][-1]
        if last.get("open_questions"):
            lines.append("최근 회의 미결 · " + " / ".join(last["open_questions"]))
        if last.get("next_check_at"):
            lines.append("다음 확인 · " + last["next_check_at"])
    if v["access"] == "member" and not plan:
        lines.append("대표가 계획을 준비하고 있어요. 팀에 보탤 아이디어나 맡고 싶은 역할을 남겨 주세요.")
    elif v["access"] == "owner" and v["intake"]["next"]:
        lines.append(v["intake"]["next"]["prompt"])
    elif not plan:
        lines.append("역할·일정·산출물 초안을 제안할 수 있습니다.")
    if v["notion_url"]:
        lines.append("Notion: " + v["notion_url"])
    available = [name for name, field in (("Drive", "drive_enabled"), ("Calendar", "calendar_enabled"), ("Notion", "notion_enabled"), ("Slack", "slack_enabled")) if v[field]]
    if available:
        lines.append("이 팀에 설정된 서비스 · " + ", ".join(available))
    for meeting in v["team_meetings"]:
        lines.append(f"확정한 팀 회의 · {meeting['start']} ~ {meeting['end']}")
    lines.append(next_action(v))
    return types.CallToolResult(content=[types.TextContent(type="text", text="\n".join(filter(None, lines)))], structuredContent=v)


@mcp.resource(WIDGET, name="조선배 팀 프로젝트", mime_type=MIME,
              meta={"ui": {"prefersBorder": True, "csp": {"connectDomains": [], "resourceDomains": []}},
                    "openai/widgetPrefersBorder": True})
def widget_document() -> str:
    return (ROOT / "build" / "project-room.html").read_text(encoding="utf-8")


@mcp.prompt(name="start_team_project", description="조선배와 팀 프로젝트 대화를 시작합니다.")
def start_team_project() -> str:
    return "조선배, 팀 프로젝트를 시작하자. 내가 알려 준 내용은 반영하고, 참고 자료와 빠진 조건부터 물어봐 줘."


@tool(read=True, widget=False)
def read_team_guide(topic: Annotated[str, Field(max_length=20, description=GUIDE_TOPICS)]) -> dict:
    """팀 운영 안내 문서 하나를 읽습니다. topic은 meetings(회의)·roles(역할)·brainstorming(발상)·schedule(일정)·participation(미응답)·research(자료 조사)·review(검토)·interaction(UI)·production(산출물)·personal(내 Claude·계정 없는 사용법) 중 하나이고, 괄호 안 한국어 이름도 받습니다."""
    # Builder tool cards do not pass enum constraints to the model, which then guesses "meeting" or "회의".
    topic = GUIDE_ALIASES.get(topic.strip().lower(), topic.strip().lower())
    if topic not in get_args(GuideTopic):
        raise ValueError("준비된 운영 주제 중 하나를 선택해 주세요.")
    text = (ROOT / "builder" / "knowledge" / (topic + ".md")).read_text(encoding="utf-8")
    return {"topic": topic, "title": text.splitlines()[0].removeprefix("# "), "text": text}


@tool()
def set_role_preferences(project_key: str, preferences: RolePreferences) -> types.CallToolResult:
    """본인의 팀 내 개인 식별자(선택), 강점, 희망·부담 업무, 가용 분을 수정합니다."""
    notice = "본인이 작성한 역할 설문을 팀에 공유했습니다."
    with store.room(project_key, write=True) as r:
        r.member()
        surveys = r.state.setdefault("preferences", {})
        previous = RolePreferences().model_dump() | surveys.get(r.actor, {})
        updated = previous | preferences.model_dump(exclude_unset=True)
        handle = updated["member_handle"].casefold()
        if handle and any(actor != r.actor and survey.get("member_handle", "").casefold() == handle
                          for actor, survey in surveys.items()):
            raise ValueError("팀에서 이미 사용하는 개인 식별자예요. 다른 식별자를 입력해 주세요.")
        team_access.ensure_member_id(r.state, r.actor)
        surveys[r.actor] = updated
        if any(previous.get(f) != updated[f] for f in ("available_minutes", "avoid")) and r.actor in preference_conflicts(r.state):
            reviews = r.state["draft"].get("reviews", {})
            if reviews.get(r.actor, {}).get("decision") == "수락":
                del reviews[r.actor]
            notice = "현재 분담과 새로 알려 준 조건이 다릅니다. 초안을 확인하고 수락하거나 조정을 요청해 주세요."
    return result(project_key, notice)


@tool()
def review_assignment(project_key: str, draft_id: str, decision: Literal["수락", "조정 요청"],
                      note: Short = "", preference_met: bool | None = None,
                      change_reflected: bool | None = None) -> types.CallToolResult:
    """팀원이 현재 분담 버전에 자신의 수락이나 조정 요청을 남깁니다. 메모는 팀에 공유됩니다."""
    with store.room(project_key, write=True) as r:
        r.member()
        draft = r.state["draft"]
        if not draft or draft["id"] != draft_id or r.actor not in assignment_members(r.state):
            raise ValueError("본인 업무가 관련된 최신 초안을 확인해 주세요.")
        if decision == "조정 요청" and not note.strip():
            raise ValueError("조정하고 싶은 업무나 시간을 알려 주세요.")
        responses = r.state.setdefault("change_requests", {})
        previous = responses.get(r.actor)
        if decision == "조정 요청":
            responses[r.actor] = dict(note=note.strip(), requested_on=draft_id, outcome="본인 확인 대기")
        elif previous and not previous.get("answered_on"):
            if change_reflected and previous["requested_on"] == draft_id:
                raise ValueError("분담안이 변경되지 않았어요. 수정안에서 반영 여부를 확인해 주세요.")
            outcome = "반영" if change_reflected else "미반영" if change_reflected is False else "반영 여부 미응답"
            previous.update(answered_on=draft_id, outcome=outcome)
        vote = {"decision": decision, "note": note.strip()}
        if decision == "수락" and preference_met is not None:
            vote["preference_met"] = preference_met
        draft.setdefault("reviews", {})[r.actor] = vote
    return result(project_key, "현재 분담안에 본인 의견을 기록했습니다.")


@tool()
def create_project(initial: Brief | None = None) -> types.CallToolResult:
    """새 팀을 한 번만 엽니다. initial 안에 팀 목표 purpose, 성공 기준 success_criteria, members 이름·역할 목록, due_date와 due_time, 과제별 details 등 확인한 값만 넣습니다."""
    return result(store.create(initial))


@tool(external=True)
async def start_video_example(url: str = "", pdf_base64: str = "", filename: Short = "요강.pdf",
                              guided: bool = False) -> types.CallToolResult:
    """비 마이 에이전트 영상 제작 체험. 공식 요강 URL 또는 PDF 하나로 독립된 가상 4인 팀을 만듭니다.
    guided가 참이면 기존 표·응답 없이 팀방에서 시작합니다. 실제 승인, 예약, 전송, 제출은 하지 않습니다."""
    refs, facts, label = await video_example.source(url, pdf_base64, filename)
    brief, tasks, meta = video_example.build_example(facts, label)
    key = store.create(brief)
    with store.room(key, write=True) as room:
        video_example.seed(room.state, refs, tasks, meta, guided=guided)
    return result(key, f"가상 4인 영상팀 · {label} · 시나리오 → 웹툰 6컷 → 실제 사용 화면과 영상 편집. 팀의 제안 일정은 7일입니다.")


@tool(read=True)
def get_project(project_key: str) -> types.CallToolResult:
    """기존 팀의 최신 정보를 조회하고 화면을 엽니다. 새 대화에서도 같은 접근 키를 씁니다."""
    return result(project_key)


@tool()
def open_example_member(project_key: str, member: Name) -> types.CallToolResult:
    """가상 4인 영상팀의 대표만 시연용 팀원 화면으로 전환합니다. 실제 팀에는 사용할 수 없습니다."""
    with store.room(project_key, write=True) as r:
        r.owner()
        if (not video_example.active(r.state) or member not in names(r.state)
                or member not in {n for n, _, _ in video_example.MEMBERS}):
            raise ValueError("가상 영상팀의 예시 인물만 선택해 주세요.")
        key = store.new_key(r.con, r.pid, "member", member)
    return result(key, "가상 팀원 체험입니다. 실제 참여자의 의견으로 집계하지 마세요.")


@tool(read=True, widget=False)
def read_team_context(project_key: str) -> dict:
    """분담 전후의 최신 팀 목표와 기준, 일정, 최근 회의의 결정·미결, 공유본과 조율 상태를 조회합니다."""
    with store.room(project_key) as r:
        return alignment.report(r.state, r.actor if r.role == "member" else None) | {"revision": r.revision}


@tool()
def share_work_update(project_key: str, basis: Name, task_id: Name, version: int, summary: Short,
                      sources: Short = "", blocker: Short = "", target: Short = "", seconds: int = 0) -> types.CallToolResult:
    """본인이 동의한 작업 요약만 팀과 공유합니다. 현재 basis·작업 version, 참고한 판(2=v1), 연결할 최종 산출물, 제출 영상 길이(초)를 사용합니다."""
    with store.room(project_key, write=True) as r:
        r.member()
        alignment.share(r.state, r.actor, basis, task_id, version, summary, sources, blocker, target, seconds)
    return result(project_key, "팀에 작업을 공유했어요. 통합 점검에서 바뀐 부분을 확인하세요.", show_notice=True)


@tool()
def respond_alignment(project_key: str, issue_id: Name, proposal_round: int, alternative: Short = "") -> types.CallToolResult:
    """해당 담당자의 명시적 동의가 있으면 현재 조율안을 수락합니다. 다른 안을 적으면 모두의 수락을 다시 받습니다. 완료 처리는 별도입니다."""
    with store.room(project_key, write=True) as r:
        r.member()
        alignment.respond(r.state, r.actor, issue_id, proposal_round, alternative)
    return result(project_key, "조율 의견을 남겼어요. 실제 반영한 뒤 수정본을 공유해 주세요.", show_notice=True)


@tool()
def set_review_outline(project_key: str, question: Short, sections: Annotated[list[Name], Field(min_length=1, max_length=12)],
                       expected_revision: int) -> types.CallToolResult:
    """대표가 팀이 합의한 공통 질문과 목차를 기록합니다. 이전 검토의 당시 질문은 유지됩니다."""
    with store.room(project_key, write=True, expected=expected_revision) as r:
        r.owner()
        team_check.set_outline(r.state, question, sections)
    return result(project_key, "공통 질문과 목차를 저장했습니다.")


@tool()
def record_draft_check(project_key: str, stage: Literal["중간", "최종"], section: Name, evidence: Short,
                       conclusion: Short, issue: Short, expected_revision: int) -> types.CallToolResult:
    """자료명·원문을 대조하고 팀이 확인한 불일치만 기록합니다. 같은 근거와 결론을 중복 집계하지 않습니다."""
    with store.room(project_key, write=True, expected=expected_revision) as r:
        r.owner()
        notice = team_check.add_check(r.state, stage, section, evidence, conclusion, issue)
    return result(project_key, notice, show_notice=True)


@tool()
def resolve_draft_check(project_key: str, check_id: str, stage: Literal["중간", "최종"], revision: Short,
                        expected_revision: int) -> types.CallToolResult:
    """팀 대표가 작성자에게 확인한 수정 내용과 사유를 원문을 유지하며 기록합니다."""
    with store.room(project_key, write=True, expected=expected_revision) as r:
        r.owner()
        team_check.resolve(r.state, check_id, stage, revision)
    return result(project_key, "수정 근거를 기록했습니다.")


@tool(read=True, widget=False)
def export_project_folder(project_key: str, mode: Literal["list", "read", "zip"] = "list",
                          path: str = "", offset: Annotated[int, Field(ge=0)] = 0,
                          expected_revision: int | None = None, alarms: bool = False) -> types.CallToolResult:
    """현재 팀 자료를 PC용 파일로 준비합니다. list는 경로 목록, read는 한 파일의 본문, zip은 다운로드용 압축 파일입니다. 다중 호출은 같은 revision을 사용합니다."""
    from .folder import export
    with store.room(project_key, expected=expected_revision) as r:
        value = export(r, mode, path, offset, alarms)
    if isinstance(value, types.CallToolResult):
        return value
    if mode == "list":
        text = f"{value['directory']} · revision {value['revision']}\n" + "\n".join(value["files"])
        blocks = [types.TextContent(type="text", text=text)]
    else:
        blocks = [types.TextContent(type="text", text=value["text"])]
        if value["next_offset"] is not None:
            blocks.append(types.TextContent(type="text", text=f"다음 offset {value['next_offset']} · revision {value['revision']}"))
    return types.CallToolResult(content=blocks, structuredContent=value)


@tool(read=True, widget=False)
def export_production(project_key: str, expected_revision: int,
                      scenes: Annotated[list[Scene], Field(min_length=1, max_length=60)] | None = None) -> types.CallToolResult:
    """최신 계획의 제작용 ZIP을 만듭니다. PPTX와 발표자 노트·대본, 영상용 컷과 SRT, 코드 예제·테스트, 보고서 중 필요한 파일만 포함합니다.
    선택 입력 scenes는 이번 영상에 쓸 컷 전체이며 합계는 video_seconds(미정 시 60초)입니다. 원본 저장·제출·렌더링은 하지 않습니다."""
    from .folder import archive_result
    with store.room(project_key, expected=expected_revision) as r:
        files = production_files(r.state, scenes, include_deck=True)
        return archive_result(f"조선배-제작-{r.pid}-r{r.revision}", files, r.revision)


@tool(read=True, widget=False)
def slack_team_status() -> dict:
    """빌더의 Slack 팀방 연결 상태를 확인합니다. 메시지·계정·토큰은 조회하지 않습니다."""
    connected = slack_runtime.connected()
    return {"configured": slack_room.enabled(), "connected": connected,
            "stage": "connected" if connected else slack_runtime.stage,
            "slack_connections": slack_runtime.connections,
            "server_started_at": STARTED_AT, "projects": store.project_count(),
            "agent_configured": bool(os.getenv("BMA_AGENT_RUN_URL") and os.getenv("BMA_AGENT_API_KEY")),
            "personal": "팀 투표·역할 수락에는 개인 AI 연결이 필요 없습니다. 개인 Claude·ChatGPT에서 채널을 참고할 때만 직접 승인하세요.",
            "access": slack_socket.bot.access_guide()}


@tool(widget=False)
def prepare_slack_link(project_key: str) -> dict:
    """대표가 지정 채널에 팀 정보 공개를 동의한 경우에만 10분짜리 개인 연결 코드를 발급합니다. 채널 전송은 포함되지 않습니다."""
    if not slack_runtime.connected():
        raise ValueError("빌더에서 Slack 연결을 먼저 확인해 주세요. 기존 팀은 여기서 계속 사용할 수 있어요.")
    return slack_room.prepare_link(project_key)


@tool(widget=False)
def preview_slack(project_key: str) -> types.CallToolResult:
    """팀 대표에게 승인된 일정 공지와 지정한 채널을 보여 줍니다. 미연결 시 복사용 본문만 반환합니다. 전송은 하지 않습니다."""
    with store.room(project_key) as r:
        r.owner()
        value = None if slack.channel_for(r.pid) else {"status": "copy", "text": slack.summary(r.state)}
    if value is None:
        value = slack.preview(project_key)
    label = {"copy": "미연결 · 직접 복사", "sent": "같은 공지 전송 완료", "preview": "미전송 · 대표 확인 필요",
             "uncertain": "전송 여부 확인 필요 · 같은 공지 재전송 중지"}[value["status"]]
    message = label + " " + value.get("channel", "") + "\n" + value["text"]
    return types.CallToolResult(content=[types.TextContent(type="text", text=message)], structuredContent=value)


@tool(external=True)
def send_slack(project_key: str, confirmation: str, confirmed: Literal[True]) -> types.CallToolResult:
    """대표가 미리 본 특정 채널·본문 전송에 명시적으로 동의한 뒤에만 10분 이내 preview_slack의 일회용 confirmation으로 게시합니다."""
    if confirmed is not True:
        raise ValueError("이 채널과 본문을 팀 대표가 확인해야 합니다.")
    slack.publish(project_key, confirmation)
    return result(project_key, "Slack에서 공지 게시를 확인했습니다.", show_notice=True)


@tool()
def update_brief(project_key: str, fields: Brief, expected_revision: int | None = None,
                 expected_brief_version: str | None = None) -> types.CallToolResult:
    """대표가 확인한 프로젝트 조건만 갱신합니다. members·deliverables는 전체 목록으로 전달합니다.
    발표 시간 '미정'은 presentation_minutes=null, 자료 없음은 reference_status='none'입니다.
    조회한 brief_version을 expected_brief_version에 넣으면 팀원이 아이디어를 올리는 동안에도 조건을 저장할 수 있습니다."""
    whole_project_revision = expected_revision if expected_brief_version is None else None
    with store.room(project_key, write=True, expected=whole_project_revision) as r:
        r.owner()
        if expected_brief_version is not None and expected_brief_version != store.brief_version(r.state):
            raise ValueError(store.REVISION_CONFLICT)
        merge_brief(r.state, fields)
    return result(project_key, "프로젝트 정보를 저장했습니다.")


@tool()
def add_reference(project_key: str, name: Short, text: str = "", url: str = "", file_base64: str = "") -> types.CallToolResult:
    """참고 본문, 링크 또는 파일을 등록합니다. 링크는 북마크로 저장하고 추출된 조건은 미확정 값으로 표시합니다."""
    with store.room(project_key):
        pass
    ref = reference(name, text, url, file_base64)
    with store.room(project_key, write=True) as r:
        refs = r.state["references"]
        if not any(x["id"] == ref["id"] for x in refs):
            if len(refs) >= 30:
                raise ValueError("이 프로젝트는 자료 30개까지 보관합니다.")
            refs.append(ref)
        r.state["brief"]["reference_status"] = "provided"
    return result(project_key, "자료를 등록했습니다. 링크는 본문을 별도로 받을 수 있습니다." if url else "자료 본문에서 찾은 조건을 확인해 주세요.")


@tool(read=True, widget=False)
def read_reference(project_key: str, reference_id: str, offset: Annotated[int, Field(ge=0)] = 0) -> dict:
    """참고 자료를 최대 4,000자 단위로 조회합니다. 링크만 등록한 경우 미열람 상태를 반환합니다."""
    with store.room(project_key) as r:
        ref = next((x for x in r.state["references"] if x["id"] == reference_id), None)
        if not ref:
            raise ValueError("이 팀에 등록된 자료를 선택해 주세요.")
        body = data_only(ref["text"])
        return {"name": ref["name"], "url": ref.get("source_url") or ref["url"], "source_text": body[offset:offset+4000],
                "more": offset+4000 < len(body), "source_truncated": ref["truncated"] or body != ref["text"],
                "suggested_fields": preview_reference(ref)["hints"], "link_only": bool(ref["url"])}


@tool()
def draft_plan(project_key: str, tasks: list[Task] | None = None, slides: list[Slide] | None = None,
               expected_revision: int | None = None) -> types.CallToolResult:
    """역할·기한·산출물 및 발표 초안을 만듭니다. 수정할 때는 제안할 전체 tasks/slides를 넣습니다."""
    with store.room(project_key, write=True, expected=expected_revision) as r:
        r.owner()
        save_draft(r.state, build_plan(r.state, tasks, slides))
    return result(project_key, "팀의 확인을 기다리는 초안입니다.")


@tool(external=True)
def approve_plan(project_key: str, draft_id: str) -> types.CallToolResult:
    """팀 대표가 화면 또는 대화에서 명시적으로 동의한 버전만 확정합니다."""
    with store.room(project_key, write=True) as r:
        r.owner()
        approve(r.state, draft_id)
        auto_notion = r.state.get("connection_options", {}).get("notion_on_approval")
    if auto_notion:
        try:
            notion.publish(project_key, draft_id)
        except ValueError as error:
            return result(project_key, f"팀 계획을 확정했습니다. Notion 기록은 확인이 필요합니다. {error}", show_notice=True)
        return result(project_key, "팀 계획을 확정하고 연결된 Notion 페이지를 확인했습니다.", show_notice=True)
    return result(project_key, "역할과 일정을 확정했습니다.")


@tool()
def set_task_status(project_key: str, plan_id: str, task_id: str, status: Literal["대기","진행 중","완료"]) -> types.CallToolResult:
    """확정된 계획의 업무 상태를 변경합니다. 팀원은 본인 업무만 변경합니다."""
    with store.room(project_key, write=True) as r:
        r.set_task_status(plan_id, task_id, status)
    return result(project_key)


@mcp.tool(meta={"ui": {"visibility": ["app"]}}, structured_output=False,
          annotations=types.ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False))
def issue_personal_connection(project_key: str, member: Name | None = None,
                              scope: Literal["read", "contribute"] = "contribute") -> types.CallToolResult:
    """개인 연결 코드 발급. 팀원은 본인, 대표는 선택한 팀원만 가능. 코드는 개인 화면에서 전달합니다."""
    with store.room(project_key, write=True) as r:
        packet = team_access.issue(r, member or "", scope)
    return types.CallToolResult(content=[types.TextContent(type="text", text="개인 연결 코드를 발급했어요. 팀방의 개인 연결 화면에서 확인하세요.")],
                                _meta={"personal_connection": packet})


@tool(read=True, widget=False)
def list_personal_connections(project_key: str) -> dict:
    """공개 팀 코드와 개인 앱 연결 현황을 확인합니다. 대표는 팀 전체, 팀원은 본인 연결을 봅니다."""
    with store.room(project_key) as r:
        return team_access.management(r)


@mcp.tool(structured_output=False, annotations=types.ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False))
def manage_personal_connections(project_key: str, action: Literal["rotate", "pause", "resume", "revoke"],
                                connection_id: str = "", confirmed: bool = False) -> dict:
    """선택한 앱을 해제합니다. 대표는 확인 후 코드 교체, 연결 중지 또는 재개를 할 수 있습니다."""
    with store.room(project_key, write=True) as r:
        if action in ("rotate", "pause") and not confirmed:
            raise ValueError("모든 팀원의 앱 연결이 해제돼요. 대표가 확인한 뒤 변경하세요.")
        return team_access.manage(r, action, connection_id)


@tool(widget=False)
def issue_invite(project_key: str, member: Name) -> dict:
    """대표가 지정한 팀원 한 명에게 전달할 1회용 코드를 발급합니다. 기존 미사용 코드는 교체됩니다."""
    with store.room(project_key, write=True) as r:
        r.owner()
        if member not in names(r.state):
            raise ValueError("먼저 해당 팀원을 등록해 주세요.")
        r.con.execute("DELETE FROM credentials WHERE project=? AND actor=? AND kind='invite'", (r.pid, member))
        return {"member": member, "invite_code": store.new_key(r.con, r.pid, "invite", member)}


@tool()
def join_project(invite_code: str) -> types.CallToolResult:
    """개별 1회용 코드로 팀원에게 고정된 접근 키를 발급하고 프로젝트를 엽니다."""
    return result(store.redeem(invite_code))


@tool()
def open_team_question(project_key: str, question: Short, expected_revision: int,
                       kind: Literal["아이디어", "진행", "자료", "검토", "회의"] = "아이디어",
                       context: Long = "") -> types.CallToolResult:
    """대표가 한 번에 한 가지 질문을 엽니다. 참고 메모와 답변은 모든 팀원이 봅니다."""
    with store.room(project_key, write=True, expected=expected_revision) as r:
        r.owner()
        if not names(r.state) or not question.strip():
            raise ValueError("팀원과 질문을 먼저 확인해 주세요.")
        previous = r.state.get("team_question")
        if previous and not previous.get("closed"):
            raise ValueError("진행 중인 질문을 먼저 마쳐 주세요.")
        if previous:
            r.state.setdefault("question_history", []).append(previous)
        r.state["team_question"] = {"id": uuid4().hex[:16], "kind": kind,
                                    "question": question.strip(), "context": context.strip(),
                                    "answers": {}, "closed": False}
    return result(project_key)


@tool()
def answer_team_question(project_key: str, question_id: Name, answer: Short) -> types.CallToolResult:
    """참여한 당사자의 한 줄 답변을 팀에 공유합니다. 마감 전까지 본인의 답만 수정합니다."""
    with store.room(project_key, write=True) as r:
        r.member()
        item = r.state.get("team_question")
        if not item or item["id"] != question_id or item["closed"]:
            raise ValueError("이미 마친 질문입니다. 최신 질문을 확인해 주세요.")
        if not answer.strip() or len(answer) > (60 if item["kind"] == "아이디어" else 400):
            raise ValueError("아이디어는 60자, 다른 답변은 400자 안에서 한 줄로 적어 주세요.")
        item["answers"][r.actor] = answer.strip()
    return result(project_key)


@tool()
def close_team_question(project_key: str, question_id: Name, expected_revision: int) -> types.CallToolResult:
    """대표가 확인한 최신 답변으로 질문을 마칩니다. 아이디어는 후보에만 보태고 투표나 합의로 간주하지 않습니다."""
    with store.room(project_key, write=True, expected=expected_revision) as r:
        r.owner()
        item = r.state.get("team_question")
        if not item or item["id"] != question_id or item["closed"]:
            raise ValueError("현재 진행 중인 질문을 선택해 주세요.")
        item["closed"] = True
        if item["kind"] == "아이디어":
            for suggestion in item["answers"].values():
                if suggestion not in r.state["ideas"]:
                    r.state["ideas"].append(suggestion)
    return result(project_key)


@tool()
def add_idea(project_key: str, idea: Name) -> types.CallToolResult:
    """팀 프로젝트에 주제 후보를 추가합니다. 후보 비교는 호스트에서 목적·제약을 근거로 제안합니다."""
    with store.room(project_key, write=True) as r:
        if idea not in r.state["ideas"]:
            r.state["ideas"].append(idea)
    return result(project_key)


@tool()
def start_poll(project_key: str, title: Name, options: Annotated[list[Name], Field(min_length=1,max_length=20)],
               kind: Literal["주제","조장","기타"] = "주제", closes_at: datetime | None = None) -> types.CallToolResult:
    """대표가 투표를 엽니다. 조장 자원자 한 명이면 그 후보와 재논의 중 고릅니다. 합의한 시한에 시간대를 포함합니다."""
    with store.room(project_key, write=True) as r:
        r.owner()
        if len(set(options)) != len(options) or (kind == "조장" and not set(options) <= set(names(r.state))):
            raise ValueError("중복 없는 보기를 입력하고 조장 후보는 팀원에서 선택해 주세요.")
        sole_nominee = kind == "조장" and len(options) == 1
        if sole_nominee:
            if options[0] == REOPEN_NOMINATIONS:
                raise ValueError("후보 이름과 재논의 보기를 구별할 수 있는 팀원 이름을 사용해 주세요.")
            options = [options[0], REOPEN_NOMINATIONS]
        elif len(options) < 2:
            raise ValueError("두 개 이상의 보기가 필요합니다.")
        if closes_at is not None and closes_at.utcoffset() is None:
            raise ValueError("투표 응답 시한에 시간대를 포함해 주세요.")
        due = closes_at.astimezone(KST).isoformat() if closes_at is not None else None
        existing = next((p for p in r.state["polls"] if not p["closed"] and
                         (p["title"], p["options"], p["kind"]) == (title, options, kind)), None)
        if existing and existing.get("closes_at") != due:
            raise ValueError("같은 투표가 이미 열려 있습니다. 기존 응답 시한을 확인해 주세요.")
        if not existing:
            if closes_at is not None and closes_at <= datetime.now(KST):
                raise ValueError("앞으로 남은 응답 시한을 정해 주세요.")
            r.state["polls"].append({"id": uuid4().hex[:12], "title": title, "kind": kind, "options": options,
                                     "closes_at": due, "single_nominee": sole_nominee, "votes": {}, "closed": False, "winner": None})
    return result(project_key)


@tool()
def extend_poll(project_key: str, poll_id: str, closes_at: datetime) -> types.CallToolResult:
    """대표가 재합의한 새 응답 시한을 기록합니다. 기존 표를 유지하며 마감한 결과는 바꿀 수 없습니다."""
    with store.room(project_key, write=True) as r:
        r.owner()
        poll = next((p for p in r.state["polls"] if p["id"] == poll_id), None)
        if not poll or poll["closed"] or closes_at.utcoffset() is None:
            raise ValueError("미확정 투표와 시간대가 있는 새 시한을 선택해 주세요.")
        due = closes_at.astimezone(KST).isoformat()
        if poll.get("closes_at") != due:
            previous = poll.get("closes_at")
            if closes_at <= datetime.now(KST) or (previous and closes_at <= datetime.fromisoformat(previous)):
                raise ValueError("기존 시한보다 늦고 현재보다 미래인 시각을 정해 주세요.")
            poll["closes_at"] = due
    return result(project_key, "기존 응답을 유지하고 새 투표 시한을 기록했습니다.")


@tool()
def cast_vote(project_key: str, poll_id: str, option: Name) -> types.CallToolResult:
    """본인의 열린 투표에 한 표를 기록합니다. 같은 사람의 재투표는 이전 선택을 바꿉니다."""
    with store.room(project_key, write=True) as r:
        r.member()
        p = next((p for p in r.state["polls"] if p["id"] == poll_id), None)
        if not p or p["closed"] or option not in p["options"]:
            raise ValueError("진행 중인 투표의 보기만 선택할 수 있습니다.")
        if p.get("closes_at") and datetime.now(KST) >= datetime.fromisoformat(p["closes_at"]):
            raise ValueError("팀이 정한 응답 시한이 지났습니다. 대표에게 재협의를 요청해 주세요.")
        p["votes"][r.actor] = option
    return result(project_key)


@tool()
def finalize_poll(project_key: str, poll_id: str, agreed_tie_choice: str = "") -> types.CallToolResult:
    """대표가 투표를 마감합니다. 동률은 팀이 합의한 공동 1위 후보를 알려줘야 확정합니다.
    조장 투표는 후보 추천 결과까지 기록하며 역할 수락은 별도로 확인합니다."""
    with store.room(project_key, write=True) as r:
        r.owner()
        p = next((p for p in r.state["polls"] if p["id"] == poll_id), None)
        if not p or not p["votes"]:
            raise ValueError("한 표 이상 있는 투표를 선택해 주세요.")
        if not p["closed"]:
            if p.get("closes_at") and datetime.now(KST) < datetime.fromisoformat(p["closes_at"]) and set(p["votes"]) != set(names(r.state)):
                raise ValueError("응답 시한이 남아 있습니다. 전원 응답 또는 시한까지 기다려 주세요.")
            counts = {opt: list(p["votes"].values()).count(opt) for opt in p["options"]}
            top = [opt for opt in counts if counts[opt] == max(counts.values())]
            winner = top[0] if len(top) == 1 else agreed_tie_choice
            if winner not in top:
                raise ValueError("동률입니다. 팀이 합의한 후보를 알려 주세요: " + ", ".join(top))
            reopen = p.get("single_nominee", False) and winner == REOPEN_NOMINATIONS
            p.update(closed=True, winner=None if reopen else winner, closed_at=datetime.now(KST).isoformat())
            if reopen:
                p["reopen_nominations"] = True
            if p["kind"] == "주제":
                previous_inputs = stable_id([r.state["brief"], r.state["topic"]])
                r.state["topic"] = winner
                refresh_decision(r.state, previous_inputs)
    return result(project_key)


@tool()
def accept_leadership(project_key: str, poll_id: str) -> types.CallToolResult:
    """가장 최근에 마감한 조장 투표의 당사자가 직접 수락해 조장 역할을 확정합니다."""
    with store.room(project_key, write=True) as r:
        r.member()
        latest = next((p for p in reversed(r.state["polls"]) if p["kind"] == "조장" and p["closed"]), None)
        if not latest or latest["id"] != poll_id or latest["winner"] != r.actor:
            raise ValueError("현재 추천된 조장 당사자만 수락할 수 있습니다.")
        if not latest.get("accepted"):
            latest["accepted"] = True
            previous_inputs = stable_id([r.state["brief"], r.state["topic"]])
            r.state["brief"]["leader"] = r.actor
            refresh_decision(r.state, previous_inputs)
    return result(project_key, "당사자가 조장 역할을 수락했습니다.")


@tool()
def set_availability(project_key: str, windows: Annotated[list[Window], Field(max_length=30)]) -> types.CallToolResult:
    """본인의 가용 시간을 시간대 포함 ISO 8601로 저장합니다. 빈 목록은 가능한 시각 없음이라는 응답입니다."""
    with store.room(project_key, write=True) as r:
        r.set_availability(windows)
    return result(project_key)


@tool(read=True, widget=False)
def find_meeting_slots(project_key: str, duration_minutes: Annotated[int, Field(ge=5,le=480)] = 30) -> dict:
    """전원 가능한 회의 후보와 아직 응답하지 않은 팀원을 반환합니다."""
    with store.room(project_key) as r:
        return meeting_options(r.state, duration_minutes)


@tool()
def record_meeting(project_key: str, notes: Long,
                   decisions: Annotated[list[Short], Field(max_length=30)] | None = None,
                   actions: Annotated[list[Task], Field(max_length=30)] | None = None,
                   held_at: datetime | None = None, attendees: Annotated[list[Name], Field(max_length=40)] | None = None,
                   agenda: Annotated[list[Short], Field(max_length=20)] | None = None,
                   open_questions: Annotated[list[Short], Field(max_length=30)] | None = None,
                   next_check_at: datetime | None = None, expected_revision: int | None = None) -> types.CallToolResult:
    """회의 일시·참석자·안건·결정·미결·다음 확인 시각을 기록합니다. 시각은 시간대 포함 형식이며 담당과 기한이 있는 후속 업무는 분담 초안에 연결됩니다."""
    with store.room(project_key, write=True, expected=expected_revision) as r:
        r.owner()
        if not notes.strip():
            raise ValueError("회의 내용을 입력해 주세요.")
        if any(t and t.utcoffset() is None for t in (held_at, next_check_at)):
            raise ValueError("회의와 다음 확인 시각에 시간대를 포함해 주세요.")
        if held_at and next_check_at and next_check_at <= held_at:
            raise ValueError("다음 확인 시각은 회의 이후로 정해 주세요.")
        if attendees and (len(set(attendees)) != len(attendees) or set(attendees) - set(names(r.state))):
            raise ValueError("등록된 팀원의 별칭으로 참석자를 확인해 주세요.")
        if any(a.meeting_id for a in actions or []):
            raise ValueError("새 회의의 식별자는 자동으로 연결합니다.")
        item = {"notes": notes, "decisions": decisions or [],
                "actions": [t.model_dump(mode="json", exclude_none=True) for t in actions or []]}
        for key, values in (("attendees", attendees), ("agenda", agenda), ("open_questions", open_questions)):
            if values:
                item[key] = values
        for key, at in (("held_at", held_at), ("next_check_at", next_check_at)):
            if at:
                item[key] = at.astimezone(KST).isoformat()
        b = r.state["brief"]
        goal_version = stable_id([b, r.state["topic"]])
        mid = stable_id([goal_version, item])
        # Legacy minutes used an ID based on the record alone. Retrying them on the
        # same goal is a no-op. A new goal must retain its own meeting and actions.
        previous_id = stable_id(item)
        if not any(m["id"] == mid or (m["id"] == previous_id and m.get("goal_version") == goal_version)
                   for m in r.state["minutes"]):
            r.state["minutes"].append(item | {"id": mid, "goal": b.get("purpose", ""),
                "goal_version": goal_version, "recorded_at": datetime.now(KST).isoformat()})
            if actions:
                base = r.state["draft"] or r.state["plan"]
                if base and base["inputs_id"] != goal_version:
                    raise ValueError("팀 목표가 바뀌었어요. 새 기준으로 계획 초안을 먼저 확인해 주세요.")
                existing = [Task(**{k: t[k] for k in Task.model_fields if k in t}) for t in (base or {}).get("tasks", [])]
                linked = [action.model_copy(update={"meeting_id": mid}) for action in actions]
                slides = [Slide(**s) for s in (base or {}).get("slides", [])] or None
                save_draft(r.state, build_plan(r.state, existing + linked, slides, suggest_speakers=False))
    return result(project_key, "회의 결정을 기록했습니다.")


def team_path(value):
    relative = value.strip().replace("\\", "/")
    if (PureWindowsPath(relative).anchor or any(p in ("", ".", "..") for p in relative.split("/"))
            or any(c in '<>:"|?*' or ord(c) < 32 for c in relative)):
        raise ValueError("팀 폴더 안의 상대 경로를 입력해 주세요. 예를 들면 06-제출/보고서.pdf입니다.")
    return relative


@tool()
def record_video_file(project_key: str, category: Name, location: Short, expected_revision: int) -> types.CallToolResult:
    """가상 영상팀의 시나리오, 웹툰 원화, 녹화본, 편집 영상, 자막 위치를 버전별로 보관합니다. 원본 업로드나 제출은 하지 않습니다."""
    if category not in video_example.ASSETS:
        raise ValueError("영상팀 파일 종류를 선택해 주세요.")
    value = public_link(location) if location.lower().startswith(("http://","https://")) else team_path(location)
    with store.room(project_key, write=True, expected=expected_revision) as r:
        demo = video_example.active(r.state)
        if not demo:
            raise ValueError("영상팀 예시에서 파일 위치를 기록할 수 있어요.")
        history = demo.setdefault("files", {}).setdefault(category, [])
        if not history or history[-1] != value:
            if len(history) >= 20:
                raise ValueError("예시에서는 종류별로 20개 버전까지 기록할 수 있어요.")
            history.append(value)
    return result(project_key)


@tool()
def record_deliverable(project_key: str, deliverable: Name, evidence_url: str = "", local_path: Short = "") -> types.CallToolResult:
    """최종 공유 URL 또는 팀 폴더 기준 상대 파일명 중 하나를 기록합니다. 파일의 실재나 제출 완료는 당사자가 확인합니다."""
    if bool(evidence_url) == bool(local_path):
        raise ValueError("최종 파일의 공유 링크 또는 팀 폴더 안의 파일명 중 하나를 적어 주세요.")
    relative = team_path(local_path) if local_path else ""
    with store.room(project_key, write=True) as r:
        if deliverable not in r.state["brief"]["deliverables"]:
            raise ValueError("등록된 산출물을 선택해 주세요.")
        paths = r.state.setdefault("evidence_paths", {})
        if evidence_url:
            r.state["evidence"][deliverable] = public_link(evidence_url)
            paths.pop(deliverable, None)
        else:
            paths[deliverable] = relative
            r.state["evidence"].pop(deliverable, None)
    return result(project_key)


@tool(external=True)
def sync_notion(project_key: str, plan_id: str, retry_if_missing: bool = False) -> types.CallToolResult:
    """승인한 계획을 연결된 Notion에 기록합니다. 불확실한 전송 후 페이지를 다시 만들 때 대표의 요청을 확인합니다."""
    notion.publish(project_key, plan_id, retry_if_missing)
    return result(project_key, "승인된 계획의 Notion 페이지를 확인했습니다.")


@tool(external=True)
async def import_drive_reference(project_key: str, file_id: str, title: Short = "") -> types.CallToolResult:
    """해당 팀에 연결한 공식 Google Drive MCP로 지정한 파일 본문을 읽어 참고 자료로 등록합니다."""
    await workspace.import_drive(project_key, file_id, title)
    return result(project_key, "Google Drive 파일 본문을 참고 자료로 불러왔습니다.")


@tool(external=True)
async def add_reference_link(project_key: str, url: str, name: Short = "참고 링크") -> types.CallToolResult:
    """비 마이 에이전트 공식 요강, 공개 GitHub 저장소(폴더 구조·열린 이슈·README와 역할 후보), 연결한 Google 파일은 내용을 확인하고, 그 외 링크는 북마크로 보관합니다."""
    url = public_link(url)
    if github_repo.parse(url):
        try:
            info = await github_repo.read(url)
        except ValueError as exc:
            add_reference(project_key, name if name != "참고 링크" else "GitHub 저장소", url=url)
            return result(project_key, str(exc), show_notice=True)
        ref = reference(f"GitHub {info['owner']}/{info['repo']}", text=info["text"])
        ref["source_url"] = info["url"]
        ref["github_areas"] = info["areas"]
        with store.room(project_key, write=True) as r:
            refs = r.state["references"]
            refs[:] = [x for x in refs if x.get("source_url") != info["url"]]
            if len(refs) >= 30:
                raise ValueError("이 프로젝트는 자료 30개까지 보관합니다.")
            refs.append(ref)
            r.state["brief"]["reference_status"] = "provided"
        areas = ", ".join(a["area"] for a in info["areas"]) or "확인된 영역 없음"
        return result(project_key, f"GitHub {info['owner']}/{info['repo']}를 읽었어요. 역할 후보: {areas}. "
                      "팀원 희망과 맞춰 분담 초안을 만들 수 있어요.", show_notice=True)
    file_id = workspace.drive_file_id(url)
    with store.room(project_key) as r:
        can_read = r.role == "owner" and file_id and workspace.capabilities(r.pid)["drive_enabled"]
    if video_example.official_url(url):
        ref, facts = await video_example.official_reference()
        with store.room(project_key, write=True) as r:
            refs = r.state["references"]
            if not any(x["id"] == ref["id"] for x in refs):
                if len(refs) >= 30:
                    raise ValueError("이 프로젝트는 자료 30개까지 보관합니다.")
                refs.append(ref)
                r.state["brief"]["reference_status"] = "provided"
        return result(project_key, f"{ref['name']} · {facts['due']} {facts['time']} 마감 · 영상은 {facts['limit']}초 이내입니다.", show_notice=True)
    message = "링크를 보관했습니다. 본문을 반영하려면 파일이나 텍스트를 첨부해 주세요."
    if can_read:
        try:
            await workspace.import_drive(project_key, file_id, name)
        except ValueError:
            message = "Drive에서 본문을 확인하지 못해 링크를 보관했습니다. 파일이나 텍스트로 이어갈 수 있습니다."
        else:
            return result(project_key, "연결된 Drive에서 자료 본문을 가져왔습니다.", show_notice=True)
    add_reference(project_key, name, url=url)
    return result(project_key, message, show_notice=True)


@tool()
def configure_connections(project_key: str, notion_on_approval: bool | None = None,
                          calendar_on_confirmation: bool | None = None) -> types.CallToolResult:
    """팀 대표가 연결된 서비스의 자동 기록을 켜거나 끕니다. 다음 계획 승인·회의 확정부터 적용합니다."""
    with store.room(project_key, write=True) as r:
        r.owner()
        if notion_on_approval and not notion.enabled(r.pid):
            raise ValueError("이 팀이 쓸 Notion 상위 페이지를 먼저 연결해 주세요.")
        if calendar_on_confirmation and not workspace.capabilities(r.pid)["calendar_enabled"]:
            raise ValueError("이 팀이 쓸 Google 캘린더를 먼저 연결해 주세요.")
        options = r.state.setdefault("connection_options", {})
        for name, value in (("notion_on_approval", notion_on_approval), ("calendar_on_confirmation", calendar_on_confirmation)):
            if value is not None:
                options[name] = value
    return result(project_key, "팀의 자동 기록 설정을 저장했습니다.", show_notice=True)


@tool(external=True)
async def confirm_team_meeting(project_key: str, start: datetime,
                         duration_minutes: Annotated[int, Field(ge=5, le=480)] = 30) -> types.CallToolResult:
    """대표가 전원의 공통 후보를 팀 일정에 확정합니다. 팀에서 자동 기록을 켠 경우 연결된 Google 캘린더에도 등록합니다."""
    if start.utcoffset() is None:
        raise ValueError("회의 시각에 시간대를 포함해 주세요.")
    at = start.astimezone(KST).isoformat()
    with store.room(project_key, write=True) as r:
        r.owner()
        meetings = r.state.setdefault("team_meetings", {})
        marker = stable_id([at, duration_minutes])
        if marker not in meetings:
            slot = next((slot for slot in meeting_options(r.state, duration_minutes)["slots"] if slot["start"] == at), None)
            if not slot:
                raise ValueError("팀원 전원이 가능한 후보를 선택해 주세요.")
            meetings[marker] = {**slot, "duration": duration_minutes, "status": "confirmed"}
        auto_calendar = r.state.get("connection_options", {}).get("calendar_on_confirmation")
    if auto_calendar:
        try:
            await workspace.book(project_key, start, duration_minutes)
        except ValueError as error:
            return result(project_key, f"팀 회의를 확정했습니다. Google 일정은 확인이 필요합니다. {error}", show_notice=True)
        return result(project_key, "팀 회의를 확정하고 Google 일정 링크를 확인했습니다.", show_notice=True)
    return result(project_key, "조선배 팀 일정에 회의를 확정했습니다.")


@tool(external=True)
async def book_team_meeting(project_key: str, start: datetime,
                            duration_minutes: Annotated[int, Field(ge=5,le=480)] = 30,
                            retry_if_missing: bool = False) -> types.CallToolResult:
    """대표가 확정한 공통 시간을 Google Calendar에 기록합니다. 불확실한 전송 후 다시 만들 때 대표의 요청을 확인합니다."""
    await workspace.book(project_key, start, duration_minutes, retry_if_missing)
    return result(project_key, "팀 캘린더의 일정을 확인했습니다.")


@mcp.custom_route("/", methods=["GET"])
async def preview(request):
    path = ROOT / "build" / "preview.html"
    if not path.exists():
        return HTMLResponse("UI를 준비하려면 npm run build를 실행해 주세요.", status_code=503)
    return HTMLResponse(path.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})


@mcp.custom_route("/starter.zip", methods=["GET"])
async def starter_download(request):
    from .folder import STARTER, project_files, zip_files
    from .workflow import fresh_project
    content = zip_files(STARTER.name, project_files(fresh_project(), "starter"))
    return Response(content, media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="joseonbae-starter.zip"'})


@mcp.custom_route("/slack/install", methods=["GET"])
async def slack_install(request):
    from . import slack_oauth
    return slack_oauth.install()


@mcp.custom_route("/slack/oauth/callback", methods=["GET"])
async def slack_callback(request):
    from starlette.concurrency import run_in_threadpool
    from . import slack_oauth
    return await run_in_threadpool(slack_oauth.callback, request)


@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    try:
        if os.getenv("JOSEONBAE_SLACK_OAUTH") == "1":
            from .slack_oauth import settings
            settings()
        if store.backend() == "postgres" or os.getenv("JOSEONBAE_REQUIRE_EXISTING_DB") == "1":
            store.db().close()
    except Exception:
        return JSONResponse({"ok": False, "storage": "unavailable"}, status_code=503)
    return JSONResponse({"ok": (ROOT / "build" / "project-room.html").is_file(), "started_at": STARTED_AT})


app = mcp.streamable_http_app()
app.router.routes.extend(miniapp_api.routes())
slack_runtime = slack_socket.Runtime(sys.modules[__name__])
app.router.lifespan_context = slack_runtime.lifespan(app.router.lifespan_context)


async def authenticate(request, call_next):
    key = os.getenv("JOSEONBAE_API_KEY")
    if request.url.path.rstrip("/") == "/mcp" and not key and os.getenv("JOSEONBAE_SLACK_OAUTH") == "1":
        return JSONResponse({"error": "운영 인증 설정을 확인하세요."}, status_code=503)
    if key and request.url.path.rstrip("/") == "/mcp":
        supplied = request.headers.get("x-api-key", "")
        if not hmac.compare_digest(supplied.encode(), key.encode()):
            return JSONResponse({"error": "MCP API 키를 확인해 주세요."}, status_code=401)
    return await call_next(request)


app.add_middleware(BaseHTTPMiddleware, dispatch=authenticate)


if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "7841")),
                access_log=os.getenv("JOSEONBAE_SLACK_OAUTH") != "1")
