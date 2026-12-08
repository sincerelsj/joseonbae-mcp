from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3

from .workflow import (KST, assignment_members, checklist, fresh_project, meeting_options, names,
                       preference_conflicts, presentation, questions, stable_id, workload)

REVISION_CONFLICT = "다른 변경이 먼저 저장됐습니다. 새로고침해 최신 내용을 확인해 주세요."


def brief_version(state):
    """Track the conditions and decisions that editing the brief could replace."""
    return stable_id([state["brief"], state["topic"], state["draft"], state["plan"],
                      [ref["id"] for ref in state["references"]], state.get("member_review_started", False)])


def db():
    path = Path(os.environ.get("JOSEONBAE_DB", "data/projects.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=8, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY, revision INTEGER NOT NULL, state TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS credentials (
            hash TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id),
            kind TEXT NOT NULL, actor TEXT NOT NULL
        );
    """)
    return con


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_key(con, pid, kind, actor):
    token = secrets.token_urlsafe(24)
    con.execute("INSERT INTO credentials VALUES (?,?,?,?)", (digest(token), pid, kind, actor))
    return token


def insert_project(con, initial=None):
    from .workflow import merge_brief
    pid = secrets.token_hex(7)
    state = fresh_project()
    if initial:
        merge_brief(state, initial)
    con.execute("INSERT INTO projects VALUES (?,0,?)", (pid, json.dumps(state, ensure_ascii=False)))
    return pid


def create(initial=None):
    con = db()
    try:
        with con:
            con.execute("BEGIN IMMEDIATE")
            pid = insert_project(con, initial)
            return new_key(con, pid, "owner", "대표")
    finally:
        con.close()


def redeem(code):
    con = db()
    try:
        with con:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT * FROM credentials WHERE hash=? AND kind='invite'", (digest(code),)).fetchone()
            if not row:
                raise ValueError("사용할 수 없는 초대 코드입니다. 팀 대표에게 새 코드를 요청해 주세요.")
            con.execute("DELETE FROM credentials WHERE hash=?", (row["hash"],))
            return new_key(con, row["project"], "member", row["actor"])
    finally:
        con.close()


@dataclass
class Room:
    con: sqlite3.Connection
    pid: str
    role: str
    actor: str
    revision: int
    state: dict

    def owner(self):
        if self.role != "owner":
            raise ValueError("이 작업은 팀 대표가 할 수 있습니다.")

    def member(self):
        if self.role != "member" or self.actor not in names(self.state):
            raise ValueError("개인 참여는 해당 팀원의 초대 코드로 입장한 뒤 할 수 있습니다.")


@contextmanager
def room(key, *, write=False, expected=None):
    if not isinstance(key, str) or not 20 <= len(key) <= 80:
        raise ValueError("프로젝트 접근 키를 확인해 주세요.")
    con = db()
    try:
        with con:
            con.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            row = con.execute("""SELECT p.id,p.revision,p.state,c.kind,c.actor FROM projects p
                                JOIN credentials c ON c.project=p.id WHERE c.hash=? AND c.kind!='invite'""",
                              (digest(key),)).fetchone()
            if not row:
                raise ValueError("접근할 수 없는 프로젝트입니다.")
            if expected is not None and expected != row["revision"]:
                raise ValueError(REVISION_CONFLICT)
            state = json.loads(row["state"])
            if row["kind"] == "member" and row["actor"] not in names(state):
                raise ValueError("현재 팀원에게만 접근 권한이 있습니다.")
            before = json.dumps(state, ensure_ascii=False)
            record = Room(con, row["id"], row["kind"], row["actor"], row["revision"], state)
            old_roster = set(names(state))
            yield record
            if write:
                after = json.dumps(state, ensure_ascii=False)
                if after != before:
                    con.execute("UPDATE projects SET revision=revision+1,state=? WHERE id=?", (after, record.pid))
                for name in old_roster - set(names(state)):
                    con.execute("DELETE FROM credentials WHERE project=? AND actor=? AND kind!='owner'", (record.pid, name))
    finally:
        con.close()


def view(key):
    from .team_check import summary
    from .production import board
    from .video_example import active
    from .slack import channel_for
    from .workspace import capabilities
    from .notion import enabled as notion_enabled
    from .references import conflicting_dates, preview_reference
    with room(key) as r:
        s = r.state
        refs = [preview_reference(ref) for ref in s["references"]]
        polls = []
        now = datetime.now(KST)
        for p in s["polls"]:
            polls.append({k: v for k, v in p.items() if k != "votes"} | {
                "total": len(p["votes"]), "counts": {opt: list(p["votes"].values()).count(opt) for opt in p["options"]},
                "expired": bool(p.get("closes_at") and datetime.fromisoformat(p["closes_at"]) <= now),
                "my_vote": p["votes"].get(r.actor) if r.role == "member" else None})
        return {"project_key": key, "project_id": r.pid, "revision": r.revision, "access": r.role, "actor": r.actor,
                "video_example": active(s), "is_example": bool(s.get("video_example")), "team_check": summary(s),
                "created_at": s.get("created_at"), "first_task_started_at": s.get("first_task_started_at"),
                "member_review_started": bool(s.get("member_review_started")),
                "preferences": s.get("preferences", {}), "assignment_members": assignment_members(s) if s["draft"] else [],
                "preference_conflicts": preference_conflicts(s),
                "workload": workload(s["draft"] or s["plan"], names(s), s.get("preferences", {})),
                "brief": s["brief"], "brief_version": brief_version(s), "intake": questions(s["brief"]), "presentation": bool(presentation(s["brief"])),
                "references": refs, "date_conflicts": conflicting_dates(s["brief"], refs),
                "ideas": s["ideas"], "polls": polls, "topic": s["topic"],
                "team_question": s.get("team_question"),
                "recent_questions": s.get("question_history", [])[-3:],
                "draft": s["draft"], "plan": s["plan"],
                "plan_outdated": bool(s["plan"] and s["plan"].get("inputs_id") != stable_id([s["brief"], s["topic"]])),
                "checklist": checklist(s), "minutes": s["minutes"],
                "meetings": meeting_options(s, 30), "my_availability": s["availability"].get(r.actor, []) if r.role == "member" else [],
                "notion_url": s["exports"].get((s["plan"] or {}).get("id"), {}).get("url"),
                "notion_needs_review": bool(s["exports"].get((s["plan"] or {}).get("id"), {}).get("uncertain")),
                "notion_enabled": notion_enabled(r.pid), "connection_options": s.get("connection_options", {}),
                "production": board(s), "slack_enabled": bool(channel_for(r.pid)),
                **capabilities(r.pid), "team_meetings": list(s.get("team_meetings", {}).values()),
                "bookings": list(s.get("bookings", {}).values())}
