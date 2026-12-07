"""One team, one configured channel. Only a previewed plan summary can leave."""
import hashlib
import json
import os
import re
import secrets
import time

import httpx

from .store import digest, room
from .workflow import stable_id


def channel_for(pid):
    channel = os.getenv("SLACK_CHANNEL_ID", "")
    if (os.getenv("SLACK_TEAM_PROJECT") == pid and os.getenv("SLACK_BOT_TOKEN")
            and re.fullmatch(r"[CG][A-Z0-9]{8,15}", channel)):
        return channel
    return ""


def summary(state):
    plan = state["plan"]
    if not plan or state["draft"] or plan.get("inputs_id") != stable_id([state["brief"], state["topic"]]):
        raise ValueError("최신 분담안을 승인한 뒤 공지를 준비해 주세요.")
    tasks = sorted((t for t in plan["tasks"] if t["status"] != "완료"), key=lambda t: t["due"])
    b = state["brief"]
    rows = [f"[팀 일정] {b['title'][:100]}", f"제출 {b['due_date']} · 완료 {len(plan['tasks']) - len(tasks)}/{len(plan['tasks'])}"]
    if plan.get("presentation_date"):
        rows.append("발표 " + plan["presentation_date"])
    rows.extend(f"{t['due']}  {t['owner']} · {t['title']} ({t['status']})" for t in tasks[:8])
    if len(tasks) > 8:
        rows.append(f"외 {len(tasks)-8}건은 팀 계획에서 확인해 주세요.")
    if not tasks:
        rows.append("남은 업무가 없습니다. 최종 제출 여부를 확인해 주세요.")
    # Never pass Slack control strings, active links or pasted credentials through.
    body = "\n".join(" ".join(row.split()) for row in rows)
    body = re.sub(r"https?://\S+|[\w.+-]+@[\w.-]+|[a-zA-Z0-9_-]{30,}", "[가림]", body, flags=re.I)
    return body.translate(str.maketrans({"@": "＠", "<": "〈", ">": "〉"}))


def payload(r):
    channel = channel_for(r.pid)
    if not channel:
        raise ValueError("이 팀에 설정된 Slack 채널이 없습니다. 공지 초안을 복사해서 공유할 수 있습니다.")
    body = summary(r.state)
    target = [r.pid, channel, r.state["plan"]["id"], body]
    fingerprint = hashlib.sha256(json.dumps(target, ensure_ascii=False).encode()).hexdigest()
    return channel, body, fingerprint


def preview(key):
    token = secrets.token_urlsafe(24)
    with room(key, write=True) as r:
        r.owner()
        channel, text, fingerprint = payload(r)
        status = r.state.get("slack_posts", {}).get(fingerprint, {}).get("status")
        if status:
            return {"channel": channel, "text": text, "status": status}
        r.state["slack_preview"] = {"hash": digest(token), "fingerprint": fingerprint,
                                   "expires": time.time() + 600, "revision": r.revision + 1}
        return {"channel": channel, "text": text, "status": "preview", "confirmation": token}


def publish(key, confirmation):
    with room(key, write=True) as r:
        r.owner()
        channel, text, fingerprint = payload(r)
        entry = r.state.get("slack_preview") or {}
        if (not secrets.compare_digest(entry.get("hash", ""), digest(confirmation))
                or entry.get("fingerprint") != fingerprint or entry.get("revision") != r.revision
                or entry.get("expires", 0) <= time.time()):
            raise ValueError("공지 내용이 바뀌었거나 확인이 만료됐습니다. 다시 미리 보세요.")
        r.state.pop("slack_preview")
        posts = r.state.setdefault("slack_posts", {})
        if fingerprint in posts:
            raise ValueError("같은 공지의 전송 기록을 확인해 주세요.")
        posts[fingerprint] = {"status": "uncertain"}
        token = os.environ["SLACK_BOT_TOKEN"]
    # Reserve before making the request. After a timeout never replay the same post.
    status = "uncertain"
    try:
        response = httpx.post("https://slack.com/api/chat.postMessage",
            headers={"Authorization": "Bearer " + token}, timeout=10, follow_redirects=False,
            json={"channel": channel, "text": text, "mrkdwn": False, "parse": "none",
                  "unfurl_links": False, "unfurl_media": False,
                  "blocks": [{"type": "section", "text": {"type": "plain_text", "text": text, "emoji": False}}]})
        if response.status_code in (400, 401, 403, 404, 429):
            status = "rejected"
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict):
            if data.get("ok") is False:
                status = "rejected"
            elif data.get("ok") is True and data.get("channel") == channel and data.get("ts"):
                status = "sent"
    except (httpx.HTTPError, ValueError):
        pass
    with room(key, write=True) as r:
        if status == "rejected":
            r.state["slack_posts"].pop(fingerprint, None)
        else:
            r.state["slack_posts"][fingerprint] = {"status": status}
    if status == "rejected":
        raise ValueError("Slack이 요청을 거절했습니다. 앱 초대와 chat:write 권한, 전송 한도를 확인해 주세요.")
    if status != "sent":
        raise ValueError("Slack 전송 여부가 불확실합니다. 중복 전송을 막았으니 채널을 확인해 주세요.")
