"""Optional Slack pilot. Disabled by default, separate from the original workspace's credentials."""
import hmac
import json
import os
import re
import secrets
from urllib.parse import urlencode, urlsplit

from cryptography.fernet import Fernet, InvalidToken
import httpx
from slack_sdk import WebClient
from starlette.responses import PlainTextResponse, RedirectResponse

from . import slack_room, store

SCOPES = ("app_mentions:read", "chat:write", "channels:read", "groups:read", "files:read", "im:write")
COOKIE = "__Host-jb-slack-install"
HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
           "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'"}
TEAM = re.compile(r"T[A-Z0-9]{8,15}")
USER = re.compile(r"[UW][A-Z0-9]{8,15}")
CHANNEL = re.compile(r"[CG][A-Z0-9]{8,15}")


def enabled():
    return os.getenv("JOSEONBAE_SLACK_OAUTH") == "1"


def settings():
    if not enabled() or not slack_room.enabled() or not os.getenv("JOSEONBAE_API_KEY"):
        raise ValueError("설치 경로가 비활성 상태입니다.")
    origin = os.environ["JOSEONBAE_PUBLIC_ORIGIN"].rstrip("/")
    parsed = urlsplit(origin)
    # The pilot uses one atomic, masked Slack configuration. Never put this in Agent inputs.
    config = json.loads(os.environ["SLACK_OAUTH_CONFIG"])
    if not isinstance(config, dict) or any(not isinstance(v, str) or not v for v in config.values()):
        raise ValueError("Slack 설치 설정을 확인하세요.")
    app, client = config["app_id"], config["client_id"]
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or
            parsed.query or parsed.fragment or parsed.path or not re.fullmatch(r"A[A-Z0-9]{8,15}", app) or
            not re.fullmatch(r"[0-9]+\.[0-9]+", client)):
        raise ValueError("Slack 설치 설정을 확인하세요.")
    return app, client, origin + "/slack/oauth/callback", Fernet(config["encryption_key"]), config["client_secret"]


def _reply(text, status):
    reply = PlainTextResponse(text, status_code=status, headers=HEADERS)
    reply.delete_cookie(COOKIE, secure=True, httponly=True, samesite="lax", path="/")
    return reply


def install():
    try:
        app, client, callback_url, cipher, _ = settings()
        state = secrets.token_urlsafe(32)
        query = urlencode(dict(client_id=client, scope=",".join(SCOPES), redirect_uri=callback_url, state=state))
        reply = RedirectResponse("https://slack.com/oauth/v2/authorize?" + query, status_code=302, headers=HEADERS)
        binding = cipher.encrypt(f"login|{app}|{state}".encode()).decode()
        reply.set_cookie(COOKIE, binding, secure=True, httponly=True, samesite="lax", path="/", max_age=600)
        return reply
    except (KeyError, ValueError, RuntimeError):
        return _reply("설치 경로를 준비 중입니다.", 404)


def callback(request):
    if not enabled():
        return _reply("설치 경로를 준비 중입니다.", 404)
    try:
        app, client, callback_url, cipher, secret = settings()
        state = request.query_params.get("state", "")
        code = request.query_params.get("code", "")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", state) or not code or len(code)>512:
            raise ValueError()
        signed = cipher.decrypt(request.cookies.get(COOKIE, "").encode(), ttl=600)
        if (not hmac.compare_digest(signed, f"login|{app}|{state}".encode()) or
                not slack_room.first_delivery("oauth:" + app + ":" + state)):
            raise ValueError()
        res = httpx.post("https://slack.com/api/oauth.v2.access", timeout=7, follow_redirects=False,
                         auth=(client, secret),
                         data={"code":code, "redirect_uri":callback_url})
        res.raise_for_status()
        info = res.json()
        if (not info.get("ok") or info.get("app_id") != app or info.get("is_enterprise_install") or
                info.get("token_type") != "bot" or info.get("refresh_token") or
                not set(SCOPES) <= set(info.get("scope", "").split(","))):
            raise ValueError()
        team, installer, bot = info["team"]["id"], info["authed_user"]["id"], info["bot_user_id"]
        token = info["access_token"]
        if (not TEAM.fullmatch(team) or not USER.fullmatch(installer) or not USER.fullmatch(bot)
                or not token.startswith("xoxb-") or team == os.environ["SLACK_TEAM_ID"]):
            raise ValueError()
        sealed = cipher.encrypt(json.dumps([app, team, bot, token]).encode()).decode()
        with slack_room.transaction() as con:
            store.bind(con, team=team)
            result = con.execute("""INSERT INTO slack_installations VALUES (?,?,?,?,?,'[]')
                       ON CONFLICT(app,team) DO UPDATE SET sealed=excluded.sealed
                       WHERE slack_installations.installer=excluded.installer AND slack_installations.bot=excluded.bot""",
                       (app, team, installer, bot, sealed))
            if not result.rowcount:
                raise ValueError()
        return _reply("설치됐어요. 설치한 사람이 Slack에서 팀 채널에 조선배를 초대하고 "
                      "자동완성으로 @joseonbae 채널 연결을 보내세요. 이어서 @joseonbae 시작 팀이름으로 시작하세요.", 200)
    except (ValueError, KeyError, TypeError, AttributeError, InvalidToken):
        return _reply("설치를 완료하지 못했어요. 같은 브라우저에서 다시 시작하고 워크스페이스와 권한을 확인하세요.", 400)
    except (httpx.HTTPError, RuntimeError):
        return _reply("Slack 또는 저장소에 연결할 수 없어요. 잠시 후 다시 설치해 주세요.", 503)


def _select_channel(app, who, sealed, enable):
    with slack_room.transaction() as con:
        store.bind(con, team=who.team, channel=who.channel)
        current = store.locked(con, "SELECT * FROM slack_installations WHERE app=? AND team=?", (app, who.team))
        if not current or current["installer"] != who.user or current["sealed"] != sealed:
            raise ValueError("설치 권한을 다시 확인하세요.")
        channels = set(json.loads(current["channels"]))
        if enable:
            existing = who._room(con)
            if existing and existing["creator"] != who.user and who.channel not in channels:
                raise ValueError("기존 팀 대표의 확인이 필요합니다.")
            channels.add(who.channel)
            if len(channels)>20:
                raise ValueError("시범 운영은 워크스페이스당 최대 20개 채널까지 지원합니다.")
        else:
            channels.discard(who.channel)
        con.execute("UPDATE slack_installations SET channels=? WHERE app=? AND team=?",
                    (json.dumps(sorted(channels)), app, who.team))


def _web(app,team,row,cipher):
    saved_app, saved_team, saved_bot, token = json.loads(cipher.decrypt(row["sealed"].encode()))
    if (saved_app, saved_team, saved_bot) == (app, team, row["bot"]):
        return WebClient(token=token, timeout=4, retry_handlers=[])


def installed_web(team,channel):
    app, _, _, cipher, _ = settings()
    with slack_room.transaction() as con:
        store.bind(con,team=team)
        row=con.execute("SELECT * FROM slack_installations WHERE app=? AND team=?",(app,team)).fetchone()
    if row and channel in json.loads(row["channels"]):
        return _web(app,team,row,cipher)


def route(req, team, decode):
    """Route authenticated Socket Mode envelopes. Never use a fallback token for an unknown team."""
    app, _, _, cipher, _ = settings()
    body = req.payload
    if (not TEAM.fullmatch(team) or team == os.environ["SLACK_TEAM_ID"] or
            body.get("api_app_id") != app or body.get("is_ext_shared_channel")):
        return
    event = body.get("event") or {}
    with slack_room.transaction() as con:
        store.bind(con, team=team)
        row = con.execute("SELECT * FROM slack_installations WHERE app=? AND team=?", (app, team)).fetchone()
        if not row:
            return
        if req.type == "events_api" and (event.get("type") == "app_uninstalled" or
                (event.get("type") == "tokens_revoked" and (event.get("tokens") or {}).get("bot"))):
            con.execute("DELETE FROM slack_installations WHERE app=? AND team=?", (app, team))
            return
    channels = json.loads(row["channels"])
    candidate = event.get("channel", "")
    invited = event.get("type") == "member_joined_channel" and event.get("user") == row["bot"]
    if req.type == "events_api" and (event.get("user") == row["installer"] or invited) and CHANNEL.fullmatch(candidate):
        channels = [*channels, candidate]
    incoming = decode(req, team, channels, row["bot"])
    if not incoming:
        return
    who, message_id, (op, args, values) = incoming
    command = values["value"] if op == "mention" else ""
    selecting = command in {"채널 연결", "채널 해제"} and who.user == row["installer"]
    if not selecting and who.channel not in json.loads(row["channels"]):
        if not invited:
            return
        incoming = who, message_id, ("invitehint",args,values)
    web = _web(app,team,row,cipher)
    if not web:
        return
    channel = web.conversations_info(channel=who.channel)["channel"]
    if (channel.get("id") != who.channel or not channel.get("is_member") or channel.get("is_archived") or
            channel.get("is_shared") is not False or channel.get("is_ext_shared") or channel.get("is_pending_ext_shared")):
        return
    if selecting:
        if not slack_room.first_delivery(message_id):
            return
        enable = command == "채널 연결"
        try:
            _select_channel(app, who, row["sealed"], enable)
            text = ("이 채널을 연결했어요. 조선배를 멘션하고 ‘시작 팀이름’ 또는 ‘현황’을 입력하세요. 자료와 남은 일을 함께 정리할 수 있어요." if enable else
                    "이 채널의 연결을 해제했어요. 기존 팀 기록은 보존됩니다.")
        except ValueError as exc:
            text = str(exc)
        web.chat_postEphemeral(channel=who.channel, user=who.user, text=text, parse="none")
        return
    return web, incoming
