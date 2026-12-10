"""Slack identities come exclusively from the authenticated Socket Mode connection."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
import json
import os
import re
import secrets
import time

from . import store
from .workflow import Brief, Member, merge_brief, names


class InvitedChannels:
    """Candidate IDs only. Slack membership is checked before reading or sending team data."""

    def __contains__(self, channel):
        return isinstance(channel, str) and bool(re.fullmatch(r"[CG][A-Z0-9]{8,15}", channel))


def enabled():
    primary = os.getenv("SLACK_CHANNEL_ID")
    return os.getenv("JOSEONBAE_SLACK_SOCKET") == "1" and all(
        os.getenv(k) for k in ("SLACK_APP_TOKEN", "SLACK_BOT_TOKEN", "SLACK_TEAM_ID")
    ) and (not primary or primary in InvitedChannels()) and bool(
        re.fullmatch(r"T[A-Z0-9]{8,15}", os.environ["SLACK_TEAM_ID"]))


def allowed_channels(primary):
    """Use invited channels by default. Keep explicit channel lists for restricted installations."""
    extra = os.getenv("SLACK_EXTRA_CHANNEL_IDS", "").strip()
    if not extra:
        return InvitedChannels()
    additional = [item.strip() for item in extra.split(",")]
    if len(additional) > 20 or not all(re.fullmatch(r"[CG][A-Z0-9]{8,15}", item) for item in additional):
        raise ValueError("추가 채널은 최대 20개의 Slack 채널 ID만 쉼표로 구분해 주세요.")
    return tuple(dict.fromkeys(([primary] if primary else []) + additional))


SLACK_SCHEMA = """
        CREATE TABLE IF NOT EXISTS slack_rooms (
            team TEXT NOT NULL, channel TEXT NOT NULL, project TEXT NOT NULL UNIQUE REFERENCES projects(id),
            creator TEXT NOT NULL, invite_only INTEGER NOT NULL, PRIMARY KEY(team,channel)
        );
        CREATE TABLE IF NOT EXISTS slack_members (
            project TEXT NOT NULL REFERENCES projects(id), uid TEXT NOT NULL, actor TEXT NOT NULL,
            PRIMARY KEY(project,uid), UNIQUE(project,actor)
        );
        CREATE TABLE IF NOT EXISTS slack_links (
            project TEXT PRIMARY KEY REFERENCES projects(id), hash TEXT UNIQUE NOT NULL,
            channel TEXT NOT NULL, expires DOUBLE PRECISION NOT NULL
        );
        CREATE TABLE IF NOT EXISTS slack_receipts (
            hash TEXT PRIMARY KEY, received DOUBLE PRECISION NOT NULL
        );
    """

AGENDA_SCHEMA = """CREATE TABLE IF NOT EXISTS slack_agenda_rooms (
    team TEXT NOT NULL, channel TEXT NOT NULL, inviter TEXT, wake DOUBLE PRECISION,
    PRIMARY KEY(team, channel)
);
CREATE INDEX IF NOT EXISTS slack_agenda_due ON slack_agenda_rooms(wake) WHERE wake IS NOT NULL;"""


def setup(con):
    if hasattr(con, "executescript"):
        con.executescript(SLACK_SCHEMA)
        con.executescript(AGENDA_SCHEMA)
        if os.getenv("JOSEONBAE_SLACK_OAUTH") == "1":
            con.execute("""CREATE TABLE IF NOT EXISTS slack_installations (
                app TEXT NOT NULL, team TEXT NOT NULL, installer TEXT NOT NULL, bot TEXT NOT NULL,
                sealed TEXT NOT NULL, channels TEXT NOT NULL, PRIMARY KEY(app,team))""")


@contextmanager
def transaction():
    with closing(store.db()) as con:
        setup(con)
        with store.transaction(con):
            yield con


def first_delivery(identity):
    with transaction() as con:
        now = time.time()
        con.execute("DELETE FROM slack_receipts WHERE received < ?", (now - 86400,))
        return bool(con.execute("INSERT INTO slack_receipts VALUES (?,?) ON CONFLICT(hash) DO NOTHING",
                                (store.digest(identity), now)).rowcount)


def prepare_link(key):
    """Owner-only, channel-bound one-time handover. Never put a key in a public message."""
    if not enabled():
        raise ValueError("이 배포에는 Slack 팀방이 설정되지 않았습니다. 대화에서 그대로 진행할 수 있어요.")
    with store.room(key) as r:
        r.owner()
        pid = r.pid
        if r.state.get("video_example"):
            raise ValueError("가상 팀원 예시는 실제 Slack 채널과 연결할 수 없어요.")
    channel = os.getenv("SLACK_CHANNEL_ID")
    if not channel:
        raise ValueError("기존 빌더 팀을 인계할 기본 채널이 설정되지 않았어요. 새 Slack 팀은 초대한 채널에서 시작할 수 있어요.")
    code = secrets.token_urlsafe(18)
    with transaction() as con:
        team = os.environ["SLACK_TEAM_ID"]
        store.bind(con, team=team, channel=channel, project=pid)
        if con.execute("SELECT 1 FROM slack_rooms WHERE (team=? AND channel=?) OR project=?",
                       (team, channel, pid)).fetchone():
            raise ValueError("이미 연결된 채널 또는 프로젝트예요. 다른 팀으로 덮어쓸 수 없어요.")
        con.execute("""INSERT INTO slack_links VALUES (?,?,?,?) ON CONFLICT(project) DO UPDATE
                       SET hash=excluded.hash,channel=excluded.channel,expires=excluded.expires""",
                    (pid, store.digest(code), channel, time.time() + 600))
    return {"channel": channel, "link_code": code, "expires_in_minutes": 10,
            "instruction": "대표 본인의 Slack에서 @조선배 연결 → 비공개 입력창에만 입력하세요. 채널에 코드를 게시하지 마세요."}


@dataclass(frozen=True)
class Identity:
    team: str
    channel: str
    user: str

    def _room(self, con):
        store.bind(con, team=self.team, channel=self.channel)
        row = con.execute("SELECT * FROM slack_rooms WHERE team=? AND channel=?",
                          (self.team, self.channel)).fetchone()
        if row:
            store.bind(con, project=row["project"])
        return row

    def lookup(self):
        with transaction() as con:
            return self._room(con)

    def save_contest(self, args, fields):
        """Commit the confirmed brief, the canonical reference and any new room together."""
        from . import video_example
        from datetime import datetime
        from .workflow import KST
        pid, version, due, at, limit, label = args
        if (not isinstance(limit, int) or limit <= 0 or
                label not in {"공식 페이지", "공식 요강 저장본 · 2026.12.07 확인"}):
            raise ValueError("요강을 다시 확인해 주세요.")
        deadline = datetime.fromisoformat(f"{due}T{at}").replace(tzinfo=KST)
        if datetime.now(KST) >= deadline:
            raise ValueError("이미 마감된 요강이에요. 새 공지를 확인해 주세요.")
        ref = video_example.notice_reference(dict(due=due, time=at, limit=limit), label)
        with transaction() as con:
            room = self._room(con)
            if (room["project"] if room else "") != pid:
                raise ValueError("채널의 팀이 바뀌었어요. 기존 팀을 확인하세요.")
            if room:
                if room["creator"] != self.user:
                    raise ValueError("대표만 조건을 저장할 수 있어요.")
            else:
                pid = store.insert_project(con, Brief(title=video_example.TITLE, member_review_required=True))
                con.execute("INSERT INTO slack_rooms VALUES (?,?,?,?,0)", (self.team, self.channel, pid, self.user))
            state = json.loads(store.locked(con, "SELECT state FROM projects WHERE id=?", (pid,))["state"])
            if room and store.brief_version(state) != version:
                raise ValueError(store.REVISION_CONFLICT)
            refs = state["references"]
            if not any(item["id"] == ref["id"] for item in refs):
                if len(refs) >= 30:
                    raise ValueError("이 프로젝트는 자료 30개까지 보관합니다.")
                refs.append(ref)
            merge_brief(state, fields)
            state["brief"]["reference_status"] = "provided"
            store.stamp_state(state)
            con.execute("UPDATE projects SET state=?, revision=revision+1 WHERE id=?",
                        (json.dumps(state, ensure_ascii=False), pid))
        return pid

    def start(self, title="", code=None):
        pid = self._start(title, code)
        # Starting a team turns on conversation memory for the channel; the welcome card says so (#10).
        # Done after the room transaction: SQLite allows one writer at a time.
        from . import slack_conversation
        if not slack_conversation.reading(self.team, self.channel):
            slack_conversation.set_reading(self.team, self.channel, True)
        return pid

    def _start(self, title="", code=None):
        with transaction() as con:
            current = self._room(con)
            if current:
                if code is not None:
                    raise ValueError("이미 시작한 채널이에요. 기존 팀을 덮어쓸 수 없어요.")
                return current["project"]
            if code is None:
                pid = store.insert_project(con, Brief(title=title or "우리 팀 프로젝트", member_review_required=True))
            else:
                store.bind(con, credential=store.digest(code))
                row = store.locked(con, "SELECT project FROM slack_links WHERE hash=? AND channel=? AND expires>?",
                                   (store.digest(code), self.channel, time.time()))
                if not row:
                    raise ValueError("연결 코드가 만료됐거나 채널이 달라요. 빌더에서 새 코드를 요청하세요.")
                pid = row["project"]
                store.bind(con, project=pid)
                con.execute("DELETE FROM slack_links WHERE project=?", (pid,))
            con.execute("INSERT INTO slack_rooms VALUES (?,?,?,?,?)",
                        (self.team, self.channel, pid, self.user, int(code is not None)))
            return pid

    def join(self, pid, value):
        with transaction() as con:
            room = self._room(con)
            if not room or room["project"] != pid:
                raise ValueError("현재 채널의 참여 버튼을 이용해 주세요.")
            existing = con.execute("SELECT actor FROM slack_members WHERE project=? AND uid=?",
                                   (pid, self.user)).fetchone()
            if existing:
                return existing["actor"]
            state = json.loads(store.locked(con, "SELECT state FROM projects WHERE id=?", (pid,))["state"])
            if room["invite_only"]:
                invite = store.locked(con, "SELECT actor FROM credentials WHERE hash=? AND project=? AND kind='invite'",
                                      (store.digest(value), pid))
                if not invite or invite["actor"] not in names(state):
                    raise ValueError("본인에게 발급된 일회용 초대 코드를 확인하세요.")
                actor = invite["actor"]
                con.execute("DELETE FROM credentials WHERE hash=?", (store.digest(value),))
            else:
                if state["draft"] or state["plan"] or state["polls"]:
                    raise ValueError("투표나 분담을 시작한 뒤에는 새 참여자를 추가할 수 없어요.")
                if not re.fullmatch(r"[\w가-힣 .-]{1,20}", value) or not value.strip():
                    raise ValueError("이름은 문자·숫자·공백·점·하이픈으로 20자 안에서 정해 주세요.")
                actor = value.strip()
                members = [*state["brief"]["members"], Member(name=actor)]
                merge_brief(state, Brief(members=members))
                store.stamp_state(state)
                con.execute("UPDATE projects SET state=?,revision=revision+1 WHERE id=?",
                            (json.dumps(state, ensure_ascii=False), pid))
            if con.execute("SELECT 1 FROM slack_members WHERE project=? AND actor=?", (pid, actor)).fetchone():
                raise ValueError("이미 연결된 팀원이에요. 별칭과 초대를 확인하세요.")
            con.execute("INSERT INTO slack_members VALUES (?,?,?)", (pid, self.user, actor))
            return actor

    @contextmanager
    def access(self, pid, *, owner=False):
        """Recheck membership, then grant one local operation. No bearer secret goes to Slack or the LLM."""
        with transaction() as con:
            row = self._room(con)
            if not row or row["project"] != pid:
                raise ValueError("이 채널의 최신 메시지에서 다시 선택해 주세요.")
            if owner:
                if row["creator"] != self.user:
                    raise ValueError("팀을 시작한 대표만 할 수 있어요.")
                key = store.new_key(con, pid, "owner", "대표")
            else:
                item = con.execute("SELECT actor FROM slack_members WHERE project=? AND uid=?",
                                   (pid, self.user)).fetchone()
                if not item:
                    raise ValueError("먼저 ‘참여하기’로 본인을 등록하세요. 대표도 직접 참여해야 해요.")
                key = store.new_key(con, pid, "member", item["actor"])
        try:
            yield key
        finally:
            with closing(store.db()) as con, store.transaction(con):
                store.bind(con, credential=store.digest(key))
                con.execute("DELETE FROM credentials WHERE hash=?", (store.digest(key),))
