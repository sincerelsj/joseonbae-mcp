"""Slack Block Kit views. Values identify versions, never project credentials."""
from datetime import datetime
import json
import re


PRIVATE = re.compile(r"https?://\S+|[\w.+-]+@[\w.-]+|(?P<run>[A-Za-z0-9_-]{24,})|(?:xox[baprs]|xapp|sk)-\S+",
                     re.IGNORECASE)


def _private(match):
    # One pass, leftmost match first: a whole key is hidden even if "sk-" appears inside it.
    # Access keys are random: they mix cases or contain digits. Lowercase words joined by hyphens,
    # such as a GitHub repository name (full-stack-fastapi-template), stay readable.
    run = match["run"]
    if run and not (re.search(r"\d", run) or (re.search(r"[a-z]", run) and re.search(r"[A-Z]", run))):
        return run
    return "[가림]"


def clean(value):
    text = PRIVATE.sub(_private, str(value))
    return text.translate(str.maketrans({"<": "〈", ">": "〉", "@": "＠"}))


def plain(text):
    return {"type": "plain_text", "text": text, "emoji": False}


def section(text):
    # plain_text collapses line breaks on some clients. Keep line breaks without
    # enabling links or user-supplied mentions, even for an AI-generated reply.
    safe = clean(text).replace("&", "&amp;")
    return {"type": "section", "text": {"type": "mrkdwn", "verbatim": True, "text": safe[:2990]}}


def card(title, body, actions=()):
    text = clean(title + "\n" + body)[:2900].strip()
    head, _, detail = text.partition("\n")
    blocks = [section("*" + head.replace("*", "") + "*\n" + detail)]
    for start in range(0, len(actions), 5):
        elements = [{"type": "button", "action_id": f"jb_{op}_{i}", "text": plain(clean(label)[:74]),
                     "value": json.dumps(data, ensure_ascii=False)}
                    for i, (label, op, *data) in enumerate(actions[start:start+5], start)]
        blocks.append({"type": "actions", "elements": elements})
    return {"text": text, "blocks": blocks}


def table_block(rows):
    return {"type": "table", "column_settings": [{"is_wrapped": True} for _ in rows[0]],
            "rows": [[{"type": "raw_text", "text": clean(cell).strip() or "—"} for cell in row] for row in rows]}


def stacked_rows(rows):
    columns, *items = rows
    return "\n\n".join("\n".join([row[0]] + [f"{col}  {val}" for col, val in zip(columns[1:], row[1:])])
                       for row in items)


def fallback_blocks(content):
    """Preserve private delivery, row labels, order and buttons on unsupported Slack surfaces."""
    blocks = []
    for block in content["blocks"]:
        if block["type"] != "table":
            blocks.append(block)
            continue
        rows = [[cell["text"] for cell in row] for row in block["rows"]]
        for start in range(1, len(rows), 5):
            blocks.append(section(stacked_rows([rows[0], *rows[start:start+5]])))
    return {**content, "blocks": blocks}


def grid(title, rows, note="", actions=()):
    rows = [[clean(s) for s in row] for row in rows]
    result = card(title, stacked_rows(rows) + ("\n" + note if note else ""), actions)
    result["blocks"][:1] = [section("*" + title + "*"), table_block(rows)]
    if note:
        result["blocks"].insert(2, section(note))
    return result


def _cells(line):
    return [c.strip().replace(r"\|", "·") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def advice(title, answer, actions=()):
    """Convert model Markdown to Slack blocks. Neither parse nor trust raw Block Kit from a model."""
    answer = clean(answer[:2200]).replace("**", "").replace("__", "").replace("`", "")
    answer = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", answer)
    answer = re.sub(r"(?m)^[ \t]*[-*] ", "• ", answer)
    # A few clients collapse all row breaks to spaces, leaving adjacent outer pipes.
    if re.search(r"\|\s*:?-{3,}:?\s*\|", answer) and "\n" not in answer:
        before, _, rest = answer.partition("|")
        answer = before + "\n|" + re.sub(r"\|[ \t]+\|", "|\n|", rest)
        row, edge, after = answer.rpartition("|")
        answer = row + edge + "\n" + after
    lines = [l.strip() for l in answer.splitlines() if l.strip()]
    parts, prose, used = [], [], False

    def flush():
        if prose:
            parts.append(section("\n".join(prose)))
            prose.clear()

    i = 0
    while i < len(lines):
        cols = _cells(lines[i])
        sep = _cells(lines[i+1]) if i+1 < len(lines) else []
        if len(cols) >= 2 and len(sep) == len(cols) and all(re.fullmatch(r":?-{2,}:?", c) for c in sep):
            flush()
            rows = [cols]
            i += 2
            while i < len(lines) and "|" in lines[i] and len(_cells(lines[i])) == len(cols):
                rows.append(_cells(lines[i]))
                i += 1
            if len(rows) == 1:
                prose.append(" · ".join(cols))
            elif not used and len(cols) <= 5 and len(rows) <= 21:
                parts.append(table_block(rows))
                used = True
            else:
                prose.append(stacked_rows(rows))
            continue
        if not re.fullmatch(r"[\s:|\-]+", lines[i]):
            prose.append(" · ".join(cols) if "|" in lines[i] else lines[i])
        i += 1
    flush()
    if not parts:
        return card(title, "내용을 읽지 못했어요. 질문을 짧게 다시 보내 주세요.", actions)
    content = card(title, "", actions)
    if len(parts) > 40:
        parts = parts[:39] + [section("나머지 내용은 범위를 좁혀 다시 물어보세요.")]
    content["blocks"][1:1] = parts
    content["text"] = "\n\n".join(b["text"]["text"].replace("*", "") for b in
                                  fallback_blocks(content)["blocks"] if b["type"] == "section")[:3900]
    return content


def start_here():
    return card("이 채널에서 팀을 시작할까요?", "팀 이름을 입력하면 채널 구성원이 각자 참여할 수 있어요.\n"
                "팀을 시작하면 조선배가 이 채널 대화를 읽고 정리를 도와요. 원하지 않으면 ‘대화 읽기 끄기’를 보내 주세요.",
                [("이 채널에서 팀 시작", "newroom")])


def welcome(pid, linked=False):
    # Keep the object particle with each phrase: 이름 takes 을, 코드 takes 를.
    how = "대표가 따로 보낸 내 초대 코드를" if linked else "팀에서 부를 이름을"
    return card("조선배 · 팀원부터 만나요", f"대표도 한 명씩 ‘참여하기’를 눌러 {how} 입력해 주세요.\n"
                "조선배가 이 채널 대화를 읽고 정리를 도와요. 확정은 각자 버튼으로 해요. 끄기: ‘대화 읽기 끄기’\n"
                "정해진 목표가 있으면 바로 입력하세요. 의견이 더 필요할 때만 첫 질문을 열어 보세요.",
                [("참여하기", "join", pid), ("자료·진행 상황", "intake", pid), ("목표와 기간", "brief", pid), ("첫 질문", "ask", pid)])


def question(pid, item):
    return card(item["question"], f"{len(item['answers'])}명 응답 · 마치기 전까지 내 답을 바꿀 수 있어요. "
                "입력한 내용은 팀 기록에 저장되고 의견을 모으면 채널에도 보여요.",
                [("내 의견 남기기", "reply", pid, item["id"]), ("개인 AI로 준비", "personal", pid, item["id"]),
                 ("의견 모으기", "collect", pid, item["id"])])


def ideas(pid, item):
    options = list(dict.fromkeys(item["answers"].values()))
    lines = [f"{i}. {v}" for i, v in enumerate(options, 1)]
    actions = [("목표와 기간", "brief", pid), ("큰 계획", "outline", pid), ("다시 묻기", "ask", pid)]
    if 2 <= len(options) <= 20 and item["kind"] == "아이디어":
        actions.append(("투표 열기 · 24시간", "poll", pid, item["id"]))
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
        actions = [("내 할 일", "tasks", pid, item["id"]), ("통합 점검", "align", pid)]
    title = "분담 초안 · 각자 확인해 주세요" if draft else "확정된 팀 일정"
    result = card(title, "\n".join(labels), actions)
    if len(item["tasks"]) <= 35:
        columns = ["업무", "담당", "기한"] + ([] if draft else ["진행"])
        rows = [[f"{i}. {t['title']}", t["owner"], t["due"][5:] + (" " + t["due_time"] if t.get("due_time") else "")] + ([] if draft else [t["status"]])
                for i, t in enumerate(item["tasks"], 1)]
        notes = labels[len(rows):]
        if not draft:
            notes = [f"완료 {sum(t['status'] == '완료' for t in item['tasks'])} / {len(rows)}건 · 내 할 일에서 시작과 완료를 기록해요."]
            data = view.get("alignment") or {}
            if data.get("issues"):
                notes.append(f"함께 확인할 항목 {len(data['issues'])}건 · 통합 점검에서 조율해요.")
        result["blocks"] = grid(title, [columns] + rows, "\n".join(notes), actions)["blocks"]
    return result


def modal(op, channel, args, initial=None):
    fields = {
        "minutes": ("회의록 남기기", [("notes", "팀에 공유할 회의 요약", 1800),
                    ("held_at", "회의 일시 · YYYY-MM-DD HH:MM", 25), ("attendees", "참석자 별칭 · 쉼표로 구분", 400),
                    ("agenda", "안건 · 한 줄에 하나", 700), ("decisions", "합의한 결정 · 한 줄에 하나", 1000),
                    ("open_questions", "아직 정하지 못한 것 · 한 줄에 하나", 700),
                    ("actions", "후속 업무 · 담당 | YYYY-MM-DD HH:MM | 할 일 | 결과물", 1200),
                    ("next_check_at", "다음 확인 · YYYY-MM-DD HH:MM (한국 시간)", 25)]),
        "join": ("팀에 참여하기", [("value", "팀에서 부를 이름", 20)]),
        "invite": ("기존 팀에 참여하기", [("value", "나만 받은 일회용 초대 코드", 80)]),
        "link": ("빌더 팀 연결하기", [("value", "대표용 연결 코드 · 채널에 쓰지 마세요", 80)]),
        "ask": ("팀에 한 가지 묻기", [("value", "어떤 아이디어를 모을까요?", 60)]),
        "reply": ("내 의견 남기기", [("value", "팀에 공유할 한 줄", 60)]),
        "share": ("내 작업 공유", [("summary", "팀과 개인 AI에 공유할 요약만 · 대화 원문 제외", 240),
                              ("sources", "참고한 번호와 버전 · 예시 2=v1, 3=v2", 100),
                              ("target", "이 작업을 쓸 최종 산출물 이름", 60),
                              ("seconds", "제출 영상일 때만 · 재생 시간(초)", 5),
                              ("blocker", "도움이 필요하면 막힌 부분 한 줄", 100)]),
        "counter": ("다른 조율안 제안", [("value", "바꿀 내용 · 양쪽에서 다시 확인해요", 180)]),
        "prefs": ("내 역할 정하기", [("member_handle", "팀에서 쓸 내 식별자", 20), ("strengths", "잘하는 일", 120), ("preferred", "맡고 싶은 일", 120)]),
        "change": ("분담 조정 요청", [("value", "어떤 일을 어떻게 바꾸고 싶나요?", 200)]),
        "swap": ("담당 변경", [("task", "초안의 업무 번호", 3), ("owner", "새 담당자의 팀 별칭", 60)]),
        "brief": ("목표와 기간 정하기", [("purpose", "목표", 360), ("deliverables", "산출물 · 쉼표로 구분", 250),
                                     ("submission_format", "제출 형식 · 분량", 250),
                                     ("start_date", "시작일", 0), ("due_date", "제출일", 0),
                                     ("due_time", "제출 시각 · HH:MM (한국 시간)", 5),
                                     ("success_criteria", "무엇을 확인하면 성공인가요?", 400)]),
    }
    title, specs = fields[op]
    blocks = []
    for name, label, limit in specs:
        element = {"type": "plain_text_input", "action_id": "entry", "max_length": limit} if limit else {
            "type": "datepicker", "action_id": "entry"}
        value = (initial or {}).get(name)
        if op == "prefs" and value:
            element["max_length"] = max(limit, len(value))
        if op == "minutes" and name in ("notes", "agenda", "decisions", "actions", "open_questions"):
            element["multiline"] = True
        if op == "brief" and limit and isinstance(value, str) and len(value) > limit:
            element["max_length"] = min(3000, len(value))
            element["multiline"] = True
        choices = (initial or {}).get("choices", [])
        if op == "share" and name == "sources" and 0 < len(choices) <= 100:
            label = "실제로 참고한 작업과 버전"
            options = [{"text": plain(clean(title)[:75]), "value": item} for title, item in choices]
            element = {"type": "multi_static_select", "action_id": "entry", "options": options,
                       "placeholder": plain("참고한 작업이 있다면 선택하세요")}
            selected = [x for x in options if x["value"] in (value or "").split(", ")]
            if selected:
                element["initial_options"] = selected
        elif value:
            element["initial_value" if limit else "initial_date"] = ", ".join(value) if isinstance(value, list) else value
        blocks.append({"type": "input", "block_id": name, "label": plain(label), "element": element})
        if name == "member_handle":
            blocks[-1].update(optional=True, hint=plain("예: minji_edit · 한글, 영문, 숫자, _, - 중 20자까지. 팀에 보이는 이름이에요. 이메일이나 연결 코드는 넣지 마세요."))
        if ((op == "share" and name != "summary") or (op == "minutes" and name != "notes") or
                (op == "brief" and name in ("due_time", "success_criteria"))):
            blocks[-1]["optional"] = True
    submit = {"link": "연결", "share": "팀에 공유", "counter": "대안 제안"}.get(op, "저장")
    return {"type": "modal", "callback_id": "jb_" + op, "private_metadata": json.dumps([channel, *args]),
            "title": plain(title), "submit": plain(submit),
            "close": plain("취소"), "blocks": blocks}
