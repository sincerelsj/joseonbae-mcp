"""Slack entry points for invitation, intake, scheduling and personal contact preferences."""

from datetime import datetime
import json

from . import slack_agenda as agenda, slack_cards as cards, slack_intake, slack_room, store

OPS = {
    "invited",
    "invitehint",
    "newroom",
    "intake",
    "material",
    "upload",
    "snapshot",
    "agenda",
    "slot",
    "slotview",
    "slotyes",
    "slotno",
    "slotend",
    "slotdone",
    "slotcopy",
    "alternate",
    "remaining",
    "dmprefs",
    "dmallow",
    "dmstop",
}


def dm_reply(who, args, direct):
    pid, sid, index, choice = args
    if choice not in ("seen", "help", "off") or type(index) is not int or index < 0:
        return
    room = who.lookup()
    if not room or room["project"] != pid:
        return
    with who.access(pid) as key, store.room(key, write=True) as r:
        item = agenda.get_session(r, sid)
        if index >= len(item["jobs"]):
            return
        job = item["jobs"][index]
        if (
            job["uid"] != who.user
            or job.get("direct") != direct
            or job["state"] not in ("sent", "uncertain")
        ):
            return
        if job.get("reply") == choice:
            return
        job.update(reply=choice, replied_at=agenda.clock().isoformat())
        if choice == "off":
            agenda.memory(r.state)["dm"][who.user] = False
            return "이 팀의 개인 확인 DM을 껐어요."
        if choice == "help":
            return "도움이 필요하군요. 시간을 조정할지 작업을 나눌지 먼저 골라 보세요. 팀에 알리고 싶을 때 팀 채널의 ‘통합 점검 → 내 작업 → 작업 공유’에서 필요한 도움만 적어 주세요."
        return "확인했어요. 일정 동의와 업무 완료는 팀 일정 카드에서 직접 표시할 수 있어요."


def form(op, who, args, title, fields, submit):
    blocks = []
    for name, label, element, optional in fields:
        blocks.append(
            {
                "type": "input",
                "block_id": name,
                "label": cards.plain(label),
                "element": {"action_id": "entry", **element},
                "optional": optional,
            }
        )
    return {
        "type": "modal",
        "callback_id": "jb_" + op,
        "private_metadata": json.dumps([who.channel, *args]),
        "title": cards.plain(title),
        "submit": cards.plain(submit),
        "close": cards.plain("취소"),
        "blocks": blocks,
    }


def field(name, label, limit, initial="", *, optional=False, multi=False):
    element = {"type": "plain_text_input", "max_length": limit, "multiline": multi}
    if initial:
        element["initial_value"] = initial[:limit]
    return name, label, element, optional


def options(pairs):
    return [{"text": cards.plain(label), "value": value} for label, value in pairs]


def intake_card(pid):
    return cards.card(
        "어디까지 진행했나요?",
        "프로젝트 공지 링크, 지난 회의 메모, 작업 중인 원고나 슬라이드를 주세요. "
        "자료가 없으면 완료한 일과 남은 일부터 함께 정리해요. 입력한 자료는 이 팀이 볼 수 있어요.",
        [
            ("링크·본문", "material", pid),
            ("파일 올리기", "upload", pid),
            ("자료 없이 시작 · 현황 검토", "snapshot", pid),
            ("팀원 참여", "join", pid),
        ],
    )


def slot_card(pid, item):
    start, end = [datetime.fromisoformat(item[k]) for k in ("start", "end")]
    body = (
        f"{start:%m월 %d일 %H:%M} ~ {end:%m월 %d일 %H:%M} 한국 시간 · {item['duration']}분\n"
        f"시작·종료 {item['warn']}분 전·종료 때 채널에 알려요.\n"
        f"동의 {list(item['replies'].values()).count('동의')} / {len(item['people'])}명"
    )
    ref = (pid, item["id"])
    buttons = []
    open_vote = item["status"] in ("확인 중", "조정 요청", "확정") and agenda.clock() < start
    if open_vote:
        by = datetime.fromisoformat(item["by"])
        body += f"\n응답 부탁 · {by:%m월 %d일 %H:%M} 한국 시간"
        body += "\n응답 대상 · " + ", ".join(item["people"].values())
        buttons += [
            ("이 활동·시간에 동의", "slotyes", *ref),
            ("다른 시간 요청", "slotno", *ref),
            ("수정안 제안", "slot", *ref),
        ]
    if item["assignee"]:
        body += "\n담당 · " + item["owner"] + (" · 완료" if item["done"] else "")
        if item["status"] == "확정" and not item["done"]:
            buttons.append(("내 업무 완료", "slotdone", *ref))
    if item["status"] in ("확인 중", "조정 요청", "확정"):
        buttons.append(("일정 마치기·취소", "slotend", *ref))
    if item["status"] in ("확정", "종료", "취소", "교체", "완료", "조정 요청"):
        buttons.append(("개인 메모리로 가져가기", "slotcopy", *ref))
    if item.get("close_reason"):
        body += "\n마친 이유 · " + item["close_reason"]
    if item.get("past_deadline"):
        body += "\n이 제안은 팀에 등록된 제출 마감을 넘겨요."
    if item["status"] in ("인원 변경", "계획 변경", "복원 후 재확인"):
        body += "\n팀 기록이 바뀌어 참석자와 시간을 다시 확인해야 해요."
        buttons += [("수정안 제안", "slot", *ref), ("개인 메모리로 가져가기", "slotcopy", *ref)]
    times = sorted(set(item.get("alternatives", {}).values()))
    if times:
        body += "\n다른 시간 후보 · " + ", ".join(x[5:16].replace("T", " ") for x in times)
    if any(j["state"] in ("uncertain", "failed") for j in item["jobs"] if not j["uid"]):
        body += "\n전달을 확인하지 못한 채널 알림이 있어요."
    card = cards.card(item["title"] + " · " + agenda.display_status(item), body, buttons)
    if open_vote:
        card["blocks"].append(
            {
                "type": "section",
                "block_id": f"jb-date:{pid}:{item['id']}",
                "text": cards.plain("다른 날짜가 좋으면 후보를 남겨 주세요."),
                "accessory": {
                    "type": "datepicker",
                    "action_id": "jb_alternative_date",
                    "placeholder": cards.plain("날짜 선택"),
                },
            }
        )
    return card


def handle(web, who, trigger, room, op, args, values):
    def show(title, fields, submit, meta=args):
        web.views_open(trigger_id=trigger, view=form(op, who, meta, title, fields, submit))

    if op in ("invited", "invitehint"):
        with slack_room.transaction() as con:
            store.bind(con, team=who.team, channel=who.channel)
            con.execute(
                """INSERT INTO slack_agenda_rooms(team,channel,inviter) VALUES (?,?,?)
                ON CONFLICT(team,channel) DO UPDATE SET inviter=COALESCE(slack_agenda_rooms.inviter,excluded.inviter)""",
                (who.team, who.channel, values.get("inviter")),
            )
        if op == "invitehint":
            return (
                cards.card(
                    "조선배를 초대했어요",
                    "앱을 설치한 분이 이 채널에서 ‘@joseonbae 채널 연결’을 보내 주세요. 연결 후 팀 자료부터 받아요.",
                ),
                False,
            )
        if room:
            return intake_card(room["project"]), False
        return (
            cards.card(
                "팀플을 어디까지 진행했나요?",
                "팀을 연 뒤 지난 작업물, 공지 링크나 메모를 받을게요. "
                "자료가 없어도 시작할 수 있어요. 기존 빌더 팀의 대표는 ‘@joseonbae 연결’을 사용해 주세요.",
                [("이 채널에서 시작", "newroom")],
            ),
            False,
        )
    if op == "newroom":
        if values is None:
            return show("우리 팀 시작", [field("title", "팀 또는 프로젝트 이름", 120)], "팀 열기")
        pid = who.start(values["title"].strip()[:120])
        return intake_card(pid), False
    if not room or not args or room["project"] != args[0]:
        raise ValueError("이 채널에서 팀을 열고 최신 카드를 선택해 주세요.")
    pid = args[0]
    if op == "intake":
        return intake_card(pid), True
    owner = room["creator"] == who.user
    owner_required = op in {"snapshot", "slot", "slotend"}
    personal = op in {"slotyes", "slotno", "slotdone", "alternate", "dmprefs", "dmallow", "dmstop"}
    with who.access(pid, owner=owner_required or (owner and not personal)) as key:
        if op in ("material", "upload"):
            if values is None:
                fields = (
                    [
                        (
                            "files",
                            "자료 최대 3개 · 각각 3 MiB",
                            {
                                "type": "file_input",
                                "max_files": 3,
                                "filetypes": ["pdf", "docx", "pptx", "hwpx", "txt", "md"],
                            },
                            False,
                        )
                    ]
                    if op == "upload"
                    else [
                        field("url", "공지나 이전 결과물 주소", 2000, optional=True),
                        field("body", "공유할 본문이나 메모", 3000, multi=True, optional=True),
                    ]
                )
                return show("팀과 자료 공유", fields, "팀에 공유")
            refs = slack_intake.collect(web, who, values)
            with store.room(key, write=True) as r:
                slack_intake.save(r.state, refs)
            extra = (
                " 일반 링크는 북마크예요. 조건을 정리하려면 공지 본문도 붙여 주세요."
                if any(x["url"] for x in refs)
                else ""
            )
            return (
                cards.card(
                    "팀 자료를 받았어요",
                    ", ".join(x["name"] for x in refs) + "." + extra,
                    [("진행 상황 검토", "snapshot", pid), ("자료 더하기", "intake", pid)],
                ),
                False,
            )
        if op == "snapshot":
            if values is None:
                with store.room(key) as r:
                    draft = agenda.progress_draft(r.state)
                    stamp = r.revision
                return show(
                    "진행 상황 검토",
                    [
                        field(
                            "done",
                            "지금까지 마친 일 · 자료에서 찾은 내용은 검토해 주세요",
                            900,
                            draft["done"],
                            optional=True,
                            multi=True,
                        ),
                        field(
                            "remaining",
                            "남은 일 · 조장 정하기, 편집, 검토 등",
                            900,
                            draft["remaining"],
                            multi=True,
                        ),
                        field("next", "다음으로 제안할 활동 한 가지", 90, draft["next"]),
                    ],
                    "팀에 공유",
                    [pid, stamp],
                )
            if len(args) != 2:
                raise ValueError("진행 상황 검토를 다시 열어 주세요.")
            with store.room(key, write=True, expected=args[1]) as r:
                agenda.save_progress(r, values)
                p = agenda.memory(r.state)["progress"]
            return (
                cards.card(
                    "진행 상황을 공유했어요",
                    f"마친 일 · {p['done'] or '아직 없음'}\n남은 일 · {p['remaining']}\n"
                    f"다음 제안 · {p['next']}\n대표가 시간을 제안하면 등록한 팀원이 한 명씩 확인해요.",
                    [
                        ("활동과 시간 제안", "slot", pid),
                        ("팀원 참여", "join", pid),
                        ("팀 일정", "agenda", pid),
                    ],
                ),
                False,
            )
        if op == "slot" and values is None:
            with store.room(key) as r:
                people = agenda.roster(r)
                pick = len(args) == 3 and args[1] == "remaining"
                older = agenda.get_session(r, args[1]) if len(args) > 1 and not pick else {}
                candidates = agenda.remaining(r.state)
                if pick and args[2] not in candidates:
                    raise ValueError("남은 일 목록이 바뀌었어요. 팀 일정에서 다시 열어 주세요.")
                title = (
                    args[2]
                    if pick
                    else older.get("title") or next(iter(candidates), agenda.next_step(r.state))
                )
                start = agenda.suggested_start(r.state, older.get("duration", 30))
                planned = [
                    (f"{t['owner']} · {t['title']}"[:75], k)
                    for k, t in agenda.plan_tasks(r.state).items()
                    if t["status"] != "완료" and t["owner"] in people.values()
                ]
                if alternatives := older.get("alternatives"):
                    upcoming = [
                        datetime.fromisoformat(t)
                        for t in alternatives.values()
                        if datetime.fromisoformat(t) > agenda.clock()
                    ]
                    if upcoming:
                        start = min(upcoming)
            choices = options(
                [
                    ("팀 회의 · 모두", "meeting"),
                    *((n + " 담당 업무", u) for u, n in people.items()),
                    *planned,
                ][:100]
            )
            selected = next(
                (o for o in choices if o["value"] == (older.get("task_key") or older.get("assignee"))),
                choices[0],
            )
            return show(
                "활동과 시간 제안",
                [
                    field("title", "이번에 함께 확인할 활동", 90, title),
                    (
                        "date",
                        "예상 날짜 · 한국 시간",
                        {"type": "datepicker", "initial_date": start.strftime("%Y-%m-%d")},
                        False,
                    ),
                    (
                        "time",
                        "예상 시작 · 팀원이 확인하면 확정",
                        {
                            "type": "timepicker",
                            "timezone": "Asia/Seoul",
                            "initial_time": start.strftime("%H:%M"),
                        },
                        False,
                    ),
                    field("duration", "진행 시간(분) · 5~240", 3, str(older.get("duration", 30))),
                    (
                        "assignee",
                        "회의 또는 담당 업무",
                        {"type": "static_select", "options": choices, "initial_option": selected},
                        False,
                    ),
                    field("count", "일정을 확인할 전체 팀원 수 · " + ", ".join(people.values())[:90], 3),
                ],
                "팀에 제안",
                [pid] if pick else args,
            )
        if op == "alternate" and values is None:
            with store.room(key) as r:
                item = agenda.get_session(r, args[1])
                if item["people"].get(who.user) != r.actor:
                    raise ValueError("이 제안의 팀원만 다른 시각을 낼 수 있어요.")
            return show(
                "다른 시간 제안",
                [
                    ("date", "팀에 공유할 날짜", {"type": "datepicker", "initial_date": args[2]}, False),
                    (
                        "time",
                        "한국 시간",
                        {
                            "type": "timepicker",
                            "timezone": "Asia/Seoul",
                            "initial_time": item["start"][11:16],
                        },
                        False,
                    ),
                ],
                "팀에 제안",
                args[:2],
            )
        if op == "remaining":
            with store.room(key) as r:
                suggestions = agenda.remaining(r.state)
            return (
                cards.card(
                    "시간을 정할 남은 일",
                    "팀이 정리한 일 중 하나를 고르면 예상 시각을 제안해요. 대표가 수정한 뒤 모두에게 물어요.",
                    [(x, "slot", pid, "remaining", x) for x in suggestions[:25]]
                    or [("새 활동 제안", "slot", pid)],
                ),
                True,
            )
        if op == "agenda":
            with store.room(key) as r:
                sessions = list(agenda.memory(r.state)["sessions"].values())
                # Slack cards show a page at a time, including still-open older activities.
                page = args[1] if len(args) > 1 and isinstance(args[1], int) else 0
                page = max(0, min(page, max(0, (len(sessions) - 1) // 8)))
                items = list(reversed(sessions))[page * 8 : page * 8 + 8]
                p = agenda.memory(r.state).get("progress", {})
            rows = [
                f"{s['start'][5:16].replace('T',' ')} · {s['title']} · {agenda.display_status(s)}"
                for s in items
            ]
            buttons = [(s["title"][:32], "slotview", pid, s["id"]) for s in items]
            if page:
                buttons.append(("최근 일정", "agenda", pid, page - 1))
            if len(sessions) > (page + 1) * 8:
                buttons.append(("이전 일정", "agenda", pid, page + 1))
            buttons += [
                ("남은 일에서 제안", "remaining", pid),
                ("새 활동 제안", "slot", pid),
                ("내 연락 설정", "dmprefs", pid),
                ("자료·진행 정리", "intake", pid),
            ]
            return (
                cards.card(
                    "팀 일정",
                    (f"다음 활동 · {p['next']}\n" if p else "")
                    + ("\n".join(rows) or "아직 제안한 일정이 없어요."),
                    buttons,
                ),
                True,
            )
        if op == "dmprefs":
            with store.room(key) as r:
                active = agenda.memory(r.state)["dm"].get(who.user, False)
            return (
                cards.card(
                    "내 연락 설정 · " + ("켜짐" if active else "꺼짐"),
                    "일정 확인 기한까지 응답이 없거나, 내가 수락한 업무 종료 30분 뒤에도 완료 표시가 없으면 한 번씩 DM으로 물어요. "
                    "한국 시간 21시~09시에는 쉬어요. 개인 사정은 팀방에 공유하지 않아요.",
                    [("개인 확인 DM 받기", "dmallow", pid), ("DM 끄기", "dmstop", pid)],
                ),
                True,
            )
        if op in ("dmallow", "dmstop"):
            with store.room(key, write=True) as r:
                agenda.memory(r.state)["dm"][who.user] = op == "dmallow"
            return (
                cards.card(
                    "개인 확인 DM " + ("켜짐" if op == "dmallow" else "꺼짐"),
                    "팀방에서 ‘알림’을 입력하면 바꿀 수 있어요.",
                ),
                True,
            )
        if op == "slotview":
            with store.room(key) as r:
                return slot_card(pid, agenda.get_session(r, args[1])), True
        if op == "slotcopy":
            with store.room(key) as r:
                original = agenda.get_session(r, args[1])
                series = original.get("series", original["id"])
                latest = next(
                    s
                    for s in reversed(list(agenda.memory(r.state)["sessions"].values()))
                    if s.get("series", s["id"]) == series
                )
                packet = {
                    "schema": "joseonbae.team-event.v1",
                    "id": f"{pid}-{series}",
                    "revision": r.revision,
                    "title": latest["title"],
                    "start": latest["start"],
                    "end": latest["end"],
                    "status": "confirmed" if latest["status"] == "확정" else "withdrawn",
                }
            # A plain-text block preserves the JSON exactly (including its stable identifier).
            content = cards.card(
                "내 일정에 가져가기",
                "아래 JSON을 복사해 개인 메모리의 ‘팀 일정 가져오기’에 붙여 주세요. 변경된 일정도 같은 방식으로 갱신해요.",
            )
            content["blocks"].append(
                {"type": "section", "text": cards.plain(json.dumps(packet, ensure_ascii=False))}
            )
            return content, True
        if op == "slotend" and values is None:
            return show(
                "일정 마치기",
                [field("reason", "일정이 끝났거나 취소된 이유 · 팀에 표시", 150)],
                "종료 확인",
            )
        with store.room(key, write=True) as r:
            if op == "slot":
                if values.get("count", "").strip() != str(len(agenda.roster(r))):
                    raise ValueError(
                        "아직 참여하지 않은 팀원에게 ‘참여하기’를 안내하고 전체 인원으로 다시 제안해 주세요."
                    )
                if values.get("assignee") == "meeting":
                    values = {**values, "assignee": ""}
                item = agenda.propose(r, values, previous=args[1] if len(args) > 1 else None)
            else:
                if len(args) != 2:
                    raise ValueError("팀 일정에서 다시 선택해 주세요.")
                item = agenda.get_session(r, args[1])
                if op in ("slotyes", "slotno"):
                    agenda.respond(r, item, who.user, "동의" if op == "slotyes" else "다른 시간")
                    if op == "slotyes":
                        item.get("alternatives", {}).pop(who.user, None)
                elif op == "alternate":
                    from .workflow import KST

                    try:
                        alt = datetime.strptime(
                            values["date"] + " " + values["time"], "%Y-%m-%d %H:%M"
                        ).replace(tzinfo=KST)
                    except (KeyError, ValueError):
                        raise ValueError("날짜와 시각을 확인해 주세요.") from None
                    if alt <= agenda.clock():
                        raise ValueError("앞으로 가능한 시각을 골라 주세요.")
                    agenda.respond(r, item, who.user, "다른 시간")
                    item.setdefault("alternatives", {})[who.user] = alt.isoformat()
                elif op == "slotend":
                    if item["status"] not in ("확정", "조정 요청", "확인 중"):
                        raise ValueError("이미 마친 일정이에요.")
                    item["close_reason"] = values["reason"][:150]
                    agenda.close(
                        item,
                        (
                            "종료"
                            if item["status"] == "확정"
                            and agenda.clock() >= datetime.fromisoformat(item["start"])
                            else "취소"
                        ),
                    )
                elif op == "slotdone":
                    if item["assignee"] != who.user or item["status"] != "확정":
                        raise ValueError("확정된 업무의 담당자만 완료를 표시할 수 있어요.")
                    if task_key := item.get("task_key"):
                        task = agenda.plan_tasks(r.state).get(task_key)
                        if not task or task["owner"] != r.actor:
                            raise ValueError("분담이 바뀌었어요. 최신 업무에서 확인해 주세요.")
                        task["status"] = "완료"
                    item["done"] = True
                    agenda.close(item, "완료")
            agenda.set_wakeup(r.con, who.team, who.channel, r.state)
            result = slot_card(pid, item)
        return result, False
