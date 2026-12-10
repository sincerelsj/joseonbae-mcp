"""Member-scoped connections to the canonical project. Only digests are persisted."""
from contextlib import closing, contextmanager
import hmac
import json
import os
import secrets
import time

from . import alignment, store, workflow
from .tool_boundary import data_only
from .miniapp_origin import origin


class AccessError(ValueError):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


TICKET_SECONDS = 600
DEVICE_SECONDS = 30 * 86400
DENIED = "팀 코드와 개인 연결 정보를 확인하세요. 연결이 만료되었다면 다시 발급받으세요."


def team_code(pid, state):
    # The full primary key is included so two projects can never share a code.
    suffix = state.get("miniapp", {}).get("suffix", "01")
    raw = pid.upper() + suffix
    return "JB-" + "-".join(raw[i:i + 4] for i in range(0, len(raw), 4))


def book(state):
    return state.setdefault("miniapp", {"suffix": "01", "enabled": True, "tickets": {}, "devices": {}})


def ensure_member_id(state, member):
    ids = book(state).setdefault("member_ids", {})
    if member not in ids:
        ids[member] = secrets.token_hex(16)
    return ids[member]


def public_info(pid, state):
    base = origin(os.getenv("JOSEONBAE_PUBLIC_ORIGIN", ""))
    return {"team_code": team_code(pid, state), "enabled": state.get("miniapp", {}).get("enabled", True),
            "miniapp_url": base + "/miniapp/" if base else ""}


def purge(state):
    records = state.get("miniapp", {})
    roster = set(workflow.names(state))
    now = time.time()
    for group in ("tickets", "devices"):
        for key, item in list(records.get(group, {}).items()):
            if item["expires_at"] <= now or item["member"] not in roster:
                del records[group][key]


def management(room):
    records = room.state.get("miniapp", {})
    if room.role != "owner":
        room.member()
    return {**public_info(room.pid, room.state), "connections": [
        {k: entry[k] for k in ("id", "member", "app_name", "scope", "expires_at")}
        for entry in records.get("devices", {}).values()
        if entry["expires_at"] > time.time() and (room.role == "owner" or entry["member"] == room.actor)
    ]}


def issue(room, member="", scope="contribute"):
    if room.role != "owner":
        room.member()
        if member and member != room.actor:
            raise AccessError(403, "본인의 연결 코드만 발급할 수 있어요.")
        member = room.actor
    if member not in workflow.names(room.state) or scope not in ("read", "contribute"):
        raise AccessError(422, "등록된 팀원과 허용할 권한을 선택하세요.")
    records = book(room.state)
    if not records["enabled"]:
        raise AccessError(403, "대표가 개인 연결을 일시 중지했어요.")
    purge(room.state)
    for key, item in list(records["tickets"].items()):
        if item["member"] == member:
            del records["tickets"][key]
    ticket = secrets.token_urlsafe(18)
    expires = int(time.time()) + TICKET_SECONDS
    records["tickets"][store.digest(ticket)] = dict(member=member, scope=scope, expires_at=expires)
    return {**public_info(room.pid, room.state), "pairing_code": ticket, "member": member,
            "scope": scope, "expires_at": expires}


def manage(room, action, connection_id=""):
    records = book(room.state)
    if action == "revoke":
        entry = next((key for key, item in records["devices"].items()
                      if item["id"] == connection_id and (room.role == "owner" or item["member"] == room.actor)), None)
        if entry is None:
            raise AccessError(404, "해제할 연결이 없어요.")
        del records["devices"][entry]
    else:
        room.owner()
        if action not in ("rotate", "pause", "resume"):
            raise AccessError(422, "지원하지 않는 관리 요청이에요.")
        if action in ("rotate", "pause"):
            records["tickets"].clear()
            records["devices"].clear()
        if action == "rotate":
            records["suffix"] = secrets.token_hex(5).upper()
        else:
            records["enabled"] = action == "resume"
    return management(room)


@contextmanager
def project(code, *, write):
    raw = code.strip().upper().replace("-", "")
    if len(raw) not in (18, 26) or not raw.startswith("JB") or any(c not in "0123456789ABCDEF" for c in raw[2:]):
        raise AccessError(401, DENIED)
    pid = raw[2:16].lower()
    with closing(store.db()) as con, store.transaction(con, write=write):
        store.bind(con, project=pid)
        query = "SELECT state,revision FROM projects WHERE id=?"
        row = store.locked(con, query, (pid,)) if write else con.execute(query, (pid,)).fetchone()
        if row is None:
            raise AccessError(401, DENIED)
        state = json.loads(row["state"])
        if not hmac.compare_digest(raw, team_code(pid, state).replace("-", "")) or not public_info(pid, state)["enabled"]:
            raise AccessError(401, DENIED)
        r = store.Room(con, pid, "member", "", row["revision"], state)
        yield r
        if write:
            store.save_state(r, row["state"])


def exchange(code, ticket, app_name):
    with project(code, write=True) as r:
        records = book(r.state)
        purge(r.state)
        proof = records["tickets"].pop(store.digest(ticket), None)
        if not proof:
            raise AccessError(401, DENIED)
        if sum(e["member"] == proof["member"] for e in records["devices"].values()) >= 12:
            raise AccessError(409, "연결 관리에서 사용하지 않는 앱을 해제한 뒤 다시 시도하세요.")
        token = "jba_" + secrets.token_urlsafe(32)
        device = dict(id=secrets.token_hex(8), member=proof["member"],
                      member_id=ensure_member_id(r.state, proof["member"]), scope=proof["scope"],
                      app_name=app_name, expires_at=int(time.time()) + DEVICE_SECONDS)
        records["devices"][store.digest(token)] = device
        return dict(device, access_token=token, token_type="Bearer", team_code=team_code(r.pid, r.state))


@contextmanager
def authorized(code, token, *, write=False, expected=None, contribute=False):
    if not token.startswith("jba_") or len(token) > 90:
        raise AccessError(401, DENIED)
    with project(code, write=write) as r:
        device = r.state.get("miniapp", {}).get("devices", {}).get(store.digest(token))
        if not device or device["expires_at"] <= time.time() or device["member"] not in workflow.names(r.state):
            raise AccessError(401, DENIED)
        if "member_id" in device and device["member_id"] != r.state["miniapp"].get("member_ids", {}).get(device["member"]):
            raise AccessError(401, DENIED)
        if contribute and device["scope"] != "contribute":
            raise AccessError(403, "읽기 전용 연결이에요.")
        if expected is not None and expected != r.revision:
            raise AccessError(409, store.REVISION_CONFLICT)
        r.actor = device["member"]
        yield r, device


def snapshot(room, device):
    from .folder import confirmed_meetings
    state = room.state
    ctx = alignment.report(state, room.actor)
    versions = {x["id"]: x for x in ctx["rows"]}
    options = workflow.meeting_options(state, 30)
    availability = {"mine": state["availability"].get(room.actor, []), "answered": room.actor in state["availability"],
                    "pending": len(options["missing"]), "candidates": options["slots"]}
    agenda = ctx["channel_agenda"]
    for item in confirmed_meetings(state):
        if item["status"] == "confirmed":
            agenda["sessions"].append({"id": workflow.stable_id([item["start"],item["end"]]),
                "title": "팀 회의", "kind":"회의", "owner":"", "status":"확정", "warn":0,
                **{k:item[k] for k in ("start","end","duration")}})
    tasks = []
    for t in ctx["schedule"]:
        work = versions.get(t["id"], {})
        tasks.append(dict(t, mine=t["owner"] == room.actor, version=work.get("version", 0),
                          summary=work.get("summary", ""), uses=work.get("uses", {})))
    return data_only(dict(schema="joseonbae.miniapp.v1", team_code=team_code(room.pid, state), revision=room.revision,
        title=state["brief"].get("title") or "새 팀 프로젝트", me=room.actor, scope=device["scope"],
        member_id=state["miniapp"].get("member_ids", {}).get(room.actor, ""),
        member_handle=state.get("preferences", {}).get(room.actor, {}).get("member_handle", ""),
        goal=ctx["goal"], members=state["brief"]["members"], plan_state=ctx["plan_state"], basis=ctx["basis"],
        plan_id=(state.get("plan") or {}).get("id") if ctx["ready"] else None, tasks=tasks,
        ideas=list(state["ideas"]), meetings=ctx["recent_meetings"], agenda=agenda, availability=availability,
        issues=[{"reason": item["reason"], "suggestion": item["suggestion"]} for item in ctx["issues"]]))
