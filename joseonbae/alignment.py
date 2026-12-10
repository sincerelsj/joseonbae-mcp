"""Team-approved context, versioned handoffs and consent. No messenger or model credentials."""
from datetime import datetime
import re

from . import workflow
from .tool_boundary import data_only


PRIVATE = re.compile(
    r"(?i)(?:https?://|postgres(?:ql)?://|www\.|[\w.+-]+@[\w.-]+|<[@#!]|"
    r"01[016789][- .]?\d{3,4}[- .]?\d{4}|(?:xox[baprs]|xapp|sk|sb_secret)-\S+|"
    r"project_key|invite_code|link_code|x-api-key|bearer\s+|[a-z0-9_-]{24,})\S*")


def _line(value, limit):
    value = " ".join(value.split())
    if not value or len(value) > limit or PRIVATE.search(value):
        raise ValueError(f"링크·연락처·접속 키와 대화 원문을 빼고 공유할 요점만 {limit}자 이내로 적어 주세요.")
    return value


def basis(state):
    plan = state.get("plan")
    if (not plan or state.get("draft") or plan.get("inputs_id") !=
            workflow.stable_id([state["brief"], state["topic"]])):
        return ""
    return workflow.stable_id([plan["id"], plan["inputs_id"], state.get("review_outline"),
                               state.get("alignment_epoch", 0)])


def _source_versions(text, task, updates):
    refs = {}
    for entry in text.split(",") if text.strip() else ():
        m = re.fullmatch(r"\s*([1-9]\d{0,2})(?:번)?(?:\s*=\s*|\s+)[vV]([1-9]\d{0,7})\s*", entry)
        if not m or m[1] == task or m[1] in refs or int(m[2]) > updates.get(m[1], {}).get("version", 0):
            raise ValueError("참고한 다른 작업의 번호와 공유된 버전을 적어 주세요. 예를 들어 2=v1, 3=v2")
        refs[m[1]] = int(m[2])
    return refs


def _issues(state, stamp, tasks, updates):
    brief = state["brief"]
    limit = re.search(r"(?<![\d.])(\d{1,5})\s*(분|초)\s*(?:이내|이하)", brief.get("submission_format") or "")
    for tid, item in updates.items():
        def issue(kind, why, suggestion, other=None):
            ids = [tid, other] if other else [tid]
            key = workflow.stable_id([stamp, kind, [(i, updates[i]["version"]) for i in ids]])
            return dict(id=key, kind=kind, tasks=ids, reason=why, suggestion=suggestion,
                        required=list(dict.fromkeys(tasks[i]["owner"] for i in ids)))

        for ref, used in item["uses"].items():
            current = updates[ref]["version"]
            if current != used:
                yield issue("version", f"{tid}번은 {ref}번 v{used} 기준이에요. 지금은 v{current}예요.",
                            f"{ref}번 담당자가 바뀐 부분을 짚고 {tid}번 담당자가 영향받은 부분만 대조해 최신 기준으로 다시 공유해요.", ref)
        if item["blocker"]:
            yield issue("help", f"{tid}번에서 도움을 요청했어요.", "막힌 부분을 같이 볼 사람과 다음 확인 시간을 정해요.")
        if item["target"] and item["target"] not in brief["deliverables"]:
            yield issue("target", f"{tid}번이 연결한 최종 산출물이 합의한 목록에 없어요.",
                        "이 결과가 어느 산출물에 필요한지 확인해요. 범위 변경은 팀에서 따로 합의해요.")
        seconds = item["seconds"]
        if seconds and limit and seconds > int(limit[1]) * (60 if limit[2] == "분" else 1):
            yield issue("duration", f"{tid}번 제출 영상은 {seconds}초로 제출 조건 {limit[1]}{limit[2]}를 초과해요.",
                        "핵심 시연을 남기고 반복 장면을 줄인 뒤 실제 재생 시간을 다시 공유해요.")


def _safe(text, limit=260):
    return PRIVATE.sub("[가림]", " ".join(data_only(str(text or "")).split()))[:limit]


def goal_context(state):
    """Project facts are read in the same authenticated transaction as work updates."""
    b = state["brief"]
    version = workflow.stable_id([b, state["topic"]])
    goal = {k: _safe(b.get(k)) for k in ("purpose", "success_criteria", "target_user", "due_date", "due_time",
                                        "submission_format", "requirements", "presentation_date") if b.get(k)}
    goal.update(version=version, topic=_safe(state["topic"]), deliverables=[_safe(x) for x in b["deliverables"]],
                details={_safe(k): _safe(v) for k, v in b.get("details", {}).items()})
    meetings = []
    for m in state.get("minutes", [])[-3:]:
        meetings.append(dict(held_at=m.get("held_at"), next_check_at=m.get("next_check_at"),
            same_goal=m.get("goal_version") == version, decisions=[_safe(x) for x in m["decisions"]],
            open_questions=[_safe(x) for x in m.get("open_questions", [])],
            actions=[{k: _safe(t.get(k)) for k in ("title", "owner", "due", "due_time")} for t in m["actions"]]))
    plan = state.get("draft") or state.get("plan") or {}
    phase = ("조건 확인" if not plan else "재검토" if plan["inputs_id"] != version else
             "수락 전 초안" if state.get("draft") else "확정")
    schedule = [{k: _safe(t[k]) for k in ("id", "title", "due", "due_time", "owner", "milestone", "done_when",
                  "status", "output", "meeting_id") if t.get(k)} for t in plan.get("tasks", [])] if phase != "재검토" else []
    return {"goal": goal, "recent_meetings": meetings, "plan_state": phase, "schedule": schedule}


def report(state, actor=None):
    stamp = basis(state)
    context = goal_context(state)
    b = state["brief"]
    goal = context["goal"]
    outline = state.get("review_outline") or {}
    safe = _safe
    due = " ".join(filter(None, [b.get("due_date"), b.get("due_time"), "KST" if b.get("due_time") else ""]))
    lines = ["팀이 공유한 프로젝트 요약",
             "팀 목표 · " + (goal.get("purpose") or "아직 미정"), "합의한 주제 · " + (goal["topic"] or "미정"),
             "산출물 · " + safe(", ".join(b["deliverables"])),
             "마감과 형식 · " + safe(due) + " " + safe(b.get("submission_format")),
             "분담 상태 · " + context["plan_state"]]
    for label, value in [("대상", b.get("target_user")), ("성공 기준", b.get("success_criteria")),
                         ("요구사항", b.get("requirements")), ("공통 질문", outline.get("question")),
                         ("목차", " → ".join(outline.get("sections", [])))]:
        if value:
            lines.append(label + " · " + safe(value))
    for key, val in goal["details"].items():
        lines.append(f"추가 조건 · {key} · {val}")
    from .slack_agenda import public_context
    shared = public_context(state)
    p = shared["progress"]
    if p:
        lines.extend(label+" · "+safe(p[k]) for k,label in (("done","마친 일"),("remaining","남은 일"),("next","다음 제안")) if p.get(k))
    for s in shared["sessions"][-5:]:
        lines.append(f"팀 활동 · {safe(s['title'])} · {s['start']} ~ {s['end']} · {s['status']}")
    context["channel_agenda"] = {"progress":{k:safe(v) for k,v in p.items()},
        "sessions":[{**s,"title":safe(s["title"]),"owner":safe(s["owner"])} for s in shared["sessions"]]}
    for meeting in context["recent_meetings"]:
        if not meeting["same_goal"]:
            lines.append("이전 목표로 기록한 회의 · 현재 기준과 대조 필요")
            continue
        for label, key in [("회의 결정", "decisions"), ("미결", "open_questions")]:
            if meeting[key]:
                lines.append(label + " · " + safe(" / ".join(meeting[key])))
        if meeting["next_check_at"]:
            lines.append("다음 확인 · " + meeting["next_check_at"])
    if not stamp:
        lines.append("검토 항목 · 현재 목표에 맞는 다음 단계와 미확정 분담")
        return dict(context, ready=False, basis="", stale=bool(state.get("alignment")),
                    issues=[], rows=[], prompt="\n".join(lines))
    tasks = {t["id"]: t for t in state["plan"]["tasks"]}
    saved = state.get("alignment", {})
    stale = bool(saved and saved["basis"] != stamp)
    current = {} if stale else saved
    updates = current.get("updates", {})
    issues = list(_issues(state, stamp, tasks, updates))
    for x in issues:
        agreement = current.get("agreements", {}).get(x["id"], {})
        x.update(proposal=agreement.get("proposal", x["suggestion"]), accepted=agreement.get("accepted", []),
                 round=agreement.get("round", 1))
        x["agreed"] = set(x["accepted"]) == set(x["required"])
        x["can_respond"] = actor in x["required"]
    today = workflow.planning_today().isoformat()
    rows = []
    for tid, task in tasks.items():
        work = updates.get(tid, {})
        rows.append(dict(id=tid, title=task["title"], owner=task["owner"], due=task["due"],
                         mine=task["owner"] == actor, overdue=task["due"] < today and task["status"] != "완료",
                         version=work.get("version", 0), summary=work.get("summary", ""),
                         uses=work.get("uses", {}), blocker=work.get("blocker", ""),
                         target=work.get("target", ""), seconds=work.get("seconds", 0)))
    assigned = {t["owner"] for t in tasks.values()}
    shared = {tasks[i]["owner"] for i in updates}
    for row in rows:
        if row["mine"]:
            task = tasks[row["id"]]
            lines.append(f"내 일 {row['id']}번 · {safe(row['title'])} · {row['due']} " +
                         " · ".join(safe(task.get(k)) for k in ("due_time", "output", "done_when") if task.get(k)))
    for row in rows:
        if row["version"]:
            refs = ", ".join(f"{i}=v{n}" for i, n in row["uses"].items())
            lines.append(f"{row['id']}=v{row['version']} {safe(row['title'])} · {safe(row['summary'])}" +
                         (" · 참고 " + refs if refs else "") + (" · 도움 요청 " + safe(row["blocker"]) if row["blocker"] else ""))
    for issue in issues:
        lines.append(issue["reason"] + (" 합의 후 반영 대기 · " if issue["agreed"] else " 제안 · ") + safe(issue["proposal"]))
    lines.append("검토 항목 · 목표와 다른 부분, 판단 근거와 대안, 팀 공유 요약(240자), 참고한 작업 번호와 버전")
    return dict(context, ready=True, basis=stamp, stale=stale, issues=issues, rows=rows, prompt="\n".join(lines),
                deliverables=b["deliverables"],
                shared=len(shared), assigned=len(assigned), unassigned=sorted(set(workflow.names(state)) - assigned),
                waiting=sorted(assigned - shared), overdue=[t["id"] for t in rows if t["overdue"]])


def share(state, actor, stamp, task_id, version, summary, sources="", blocker="", target="", seconds=0):
    if not stamp or stamp != basis(state):
        raise ValueError("팀 목표나 분담이 바뀌었어요. 확정된 일정을 다시 열어 주세요.")
    task = next((x for x in state["plan"]["tasks"] if x["id"] == task_id and x["owner"] == actor), None)
    if not task:
        raise ValueError("본인이 맡은 작업만 공유할 수 있어요.")
    data = state.get("alignment", {})
    if data.get("basis") != stamp:
        data = {"basis": stamp, "updates": {}, "agreements": {}}
    updates = data["updates"]
    previous = updates.get(task_id, {})
    if version != previous.get("version", 0):
        raise ValueError("공유본이 바뀌었어요. 작업을 다시 열어 주세요.")
    if type(seconds) is not int or not 0 <= seconds <= 86400:
        raise ValueError("제출 영상 길이를 초 단위로 적어 주세요.")
    refs = {} if sources.strip() == "없음" else _source_versions(sources, task_id, updates)
    if previous.get("uses") and not refs and sources.strip() != "없음":
        raise ValueError("기존 참고 버전을 확인해 주세요. 이제 참고하지 않는다면 ‘없음’을 적어 주세요.")
    update = dict(version=version + 1, summary=_line(summary, 240), uses=refs,
                  blocker=_line(blocker, 100) if blocker.strip() else "",
                  target=_line(target, 60) if target.strip() else "", seconds=seconds,
                  shared_at=datetime.now(workflow.KST).isoformat())
    if previous:
        old = [x for x in report(state)["issues"] if task_id in x["tasks"] and x["accepted"]]
        data["history"] = (data.get("history", []) + [dict(task=task_id, work=previous, decisions=old)])[-30:]
    updates[task_id] = update
    state["alignment"] = data
    active = {i["id"] for i in report(state)["issues"]}
    data["agreements"] = {k: v for k, v in data["agreements"].items() if k in active}


def respond(state, actor, issue_id, proposal_round, alternative=""):
    item = next((x for x in report(state, actor)["issues"] if x["id"] == issue_id), None)
    if not item or proposal_round != item["round"]:
        raise ValueError("작업이나 조율안이 변경됐어요. 통합 점검을 다시 열어 주세요.")
    if not item["can_respond"]:
        raise ValueError("이 작업의 담당자가 직접 답할 수 있어요.")
    data = state["alignment"]["agreements"]
    if alternative:
        data[issue_id] = dict(proposal=_line(alternative, 180), accepted=[], round=proposal_round + 1)
    else:
        record = data.setdefault(issue_id, dict(proposal=item["proposal"], accepted=[], round=proposal_round))
        if actor not in record["accepted"]:
            record["accepted"].append(actor)


def kakao_preview(report):
    """Non-sending projection for a future group chat. No personal data or write action."""
    if not report["ready"]:
        return {"title": "팀 기준 확인", "body": "먼저 목표와 분담을 확정해 주세요.", "buttons": ["팀 기준 보기"]}
    return {"title": "작업 통합 점검",
            "body": f"공유 {report['shared']}/{report['assigned']}명 · 함께 확인할 항목 {len(report['issues'])}건",
            "buttons": ["팀 기준 보기"] + (["조율안 보기"] if report["issues"] else [])}
