"""Slack Block Kit views. Values identify versions, never project credentials."""
from datetime import datetime
import json
import re


def clean(value):
    text = re.sub(r"(?i)https?://\S+|[\w.+-]+@[\w.-]+|[A-Za-z0-9_-]{24,}|(?:xox[baprs]|xapp|sk)-\S+",
                  "[가림]", str(value))
    return text.translate(str.maketrans({"<": "〈", ">": "〉", "@": "＠"}))


def plain(text):
    return {"type": "plain_text", "text": text, "emoji": False}


def card(title, body, actions=()):
    text = clean(title + "\n" + body)[:2900].strip()
    blocks = [{"type": "section", "text": plain(text)}]
    for start in range(0, len(actions), 5):
        elements = [{"type": "button", "action_id": f"jb_{op}_{i}", "text": plain(clean(label)[:74]),
                     "value": json.dumps(data, ensure_ascii=False)}
                    for i, (label, op, *data) in enumerate(actions[start:start+5], start)]
        blocks.append({"type": "actions", "elements": elements})
    return {"text": text, "blocks": blocks}


def welcome(pid, linked=False):
    how = "대표가 따로 보낸 내 초대 코드" if linked else "팀에서 부를 이름"
    return card("조선배 · 팀원부터 만나요", f"대표도 한 명씩 ‘참여하기’를 눌러 {how}를 입력해 주세요.\n"
                "팀에 공유할 내용만 적어 주세요. 채널의 일반 대화는 읽지 않아요.\n"
                "다 모였으면 대표가 첫 질문을 열어 주세요. 다시 보려면 ‘조선배’를 멘션하고 현황을 입력하세요.",
                [("참여하기", "join", pid), ("첫 질문", "ask", pid), ("목표와 기간", "brief", pid)])


def question(pid, item):
    return card(item["question"], f"{len(item['answers'])}명 응답 · 마치기 전까지 내 답을 바꿀 수 있어요. "
                "입력한 내용은 팀 기록에 저장되고 의견을 모으면 채널에도 보여요.",
                [("내 의견 남기기", "reply", pid, item["id"]), ("의견 모으기", "collect", pid, item["id"])])


def ideas(pid, item):
    options = list(dict.fromkeys(item["answers"].values()))
    lines = [f"{i}. {v}" for i, v in enumerate(options, 1)]
    actions = [("다시 묻기", "ask", pid)]
    if 2 <= len(options) <= 20 and item["kind"] == "아이디어":
        actions.insert(0, ("투표 열기 · 24시간", "poll", pid, item["id"]))
    body = "\n".join(lines) or "아직 받은 의견이 없어요."
    if len(options) > 20:
        body += "\n후보를 20개 이하로 좁힌 뒤 새 질문을 열어 주세요."
    return card(f"의견 {len(item['answers'])}개 · 합의 전", body, actions)


def poll(pid, item):
    due = datetime.fromisoformat(item["closes_at"]).strftime("%m월 %d일 %H:%M") if item.get("closes_at") else "미정"
    actions = [(str(i + 1) + "번", "vote", pid, item["id"], i) for i in range(len(item["options"]))]
    actions.append(("결과 확정", "finish", pid, item["id"]))
    options = "\n".join(f"{i}. {value}" for i, value in enumerate(item["options"], 1))
    return card(item["title"], options + f"\n마감 {due} (한국 시간) · {item['total']}명 참여\n한 사람 한 표, 마감 전 변경 가능",
                actions)


def plan(pid, view):
    draft = view["draft"]
    item = draft or view["plan"]
    labels = [f"{i}. {t['due'][5:]}  {t['owner']} · {t['title']}" + (" · " + t["status"] if not draft else "")
              for i, t in enumerate(item["tasks"], 1)]
    if draft:
        for name, review in item.get("reviews", {}).items():
            labels.append(name + " · " + review["decision"] + " " + review.get("note", ""))
        actions = [("내 분담 수락", "accept", pid, item["id"]), ("조정 요청", "change", pid, item["id"]),
                   ("담당 변경", "swap", pid, item["id"]), ("분담 확정", "approve", pid, item["id"])]
        if len("\n".join(labels)) > 2600:
            return card("전체 분담안 확인 필요", "분담안이 길어요. 빌더에서 전체 내용을 검토하고 수락해 주세요.")
    else:
        actions = [("내 할 일", "tasks", pid, item["id"])]
    return card("분담 초안 · 각자 확인해 주세요" if draft else "확정된 팀 일정", "\n".join(labels), actions)


def modal(op, channel, args, initial=None):
    fields = {
        "join": ("팀에 참여하기", [("value", "팀에서 부를 이름", 20)]),
        "invite": ("기존 팀에 참여하기", [("value", "나만 받은 일회용 초대 코드", 80)]),
        "link": ("빌더 팀 연결하기", [("value", "대표용 연결 코드 · 채널에 쓰지 마세요", 80)]),
        "ask": ("팀에 한 가지 묻기", [("value", "어떤 아이디어를 모을까요?", 60)]),
        "reply": ("내 의견 남기기", [("value", "팀에 공유할 한 줄", 60)]),
        "prefs": ("내 역할 정하기", [("strengths", "잘하는 일", 120), ("preferred", "맡고 싶은 일", 120)]),
        "change": ("분담 조정 요청", [("value", "어떤 일을 어떻게 바꾸고 싶나요?", 200)]),
        "swap": ("담당 변경", [("task", "초안의 업무 번호", 3), ("owner", "새 담당자의 팀 별칭", 60)]),
        "brief": ("목표와 기간 정하기", [("purpose", "목표", 360), ("deliverables", "산출물 · 쉼표로 구분", 250),
                                     ("submission_format", "제출 형식 · 분량", 250),
                                     ("start_date", "시작일", 0), ("due_date", "제출일", 0)]),
    }
    title, specs = fields[op]
    blocks = []
    for name, label, limit in specs:
        element = {"type": "plain_text_input", "action_id": "entry", "max_length": limit} if limit else {
            "type": "datepicker", "action_id": "entry"}
        value = (initial or {}).get(name)
        if value:
            element["initial_value" if limit else "initial_date"] = ", ".join(value) if isinstance(value, list) else value
        blocks.append({"type": "input", "block_id": name, "label": plain(label), "element": element})
    return {"type": "modal", "callback_id": "jb_" + op, "private_metadata": json.dumps([channel, *args]),
            "title": plain(title), "submit": plain("연결" if op == "link" else "저장"),
            "close": plain("취소"), "blocks": blocks}
