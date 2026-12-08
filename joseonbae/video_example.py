"""A separate, fictional four-person video workshop built from the Be My Agent notice."""
import asyncio
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

from .references import reference
from .workflow import Brief, KST, Task, build_plan, save_draft

OFFICIAL = "https://arena.aifactory.space/bemyagent"
PAGES = {
    ("arena.aifactory.space", "/bemyagent"),
    ("arena.aifactory.space", "/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673"),
    ("aifactory.space", "/ko/competitions/9323"),
}
# Verified on 2026-12-07. Use only for these contest pages, and identify offline use.
SNAPSHOT = ("2026 비 마이 에이전트 공모전\n작품 제출 마감 2026.12.11(금) 15:00\n"
            "시연 영상 링크 · 5분 이내\n에이전트의 실제 사용 과정과 결과를 영상에 담습니다.")
TITLE = "비 마이 에이전트 시연 영상"
LINK = "시연 영상 링크"
ASSETS = ("시나리오", "웹툰 원화", "녹화본", "편집 영상", "자막")


def official_url(url):
    try:
        p = urlsplit(url.strip())
        return p.scheme == "https" and (p.netloc.lower(), p.path.rstrip("/")) in PAGES
    except ValueError:
        return False


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript", "svg", "template"}:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript", "svg", "template"}:
            self.skip = max(0, self.skip - 1)

    def handle_data(self, text):
        if not self.skip and text.strip():
            self.parts.append(text.strip())


async def _fetch():
    # The input URL never becomes a request target. No query strings or redirects.
    async with httpx.AsyncClient(timeout=3, follow_redirects=False, trust_env=False) as client:
        async with client.stream("GET", OFFICIAL, headers={"Accept":"text/html"}) as r:
            r.raise_for_status()
            if "text/html" not in r.headers.get("content-type", ""):
                return ""
            data = bytearray()
            async for chunk in r.aiter_bytes():
                data.extend(chunk)
                if len(data) > 2_000_000:
                    return ""
    page = VisibleText()
    page.feed(data.decode("utf-8", errors="replace"))
    return "\n".join(page.parts)


def is_contest(text):
    compact = re.sub(r"\s+", "", text).lower()
    return bool(re.search(r"2026(?:년)?(?:비마이에이전트|bemyagent)", compact))


def conditions(text):
    """Extract submission dates separately from registration, judging and announcements."""
    compact = re.sub(r"\s+", "", text).replace("：", ":")
    pattern = (r"(?:작품제출(?:마감|기한|일시)?|영상제출마감|제출(?:마감|기한|일시)|마감일시)"
               r"(?:일시|일)?[:·|~-]*(?:(20\d\d)[년./-])?(\d{1,2})[월./-](\d{1,2})(?:일)?"
               r"(?:\([월화수목금토일](?:요일)?\))?(오전|오후)?(?:(\d{1,2})(?::(\d\d)|시(?:(\d{1,2})분)?))?")
    dates, times, limits = set(), set(), set()
    for year, month, day, meridian, hour, minutes, spoken in re.findall(pattern, compact):
        try:
            dates.add(date(int(year or "2026"), int(month), int(day)).isoformat())
        except ValueError:
            raise ValueError("제출 날짜를 읽기 어려워요. 요강의 마감일을 확인해 주세요.") from None
        if hour:
            h = int(hour) if not meridian else int(hour) % 12 + (12 if meridian == "오후" else 0)
            m = int(minutes or spoken or 0)
            if h > 23 or m > 59:
                raise ValueError("제출 시각을 확인해 주세요.")
            times.add(f"{h:02}:{m:02}")
    for amount, unit in re.findall(r"(?:시연)?영상(?:링크|주소|길이|분량|제출|필수|URL|은|는|제한|최대|·|:|\(|\||,|·)*(\d{1,3})(분|초)(?!\d)", compact, re.I):
        limits.add(int(amount) * (60 if unit == "분" else 1))
    for amount, unit in re.findall(r"(\d{1,3})(분|초)(?:이내|이하)(?:의)?시연영상", compact):
        limits.add(int(amount) * (60 if unit == "분" else 1))
    if any(len(values)>1 for values in (dates, times, limits)):
        raise ValueError("자료에 마감이나 영상 분량이 여러 개예요. 최신 요강 한 부로 다시 시작해 주세요.")
    return dict(due=next(iter(dates),None), time=next(iter(times),None), limit=next(iter(limits),None))


async def official_reference():
    try:
        text = await asyncio.wait_for(_fetch(), timeout=4)
    except (httpx.HTTPError, TimeoutError):
        text = ""
    facts = conditions(text) if is_contest(text) else {}
    live = bool(facts) and all(facts.values())
    if not live:
        cached = conditions(SNAPSHOT)
        if any(value and value != cached[k] for k,value in facts.items()):
            raise ValueError("공식 공지에서 변경된 조건이 보여요. 최신 요강 PDF로 확인해 주세요.")
        facts = cached
    label = "공식 페이지" if live else "공식 요강 저장본 · 2026.12.07 확인"
    return notice_reference(facts, label), facts


def notice_reference(facts, label):
    """Rebuild the same reference when the Slack user confirms a preview."""
    # Keep only the three relevant facts. Avoid importing unrelated deadlines or page instructions.
    summary = (f"2026 비 마이 에이전트 공모전\n작품 제출 마감 {facts['due']} {facts['time']} (한국 시간)\n"
               f"시연 영상 링크 · {facts['limit']}초 이내\n실제 사용 과정과 결과를 담습니다.")
    ref = reference(label, text=summary)
    ref["source_url"] = OFFICIAL
    return ref


async def source(url="", pdf_base64="", filename="요강.pdf"):
    if bool(url.strip()) == bool(pdf_base64):
        raise ValueError("공식 요강 링크 또는 PDF 중 하나를 주세요.")
    if url.strip():
        if not official_url(url):
            raise ValueError("비 마이 에이전트 공식 대회 링크를 붙여넣거나 요강 PDF를 올려 주세요.")
        ref, facts = await official_reference()
        return [ref], facts, ref["name"]
    if not filename.lower().endswith(".pdf"):
        raise ValueError("요강 PDF 파일을 선택해 주세요.")
    pdf = reference(filename, file_base64=pdf_base64)
    if not is_contest(pdf["text"]):
        raise ValueError("이 PDF에서 2026 비 마이 에이전트 공모전명을 확인하지 못했어요. 공식 요강 링크나 PDF를 확인해 주세요.")
    facts = conditions(pdf["text"])
    if all(facts.values()) and re.search(r"영상.{0,24}(?:링크|URL|주소)", re.sub(r"\s+", "", pdf["text"]), re.I):
        return [pdf], facts, "업로드한 PDF"
    ref, official = await official_reference()
    if any(value and value != official[k] for k,value in facts.items()):
        raise ValueError("PDF와 공식 요강의 마감 또는 영상 제한이 달라요. 최신 요강을 확인해 주세요.")
    return [pdf, ref], official, "PDF + " + ref["name"] + "에서 빠진 조건 보완"


MEMBERS = [("하늘","시나리오·대사","이야기 구성"),("윤","웹툰 콘티·작화","인물과 표정 그리기"),
           ("여름","화면 녹화·영상 편집","장면 전환과 음성 편집"),("해솔","파일 관리·자막·검수","버전 비교와 자막 교정")]
IDEAS = ["마감 일주일 전, 읽고도 답이 없는 단체방", "그림을 잘 그리는 팀원이 파일 정리만 맡았다면?",
         "최종, 진짜 최종, 진짜 진짜 최종 중에 어떤 파일이지?", "영상은 완성했는데 심사위원이 링크를 못 연다면?"]
# Each row is a comic panel followed by the actual interaction to record for the film.
PANELS = [
    ("요강 한 장으로 시작", "하늘이 공모전 링크를 올리자 나머지 세 명이 마감일을 찾느라 각자 스크롤한다.",
     "하늘", "우리 일주일 남았어. 영상은 몇 분까지지?", "공식 링크 또는 요강 PDF 하나를 넣고 제출 시각과 영상 제한이 표시되는 화면을 녹화한다.", 15),
    ("첫 장면 고르기", "말풍선이 비어 있던 단체방에 네 사람의 서로 다른 첫 장면이 하나씩 차오른다.",
     "해솔", "다들 ‘최종’ 파일이 세 개였던 적 있지? 그걸로 시작하자.", "팀 활동에서 아이디어를 하나 더 적고 투표 후보를 불러온다. 실제 투표 결과가 있을 때만 보여 준다.", 25),
    ("강점에 맞춰 분담", "그림을 그리던 윤이 손을 들고, 여름은 이어폰을 끼며 편집 화면을 펼친다.",
     "윤", "내가 웹툰을 그릴게. 여름아, 완성된 컷을 이어 줄래?", "팀원별 희망 역할과 분담안을 비교한다. 업무량을 확인하고 필요하면 담당자를 바꾼다.", 30),
    ("일주일 거꾸로 세기", "달력의 마지막 칸에서 거꾸로 선이 이어진다. 웹툰 완성일과 편집 시작일이 맞닿는다.",
     "여름", "넷째 날까지 원화를 받으면 남은 사흘에 녹화랑 편집이 가능해.", "7일 일정에서 시나리오, 콘티, 원화, 녹화, 편집 순서와 공통 회의 후보를 보여 준다.", 30),
    ("원화부터 영상까지", "비슷한 이름의 원화가 쌓인다. 해솔이 버전별로 묶은 여섯 컷을 여름에게 건넨다.",
     "해솔", "원화 2판은 이 폴더에 있어. 이걸로 영상 만들면 돼.", "프로젝트 폴더에서 파일 위치를 확인하고 웹툰 원화와 실제 사용 화면을 번갈아 편집한다.", 45),
    ("마감 알림과 마지막 재생", "전날 알림을 본 하늘이 로그인하지 않은 창에서 재생을 누른다. 네 명의 표정이 풀린다.",
     "하늘", "다른 기기에서도 끝까지 재생돼. 이제 이 링크를 제출하자.", "캘린더 알림 파일과 제출 점검표를 보여 준다. 실제 영상 링크는 재생을 확인한 다음 기록한다.", 35)
]


def build_example(facts, source_label):
    deadline = date.fromisoformat(facts["due"])
    if not 30 <= facts["limit"] <= 7200:
        raise ValueError("영상 제한을 다시 확인해 주세요. 이 예시는 30초 이상의 시연 영상용입니다.")
    days = [(deadline-timedelta(days=6-i)).isoformat() for i in range(7)]
    target = min(180, facts["limit"])
    limit = f"{facts['limit']//60}분" if facts["limit"]%60==0 else f"{facts['limit']}초"
    brief = Brief(title=TITLE, reference_status="none", target_user="조선배를 처음 보는 공모전 심사위원",
                  purpose="네 명의 팀플을 웹툰으로 그린 뒤, 조선배 사용 화면과 함께 영상으로 만들어요.",
                  success_criteria="웹툰 속 문제를 실제 조선배로 해결하는 과정과 결과가 보이고 영상 링크가 끝까지 재생됩니다.",
                  members=[{"name":n,"role":r} for n,r,_ in MEMBERS], start_date=days[0],due_date=days[-1],
                  deliverables=[LINK], video_seconds=target, presentation_required=False, member_review_required=True,
                  submission_format=f"{days[-1]} {facts['time']} (한국 시간)까지 {limit} 이내 시연 영상 링크 제출",
                  requirements="실제 사용 과정과 실행 결과를 담습니다. 웹툰과 7일 일정은 가상 팀의 제작 방식입니다.")
    rows = [
        (0,"팀플 문제 브레인스토밍","하늘","네 명의 아이디어와 첫 장면 후보",30,10),
        (1,"팀플 시나리오와 대사 쓰기","하늘","요강 입력부터 제출 점검까지 여섯 장면의 대사",50,10),
        (2,"조선배 기능별 웹툰 콘티 그리기","윤","인물 대사와 실제 기능을 짝지은 6컷 콘티",45,5),
        (3,"웹툰 원화 6컷 완성하기","윤","인물과 말풍선을 확인한 웹툰 원화 2판",65,5),
        (3,"원화 버전과 파일 위치 정리하기","해솔","원화 6컷의 순서와 최종 버전을 정리한 파일 목록",20,10),
        (4,"조선배 실제 사용 화면 녹화하기","여름","개인정보를 가린 기능별 화면 녹화본",40,5),
        (5,"웹툰과 녹화본을 영상으로 편집하기","여름","웹툰 장면과 실제 실행 결과가 이어지는 편집본",65,5),
        (5,"자막과 음성 맞추기","해솔","처음과 마지막 자막의 시점까지 확인한 SRT",40,5),
        (6,"다른 기기에서 영상 링크 확인하기","해솔","로그아웃한 창에서 재생과 길이, 접근 권한을 확인한 기록",15,5),
        (6,f"{facts['time']} 전에 영상 링크 제출하기","하늘",LINK,10,5)
    ]
    tasks = [Task(title=t,owner=n,due=days[i],output=o,work_minutes=w,coordination_minutes=c) for i,t,n,o,w,c in rows]
    panels, elapsed = [], 0
    for i,(title,comic,speaker,line,capture,weight) in enumerate(PANELS):
        end = round(sum(p[-1] for p in PANELS[:i+1])*target/180)
        panels.append(dict(title=title,comic=comic,speaker=speaker,line=line,capture=capture,seconds=end-elapsed))
        elapsed = end
    meta = {**facts, "source":source_label,"days":days,"panels":panels,"target":target,
            "files":{kind:[] for kind in ASSETS}}
    return brief,tasks,meta


def seed(state, refs, tasks, meta, *, guided=False):
    state["video_example"] = meta
    state["references"] = refs
    state["brief"]["reference_status"] = "provided"
    if guided:
        # Keep the example storyboard and suggested tasks, never pre-fill personal replies.
        for member in state["brief"]["members"]:
            member["role"] = ""
        save_draft(state, build_plan(state, tasks))
        return
    state["ideas"] = list(IDEAS)
    state["preferences"] = {n:dict(strengths=s,preferred=r,avoid="",available_minutes=150) for n,r,s in MEMBERS}
    state["availability"] = {n:[{"start":meta["days"][3]+f"T{18+i//2}:00:00+09:00",
                                "end":meta["days"][3]+"T20:00:00+09:00"}] for i,(n,_,_) in enumerate(MEMBERS)}
    # A fresh rehearsal gives voters time even if the example's first day has passed.
    now = datetime.now(KST)
    deadline = datetime.fromisoformat(meta["due"] + "T" + meta["time"] + ":00+09:00")
    until = min(now + timedelta(hours=2), deadline) if deadline > now else now + timedelta(hours=2)
    state["polls"].append(dict(id=uuid4().hex[:12],title="웹툰 첫 장면으로 어떤 상황이 좋을까요?",
                               kind="주제",options=list(IDEAS),closes_at=until.isoformat(),single_nominee=False,votes={},closed=False,winner=None))
    save_draft(state,build_plan(state,tasks))


def active(state):
    meta, b = state.get("video_example"),state["brief"]
    if (meta and b.get("title")==TITLE and b["deliverables"]==[LINK] and not b.get("presentation_required")
            and b.get("video_seconds")==meta["target"] and b.get("due_date")==meta["due"]
            and b.get("start_date")==meta["days"][0]):
        if state.get("topic"):
            panels = list(meta["panels"])
            panels[1] = {**panels[1], "line": "첫 장면은 이걸로 가자. " + state["topic"],
                         "capture": "팀 활동에서 마감한 주제 투표의 결과를 보여 준다."}
            return {**meta, "panels": panels}
        return meta
    return None


def cuts(meta):
    return [dict(title=p["title"],seconds=p["seconds"],text=p["comic"]+" → "+p["capture"],
                 narration=p["speaker"]+" · "+p["line"]) for p in meta["panels"]]


def comic_script(meta):
    return "# 조선배 웹툰 콘티 · 6컷\n\n" + "\n\n".join(
        f"## {i}. {p['title']}\n\n그림 · {p['comic']}\n\n{p['speaker']}  “{p['line']}”\n\n이어 찍을 화면 · {p['capture']}"
        for i,p in enumerate(meta["panels"],1)) + "\n"
