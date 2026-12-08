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


def enabled():
    return os.getenv("JOSEONBAE_SLACK_SOCKET") == "1" and all(
        os.getenv(k) for k in ("SLACK_APP_TOKEN", "SLACK_BOT_TOKEN", "SLACK_CHANNEL_ID", "SLACK_TEAM_ID")
    ) and bool(re.fullmatch(r"[CG][A-Z0-9]{8,15}", os.environ["SLACK_CHANNEL_ID"])) and bool(
        re.fullmatch(r"T[A-Z0-9]{8,15}", os.environ["SLACK_TEAM_ID"]))


def setup(con):
    con.executescript("""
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
            channel TEXT NOT NULL, expires REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS slack_receipts (
            hash TEXT PRIMARY KEY, received REAL NOT NULL
        );
    """)


@contextmanager
def transaction():
    with closing(store.db()) as con, con:
        setup(con)
        con.execute("BEGIN IMMEDIATE")
        yield con


def first_delivery(identity):
    with transaction() as con:
        now = time.time()
        con.execute("DELETE FROM slack_receipts WHERE received < ?", (now - 86400,))
        return bool(con.execute("INSERT OR IGNORE INTO slack_receipts VALUES (?,?)",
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
    channel = os.environ["SLACK_CHANNEL_ID"]
    code = secrets.token_urlsafe(18)
    with transaction() as con:
        if con.execute("SELECT 1 FROM slack_rooms WHERE channel=? OR project=?", (channel, pid)).fetchone():
            raise ValueError("이미 연결된 채널 또는 프로젝트예요. 다른 팀으로 덮어쓸 수 없어요.")
        con.execute("INSERT OR REPLACE INTO slack_links VALUES (?,?,?,?)",
                    (pid, store.digest(code), channel, time.time() + 600))
    return {"channel": channel, "link_code": code, "expires_in_minutes": 10,
            "instruction": "대표 본인의 Slack에서 @조선배 연결 → 비공개 입력창에만 입력하세요. 채널에 코드를 게시하지 마세요."}


@dataclass(frozen=True)
class Identity:
    team: str
    channel: str
    user: str

    def _room(self, con):
        return con.execute("SELECT * FROM slack_rooms WHERE team=? AND channel=?",
                           (self.team, self.channel)).fetchone()

    def lookup(self):
        with transaction() as con:
            return self._room(con)

    def start(self, title="", code=None):
        with transaction() as con:
            current = self._room(con)
            if current:
                if code is not None:
                    raise ValueError("이미 시작한 채널이에요. 기존 팀을 덮어쓸 수 없어요.")
                return current["project"]
            if code is None:
                pid = store.insert_project(con, Brief(title=title or "우리 팀 프로젝트", member_review_required=True))
            else:
                row = con.execute("SELECT project FROM slack_links WHERE hash=? AND channel=? AND expires>?",
                                  (store.digest(code), self.channel, time.time())).fetchone()
                if not row:
                    raise ValueError("연결 코드가 만료됐거나 채널이 달라요. 빌더에서 새 코드를 요청하세요.")
                pid = row["project"]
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
            state = json.loads(con.execute("SELECT state FROM projects WHERE id=?", (pid,)).fetchone()[0])
            if room["invite_only"]:
                invite = con.execute("SELECT actor FROM credentials WHERE hash=? AND project=? AND kind='invite'",
                                     (store.digest(value), pid)).fetchone()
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
            with closing(store.db()) as con:
                con.execute("DELETE FROM credentials WHERE hash=?", (store.digest(key),))
