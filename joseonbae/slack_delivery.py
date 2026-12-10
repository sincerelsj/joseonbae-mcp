"""Deliver due, agreed Slack events from the same store used to record responses."""

from datetime import datetime, timedelta
import json
import logging
import math
import os

from slack_sdk.errors import SlackApiError

from . import slack_agenda as agenda, slack_cards as cards, slack_room, store

LOG = logging.getLogger(__name__)


def due_rooms(now):
    with slack_room.transaction() as con:
        if store.backend() == "postgres":
            rows = con.execute("SELECT team,channel FROM slack_due_channels LIMIT 40").fetchall()
        else:
            rows = con.execute(
                """SELECT team,channel FROM slack_agenda_rooms WHERE wake<=?
                                ORDER BY wake LIMIT 40""",
                (now.timestamp(),),
            ).fetchall()
        return [(r["team"], r["channel"]) for r in rows]


def update(team, channel, work):
    with slack_room.transaction() as con:
        store.bind(con, team=team, channel=channel)
        row = con.execute(
            "SELECT project FROM slack_rooms WHERE team=? AND channel=?", (team, channel)
        ).fetchone()
        if not row:
            con.execute(
                "UPDATE slack_agenda_rooms SET wake=NULL WHERE team=? AND channel=?", (team, channel)
            )
            return
        pid = row["project"]
        store.bind(con, project=pid)
        raw = store.locked(con, "SELECT state FROM projects WHERE id=?", (pid,))["state"]
        state = json.loads(raw)
        result = work(pid, state)
        new = json.dumps(state, ensure_ascii=False)
        if raw != new:
            # Only delivery bookkeeping changes here. Do not invalidate the team's open editing forms.
            con.execute("UPDATE projects SET state=? WHERE id=?", (new, pid))
        agenda.set_wakeup(con, team, channel, state)
        return result


def claim(team, channel, now):
    def choose(pid, state):
        for item in state.get("facilitation", {}).get("sessions", {}).values():
            for i, job in enumerate(item["jobs"]):
                if job["state"] != "pending" or job["at"] > now.timestamp():
                    continue
                if not agenda.eligible(state, item, job, now):
                    job["state"] = "skipped"
                    continue
                if job["uid"] and (now.hour >= 21 or now.hour < 9):
                    morning = (now + timedelta(days=int(now.hour >= 21))).replace(
                        hour=9, minute=0, second=0, microsecond=0
                    )
                    job["at"] = morning.timestamp()
                    if job["at"] >= job["until"]:
                        job["state"] = "skipped"
                    continue
                # A process crash after reserving must never send a second, possibly duplicate DM.
                job["state"] = "uncertain"
                return pid, item, i

    return update(team, channel, choose)


def finish(team, channel, sid, index, status, now, delay=None):
    def mark(pid, state):
        item = state["facilitation"]["sessions"][sid]
        job = item["jobs"][index]
        if job["state"] == "uncertain":
            job["state"] = status
            if delay is not None:
                job["at"] = now.timestamp() + delay
                if job["at"] >= job["until"]:
                    job["state"] = "skipped"

    update(team, channel, mark)


def local_channel(web, channel, bot_id=None):
    info = web.conversations_info(channel=channel)["channel"]
    return (
        info.get("id") == channel
        and info.get("is_shared") is False
        and not any(info.get(k) for k in ("is_im", "is_mpim", "is_archived", "is_ext_shared", "is_pending_ext_shared"))
        and (info.get("is_member") is True or (
            "is_member" not in info and info.get("is_private") and bot_id and still_member(web, channel, bot_id)
        ))
    )


def still_member(web, channel, uid):
    cursor = ""
    for _ in range(10):
        res = web.conversations_members(channel=channel, limit=200, cursor=cursor)
        if uid in res["members"]:
            return True
        cursor = (res.get("response_metadata") or {}).get("next_cursor")
        if not cursor:
            return False
    return False


def allowed_now(team, channel, pid, sid, index, now, direct=None):
    def check(current_pid, state):
        if current_pid != pid:
            return False
        item = state.get("facilitation", {}).get("sessions", {}).get(sid)
        if not item or index >= len(item["jobs"]):
            return False
        job = item["jobs"][index]
        if job["state"] != "uncertain" or not agenda.eligible(state, item, job, now):
            return False
        if direct:
            job["direct"] = direct
        return True

    return update(team, channel, check)


def notify(web, team, channel, pid, item, i, now):
    job = item["jobs"][i]
    kind, uid = job["kind"], job["uid"]
    destination = channel
    if uid:
        if not still_member(web, channel, uid):
            return "skipped"
        destination = web.conversations_open(users=uid)["channel"]["id"]
        if not destination.startswith("D"):
            return "failed"
        message = (
            f"‘{item['title']}’ 일정에 아직 응답이 없어요. 시간이 맞나요? 팀 채널의 ‘팀 일정’에서 동의하거나 다른 시간을 요청할 수 있어요."
            if kind == "reply"
            else f"‘{item['title']}’의 예정 시간이 지났어요. 이미 마쳤다면 팀 일정에서 완료를 눌러 주세요. "
            "도움이나 새 시간이 필요하면 팀에 공유할 내용만 골라 알려 주세요."
        )
        reference = (channel, pid, item["id"], i)
        content = cards.card(
            "조선배 · 개인 확인",
            message + "\n지금 상황만 알려줘도 괜찮아요. 아래 답은 이 DM에만 표시돼요.",
            [
                ("확인했어요", "dmreply", *reference, "seen"),
                ("도움이 필요해요", "dmreply", *reference, "help"),
                ("개인 확인 DM 끄기", "dmreply", *reference, "off"),
            ],
        )
    else:
        start, end = (datetime.fromisoformat(item[k]) for k in ("start", "end"))
        if kind == "start":
            body = f"{start:%H:%M}~{end:%H:%M} · 오늘 정할 한 가지를 먼저 확인해 주세요."
            buttons = [("팀 일정", "slotview", pid, item["id"]), ("의견 모으기", "ask", pid)]
        elif kind == "warning":
            left = max(1, math.ceil((end - now).total_seconds() / 60))
            body = f"종료까지 {left}분 남았어요. 결정과 남은 일, 담당자를 정리해 주세요."
            buttons = [("팀 일정", "slotview", pid, item["id"])]
        else:
            body = "예정 시간이 끝났어요. 마친 일과 다음 확인 사항을 남겨 주세요."
            buttons = (
                [("내 업무 완료", "slotdone", pid, item["id"])]
                if item["assignee"]
                else [("회의록 작성", "minutes", pid)]
            )
        content = cards.card(item["title"], body, buttons)
    if not allowed_now(team, channel, pid, item["id"], i, now, destination if uid else None):
        return "skipped"
    web.chat_postMessage(
        channel=destination, parse="none", mrkdwn=False, unfurl_links=False, unfurl_media=False, **content
    )
    return "sent"


def tick(primary_web, primary_team, channels, now=None, primary_bot=None):
    for team, channel in due_rooms(now or agenda.clock()):
        for _ in range(24):
            at = now or agenda.clock()
            claimed = claim(team, channel, at)
            if not claimed:
                break
            pid, item, index = claimed
            delay = None
            try:
                if team == primary_team:
                    web = primary_web if channel in channels else None
                else:
                    from .slack_oauth import installed_web

                    web = (
                        installed_web(team, channel) if os.getenv("JOSEONBAE_SLACK_OAUTH") == "1" else None
                    )
                status = (
                    notify(web, team, channel, pid, item, index, at)
                    if web and local_channel(web, channel, primary_bot if team == primary_team else None)
                    else "skipped"
                )
            except SlackApiError as exc:
                if exc.response.status_code == 429:
                    delay = max(1, int(exc.response.headers.get("Retry-After", 60)))
                    status = "pending"
                else:
                    status = "failed" if exc.response.status_code < 500 else "uncertain"
            except Exception as exc:
                LOG.warning("Slack reminder delivery unconfirmed (%s)", type(exc).__name__)
                status = "uncertain"
            finish(team, channel, item["id"], index, status, at, delay)
