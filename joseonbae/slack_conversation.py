"""Channel conversation memory for Slack teams (#10).

Joseonbae reads the conversation of a channel it was invited to, so a mention can build on what the
team already discussed. Reading and deciding stay separate: the conversation only feeds summaries and
candidate decisions; assignments, dates and approvals are still confirmed with buttons by the people
involved. The team is told when reading starts and any member can turn it off.

Stored per channel: Slack message timestamp, thread, author ID and up to 1,000 characters of text.
At most the latest 300 messages and 14 days are kept. SQLite only; under PostgreSQL this is off.
"""
from __future__ import annotations

from contextlib import closing
import re
import time

from . import store

KEEP_MESSAGES = 300
KEEP_SECONDS = 14 * 86400
MAX_TEXT = 1000
# Normal messages, file shares and thread replies echoed to the channel. Skip edits, joins, bots.
READABLE_SUBTYPES = (None, "file_share", "thread_broadcast")
MISSING_SCOPE = -1
SCOPE_HELP = ("Slack 앱에 대화 읽기 권한(channels:history, groups:history)과 이벤트(message.channels, message.groups)가 없어요. "
              "App Manifest를 갱신하고 Reinstall to Workspace를 해 주세요.")

SCHEMA = """
CREATE TABLE IF NOT EXISTS slack_messages (
    team TEXT NOT NULL, channel TEXT NOT NULL, ts TEXT NOT NULL, thread TEXT, uid TEXT NOT NULL,
    text TEXT NOT NULL, created REAL NOT NULL, PRIMARY KEY(team, channel, ts)
);
CREATE TABLE IF NOT EXISTS slack_summaries (
    team TEXT NOT NULL, channel TEXT NOT NULL, text TEXT NOT NULL, attendees TEXT NOT NULL, created REAL NOT NULL,
    PRIMARY KEY(team, channel)
);
CREATE TABLE IF NOT EXISTS slack_reading (
    team TEXT NOT NULL, channel TEXT NOT NULL, enabled INTEGER NOT NULL, changed REAL NOT NULL,
    PRIMARY KEY(team, channel)
);
"""

NOTICE = ("조선배가 이 채널의 대화를 읽고 정리를 도와요. 정리는 제안일 뿐이고, 담당·기한·확정은 각자 버튼으로 해요. "
          "끄려면 ‘@joseonbae 대화 읽기 끄기’를 보내 주세요.")


def available():
    return store.backend() == "sqlite"


def _db():
    con = store.db()
    con.executescript(SCHEMA)
    return con


def set_reading(team, channel, enabled):
    if not available():
        return
    with closing(_db()) as con, con:
        con.execute("INSERT INTO slack_reading VALUES (?,?,?,?) ON CONFLICT(team,channel) "
                    "DO UPDATE SET enabled=excluded.enabled, changed=excluded.changed",
                    (team, channel, int(bool(enabled)), time.time()))
        if not enabled:
            # Turning reading off also forgets what was already read in this channel.
            con.execute("DELETE FROM slack_messages WHERE team=? AND channel=?", (team, channel))
            con.execute("DELETE FROM slack_summaries WHERE team=? AND channel=?", (team, channel))


def reading(team, channel):
    if not available():
        return False
    with closing(_db()) as con:
        row = con.execute("SELECT enabled FROM slack_reading WHERE team=? AND channel=?", (team, channel)).fetchone()
    return bool(row and row[0])


def readable(event):
    return (event.get("type") == "message" and event.get("subtype") in READABLE_SUBTYPES
            and not event.get("bot_id") and bool(event.get("user")) and bool(event.get("ts")))


def record(team, channel, event, bot_id=None):
    """Store one human channel message if reading is on. Returns True when stored.

    A message that calls the bot is a command answered on its own, not team conversation."""
    if not readable(event) or not reading(team, channel):
        return False
    text = (event.get("text") or "").strip()
    if bot_id and f"<@{bot_id}>" in text:
        return False
    if not text and event.get("files"):
        text = "(파일 공유)"
    if not text:
        return False
    now = time.time()
    with closing(_db()) as con, con:
        con.execute("INSERT INTO slack_messages VALUES (?,?,?,?,?,?,?) ON CONFLICT(team,channel,ts) DO NOTHING",
                    (team, channel, event["ts"], event.get("thread_ts"), event["user"], text[:MAX_TEXT], now))
        con.execute("DELETE FROM slack_messages WHERE team=? AND channel=? AND created < ?",
                    (team, channel, now - KEEP_SECONDS))
        con.execute("""DELETE FROM slack_messages WHERE team=? AND channel=? AND ts NOT IN (
                       SELECT ts FROM slack_messages WHERE team=? AND channel=? ORDER BY CAST(ts AS REAL) DESC LIMIT ?)""",
                    (team, channel, team, channel, KEEP_MESSAGES))
    return True


SUMMARY_SECONDS = 3 * 3600


def save_summary(team, channel, text, conversation):
    """Keep the latest '대화 정리' answer so the minutes form can start from it. It is not a decision."""
    if not reading(team, channel):
        return
    names = list(dict.fromkeys(line.split(":", 1)[0] for line in conversation if ":" in line))
    with closing(_db()) as con, con:
        con.execute("INSERT INTO slack_summaries VALUES (?,?,?,?,?) ON CONFLICT(team,channel) DO UPDATE SET "
                    "text=excluded.text, attendees=excluded.attendees, created=excluded.created",
                    (team, channel, text[:1600], ", ".join(n for n in names if n != "채널 참여자")[:400], time.time()))


def last_summary(team, channel):
    """The summary saved in the last few hours, as minutes-form initial values, or None."""
    if not reading(team, channel):
        return None
    with closing(_db()) as con:
        row = con.execute("SELECT text, attendees, created FROM slack_summaries WHERE team=? AND channel=?",
                          (team, channel)).fetchone()
    if not row or row[2] < time.time() - SUMMARY_SECONDS:
        return None
    notes = "대화 정리에서 가져온 확정 전 제안이에요. 팀이 합의한 것만 남기고 고쳐 저장하세요.\n" + row[0]
    return {"notes": notes[:1800], "attendees": row[1] or None}


def backfill(web, team, channel, bot_id=None, limit=50):
    """Fill a channel whose memory is empty (for example after a restart) from Slack history."""
    if not reading(team, channel):
        return 0
    with closing(_db()) as con:
        if con.execute("SELECT 1 FROM slack_messages WHERE team=? AND channel=? LIMIT 1", (team, channel)).fetchone():
            return 0
    try:
        history = web.conversations_history(channel=channel, limit=limit).get("messages", [])
    except Exception as exc:
        # An app installed before #10 lacks channels:history / groups:history. Say so; other errors pass.
        error = getattr(getattr(exc, "response", None), "get", lambda *_: None)("error")
        return MISSING_SCOPE if error in ("missing_scope", "not_allowed_token_type") else 0
    stored = 0
    for message in reversed(history):
        if message.get("user") != bot_id and record(team, channel, dict(message, type="message"), bot_id):
            stored += 1
    return stored


def recent(team, channel, project=None, limit=40, thread=None, budget=3000):
    """Latest messages, oldest first, with Slack IDs replaced by team aliases."""
    if not reading(team, channel):
        return []
    with closing(_db()) as con:
        if thread:
            rows = con.execute("SELECT uid,text,ts FROM slack_messages WHERE team=? AND channel=? AND (thread=? OR ts=?) "
                               "ORDER BY CAST(ts AS REAL) DESC LIMIT ?", (team, channel, thread, thread, limit)).fetchall()
        else:
            rows = con.execute("SELECT uid,text,ts FROM slack_messages WHERE team=? AND channel=? "
                               "ORDER BY CAST(ts AS REAL) DESC LIMIT ?", (team, channel, limit)).fetchall()
        aliases = {}
        if project:
            aliases = {r[0]: r[1] for r in con.execute(
                "SELECT uid, actor FROM slack_members WHERE project=?", (project,)).fetchall()}
    lines, used = [], 0
    for uid, text, _ in rows:
        name = aliases.get(uid, "채널 참여자")
        body = re.sub(r"<@([UW][A-Z0-9]+)>", lambda m: "@" + aliases.get(m[1], "참여자"), text)
        body = re.sub(r"<(https?://[^>|]+)(?:\|[^>]+)?>", r"\1", body)
        line = f"{name}: {' '.join(body.split())}"
        if used + len(line) > budget:
            break
        lines.append(line)
        used += len(line)
    return list(reversed(lines))
