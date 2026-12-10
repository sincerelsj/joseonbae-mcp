"""Shared channel intake, individual agreement and time-boxed team work."""

from datetime import datetime, timedelta
import secrets

from . import store
from .workflow import KST, meeting_options, names


def clock():
    return datetime.now(KST)


def memory(state):
    return state.setdefault("facilitation", {"sessions": {}, "dm": {}})


def public_context(state):
    data = state.get("facilitation", {})
    return {
        "progress": data.get("progress", {}),
        "sessions": [
            {
                **{
                    k: item[k] for k in ("id", "title", "start", "end", "duration", "kind", "owner", "warn")
                },
                "status": display_status(item),
            }
            for item in data.get("sessions", {}).values()
        ],
    }


def display_status(item):
    now = clock()
    if item["status"] in ("확인 중", "조정 요청") and now >= datetime.fromisoformat(item["start"]):
        return "미확정 종료"
    if item["status"] == "확정" and now >= datetime.fromisoformat(item["end"]):
        return "완료 확인 중" if item["assignee"] else "시간 종료"
    return item["status"]


def remaining(state):
    data = state.get("facilitation", {})
    p = data.get("progress", {})
    used = {
        s["title"]
        for s in data.get("sessions", {}).values()
        if s["status"] not in ("취소", "교체") and display_status(s) != "미확정 종료"
    }
    items = [next_step(state), *(line.strip("-• \t") for line in p.get("remaining", "").splitlines())]
    return list(dict.fromkeys(x[:90] for x in items if x and x[:90] not in used))


def suggested_start(state, duration, now=None):
    now = now or clock()
    earliest = now + timedelta(minutes=15)
    known = [datetime.fromisoformat(x["start"]) for x in meeting_options(state, duration)["slots"]]
    future = [x for x in known if x >= earliest]
    if future:
        return min(future)
    candidate = earliest.replace(second=0, microsecond=0)
    candidate += timedelta(minutes=(15 - candidate.minute % 15) % 15)
    if candidate.hour < 9:
        candidate = candidate.replace(hour=9, minute=0)
    elif candidate.hour >= 21:
        candidate = (candidate + timedelta(days=1)).replace(hour=9, minute=0)
    # Successive remaining activities get distinct proposed time slots.
    for s in sorted(state.get("facilitation", {}).get("sessions", {}).values(), key=lambda x: x["start"]):
        if s["status"] not in ("확정", "확인 중", "조정 요청"):
            continue
        start, end = (datetime.fromisoformat(s[k]) for k in ("start", "end"))
        if candidate < end and start < candidate + timedelta(minutes=duration):
            candidate = end
    return candidate


def next_step(state):
    progress = state.get("facilitation", {}).get("progress", {})
    if progress.get("next"):
        return progress["next"]
    if not state["brief"].get("purpose"):
        return "목표와 산출물 정하기"
    if not state.get("topic") and not state["brief"].get("deliverables"):
        return "주제 브레인스토밍"
    if not (state["draft"] or state["plan"]):
        return "역할과 남은 일정 정하기"
    return "중간 결과물과 마감 점검"


def progress_draft(state):
    data = state.get("facilitation", {}).get("progress")
    if data:
        return {k: data[k] for k in ("done", "remaining", "next")}
    refs = state["references"]
    notes = [*state["minutes"][-1].get("decisions", [])] if state["minutes"] else []
    plan = state.get("plan") or {}
    if state.get("draft") or plan.get("inputs_id") != state.get("goal_version"):
        plan = {}
    left = []
    for task in plan.get("tasks", []):
        (notes if task["status"] == "완료" else left).append(task["title"])
    # Source excerpts are candidates. Only a human-confirmed summary enters the shared record.
    for ref in refs[-3:]:
        for line in ref["text"].splitlines():
            line = line.strip()
            if line and any(word in line for word in ("완료", "확정", "정했", "마쳤", "제작했")):
                notes.append(line[:120])
            elif line and any(word in line for word in ("예정", "남은", "필요", "해야", "마감", "회의")):
                left.append(line[:120])
    actionable = next((x for x in left if not any(t in x for t in ("공식 마감", "제출 기한"))), "")
    return {
        "done": "\n".join(dict.fromkeys(notes))[:900],
        "remaining": "\n".join(dict.fromkeys(left))[:900],
        "next": actionable[:90] or next_step(state),
    }


def save_progress(r, values):
    r.owner()
    fields = {k: str(values.get(k, "")).strip() for k in ("done", "remaining", "next")}
    if (
        not fields["remaining"]
        or not fields["next"]
        or any(len(fields[k]) > n for k, n in (("done", 900), ("remaining", 900), ("next", 90)))
    ):
        raise ValueError("완료한 일은 비워도 괜찮아요. 남은 일과 먼저 제안할 활동을 적어 주세요.")
    memory(r.state)["progress"] = {**fields, "reviewed_at": clock().isoformat()}


def notice(job, at, expires, uid=""):
    return {"kind": job, "at": at.timestamp(), "until": expires.timestamp(), "uid": uid, "state": "pending"}


def roster(r):
    people = {
        row["uid"]: row["actor"]
        for row in r.con.execute("SELECT uid,actor FROM slack_members WHERE project=?", (r.pid,)).fetchall()
        if row["actor"] in names(r.state)
    }
    if not people or set(people.values()) != set(names(r.state)):
        raise ValueError("일정을 확인할 팀원이 먼저 모두 ‘참여하기’로 등록해 주세요.")
    return people


def plan_tasks(state):
    plan = state.get("plan")
    if not plan or state.get("draft") or plan["inputs_id"] != state["goal_version"]:
        return {}
    return {f"task:{plan['id']}:{t['id']}": t for t in plan["tasks"]}


def propose(r, values, now=None, previous=None):
    r.owner()
    now = now or clock()
    people = roster(r)
    title = values.get("title", "").strip()
    try:
        start = datetime.strptime(values["date"] + " " + values["time"], "%Y-%m-%d %H:%M").replace(
            tzinfo=KST
        )
        duration = int(values["duration"])
    except (KeyError, ValueError):
        raise ValueError("한국 시간으로 날짜와 시작 시각, 진행할 분 수를 선택해 주세요.") from None
    if (
        not 1 <= len(title) <= 90
        or start <= now
        or start > now + timedelta(days=365)
        or not 5 <= duration <= 240
    ):
        raise ValueError("활동 이름과 앞으로 1년 이내의 시각, 5~240분 길이를 확인해 주세요.")
    assignee = values.get("assignee", "")
    task_key = ""
    if assignee.startswith("task:"):
        task_key = assignee
        task = plan_tasks(r.state).get(task_key)
        if not task or task["status"] == "완료" or task["owner"] not in people.values():
            raise ValueError("최신 분담표의 미완료 업무를 선택해 주세요.")
        assignee = next(u for u, n in people.items() if n == task["owner"])
    if assignee and assignee not in people:
        raise ValueError("이 채널에 등록된 담당자를 선택해 주세요.")
    group = memory(r.state)
    sessions = group["sessions"]
    if len(sessions) >= 200:
        raise ValueError("이 프로젝트는 일정 200개까지 보관합니다.")
    if previous:
        prior = get_session(r, previous)
        if prior["status"] not in (
            "확인 중",
            "조정 요청",
            "인원 변경",
            "계획 변경",
            "복원 후 재확인",
            "확정",
        ) or (now >= datetime.fromisoformat(prior["start"]) and prior["status"] != "복원 후 재확인"):
            raise ValueError("이 일정은 변경할 수 없어요. 팀 일정에서 다시 확인해 주세요.")
        close(prior, "교체")
    end = start + timedelta(minutes=duration)
    by = min(now + timedelta(days=1), now + (start - now) / 2)
    identifier = secrets.token_hex(6)
    item = dict(
        id=identifier,
        series=(prior.get("series", prior["id"]) if previous else identifier),
        title=title,
        start=start.isoformat(),
        end=end.isoformat(),
        duration=duration,
        warn=min(5, max(1, duration // 2)),
        owner=people.get(assignee, ""),
        assignee=assignee,
        task_key=task_key,
        kind="업무" if assignee else "회의",
        status="확인 중",
        people=people,
        replies={},
        by=by.isoformat(),
        done=False,
        jobs=[notice("reply", by, start, uid) for uid in people],
    )
    if due := r.state["brief"].get("due_date"):
        item["past_deadline"] = end.isoformat()[:10] > due or (
            end.isoformat()[:10] == due
            and bool(r.state["brief"].get("due_time"))
            and end.strftime("%H:%M") > r.state["brief"]["due_time"]
        )
    sessions[item["id"]] = item
    return item


def close(item, state):
    item["status"] = state
    for job in item["jobs"]:
        if job["state"] == "pending":
            job["state"] = "skipped"


def recheck_team(state):
    current = set(names(state))
    tasks = plan_tasks(state)
    for item in state.get("facilitation", {}).get("sessions", {}).values():
        if item["status"] not in ("확정", "확인 중", "조정 요청"):
            continue
        if task_key := item.get("task_key"):
            task = tasks.get(task_key)
            if not task or task["owner"] != item["owner"]:
                close(item, "계획 변경")
                continue
            if task["status"] == "완료":
                item["done"] = True
                close(item, "완료")
                continue
        if set(item["people"].values()) != current and datetime.fromisoformat(item["end"]) > clock():
            close(item, "인원 변경")


def get_session(r, sid):
    item = memory(r.state)["sessions"].get(sid)
    if not item:
        raise ValueError("이 팀의 일정 목록에서 다시 선택해 주세요.")
    return item


def respond(r, item, uid, answer, now=None):
    r.member()
    now = now or clock()
    start, end = (datetime.fromisoformat(item[k]) for k in ("start", "end"))
    if item["people"].get(uid) != r.actor or roster(r) != item["people"]:
        raise ValueError("팀원 구성이 바뀌었어요. 대표가 새 일정안을 제안해 주세요.")
    if item["status"] not in ("확인 중", "확정", "조정 요청") or now >= start:
        raise ValueError("종료되었거나 시작한 일정이에요. 최신 팀 일정을 확인해 주세요.")
    if answer not in ("동의", "다른 시간") or item["replies"].get(uid) == answer:
        return
    item["replies"][uid] = answer
    if answer == "다른 시간":
        item["status"] = "조정 요청"
        # A conflicting reply withdraws any bookable slot immediately.
        for job in item["jobs"]:
            if job["kind"] != "reply" and job["state"] == "pending":
                job["state"] = "skipped"
    elif all(item["replies"].get(u) == "동의" for u in item["people"]):
        item["status"] = "확정"
        # Use a new set after a withdrawal. Never resurrect a previously claimed message.
        item["jobs"] += [
            notice("start", start, end - timedelta(minutes=item["warn"])),
            notice("warning", end - timedelta(minutes=item["warn"]), end),
            notice("end", end, end + timedelta(minutes=20)),
        ]
        if item["assignee"]:
            item["jobs"].append(
                notice("overdue", end + timedelta(minutes=30), end + timedelta(days=1), item["assignee"])
            )
    elif "다른 시간" not in item["replies"].values():
        item["status"] = "확인 중"


def set_wakeup(con, team, channel, state):
    store.bind(con, team=team, channel=channel)
    times = [
        j["at"]
        for s in state.get("facilitation", {}).get("sessions", {}).values()
        for j in s["jobs"]
        if j["state"] == "pending"
    ]
    con.execute(
        """INSERT INTO slack_agenda_rooms(team,channel,wake) VALUES (?,?,?)
        ON CONFLICT(team,channel) DO UPDATE SET wake=excluded.wake""",
        (team, channel, min(times, default=None)),
    )


def eligible(state, item, job, now):
    uid = job["uid"]
    if now.timestamp() >= job["until"] or set(names(state)) != set(item["people"].values()):
        return False
    if uid and not state.get("facilitation", {}).get("dm", {}).get(uid):
        return False
    if job["kind"] == "reply":
        return item["status"] in ("확인 중", "조정 요청") and uid not in item["replies"]
    return item["status"] == "확정" and (job["kind"] != "overdue" or not item["done"])
