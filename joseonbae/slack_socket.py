"""One outbound Socket Mode connection in the Builder-hosted MCP process."""
from contextlib import asynccontextmanager
import html
import json
import logging
import os
import random
import re
import time
from threading import Event, Thread

from pydantic import ValidationError
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from slack_sdk.socket_mode import SocketModeClient
from slack_sdk.socket_mode.response import SocketModeResponse

from . import slack_cards as cards, slack_bot as bot, slack_room, slack_facilitation, slack_delivery, store, slack_conversation

LOG = logging.getLogger(__name__)
COMMANDS = {"참여": "join", "현황": "status", "역할": "prefs", "질문": "ask", "목표": "brief",
            "팀 목표": "goal", "팀 기준": "goal", "회의록": "notes", "회의 기록": "minutes", "회의록 작성": "minutes",
            "계획": "outline", "큰 계획": "outline", "일정": "schedule", "분담": "draft", "세부 일정": "schedule",
            "진행": "status", "진행 관리": "status", "브레인스토밍": "ask",
            "자료": "source", "내 할 일": "tasks", "내일정": "tasks",
            "통합 점검": "align", "작업 공유": "align", "내 AI 맥락": "context"}


def decode(req, team, channel, bot_id):
    """Accept only signed-in Slack members of the configured, non-shared channel."""
    body = req.payload
    channels = (channel,) if isinstance(channel, str) else channel
    if body.get("is_ext_shared_channel"):
        return
    if req.type == "events_api":
        ev = body.get("event") or {}
        channel = ev.get("channel")
        if (body.get("is_ext_shared_channel") or body.get("team_id") != team
                or ev.get("team", team) != team or channel not in channels
                or not body.get("event_id")):
            return
        if ev.get("type") == "member_joined_channel" and ev.get("user") == bot_id:
            inviter=ev.get("inviter","")
            if not re.fullmatch(r"[UW][A-Z0-9]{8,15}",inviter or "") or inviter==bot_id:
                inviter=None
            return (slack_room.Identity(team,channel,inviter or bot_id), f"{team}:{channel}:{body['event_id']}",
                    ("invited",[],{"inviter":inviter}))
        if ev.get("type") == "message":
            # Plain channel messages are kept as conversation memory when the team allows it (#10).
            # A mention also arrives as a message event; that copy is what gets stored.
            if ev.get("channel_type") == "im" or not slack_conversation.readable(ev):
                return
            user = ev["user"]
            message_id = body["event_id"]
            data = ("observe", [], {"event": ev})
            if user and user != bot_id and re.fullmatch(r"[UW][A-Z0-9]{8,15}", user):
                return slack_room.Identity(team, channel, user), f"{team}:{channel}:{message_id}", data
            return
        if ev.get("type") != "app_mention" or ev.get("bot_id") or ev.get("subtype") not in (None,"file_share"):
            return
        text = ev.get("text", "")
        mention = f"<@{bot_id}>"
        if mention not in text:
            return
        user = ev.get("user")
        command = html.unescape(text.replace(mention, "", 1)).strip()
        # Slack's list mode puts a bullet before the mention ("• @조선배 대화 정리"); it is not part of the command.
        command = re.sub(r"^[•◦▪‣·*\-\s]+", "", command)
        message_id = body["event_id"]
        data = ("mention", [], {"value": command})
        if ev.get("files") and command in ("","자료","자료 공유","자료 등록"):
            data = ("mention",[],{"value":"첨부 자료","files":[f.get("id") for f in ev["files"] if isinstance(f,dict)]})
    elif req.type == "interactive":
        actor = body.get("user") or {}
        user = actor.get("id")
        if (body.get("team") or {}).get("id") != team or actor.get("team_id", team) != team:
            return
        if body["type"] == "block_actions":
            channel = (body.get("channel") or {}).get("id")
            item = body["actions"][0]
            if item.get("action_id")=="jb_alternative_date" and channel in channels:
                block = re.fullmatch(r"jb-date:([a-f0-9]{14}):([a-f0-9]{12})",item.get("block_id",""))
                selected = item.get("selected_date","")
                if not block or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",selected) or not re.fullmatch(r"[UW][A-Z0-9]{8,15}",user or "") or user==bot_id:
                    return
                return (slack_room.Identity(team,channel,user),f"{team}:{channel}:{user}:{item['action_ts']}:date",
                        ("alternate",[block[1],block[2],selected],None))
            match = re.fullmatch(r"jb_([a-z]+)_\d+", item["action_id"])
            if not match:
                return
            args = json.loads(item["value"])
            if match[1] == "dmreply":
                if not isinstance(args,list) or len(args)!=5 or args[0] not in channels or not re.fullmatch(r"D[A-Z0-9]{8,15}",channel or ""):
                    return
                direct, channel = channel, args[0]
                data = ("dmreply",args[1:],{"direct":direct})
            else:
                if channel not in channels:
                    return
                data = (match[1],args,None)
            message_id = f"{user}:{item['action_ts']}:{item['action_id']}"
        elif body["type"] == "view_submission":
            view = body["view"]
            if not view.get("callback_id", "").startswith("jb_"):
                return
            target, *args = json.loads(view["private_metadata"])
            if target not in channels:
                return
            channel = target
            values = {}
            for name, field in view["state"]["values"].items():
                entry=field["entry"]
                if entry.get("type")=="file_input":
                    values[name]=[f.get("id") if isinstance(f,dict) else f for f in (entry.get("files") or [])]
                else:
                    values[name]=(entry.get("value") or entry.get("selected_date") or entry.get("selected_time")
                                  or (entry.get("selected_option") or {}).get("value") or "").strip()
            source = view["state"]["values"].get("sources", {}).get("entry", {})
            if source.get("type") == "multi_static_select":
                values["sources"] = ", ".join(o["value"] for o in source.get("selected_options") or []) or "없음"
            data = (view["callback_id"][3:], args, values)
            message_id = view["id"] + ":" + user
        else:
            return
    else:
        return
    if user and user != bot_id and re.fullmatch(r"[UW][A-Z0-9]{8,15}", user):
        return slack_room.Identity(team, channel, user), f"{team}:{channel}:{message_id}", data


class Listener:
    def __init__(self, api, team, channel, bot_id):
        self.api, self.team, self.channel, self.bot_id = api, team, channel, bot_id
        self._local = {}  # channel -> (is a local, joined channel, expiry) for conversation messages

    def _local_channel(self, web, channel, observe):
        # Every chat message would otherwise call conversations.info. Cache it for plain messages only.
        if observe:
            hit = self._local.get(channel)
            if hit and hit[1] > time.monotonic():
                return hit[0]
        ok = slack_delivery.local_channel(web, channel, self.bot_id)
        if observe:
            if len(self._local) > 500:
                self._local.clear()
            self._local[channel] = (ok, time.monotonic() + 600)
        return ok

    def __call__(self, client, req):
        # Slack expects an ACK within 3 seconds, before DB, Agent or Web API work.
        client.send_socket_mode_response(SocketModeResponse(envelope_id=req.envelope_id))
        try:
            team = (req.payload.get("team") or {}).get("id") if req.type == "interactive" else req.payload.get("team_id")
            if team == self.team:
                web = client.web_client
                incoming = decode(req, self.team, self.channel, self.bot_id)
            elif team and os.getenv("JOSEONBAE_SLACK_OAUTH") == "1":
                from .slack_oauth import route
                resolved = route(req, team, decode)
                if not resolved:
                    return
                web, incoming = resolved
            else:
                return
            if not incoming:
                return
            who, message_id, data = incoming
            observe = data[0] == "observe"
            if observe and not slack_conversation.reading(who.team, who.channel):
                return
            if (team == self.team and isinstance(self.channel, slack_room.InvitedChannels)
                    and not self._local_channel(web, who.channel, observe)):
                return
            if not slack_room.first_delivery(message_id):
                return
            if data[0] == "observe":
                slack_conversation.record(who.team, who.channel, data[2]["event"], self.bot_id)
                return
            # Answer a mention inside a thread in that thread.
            thread = (req.payload.get("event") or {}).get("thread_ts") if req.type == "events_api" else None
            if data[0] == "dmreply":
                reply = slack_facilitation.dm_reply(who,data[1],data[2]["direct"])
                if reply:
                    web.chat_postMessage(channel=data[2]["direct"],text=reply,parse="none",mrkdwn=False)
                return
            try:
                response = self.respond(web, who, req.payload.get("trigger_id"), *data)
            except ValidationError:
                response = (cards.card("입력 확인", "중복되는 이름, 분량과 날짜를 확인하고 다시 입력해 주세요."), True)
            except ValueError as exc:
                response = (cards.card("확인할 내용", str(exc)), True)
            if not response:
                return
            content, private = response
            def send(message):
                if thread:
                    message = dict(message, thread_ts=thread)
                if private:
                    return web.chat_postEphemeral(channel=who.channel, user=who.user, parse="none", **message)
                return web.chat_postMessage(channel=who.channel, mrkdwn=False, parse="none",
                                            unfurl_links=False, unfurl_media=False, **message)
            try:
                send(content)
            except SlackApiError as exc:
                # Retry only a definite schema rejection. No retry on network ambiguity.
                if (exc.response.get("error") not in {"invalid_blocks", "invalid_blocks_format", "invalid_attachments"}
                        or not any(b["type"] == "table" for b in content["blocks"])):
                    raise
                send(cards.fallback_blocks(content))
        except Exception as exc:
            # Never log user payloads, token-bearing response URLs or retry uncertain writes.
            LOG.warning("Slack event could not be completed (%s)", type(exc).__name__)

    def respond(self, web, who, trigger, op, args, values):
        if who.team != self.team and (op == "link" or (op == "mention" and values["value"].split(" ", 1)[0] == "연결")):
            raise ValueError("이 워크스페이스에서는 ‘시작 팀 이름’으로 별도 팀을 만들어 주세요.")
        if op == "practice":
            if len(args) != 1 or args[0] not in ("start", "workload", "files", "outline", "roles", "week",
                                                "progress", "delay", "done"):
                raise ValueError("새 연습 카드에서 선택해 주세요.")
            return bot.practice(args[0]), True
        if op == "mention":
            cmd = values["value"]
            word, _, rest = cmd.partition(" ")
            rest = rest.strip()
            if word == "연습":
                if rest:
                    return bot.practice("consult", rest, who), True
                bot.clear_practice(who)
                return bot.practice(), False
        room = who.lookup()
        if op == "minilink" or (op == "mention" and cmd in ("팀 코드", "개인 메모리 연결", "미니앱", "팀 연결 관리")):
            from .slack_team_codes import panel
            return panel(who, room, "button" if op == "minilink" else "menu", args), True
        if op in slack_facilitation.OPS:
            return slack_facilitation.handle(web,who,trigger,room,op,args,values)
        if op == "personal":
            return bot.personal_card(who, room, args), True
        if op == "contest":
            if values is None:
                web.views_open(trigger_id=trigger, view=bot.contest_form(who, room, args))
                return
            fields = bot.brief_fields(values)
            pid = who.save_contest(args, fields)
            return cards.card("영상팀 조건을 저장했어요",
                              f"{fields.purpose}\n{fields.start_date} ~ {fields.due_date} · {fields.submission_format}\n"
                              "참여하지 않은 분은 각자 별칭을 등록해 주세요. 웹툰 첫 장면에는 어떤 팀플 문제를 담아 볼까요?",
                              [("참여하기", "join", pid), ("첫 질문 열기", "ask", pid), ("큰 계획", "outline", pid)]), False
        if op == "mention":
            if cmd in ("개인 AI", "내 AI", "Claude", "ChatGPT", "내 의견"):
                return bot.personal_card(who, room), True
            if cmd == "알림":
                if room:
                    return slack_facilitation.handle(web,who,trigger,room,"dmprefs",[room["project"]],None)
                return cards.card("내 알림 설정", "팀 일정 메시지에서 더보기 → 나중에 알림을 선택하고 시각을 정하세요. "
                                  "메뉴가 없으면 기기 캘린더를 사용하세요. 지금 등록된 알림은 없어요."), True
            if cmd in ("대화 읽기 끄기", "대화 읽기 중지"):
                slack_conversation.set_reading(who.team, who.channel, False)
                return cards.card("대화 읽기를 껐어요", "이 채널에서 읽어 둔 대화도 지웠어요. 멘션한 메시지만 읽어요. "
                                  "다시 켜려면 팀 대표가 ‘@joseonbae 대화 읽기 켜기’를 보내 주세요."), False
            if cmd == "대화 읽기 켜기":
                if not room or room["creator"] != who.user:
                    raise ValueError("팀 대표가 켤 수 있어요. 팀을 먼저 시작해 주세요.")
                slack_conversation.set_reading(who.team, who.channel, True)
                return cards.card("대화 읽기를 켰어요", slack_conversation.NOTICE), False
            if not cmd and not room:
                return cards.start_here(), True
            if not cmd or cmd in ("도움", "도움말"):
                return cards.card("조선배 사용법", bot.HELP), True
            if bot.contest_url(rest if word == "자료" else cmd):
                return bot.contest_preview(who, room), True
            if word not in ("자료", "질문", "시작") and bot.access_question(cmd):
                return cards.card("조선배 시작 방법", bot.access_guide(), [("혼자 연습하기", "practice", "start")]), True
            if word == "시작":
                if len(rest) > 120:
                    raise ValueError("프로젝트 이름만 120자 안으로 적어 주세요.")
                pid = who.start(rest)
                return cards.welcome(pid, bool(who.lookup()["invite_only"])), False
            if word == "연결":
                if rest:
                    raise ValueError("채널에 적힌 코드는 사용하지 마세요. 새 코드를 받고 ‘연결’만 입력하세요.")
                if room:
                    raise ValueError("이미 연결된 팀이 있어요.")
                if who.team != os.environ.get("SLACK_TEAM_ID") or who.channel != os.environ.get("SLACK_CHANNEL_ID"):
                    raise ValueError("기존 빌더 팀 연결은 기본 채널에서만 가능해요. 여기서는 ‘시작 팀 이름’으로 새 팀을 열 수 있어요.")
                return cards.card("빌더 프로젝트 이어가기", "대표만 눌러 주세요. 연결 후 이 채널에서 팀의 질문과 일정, "
                                  "역할이 보일 수 있어요.", [("연결 코드 입력", "link")]), True
            if not room:
                return cards.start_here(), True
            pid = room["project"]
            if cmd in ("팀 일정","회의 일정","팀 스케줄","일정 제안","진행 정리","자료 받기","자료 접수","자료","첨부 자료"):
                flow = "agenda" if cmd in ("팀 일정","회의 일정","팀 스케줄","일정 제안") else "intake"
                if cmd=="첨부 자료" and values.get("files"):
                    return slack_facilitation.handle(web,who,trigger,room,"upload",[pid],values)
                return slack_facilitation.handle(web,who,trigger,room,flow,[pid],None)
            op = COMMANDS.get(cmd, COMMANDS.get(word, "consult") if word in ("질문", "자료") else "consult")
            args = [pid]
            if op == "consult":
                values = {"value": cmd}
            elif op == "source" or (op == "ask" and rest):
                values = {"value": rest}
            elif op in bot.FORM_ACTIONS:
                label = {"join": "참여하기", "ask": "질문 열기", "prefs": "내 역할", "brief": "목표와 기간", "minutes": "회의록 작성"}[op]
                return cards.card(label, "아래 버튼을 누르면 입력창이 열려요.", [(label, op, pid)]), True
            else:
                values = None
        if op == "link" and values is not None:
            return cards.welcome(who.start(code=values["value"]), True), False
        if op in bot.FORM_ACTIONS and values is None:
            initial = None
            if op != "link":
                if not room or not args or args[0] != room["project"]:
                    raise ValueError("현재 채널의 최신 버튼을 이용하세요.")
                if op == "join" and room["invite_only"]:
                    op = "invite"
                if op == "prefs":
                    with who.access(args[0]) as key, store.room(key) as member:
                        initial = member.state.get("preferences", {}).get(member.actor, {})
                if op in bot.OWNER_ACTIONS and room["creator"] != who.user:
                    raise ValueError("대표만 열 수 있어요.")
                if op == "minutes":
                    with who.access(args[0], owner=True) as key:
                        args = [args[0], store.view(key)["revision"]]
                    # Opened after '대화 정리': start from that proposal; the owner edits and saves (#10).
                    initial = slack_conversation.last_summary(who.team, who.channel)
                if op == "brief":
                    with who.access(args[0], owner=True) as key:
                        v = store.view(key)
                        args = [args[0], v["brief_version"]]
                        initial = v["brief"]
                if op in ("share", "counter"):
                    with who.access(args[0]) as key:
                        data = self.api.read_team_context(key)
                        initial = bot.alignment_form(op, args, data)
            web.views_open(trigger_id=trigger, view=cards.modal(op, who.channel, args, initial))
            return
        if not room:
            raise ValueError("팀을 먼저 열어 주세요.")
        return bot.action(self.api, who, room, op, args, values, web=web, bot_id=self.bot_id)


class Runtime:
    def __init__(self, api):
        self.api = api
        self.client = None
        self.stage = "not_started"
        self.stop = Event()
        self.connections = None  # num_connections from Slack's latest Socket Mode hello

    def connected(self):
        return bool(self.client and self.client.is_connected() and self.stage == "socket_started")

    def _watch_hello(self, said_hello):
        """Track how many Socket Mode connections Slack counts for this app.

        Each instance keeps its own SQLite file, so two instances on one Slack app split a team's
        records and both send reminders. Slack reports the live connection count in every hello.
        """
        def listener(client, message, raw):
            count = message.get("num_connections")
            if message.get("type") != "hello" or not isinstance(count, int):
                return
            self.connections = count
            # When Slack refreshes a connection the new one opens before the old closes, so a single
            # instance briefly counts 2. More than that after the first hello means another listener.
            if said_hello.is_set() and count > 2:
                LOG.warning("Slack reports %d Socket Mode connections for this app. "
                            "Another Joseonbae instance may be running; keep one instance per Slack app.", count)
            said_hello.set()
        return listener

    def serve(self):
        # The SDK handles reconnects once a socket is established. Retry initial failures separately.
        while not self.stop.is_set():
            try:
                self.stage = "storage_check"
                if store.backend() == "postgres" or os.getenv("JOSEONBAE_REQUIRE_EXISTING_DB") == "1":
                    store.db().close()
                self.stage = "bot_auth"
                web = WebClient(token=os.environ["SLACK_BOT_TOKEN"], timeout=6, retry_handlers=[])
                info = web.auth_test()
                team = info["team_id"]
                if team != os.environ["SLACK_TEAM_ID"]:
                    self.stage = "workspace_mismatch"
                    LOG.error("Slack workspace mismatch. Socket Mode disabled.")
                    return
                self.stage = "socket_connect"
                self.client = SocketModeClient(app_token=os.environ["SLACK_APP_TOKEN"], web_client=web)
                said_hello = Event()
                self.client.message_listeners.append(self._watch_hello(said_hello))
                self.client.connect()
                # Listen for events only when no other instance holds this app. A new release that
                # overlaps the old one waits here and takes over once the old connection closes.
                if said_hello.wait(10) and self.connections > 1:
                    self.stage = "other_instance_connected"
                    LOG.warning("Slack already has %d connection(s) for this app. Not listening; "
                                "retrying later. Keep one instance per Slack app.", self.connections - 1)
                    self.client.close()
                    self.client = None
                    self.stop.wait(random.uniform(20, 60))
                    continue
                channels = slack_room.allowed_channels(os.getenv("SLACK_CHANNEL_ID"))
                listener = Listener(self.api, team, channels, info["user_id"])
                self.client.socket_mode_request_listeners.append(listener)
                self.stage = "socket_started"
                while not self.stop.is_set():
                    try:
                        slack_delivery.tick(web, team, channels, primary_bot=info["user_id"])
                    except Exception as exc:
                        LOG.warning("Slack scheduler unavailable (%s)", type(exc).__name__)
                    self.stop.wait(15)
            except Exception as exc:
                self.stage += "_failed"
                LOG.warning("Slack initial connection failed (%s)", type(exc).__name__)
            finally:
                if self.client:
                    self.client.close()
                    self.client = None
            self.stop.wait(30)

    def lifespan(self, upstream):
        @asynccontextmanager
        async def wrapped(app):
            async with upstream(app) as state:
                worker = None
                if slack_room.enabled():
                    self.stop.clear()
                    worker = Thread(target=self.serve, name="joseonbae-slack", daemon=True)
                    worker.start()
                try:
                    yield state
                finally:
                    if worker:
                        self.stop.set()
                        worker.join(timeout=2)
        return wrapped
