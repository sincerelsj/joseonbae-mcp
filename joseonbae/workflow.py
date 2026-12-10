from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


KST = timezone(timedelta(hours=9))
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=400)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2400)]
STATUS = ("대기", "진행 중", "완료")
NO_ORAL = re.compile(r"(?:구두\s*|현장\s*)?발표(?:는|가|를)?\s*[:：]?\s*(?:없|생략|미실시|안\s*(?:함|해|하))")


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Member(Input):
    name: Name
    role: Short = ""


Clock = Annotated[str, StringConstraints(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")]


def split_when(data, field):
    if not isinstance(data, dict):
        return data
    data = dict(data)
    value = data.get(field)
    if isinstance(value, str):
        text = value.strip()
        kr = re.fullmatch(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일(?:\s*(오전|오후)?\s*(\d{1,2})시(?:\s*(\d{1,2})분)?)?", text)
        if kr:
            y, m, d, part, hour, minute = kr.groups()
            text = date(int(y), int(m), int(d)).isoformat()
            if hour:
                h = int(hour)
                if part:
                    if not 1 <= h <= 12:
                        raise ValueError("오전·오후 시각을 확인해 주세요.")
                    h = h % 12 + (12 if part == "오후" else 0)
                text += f"T{h:02d}:{int(minute or 0):02d}"
            data[field] = text
        if re.match(r"^\d{4}-\d\d-\d\d[T ]\d", text):
            value = datetime.fromisoformat(text.removesuffix(" KST"))
    if isinstance(value, datetime):
        local = value.astimezone(KST) if value.tzinfo else value
        if local.second or local.microsecond:
            raise ValueError("마감은 분 단위로 알려 주세요.")
        at = local.strftime("%H:%M")
        if data.get("due_time") and data["due_time"] != at:
            raise ValueError("마감 시각이 서로 달라요. 한국 시간으로 확인해 주세요.")
        data[field], data["due_time"] = local.date(), at
    return data


def pieces(value):
    return [x.strip() for x in re.split(r"[,，;\n]+", value) if x.strip()] if isinstance(value, str) else value


def roster_input(value):
    if isinstance(value, dict):
        return [value] if "name" in value else [{"name": k, "role": v} for k, v in value.items()]
    rows = pieces(value)
    if not isinstance(rows, list):
        return rows
    out = []
    for row in rows:
        if isinstance(row, str):
            parts = re.split(r"\s*[:：/／|\t]\s*", row.strip().strip("|"), maxsplit=1)
            if parts[0].strip() in ("이름", "팀원", "별칭") and len(parts) == 2 and "역할" in parts[1]:
                continue
            if re.fullmatch(r"[\s:|-]+", row):
                continue
            row = {"name": parts[0].strip()}
            if len(parts) > 1:
                row["role"] = parts[1].strip()
        out.append(row)
    if rows and not out:
        raise ValueError("명단에서 팀원 이름을 확인해 주세요.")
    return out


class RolePreferences(Input):
    member_handle: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20, pattern=r"^[a-zA-Z0-9가-힣_-]*$")] = ""
    strengths: Short = ""
    preferred: Short = ""
    avoid: Short = ""
    available_minutes: int | None = Field(default=None, ge=0, description="프로젝트 전체에 쓸 수 있다고 본인이 밝힌 분")


class Brief(Input):
    title: Short | None = None
    members: list[Member] | None = Field(default=None, max_length=40)
    purpose: Long | None = None
    target_user: Short | None = Field(default=None, description="프로젝트 결과를 쓸 대상. 발표 청중과 구분")
    success_criteria: Short | None = Field(default=None, description="팀이 합의한 검증 방법과 성공 조건")
    video_seconds: int | None = Field(default=None, ge=5, le=7200, description="제출 영상 길이(초)")
    start_date: date | None = None
    due_date: date | None = None
    due_time: Clock | None = Field(default=None, description="제출 시각 HH:MM 한국 시간")
    team_size: int | None = Field(default=None, ge=1, le=40, description="인원만 알 때 사용")
    details: dict[Name, Short | None] | None = Field(default=None, max_length=24,
        description="과제별 추가 조건. 보낸 항목만 변경하고 null로 해당 항목을 지움")
    presentation_date: date | None = Field(default=None, description="확인한 구두 발표 날짜. 제출 마감과 따로 저장")
    deliverables: list[Name] | None = Field(default=None, max_length=20)
    submission_format: Long | None = None
    requirements: Long | None = None
    presentation_required: bool | None = None
    presentation_minutes: int | None = Field(default=None, ge=1, le=240)
    audience: Short | None = None
    reference_status: Literal["none", "ask"] | None = None
    member_review_required: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def flexible_fields(cls, value):
        data = split_when(value, "due_date")
        if not isinstance(data, dict):
            return data
        if "members" in data:
            data["members"] = roster_input(data["members"])
        if "deliverables" in data:
            data["deliverables"] = pieces(data["deliverables"])
        if isinstance(data.get("details"), dict):
            extra = {}
            for name, item in data["details"].items():
                label = str(name).strip()
                if label in extra or re.search(r"(?i)api[-_ ]?key|password|token|secret|access_key|project_key|invite_code|비밀번호|토큰|접근 키|인증 키", label):
                    raise ValueError("중복 항목이나 인증 정보는 팀 조건에서 빼 주세요.")
                if isinstance(item, (int, float, bool)):
                    item = str(item)
                if isinstance(item, str) and (not item.strip() or re.search(r"(?i)pk_prod_|xox[baprs]-|sk-[a-z0-9_-]{12}|postgres(?:ql)?://|xapp-|bearer\s+", item)):
                    raise ValueError("빈 값이나 인증 정보는 팀 조건에서 빼 주세요.")
                extra[label] = item
            data["details"] = extra
        return data

    @model_validator(mode="after")
    def distinct_members(self):
        names = [m.name.casefold() for m in self.members or []]
        if len(names) != len(set(names)):
            raise ValueError("팀원 이름이 겹칩니다. 구별할 수 있는 이름을 사용해 주세요.")
        return self


class Task(Input):
    title: Name
    owner: Name
    due: date
    due_time: Clock | None = None
    milestone: Short | None = Field(default=None, description="단계 또는 중간 산출물")
    done_when: Short | None = Field(default=None, description="팀이 정한 완료 기준")
    meeting_id: Name | None = Field(default=None, description="후속 업무의 원래 회의 식별자")
    output: Short = ""
    work_minutes: int | None = Field(default=None, ge=0, description="예상 실무 시간(분). 미정이면 생략")
    coordination_minutes: int | None = Field(default=None, ge=0, description="공지·조율·취합 등 예상 관리 시간(분). 없으면 0")


    @model_validator(mode="before")
    @classmethod
    def normalize_deadline(cls, value):
        return split_when(value, "due")


class Slide(Input):
    title: Name
    speaker: Name
    seconds: int = Field(ge=1, le=14400)
    point: Short = ""
    narration: Short = Field(default="", description="발표자가 실제로 읽을 문장. 대본과 발표자 노트에 함께 반영")


class Window(Input):
    start: datetime
    end: datetime

    @model_validator(mode="after")
    def valid_window(self):
        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("가용 시간에는 시간대(예: +09:00)를 포함해 주세요.")
        if self.end <= self.start:
            raise ValueError("종료 시각이 시작 시각보다 늦어야 합니다.")
        return self


def fresh_project():
    return {
        "created_at": datetime.now(KST).isoformat(),
        "brief": {"reference_status": "ask", "members": [], "deliverables": []},
        "references": [], "ideas": [], "polls": [], "topic": "", "draft": None, "plan": None,
        "availability": {}, "minutes": [], "evidence": {}, "exports": {},
    }


def presentation(brief):
    explicit = brief.get("presentation_required")
    if explicit is not None:
        return explicit
    text = " / ".join([*brief["deliverables"], brief.get("submission_format") or ""])
    if NO_ORAL.search(text):
        return False
    if brief.get("presentation_date") or brief.get("presentation_minutes"):
        return True
    material = r"(?:발표|프레젠테이션|presentation)\s*(?:용\s*)?(?:자료|슬라이드|pptx?|대본|파일|영상|녹화본|slides?|deck)"
    if re.search(r"발표|프레젠테이션|피칭|\bpresentation\b|\bpitch\b", re.sub(material, "", text, flags=re.I), re.I):
        return True
    if re.search(material + r"|ppt|슬라이드|피피티|\bslides?\b|\bdeck\b", text, re.I):
        return None
    return False


def questions(brief):
    period_prompt = "프로젝트 시작일과 제출 마감일은 언제인가요?"
    if brief.get("start_date"):
        period_prompt = "제출 마감일은 언제인가요?"
    elif brief.get("due_date"):
        period_prompt = "프로젝트 시작일은 언제인가요?"
    steps = [
        ("references", "과제 공지, 과제계획서나 채점표가 있나요? 파일·본문·링크를 주시거나 ‘자료 없음’이라고 해 주세요.", brief["reference_status"] != "ask"),
        ("members", "팀원 이름과 희망 역할을 알려 주세요. 역할을 아직 정하지 않았다면 이름만 받아도 됩니다.", bool(brief["members"])),
        ("title", "프로젝트 이름이나 수업에서 다룰 주제는 무엇인가요? 임시 제목도 괜찮습니다.", bool(brief.get("title"))),
        ("purpose", "이 프로젝트는 누구의 어떤 문제를 해결하려고 하나요?", bool(brief.get("purpose"))),
        ("period", period_prompt, bool(brief.get("start_date") and brief.get("due_date"))),
        ("deliverables", "마지막에 무엇을 제출하나요? 보고서, 프로토타입, 발표처럼 여러 가지여도 됩니다.", bool(brief["deliverables"])),
        ("submission_format", "제출 형식과 분량은 어떻게 되나요? 파일 형식, 양식, 제출처 중 정해진 내용을 알려 주세요.", bool(brief.get("submission_format"))),
    ]
    needs_presentation = presentation(brief)
    if needs_presentation is None:
        steps.append(("presentation_required", "슬라이드 제출과 함께 실제 구두 발표도 하나요?", False))
    if needs_presentation:
        steps.extend([
            ("presentation_minutes", "발표 시간은 몇 분인가요? 정해지지 않았다면 ‘미정’으로 둘 수 있습니다.", "presentation_minutes" in brief),
            ("audience", "누구에게 발표하나요? 미정이면 미정이라고 알려 주세요.", bool(brief.get("audience"))),
        ])
    missing = [{"key": k, "prompt": q} for k, q, ok in steps if not ok]
    return {"next": missing[0] if missing else None, "missing": missing, "total": len(steps), "done": len(steps) - len(missing)}


def merge_brief(state, patch: Brief):
    changes = patch.model_dump(exclude_unset=True, mode="json")
    if state.get("member_review_started") and "member_review_required" in changes and not changes["member_review_required"]:
        raise ValueError("팀원 수락 절차를 시작한 프로젝트는 당사자 확인을 유지합니다.")
    if changes.get("members") is None:
        changes.pop("members", None)
    else:
        saved = {m["name"]: m.get("role", "") for m in state["brief"]["members"]}
        changes["members"] = [{"name": m.name, "role": m.role if "role" in m.model_fields_set
                               else saved.get(m.name, "")} for m in patch.members]
    extra = changes.pop("details", None)
    if extra:
        combined = {k: v for k, v in (state["brief"].get("details", {}) | extra).items() if v is not None}
        if len(combined) > 24:
            raise ValueError("과제별 조건을 24개 이내로 묶어 주세요.")
        changes["details"] = combined
    if changes.get("deliverables") is None:
        changes.pop("deliverables", None)
    if changes.get("reference_status") is None or state["references"]:
        changes.pop("reference_status", None)
    b = state["brief"] | changes
    if b.get("team_size") and b["team_size"] < len(b["members"]):
        raise ValueError("명단이 예상 인원보다 많아요. 전체 인원을 같이 확인해 주세요.")
    if b.get("due_time") and not b.get("due_date"):
        raise ValueError("마감 시각과 함께 날짜를 알려 주세요.")
    if b.get("due_date") and b.get("start_date") and b["due_date"] < b["start_date"]:
        raise ValueError("마감일이 시작일보다 빠릅니다.")
    if presentation(b) and b.get("presentation_date") and b.get("start_date") and b["presentation_date"] < b["start_date"]:
        raise ValueError("구두 발표일이 프로젝트 시작일보다 빠릅니다. 공지의 날짜를 확인해 주세요.")
    if b != state["brief"]:
        old = {m["name"] for m in state["brief"]["members"]}
        new = {m["name"] for m in b["members"]}
        if old - new and (state["plan"] or state["polls"] or state["minutes"]):
            raise ValueError("기록이 있는 팀의 팀원 이름을 삭제하거나 바꿀 수 없습니다. 역할은 수정할 수 있습니다.")
        for name in old - new:
            connections = state.get("miniapp", {})
            connections.get("member_ids", {}).pop(name, None)
            for kind in ("tickets", "devices"):
                entries = connections.get(kind, {})
                for key in [key for key, item in entries.items() if item["member"] == name]:
                    del entries[key]
            state["availability"].pop(name, None)
            state.get("preferences", {}).pop(name, None)
            for question in [*state.get("question_history", []), state.get("team_question")]:
                if question:
                    question["answers"].pop(name, None)
        state["brief"] = b
        state["draft"] = None


def stable_id(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def names(state):
    return [m["name"] for m in state["brief"]["members"]]


def planning_today():
    return datetime.now(KST).date()


def build_plan(state, custom_tasks: list[Task] | None = None, custom_slides: list[Slide] | None = None,
               *, suggest_speakers=True):
    from .production import classify, ROUTES
    b = state["brief"]
    missing = questions(b)["next"]
    # Meeting actions do not require a speaker roster or a finished presentation brief.
    if missing and (suggest_speakers or missing["key"] not in {"presentation_required", "presentation_minutes", "audience"}):
        raise ValueError(missing["prompt"])
    start, end = date.fromisoformat(b["start_date"]), date.fromisoformat(b["due_date"])
    oral = presentation(b)
    talk_date = date.fromisoformat(b["presentation_date"]) if oral and b.get("presentation_date") else None
    first_deadline = min(end, talk_date or end)
    last_deadline = max(end, talk_date or end)
    topic = state["topic"] or b["title"]
    roster = names(state)
    surveys = state.get("preferences", {})
    available_members = [m for m in b["members"] if surveys.get(m["name"], {}).get("available_minutes") != 0]
    loads = Counter({n: 0 for n in roster})

    def owner(*keywords):
        def rank(member):
            name = member["name"]
            survey = surveys.get(name, {})
            preferred = (survey.get("preferred") or member.get("role", "")).lower()
            avoids = any(k in survey.get("avoid", "").lower() for k in keywords)
            wants = any(k in preferred for k in keywords) or ("조장" in keywords and name == b.get("leader"))
            skilled = any(k in survey.get("strengths", "").lower() for k in keywords)
            return avoids, not wants, not skilled, loads[name]
        person = min(available_members, key=rank)["name"]
        loads[person] += 1
        return person

    def task(title, person, at, output, milestone=end):
        day = start + timedelta(days=round((milestone - start).days * at))
        return {"title": title, "owner": person, "due": day.isoformat(), "output": output}

    if custom_tasks is None:
        today = planning_today()
        if first_deadline < today:
            raise ValueError("이미 지난 마감일이 있습니다. 제출·발표 여부와 연장 일정을 확인해 주세요.")
        start = max(start, today)
        if not available_members:
            raise ValueError("모든 팀원이 가용 시간을 0분으로 답했습니다. 범위나 기한을 조정하고 가능한 업무를 확인해 주세요.")
        tasks = [task("범위와 성공 기준 합의", owner("기획", "조장", "pm"), .12, (b.get("success_criteria") or b["purpose"])[:380], first_deadline),
                 task("참고 자료 조사와 근거 정리", owner("조사", "분석", "리서치"), .35, topic + " 근거 목록", first_deadline)]
        kinds = {classify(item) for item in b["deliverables"]}
        comic_video = "video" in kinds and ("comic" in kinds or any(
            re.search(r"웹툰|만화|webtoon|comic", item, re.I) for item in b["deliverables"]))
        if comic_video:
            tasks[1] = task("컷별 시나리오와 대사", owner("대사", "시나리오", "글"), .2,
                            topic[:280] + " 장면별 대사와 전환점", first_deadline)
            if "comic" not in kinds:
                tasks.append(task("웹툰 콘티와 작화", owner(*ROUTES["comic"]["roles"]), .46,
                                  "순서와 대사를 확인한 원화", first_deadline))
        for item in sorted(b["deliverables"], key=lambda x: ROUTES[classify(x)]["fraction"]):
            kind = classify(item)
            route = ROUTES[kind]
            if comic_video and kind == "video":
                tasks.append(task("실제 사용 화면 녹화와 취합", owner("녹화", "취합", "촬영"), .65,
                                  "웹툰 해결 장면과 맞는 녹화 원본", first_deadline))
                tasks.append(task(item[:50] + " 초안 제작", owner("편집", "영상"), .79, item, first_deadline))
                continue
            milestone = first_deadline if kind in {"slides", "script", "talk"} or (
                kind in {"code", "video"} and (oral or "slides" in kinds)) else end
            who = owner(*route["roles"])
            tasks.append(task(item[:50] + " 초안 제작", who, route["fraction"], item, milestone))
        if kinds & {"code", "video", "slides", "script"}:
            editor = owner("자막", "검수", "교정") if comic_video else owner("검수", "테스트", "qa", "편집")
            tasks.append(task("자막·링크 교차 검토" if comic_video else "산출물 통합과 교차 검토", editor,
                              .94 if comic_video else .84, "다른 팀원이 파일을 열고 재생·실행 및 제출 조건 확인", first_deadline))
        if oral:
            rehearsal = max(start, talk_date - timedelta(days=1)) if talk_date else end
            tasks.append(task("발표 리허설과 예상 질문 정리", owner("발표", "기획"), 1 if talk_date else .86, "발표 대본·Q&A 메모", rehearsal))
        tasks.append(task("제출 양식 대조 및 최종 제출", owner("조장", "편집", "검수"), 1, b["submission_format"][:250]))
        for i, person in enumerate(m["name"] for m in available_members if not loads[m["name"]]):
            item = b["deliverables"][i % len(b["deliverables"])]
            tasks.insert(-1, task(item[:47] + " 교차 검토", person, .82, "검토 의견과 반영 확인", first_deadline))
        tasks.sort(key=lambda item: item["due"])
    else:
        if not custom_tasks or len(custom_tasks) > 60:
            raise ValueError("업무는 1~60개로 작성해 주세요.")
        tasks = [t.model_dump(mode="json", exclude_none=True) for t in custom_tasks]
    for t in tasks:
        if t["owner"] not in roster or not b["start_date"] <= t["due"] <= last_deadline.isoformat():
            raise ValueError("각 업무에는 등록된 팀원과 프로젝트 기간 안의 기한이 필요합니다.")
        if t.get("meeting_id") and not any(m["id"] == t["meeting_id"] for m in state["minutes"]):
            raise ValueError("이 팀 회의록에서 후속 업무의 출처를 확인해 주세요.")
        if t["due"] == b["due_date"] and b.get("due_time") and (t.get("due_time") or "") > b["due_time"]:
            raise ValueError("마감일의 업무 시각이 제출 시각보다 늦습니다.")
    slides = []
    if oral and (suggest_speakers or custom_slides is not None):
        minutes = b.get("presentation_minutes") or 5
        stages = [("문제와 대상", .18, b["purpose"][:180]), ("접근 방법", .23, topic[:360] + "의 방법과 선택 근거"),
                  ("결과와 시연", .37, ", ".join(b["deliverables"])[:400]), ("결론과 질의응답", .22, b.get("success_criteria") or "한계와 다음 단계, 예상 질문")]
        available = [m for m in available_members if "발표" not in surveys.get(m["name"], {}).get("avoid", "")]
        speakers = [m["name"] for m in available if any(k in (surveys.get(m["name"], {}).get("preferred") or m.get("role", "")).lower()
                                                        for k in ("발표", "진행", "present"))] or [m["name"] for m in available]
        if custom_slides is None:
            if not speakers:
                raise ValueError("자동으로 제안할 발표자가 없습니다. 가능한 팀원과 의사를 확인하고 발표 구성을 다시 정해 주세요.")
            seconds_left = minutes * 60
            for i, (title, weight, point) in enumerate(stages):
                seconds = round(minutes * 60 * weight) if i < len(stages) - 1 else seconds_left
                seconds_left -= seconds
                slides.append({"title": title, "speaker": speakers[i % len(speakers)], "seconds": seconds, "point": point})
        else:
            slides = [s.model_dump(mode="json", exclude_defaults=True) | {"point": s.point} for s in custom_slides]
            if not slides or len(slides) > 40 or any(s["speaker"] not in roster for s in slides):
                raise ValueError("각 발표 구간에 등록된 발표자를 지정해 주세요.")
            if sum(s["seconds"] for s in slides) != minutes * 60:
                raise ValueError(f"발표 구간을 합하면 {minutes}분이어야 합니다.")
    elif custom_slides:
        raise ValueError("발표가 필요한 프로젝트에서만 발표 구간을 저장할 수 있습니다.")
    body = {"topic": topic, "tasks": tasks, "slides": slides, "timing_assumed": bool(slides and not b.get("presentation_minutes")),
            "audience": b.get("audience") or "", "submission_format": b["submission_format"], "requirements": b.get("requirements") or ""}
    if talk_date:
        body["presentation_date"] = talk_date.isoformat()
    body["inputs_id"] = stable_id([b, state["topic"]])
    body["id"] = stable_id([b, body])
    return body


def save_draft(state, draft):
    if state["brief"].get("member_review_required"):
        state["member_review_started"] = True
    if not state["draft"] or state["draft"]["id"] != draft["id"]:
        previous = state["draft"] or state["plan"]
        if previous and previous["tasks"] != draft["tasks"]:
            summary = workload(previous, names(state), state.get("preferences", {}))
            current = workload(draft, names(state), state.get("preferences", {}))
            if summary["members"] != current["members"]:
                state["prior_load"] = {row["name"]: row["share_percent"] for row in summary["members"]}
        state["draft"] = draft


def refresh_decision(state, previous_inputs):
    """Keep the team's actual tasks on a vote. Never rewrite the approved version."""
    plan = state["draft"] or state["plan"]
    if not plan or plan.get("inputs_id") != previous_inputs or questions(state["brief"])["next"]:
        return
    tasks = [Task(**{k: t[k] for k in Task.model_fields if k in t}) for t in plan["tasks"]]
    slides = [Slide(**s) for s in plan["slides"]]
    save_draft(state, build_plan(state, tasks, slides or None))


def assignment_members(state):
    affected = set()
    for plan in (state.get("plan"), state.get("draft")):
        if plan:
            affected.update(t["owner"] for t in plan["tasks"])
            affected.update(s["speaker"] for s in plan["slides"])
    return [name for name in names(state) if name in affected]


def preference_conflicts(state):
    draft = state.get("draft")
    if not draft:
        return []
    speakers = {slide["speaker"] for slide in draft["slides"]}
    assigned = speakers | {task["owner"] for task in draft["tasks"]}
    surveys = state.get("preferences", {})
    load = workload(draft, names(state), surveys)
    conflicts = {row["name"] for row in load["members"] if row["over_capacity"]}
    conflicts.update(name for name, survey in surveys.items()
                     if (name in assigned and survey.get("available_minutes") == 0)
                     or (name in speakers and "발표" in survey.get("avoid", "")))
    conflicts.update(name for name, item in state.get("change_requests", {}).items()
                     if name in assigned and not item.get("answered_on"))
    return [name for name in names(state) if name in conflicts]


def workload(plan, roster, preferences):
    if not plan:
        return None
    rows = {name: {"name": name, "work_minutes": 0, "coordination_minutes": 0, "unestimated_tasks": 0,
                   "available_minutes": preferences.get(name, {}).get("available_minutes")} for name in roster}
    for task in plan["tasks"]:
        row = rows[task["owner"]]
        row["unestimated_tasks"] += int(task.get("work_minutes") is None or task.get("coordination_minutes") is None)
        for field in ("work_minutes", "coordination_minutes"):
            row[field] += task.get(field) or 0
    totals = [row["work_minutes"] + row["coordination_minutes"] for row in rows.values()]
    complete = not any(row["unestimated_tasks"] for row in rows.values())
    total = sum(totals)
    for row, minutes in zip(rows.values(), totals):
        # Round nonnegative shares to the nearest tenth, half up.
        row["share_percent"] = ((2000 * minutes + total) // (2 * total)) / 10 if complete and total else None
        row["over_capacity"] = row["available_minutes"] is not None and minutes > row["available_minutes"]
    return {"members": list(rows.values()), "known_minutes": total, "estimates_complete": complete,
            "max_share_percent": max(row["share_percent"] for row in rows.values()) if complete and total else None}


def approve(state, draft_id):
    if state.get("plan") and state["plan"]["id"] == draft_id and not state["draft"]:
        return
    draft = state.get("draft")
    if not draft or draft["id"] != draft_id:
        raise ValueError("초안이 바뀌었습니다. 최신 초안을 확인한 뒤 승인해 주세요.")
    responses = draft.get("reviews", {})
    if any(v["decision"] == "조정 요청" for v in responses.values()):
        raise ValueError("조정 요청이 남아 있습니다. 당사자와 협의한 뒤 수정안을 제시해 주세요.")
    required = assignment_members(state) if state["brief"].get("member_review_required") else preference_conflicts(state)
    waiting = [n for n in required if responses.get(n, {}).get("decision") != "수락"]
    if waiting:
        raise ValueError("현재 초안에 당사자 수락이 필요합니다. 확인 대기 · " + ", ".join(waiting))
    def identity(task):
        return tuple(task.get(k) for k in ("title", "owner", "due", "due_time", "output", "milestone", "done_when", "meeting_id"))
    old_tasks = {identity(t): t for t in (state.get("plan") or {}).get("tasks", [])}
    tasks = []
    for i, t in enumerate(draft["tasks"], start=1):
        old = old_tasks.get(identity(t), {})
        tasks.append(t | {"id": str(i), "status": old.get("status", "대기")})
    if state.get("alignment") and (state.get("plan") or {}).get("id") != draft_id:
        state["alignment_epoch"] = state.get("alignment_epoch", 0) + 1
    state["plan"] = draft | {"tasks": tasks}
    state["draft"] = None


def meeting_options(state, duration):
    roster = names(state)
    missing = [n for n in roster if n not in state["availability"]]
    if missing or not roster:
        return {"missing": missing, "slots": []}
    common = None
    for name in roster:
        intervals = sorted((datetime.fromisoformat(w["start"]), datetime.fromisoformat(w["end"])) for w in state["availability"][name])
        merged = []
        for a, b in intervals:
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
            else:
                merged.append((a, b))
        common = merged if common is None else [(max(a,c), min(b,d)) for a,b in common for c,d in merged if max(a,c) < min(b,d)]
    length = timedelta(minutes=duration)
    return {"missing": [], "slots": [{"start": a.astimezone(KST).isoformat(), "end": (a+length).astimezone(KST).isoformat()}
                                     for a,b in common if a+length <= b][:8]}


def checklist(state):
    b = state["brief"]
    items = [{"name": x, "evidence": state["evidence"].get(x, ""),
              "local_path": state.get("evidence_paths", {}).get(x, "")} for x in b["deliverables"]]
    tasks = (state["plan"] or {}).get("tasks", [])
    return {"items": items, "open_tasks": sum(t["status"] != "완료" for t in tasks),
            "format": b.get("submission_format") or "", "requirements": b.get("requirements") or ""}
