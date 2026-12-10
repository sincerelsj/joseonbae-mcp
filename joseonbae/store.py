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

CORE_SCHEMA = """
    CREATE TABLE IF NOT EXISTS projects (
        id TEXT PRIMARY KEY, revision BIGINT NOT NULL CHECK (revision>=0), state TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS credentials (
        hash TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id),
        kind TEXT NOT NULL, actor TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS credentials_project ON credentials(project);
"""


def brief_version(state):
    """Track the conditions and decisions that editing the brief could replace."""
    return stable_id([state["brief"], state["topic"], state["draft"], state["plan"],
                      [ref["id"] for ref in state["references"]], state.get("member_review_started", False)])


def database_path():
    return Path(os.environ.get("JOSEONBAE_DB", "data/projects.sqlite3"))


def backend():
    selected = os.getenv("JOSEONBAE_STORAGE", "sqlite").strip().lower()
    if selected == "sqlite" and ("JOSEONBAE_PG_URL" in os.environ or "JOSEONBAE_STORE_ID" in os.environ):
        raise RuntimeError("PostgreSQL 설정이 있습니다. JOSEONBAE_STORAGE를 확인하세요.")
    if selected not in {"sqlite", "postgres"}:
        raise RuntimeError("저장소 종류를 확인하세요.")
    return selected


def db():
    if backend() == "postgres":
        from .postgres import connect_runtime
        return connect_runtime()
    path = database_path()
    if os.environ.get("JOSEONBAE_REQUIRE_EXISTING_DB") == "1":
        # Fail closed if a replacement container has lost the populated volume.
        # mode=rw prevents a missing file being recreated between checking and opening.
        con = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=8, isolation_level=None)
        try:
            if not con.execute("SELECT 1 FROM projects LIMIT 1").fetchone():
                raise RuntimeError("기존 프로젝트를 찾지 못했습니다. 저장소 연결과 복구본을 확인하세요.")
        except Exception:
            con.close()
            raise
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(path, timeout=8, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(CORE_SCHEMA)
    return con


def project_count():
    """Teams in this instance's SQLite file, or None under PostgreSQL row security.

    The Builder container keeps SQLite in /tmp, so a redeploy starts from zero teams.
    """
    if backend() != "sqlite":
        return None
    con = db()
    try:
        return con.execute("SELECT count(*) FROM projects").fetchone()[0]
    finally:
        con.close()


@contextmanager
def transaction(con, *, write=True):
    if isinstance(con, sqlite3.Connection):
        with con:
            con.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield
    else:
        with con.transaction():
            yield


def bind(con, **scope):
    """Set transaction-local PostgreSQL access scope from authenticated identifiers only."""
    if not isinstance(con, sqlite3.Connection):
        con.bind(**scope)


def locked(con, sql, params):
    if not isinstance(con, sqlite3.Connection):
        sql += " FOR UPDATE"
    return con.execute(sql, params).fetchone()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_key(con, pid, kind, actor):
    token = secrets.token_urlsafe(24)
    con.execute("INSERT INTO credentials VALUES (?,?,?,?)", (digest(token), pid, kind, actor))
    return token


def stamp_state(state):
    from .alignment import basis
    from .team_access import purge
    from .workflow import stable_id
    purge(state)
    state["goal_version"] = stable_id([state["brief"], state["topic"]])
    state["active_basis"] = basis(state)
    if state.get("facilitation"):
        from .slack_agenda import recheck_team
        recheck_team(state)


def insert_project(con, initial=None):
    from .workflow import merge_brief
    pid = secrets.token_hex(7)
    bind(con, project=pid)
    state = fresh_project()
    if initial:
        merge_brief(state, initial)
    stamp_state(state)
    con.execute("INSERT INTO projects VALUES (?,0,?)", (pid, json.dumps(state, ensure_ascii=False)))
    return pid


def create(initial=None):
    con = db()
    try:
        with transaction(con):
            pid = insert_project(con, initial)
            return new_key(con, pid, "owner", "대표")
    finally:
        con.close()


def redeem(code):
    con = db()
    try:
        with transaction(con):
            bind(con, credential=digest(code))
            row = locked(con, "SELECT * FROM credentials WHERE hash=? AND kind='invite'", (digest(code),))
            if not row:
                raise ValueError("사용할 수 없는 초대 코드입니다. 팀 대표에게 새 코드를 요청해 주세요.")
            bind(con, project=row["project"])
            con.execute("DELETE FROM credentials WHERE hash=?", (row["hash"],))
            return new_key(con, row["project"], "member", row["actor"])
    finally:
        con.close()


@dataclass
class Room:
    con: object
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

    def set_task_status(self, plan_id, task_id, status):
        plan = self.state["plan"]
        if plan and plan["inputs_id"] != stable_id([self.state["brief"], self.state["topic"]]):
            raise ValueError("팀 목표나 조건이 바뀌었습니다. 새 기준으로 계획을 확인해 주세요.")
        task = next((t for t in plan["tasks"] if t["id"] == task_id), None) if plan and plan["id"] == plan_id else None
        if not task or (self.role != "owner" and self.actor != task["owner"]):
            raise ValueError("현재 계획에서 변경 가능한 업무를 선택해 주세요.")
        task["status"] = status
        if status == "진행 중":
            self.state.setdefault("first_task_started_at", datetime.now(KST).isoformat())

    def set_availability(self, windows):
        self.member()
        self.state["availability"][self.actor] = [w.model_dump(mode="json") for w in windows]


def save_state(record, before):
    """Commit under the project lock. App pairing must not invalidate teammates' edits."""
    state = record.state
    after = json.dumps(state, ensure_ascii=False)
    if after == before:
        return
    old = json.loads(before)
    old.pop("miniapp", None)
    changed = old != {k: v for k, v in state.items() if k != "miniapp"}
    if changed:
        stamp_state(state)
        after = json.dumps(state, ensure_ascii=False)
    record.con.execute("UPDATE projects SET revision=revision+?,state=? WHERE id=?", (int(changed), after, record.pid))


@contextmanager
def room(key, *, write=False, expected=None):
    if not isinstance(key, str) or not 20 <= len(key) <= 80:
        raise ValueError("프로젝트 접근 키를 확인해 주세요.")
    con = db()
    try:
        with transaction(con, write=write):
            token_hash = digest(key)
            bind(con, credential=token_hash)
            credential = con.execute("SELECT project FROM credentials WHERE hash=? AND kind!='invite'",
                                     (token_hash,)).fetchone()
            if not credential:
                raise ValueError("접근할 수 없는 프로젝트입니다.")
            bind(con, project=credential["project"])
            query = """SELECT p.id,p.revision,p.state,c.kind,c.actor FROM projects p
                       JOIN credentials c ON c.project=p.id WHERE c.hash=? AND c.kind!='invite' AND p.id=?"""
            args = (token_hash, credential["project"])
            row = locked(con, query, args) if write else con.execute(query, args).fetchone()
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
                save_state(record, before)
                for name in old_roster - set(names(state)):
                    con.execute("DELETE FROM credentials WHERE project=? AND actor=? AND kind!='owner'", (record.pid, name))
                    if not isinstance(con, sqlite3.Connection) or con.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='slack_members'"
                    ).fetchone():
                        con.execute("DELETE FROM slack_members WHERE project=? AND actor=?", (record.pid, name))
    finally:
        con.close()


def view(key):
    from .team_access import public_info
    from .alignment import report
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
                "team_connection": public_info(r.pid, s),
                "video_example": active(s), "is_example": bool(s.get("video_example")), "team_check": summary(s),
                "alignment": report(s, r.actor if r.role == "member" else None),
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
