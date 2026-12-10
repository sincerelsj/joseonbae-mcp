"""Return these member pairing controls only through Slack's ephemeral response."""
from . import slack_cards as cards, store, team_access


def panel(who, room, action="menu", args=()):
    if not room:
        return cards.card("팀을 먼저 열어 주세요", "대표가 ‘시작 팀 이름’을 보내고 각자 ‘참여하기’로 등록하세요.")
    pid = room["project"]
    if args and args[0] != pid:
        raise ValueError("현재 팀의 연결 화면을 다시 여세요.")
    owner = room["creator"] == who.user
    operation = args[1] if action == "button" and len(args) >= 2 else "menu"
    admin = operation in ("rotate", "pause", "resume", "confirmrotate", "confirmpause")
    with who.access(pid, owner=admin or (owner and operation in ("menu", "revoke"))) as key:
        with store.room(key, write=operation not in ("menu", "rotate", "pause")) as r:
            current = team_access.management(r)
            code = current["team_code"]
            if admin and (len(args) != 3 or args[2] != code):
                raise ValueError("팀 코드가 바뀌었어요. ‘팀 코드’로 다시 여세요.")
            if operation in ("rotate", "pause"):
                return cards.card("팀 연결 변경 확인", "모든 팀원의 기존 앱 연결과 미사용 개인 코드가 해제돼요.",
                                  [("확인", "minilink", pid, "confirm"+operation, code)])
            if admin:
                current = team_access.manage(r, operation.removeprefix("confirm"))
            elif operation in ("read", "contribute"):
                packet = team_access.issue(r, scope=operation)
                card = cards.card("내 개인 연결 코드", "10분 안에 미니앱 또는 개인 메모리의 ‘내 팀 연결’에 입력하세요. "
                                  "이 메시지는 본인에게만 보여요.")
                card["blocks"].append({"type": "section", "text": cards.plain(
                    f"팀 코드\n{code}\n\n개인 연결 코드\n{packet['pairing_code']}")})
                if packet["miniapp_url"]:
                    card["blocks"].append({"type": "section", "text": cards.plain(packet["miniapp_url"]+"#team="+code)})
                return card
            elif operation == "revoke" and len(args) == 3:
                current = team_access.manage(r, "revoke", args[2])
            elif operation != "menu":
                raise ValueError("팀 연결 화면을 다시 여세요.")
            code = current["team_code"]
            buttons = []
            if current["enabled"]:
                buttons.extend([("내 개인 연결 코드", "minilink", pid, "contribute"), ("조회만 허용", "minilink", pid, "read")])
            if owner:
                buttons.extend([("팀 코드 교체", "minilink", pid, "rotate", code),
                                ("연결 중지" if current["enabled"] else "연결 재개", "minilink", pid,
                                 "pause" if current["enabled"] else "resume", code)])
            for d in current["connections"][:12]:
                buttons.append((f"{d['member']} · {d['app_name']} 해제", "minilink", pid, "revoke", d["id"]))
            return cards.card("개인 메모리와 미니앱", "팀 코드 · "+code+"\n각자 ‘내 개인 연결 코드’를 받아 연결하세요. "
                              "팀원 등록이 필요하면 먼저 ‘참여’를 입력하세요.", buttons)
