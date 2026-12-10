"""Portable, account-free project files. Only explicitly shared team data is exported."""
import base64
from datetime import date, datetime, time, timedelta, timezone
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile

from icalendar import Alarm, Calendar, Event
from mcp import types

from .workflow import KST, checklist, presentation, stable_id
from . import video_example


STARTER = Path(__file__).resolve().parents[1] / "조선배-시작폴더"
GUIDES = STARTER.parent / "builder" / "knowledge"
FIRST = "시작하기.md"
SCHEDULE = "04-일정/일정과알림.md"


def bullets(items, empty):
    return "\n".join("- " + row for row in items) or empty


def tasks_text(tasks):
    rows = []
    for t in tasks:
        details = [t["due"] + (" " + t["due_time"] if t.get("due_time") else ""), t["owner"], t["title"],
                   t.get("output") or "결과물 미정", t.get("status") or "제안"]
        details.extend(f"{label} {t[k]}" for k, label in (("milestone","단계"), ("done_when","완료 기준"),
                                                          ("meeting_id","회의")) if t.get(k))
        for field, label in (("work_minutes", "실무"), ("coordination_minutes", "조율·취합")):
            if t.get(field) is not None:
                details.append(f"{label} {t[field]}분")
        rows.append(" · ".join(details))
    return bullets(rows, "담당 · 기한 · 업무 · 결과물 · 상태")


def confirmed_meetings(state):
    entries = {}
    for item in [*state.get("team_meetings", {}).values(), *state.get("bookings", {}).values()]:
        if item.get("status") == "confirmed":
            entries[(item["start"], item["end"])] = item
    from .slack_agenda import public_context
    agreed = [s for s in public_context(state)["sessions"] if s["status"]=="확정"]
    return sorted([*entries.values(),*agreed], key=lambda item: item["start"])


def deadlines(state):
    plan = state.get("plan")
    demo = video_example.active(state)
    if demo and (state.get("draft") or plan):
        chosen = state.get("draft") or plan
        rows = []
        for i, due in enumerate(demo["days"]):
            jobs = [t for t in chosen["tasks"] if t["due"] == due]
            title = " · ".join(t["title"] for t in jobs) or "여유 시간"
            when = demo["time"] if i == 6 else "18:00"
            phase = "가상 팀 초안" if state.get("draft") else "가상 팀"
            rows.append((f"video-day-{i}", due, f"[{phase}] {when} {title}",
                         "\n".join(t["owner"] + " · " + t["output"] for t in jobs)))
        return rows
    current = plan and plan.get("inputs_id") == stable_id([state["brief"], state["topic"]])
    rows = []
    if state["brief"].get("due_date"):
        when = state["brief"].get("due_time")
        rows.append(("submission", state["brief"]["due_date"], "프로젝트 제출" + (" " + when if when else ""),
                     state["brief"].get("submission_format") or ""))
    if state["brief"].get("presentation_date") and presentation(state["brief"]):
        rows.append(("presentation", state["brief"]["presentation_date"], "구두 발표", state["brief"].get("audience") or ""))
    if current:
        rows.extend((f"{plan['id']}-{task['id']}", task["due"], f"{task['title']} · {task['owner']}" +
                     (" " + task["due_time"] if task.get("due_time") else ""), task.get("output") or "")
                    for task in plan["tasks"] if task["status"] != "완료")
    for item in state["minutes"]:
        if item.get("next_check_at") and item.get("goal_version") == stable_id([state["brief"], state["topic"]]):
            when = datetime.fromisoformat(item["next_check_at"]).astimezone(KST)
            rows.append(("follow-" + item["id"], when.date().isoformat(), "회의 후속 확인 " + when.strftime("%H:%M"),
                         " / ".join(item.get("open_questions", []))))
    return sorted(rows, key=lambda item: item[1])


def calendar_text(state, project_id, rows, meetings, alarms):
    cal = Calendar()
    cal.add("prodid", "-//Joseonbae//Team Project//KO")
    cal.add("version", "2.0")
    created = state.get("created_at") or "1970-01-01T00:00:00+00:00"
    stamp = datetime.fromisoformat(created).astimezone(timezone.utc)

    def add(uid, start, end, title, description, alarm_at=None):
        # A fixed +09:00 offset is written as TZID="UTC+09:00" without VTIMEZONE, which readers
        # treat as their own local time. Write instants in UTC so every calendar app agrees.
        if isinstance(start, datetime):
            start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        event = Event()
        for name, value in (("uid", uid + "@joseonbae"), ("dtstamp", stamp), ("dtstart", start),
                            ("dtend", end), ("summary", title), ("description", description)):
            event.add(name, value)
        if alarms and alarm_at:
            alarm = Alarm()
            alarm.add("action", "DISPLAY")
            alarm.add("description", title)
            alarm.add("trigger", alarm_at.astimezone(timezone.utc))
            event.add_component(alarm)
        cal.add_component(event)

    plan = state.get("plan") or {}
    times = {"submission": state["brief"].get("due_time")}
    times.update({f"{plan['id']}-{t['id']}": t.get("due_time") for t in plan.get("tasks", [])})
    times.update({"follow-" + m["id"]: datetime.fromisoformat(m["next_check_at"]).astimezone(KST).strftime("%H:%M")
                  for m in state["minutes"] if m.get("next_check_at")})
    for key, due, title, detail in rows:
        day = date.fromisoformat(due)
        before = day - timedelta(days=1)
        alarm = datetime.combine(before, time(9), KST)
        if times.get(key):
            at = datetime.combine(day, time.fromisoformat(times[key]), KST)
            add(f"{project_id}-{key}", at, at + timedelta(minutes=15), title, detail, alarm)
        elif key.startswith("video-day-"):
            clock = time.fromisoformat(state["video_example"]["time"]) if key == "video-day-6" else time(18)
            at = datetime.combine(day, clock, KST)
            add(f"{project_id}-{key}", at, at + timedelta(minutes=15), title, detail, alarm)
        else:
            add(f"{project_id}-{key}", day, day + timedelta(days=1), title, detail, alarm)
    for item in meetings:
        start = datetime.fromisoformat(item["start"]).astimezone(timezone.utc)
        end = datetime.fromisoformat(item["end"]).astimezone(timezone.utc)
        uid = item.get("id") or f"{int(start.timestamp() * 1000)}-{int(end.timestamp() * 1000)}"
        add(f"{project_id}-{uid}", start, end, item.get("title") or (state["brief"].get("title") or "팀플")+" 회의",
            item.get("url") or "")
    return cal.to_ical().decode("utf-8")


def project_files(state, project_id, alarms=False):
    b = state["brief"]
    approved = state.get("plan")
    draft = state.get("draft")
    guides = ["# 팀 운영 가이드", "일반 채팅에서는 해당 절을 복사해서 사용하세요. 업무별 도구 이름은 조선배를 연결한 환경에서 사용할 수 있습니다."]
    for guide in sorted(GUIDES.glob("*.md")):
        guides.append(re.sub(r"^(#{1,5}) ", r"#\1 ", guide.read_text(encoding="utf-8").strip(), flags=re.M))
    files = {FIRST: (STARTER / FIRST).read_text(encoding="utf-8"), "팀운영가이드.md": "\n\n".join(guides) + "\n"}
    roster = ", ".join(m["name"] + (f" ({m['role']})" if m.get("role") else "") for m in b["members"])
    fields = [("프로젝트", b.get("title")), ("목적", b.get("purpose")), ("시작일", b.get("start_date")),
              ("마감일", b.get("due_date")), ("팀원·희망 역할", roster), ("산출물", ", ".join(b["deliverables"])),
              ("제출 양식", b.get("submission_format")), ("평가 기준", b.get("requirements"))]
    if presentation(b) and b.get("presentation_date"):
        fields.append(("구두 발표일", b["presentation_date"]))
    if b.get("due_time"):
        fields.append(("제출 시각(한국)", b["due_time"]))
    fields.extend(b.get("details", {}).items())
    for label, key in (("사용 대상", "target_user"), ("성공 기준", "success_criteria"), ("영상 길이(초)", "video_seconds")):
        if b.get(key):
            fields.append((label, b[key]))
    brief = ["# 과제 조건", *(f"- {label} · {value or '미정'}" for label, value in fields), "", "## 참고 자료"]
    for i, ref in enumerate(state["references"], 1):
        filename = f"자료-{i:02d}.txt"
        source = ref.get("source_url") or ref.get("url") or ""
        brief.append(f"- {ref['name']} · " + (filename if ref.get("text") else "북마크") + (f" · {source}" if source else ""))
        if ref.get("text"):
            files["01-과제자료/" + filename] = ref["text"] + ("\n\n[보관된 본문은 여기까지입니다.]" if ref.get("truncated") else "")
    if not state["references"]:
        brief.append("과제 공지·평가표·팀이 고른 자료의 이름과 출처를 적으세요.")
    else:
        brief.append("\n자료 TXT 파일에는 조선배가 읽어 보관한 본문이 들어 있습니다. 받은 원본은 이 폴더에 함께 보관하세요.")
    files["01-과제자료/과제조건.md"] = "\n".join(brief) + "\n"

    team = ["# 팀 계획", f"팀원 · {roster or '미정'}", f"합의한 주제 · {state.get('topic') or '미정'}",
            f"수락한 조장 · {b.get('leader') or '미정'}", "## 아이디어", bullets(state["ideas"], "팀원이 제안한 아이디어를 모으세요."),
            "## 확정한 업무", tasks_text(approved["tasks"]) if approved else "승인 대기"]
    if approved and approved.get("inputs_id") != stable_id([b, state["topic"]]):
        team.append("승인 이후 과제 조건이 바뀌었습니다. 이전 분담의 기한을 다시 확인하세요.")
    if draft:
        team.extend(["## 검토 중인 초안", tasks_text(draft["tasks"])])
    for poll in state["polls"]:
        votes = list(poll.get("votes", {}).values())
        counts = ", ".join(f"{option} {votes.count(option)}표" for option in poll["options"])
        team.extend([f"## 투표 · {poll['title']}", counts,
                     f"{'마감' if poll['closed'] else '진행 중'} · {poll.get('winner') or '결과 미정'}"])
    files["02-팀계획/팀계획.md"] = "\n\n".join(team) + "\n"
    minutes = ["# 회의록"]
    for i, item in enumerate(state["minutes"], 1):
        minutes += [f"## 회의 {i} · {item['id']}", "당시 팀 목표 · " + (item.get("goal") or "미기록")]
        for field, label in (("held_at","회의 시각"), ("attendees","참석"), ("agenda","안건"),
                             ("open_questions","미결"), ("next_check_at","다음 확인")):
            if item.get(field):
                minutes.append(label + " · " + (" / ".join(item[field]) if isinstance(item[field], list) else item[field]))
        minutes += [item["notes"], "### 결정", bullets(item["decisions"], "기록된 결정 없음"),
                    "### 후속 업무", tasks_text(item["actions"]) if item["actions"] else "기록된 후속 업무 없음"]
    if not state["minutes"]:
        minutes.append("일시 · 참석자 · 안건\n\n결정한 것\n\n미결 사항\n\n후속 업무 · 담당 · 기한")
    files["03-회의/회의록.md"] = "\n\n".join(minutes) + "\n"
    if state.get("alignment"):
        from .alignment import report
        data = report(state)
        if data["ready"] and not data["stale"]:
            items = ["# 팀 공유본과 조율 기록"]
            for row in data["rows"]:
                if row["version"]:
                    items.append(f"## {row['id']}번 {row['title']} v{row['version']}\n{row['summary']}")
            for x in data["issues"]:
                items.append(x["reason"] + "\n" + x["proposal"] + (" · 합의 후 반영 대기" if x["agreed"] else " · 조율 중"))
            files["03-회의/작업통합.md"] = "\n\n".join(items) + "\n"
    if state.get("review_outline"):
        from .team_check import review_text
        files["03-회의/초안검토.md"] = review_text(state)

    rows = deadlines(state)
    meetings = confirmed_meetings(state)
    schedule = ["# 일정과 알림", "## 마감", bullets((f"{d} · {t}" for _, d, t, _ in rows), "확정한 마감 없음"),
                "## 확정한 회의", bullets((f"{m['start']} ~ {m['end']}" for m in meetings), "확정한 회의 없음"),
                "## 알림 요청문",
                "아래는 한국시간 기준의 알림 후보야. 내가 원하는 항목과 시각을 확인한 뒤 내 계정에만 예약해 줘. "
                "지난 시각과 이미 예약된 항목은 건너뛰고, 실제로 등록한 항목과 다음 실행 시각을 알려 줘. "
                "예약 도구가 없다면 캘린더로 가져갈 일정을 보여 줘.",
                bullets((f"{date.fromisoformat(d) - timedelta(days=1)} 오전 9시 KST · {t} (마감 {d})"
                         for _, d, t, _ in rows), "담당 업무와 마감이 정해지면 알릴 날짜와 시각을 적으세요.")]
    files[SCHEDULE] = "\n\n".join(schedule) + "\n"
    if rows or meetings:
        files["04-일정/팀일정.ics"] = calendar_text(state, project_id, rows, meetings, alarms)

    slides = ["# 발표 구성", f"청중 · {b.get('audience') or '미정'}"]
    for label, plan in (("확정한 구성", approved), ("검토 중인 초안", draft)):
        if plan and plan["slides"]:
            slides.append(f"## {label}")
            if plan.get("presentation_date"):
                slides.append("구두 발표일 · " + plan["presentation_date"])
            slides.extend([bullets((f"{s['title']} · {s['speaker']} · {s['seconds']}초 · {s['point']}"
                                                    for s in plan["slides"]), ""),
                           f"합계 {sum(s['seconds'] for s in plan['slides'])}초" + (" (시간 미정, 5분 가정)" if plan["timing_assumed"] else "")])
    if len(slides) == 2:
        slides.append("구두 발표 여부와 시간을 확인한 뒤 구간별 내용·발표자·분량·리허설 일정을 적으세요.")
    if b.get("presentation_required") is not False and (presentation(b) is not False or not b["deliverables"] or len(slides) > 2):
        files["05-발표/발표구성.md"] = "\n\n".join(slides) + "\n"
    check = checklist(state)
    files["06-제출/제출점검.md"] = "\n\n".join(["# 제출 점검", f"제출 양식 · {check['format'] or '미정'}",
        f"평가 기준 · {check['requirements'] or '미정'}", bullets(
            (f"{x['name']} · {x['evidence'] or x.get('local_path') or '최종 파일명 또는 링크 확인 대기'}" for x in check["items"]),
            "산출물 · 최종 파일명 또는 링크 · 담당자"), "실제 제출 일시와 접수 확인은 제출 후 적으세요."]) + "\n"
    from .production import current, production_files
    if current(state):
        files.update({"07-제작/" + path: body for path, body in production_files(state).items()})
    demo = video_example.active(state)
    if demo:
        files["07-제작/파일목록.md"] = "\n\n".join(["# 영상팀 파일 위치와 버전", "원본 파일은 팀이 지정한 위치에 따로 보관합니다.",
            *(f"## {kind}\n" + bullets((f"v{i} · {path}" for i,path in enumerate(demo.get("files",{}).get(kind,[]),1)),
                                       "아직 위치를 기록하지 않았어요.") for kind in video_example.ASSETS)]) + "\n"
    return files


def export(room, mode, path, offset, alarms):
    files = project_files(room.state, room.pid, alarms)
    title = re.sub(r'[^\w가-힣 -]+', "-", room.state["brief"].get("title") or "팀플").strip(" -")[:36] or "팀플"
    directory = f"조선배-{title}-{room.pid}-r{room.revision}"
    metadata = {"directory": directory, "revision": room.revision}
    if mode == "read":
        if path not in files:
            raise ValueError("이 프로젝트 파일 목록에 있는 경로를 선택해 주세요.")
        content = files[path]
        end = min(offset + 8000, len(content))
        return metadata | {"path": path, "text": content[offset:end], "next_offset": end if end < len(content) else None}
    if mode == "list":
        return metadata | {"files": list(files)}
    return archive_result(directory, files, room.revision)


def archive_result(directory, files, revision):
    filename = directory + ".zip"
    resource = types.BlobResourceContents(uri="file:///" + filename, mimeType="application/zip",
                                         blob=base64.b64encode(zip_files(directory, files)).decode("ascii"))
    return types.CallToolResult(content=[types.TextContent(type="text", text=filename),
                                         types.EmbeddedResource(type="resource", resource=resource)],
                                structuredContent={"directory": directory, "revision": revision, "filename": filename,
                                                   "files": list(files)})


def zip_files(directory, files):
    archive = BytesIO()
    with ZipFile(archive, "w", ZIP_DEFLATED) as zipped:
        for name, content in files.items():
            zipped.writestr(directory + "/" + name, content if isinstance(content, bytes) else content.encode("utf-8"))
    return archive.getvalue()
