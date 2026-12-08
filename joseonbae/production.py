"""Deterministic production files from team inputs. No model or external writes."""
from datetime import datetime
from io import BytesIO
import json
import re

from pydantic import Field

from .workflow import Input, KST, Name, Short, presentation, stable_id
from . import video_example


def route(label, roles, fraction, tool, first, check):
    return dict(label=label, roles=roles, fraction=fraction, tool=tool, first=first, check=check)


ROUTES = {
    "comic": route("웹툰", ("웹툰", "작화", "그림", "콘티", "일러스트", "디자인"), .46, "컷별 콘티와 대사",
                   "장면마다 한 줄 대사와 화면 구성을 맞추기", "컷을 순서대로 읽고 문제와 해결이 드러나는지 확인"),
    "code": route("코딩", ("개발", "구현", "코드", "코딩", "프론트", "백엔드", "python"), .43, "VS Code · GitHub Issues",
                  "사용자 행동 한 가지를 입력 → 처리 → 결과로 나눠 구현", "새 환경에서 실행하고 정상·빈 입력 테스트 통과"),
    "video": route("영상", ("영상", "촬영", "편집", "연출"), .59, "Clipchamp · Premiere Pro용 SRT",
                   "시연 화면을 정하고 컷별 내레이션 녹음", "첫·마지막 자막 싱크, 길이, 음원 사용권 확인"),
    "slides": route("PPT", ("디자인", "슬라이드", "ppt", "피피티", "시각화"), .68, "PowerPoint · Google Slides",
                    "장마다 주장 하나와 근거 또는 시연 화면 배치", "다른 기기에서 글꼴, 출처, 영상 재생 확인"),
    "script": route("발표 대본", ("대본", "발표", "원고", "진행"), .74, "발표자 노트 · Markdown",
                    "장마다 읽을 문장과 다음 장으로 넘길 말 작성", "화자와 구간 합계 확인 후 소리 내어 검산"),
    "talk": route("구두 발표", ("발표", "진행", "피칭"), .76, "발표자 노트 · 타이머",
                  "청중에게 남길 결론을 정하고 화자별로 연습", "제한 시간 내 발표하고 예상 질문에 근거로 답하기"),
    "report": route("보고서", ("작성", "보고서", "편집", "조사"), .62, "Word · Google Docs용 원고",
                    "주장과 근거를 짝지어 단락별로 작성", "인용 원문, 분량과 제출 양식 대조"),
    "other": route("기타 산출물", ("기획", "작성", "검수"), .65, "제작 체크리스트",
                   "제출 형식에 맞는 최소 예시 하나 만들기", "작성자 외 한 명이 파일과 평가 기준을 대조"),
}
PATTERNS = [
    ("video", r"영상|동영상|녹화|비디오|video|mp4|숏폼|릴스"),
    ("comic", r"웹툰|만화|webtoon|comic"),
    ("script", r"대본|(?<!자바)스크립트|발표\s*원고|\bscript\b"),
    ("slides", r"ppt|슬라이드|발표\s*자료|피피티|\bslides?\b|deck"),
    ("code", r"구현|코드|코딩|앱|웹\s*(?:사이트|서비스|페이지)|프로토타입|개발|github|소프트웨어|javascript|자바스크립트|python|프로그램|repository"),
    ("report", r"보고서|논문|제안서|기획서|report|docx"),
    ("talk", r"발표|pitch|프레젠테이션|presentation"),
]


def classify(item):
    return next((k for k, pattern in PATTERNS if re.search(pattern, item, re.I)), "other")


def current(state):
    plan = state["draft"] or state["plan"]
    if plan and plan["inputs_id"] == stable_id([state["brief"], state["topic"]]):
        return plan
    return None


def board(state):
    b, plan = state["brief"], current(state)
    demo = video_example.active(state)
    today = datetime.now(KST).date().isoformat()
    tasks = (plan or {}).get("tasks", [])
    outstanding = sorted((t for t in tasks if t.get("status") != "완료"), key=lambda t: t["due"])
    items = []
    for item in b["deliverables"]:
        key = classify(item)
        route = ROUTES[key]
        t = next((t for t in tasks if item == t["output"] or t["title"] == item[:50] + " 초안 제작"), None)
        if not t:
            matches = [t for t in tasks if item.lower() in (t["title"] + " " + t["output"]).lower()]
            if len(matches) == 1:
                t = matches[0]
        items.append({"name": item, "kind": key, "owner": t["owner"] if t else "", "due": t["due"] if t else "",
                      **{k: route[k] for k in ("tool", "first", "check")}})
    kinds = {i["kind"] for i in items}
    if presentation(b) and not kinds & {"script", "talk"}:
        items.append({"name": "발표 대본 제안", "kind": "script",
                      "owner": ", ".join(dict.fromkeys(s["speaker"] for s in (plan or {}).get("slides", []))),
                      "due": b.get("presentation_date") or "", **{k: ROUTES["script"][k] for k in ("tool","first","check")}})
    gaps = [m["name"] for m in b["members"] if not (m.get("role") or state.get("preferences", {}).get(m["name"], {}).get("preferred"))]
    return {"items": sorted(items, key=lambda x: ROUTES[x["kind"]]["fraction"]), "today": today,
            "cuts": (video_example.cuts(demo) if demo else video_rows(b, None)) if plan and "video" in kinds else [],
            "unassigned_roles": gaps, "next": outstanding[:4],
            "late": sum(t["due"] < today for t in outstanding), "remaining": len(outstanding),
            "phase": "초안" if state["draft"] else "확정" if plan else "재검토" if state["plan"] else "준비"}


class Scene(Input):
    title: Name
    text: Short = Field(min_length=1, description="슬라이드 본문 또는 영상 화면 설명")
    narration: Short = Field(min_length=1, description="읽을 문장 또는 자막")
    seconds: int = Field(ge=1, le=7200, description="이 영상 컷의 초")


def stamp(seconds):
    return f"{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}"


def clean(text):
    return " ".join(text.replace("-->", "→").split())


def goal_lines(b):
    return [b["title"], b.get("target_user") or "대상 합의 필요", b["purpose"],
            b.get("success_criteria") or "검증 방법 합의 필요"]


def slide_rows(state):
    b, plan = state["brief"], current(state)
    title, target, purpose, criteria = goal_lines(b)
    rows = (plan or {}).get("slides") or [
        {"title": "프로젝트 목표", "point": purpose},
        {"title": "필요한 사람", "point": target},
        {"title": "제작 범위", "point": ", ".join(b["deliverables"])},
        {"title": "성공 기준", "point": criteria},
    ]
    return [{**s, "point": s.get("point") or s["title"],
             "narration": s.get("narration") or f"{s['title']}에 대해 말씀드리겠습니다. {s.get('point') or purpose}"}
            for s in rows]


def video_rows(b, scenes):
    duration = b.get("video_seconds") or 60
    if scenes:
        if sum(s.seconds for s in scenes) != duration:
            raise ValueError(f"컷을 합하면 {duration}초여야 합니다. 영상 길이와 컷별 시간을 확인해 주세요.")
        return [s.model_dump() for s in scenes]
    title, target, purpose, criteria = goal_lines(b)
    cuts = [("상황", "대상이 겪는 불편을 보여 주는 장면", f"이 프로젝트는 {target}을 위한 제안입니다." if b.get("target_user") else title),
            ("목표", "문제와 해결 목표를 한 화면으로 비교", purpose),
            ("시연", "핵심 행동 한 가지의 시작 화면부터 결과까지 녹화", "실제 사용 과정을 함께 보겠습니다."),
            ("검증", "결과를 평가 기준과 나란히 보여 주기", criteria)]
    ends = [0, round(duration*.15), round(duration*.35), round(duration*.80), duration]
    return [dict(title=t, text=visual, narration=n, seconds=ends[i+1]-ends[i]) for i,(t,visual,n) in enumerate(cuts)]


def production_files(state, scenes=None, include_deck=False):
    plan, b = current(state), state["brief"]
    if not plan:
        raise ValueError("현재 조건으로 계획 초안을 먼저 만들어 주세요.")
    view = board(state)
    kinds = {i["kind"] for i in view["items"]}
    if scenes is not None and ("video" not in kinds or not scenes):
        raise ValueError("영상 산출물을 추가하고 한 컷 이상 입력해 주세요.")
    title, target, purpose, criteria = goal_lines(b)
    goal = f"# {title}\n\n대상 · {target}\n\n{purpose}\n\n완료 기준 · {criteria}\n\n제출 · {b['due_date']} · {b['submission_format']}"
    files = {"제작계획.md": goal + f"\n\n## {view['phase']} 분담과 확인 사항\n\n" + "\n\n".join(
        f"### {i['name']} · {i['owner'] or '분담 확인 필요'} · {i['due'] or '기한 확인 필요'}\n{i['tool']}\n\n- {i['first']}\n- [ ] {i['check']}"
        for i in view["items"])}
    if kinds & {"slides", "script", "talk"}:
        rows = slide_rows(state)
        files["발표/장별원고.md"] = "\n\n".join(f"## {i}. {s['title']}\n\n{s['point']}" for i,s in enumerate(rows, 1))
        if "slides" in kinds and include_deck:
            files["발표/슬라이드초안.pptx"] = pptx_bytes(title, rows, bool(plan["slides"] or "script" in kinds))
        if plan["slides"] or "script" in kinds:
            elapsed = 0
            script = ["# 발표 대본 초안"]
            if plan["timing_assumed"]:
                script.append("발표 시간 미정으로 5분을 가정했습니다.")
            for i,s in enumerate(rows, 1):
                seconds = s.get("seconds", 0)
                timing = f" · {stamp(elapsed)}–{stamp(elapsed+seconds)} · {s['speaker']}" if seconds else ""
                script.append(f"## {i}. {s['title']}{timing}\n\n{s['narration']}")
                elapsed += seconds
            if elapsed:
                script.append(f"합계 {elapsed}초")
            files["발표/발표대본.md"] = "\n\n".join(script)
    if "video" in kinds:
        shots = ["# 영상 컷 구성 초안", "길이 미정으로 60초를 가정했습니다." if not b.get("video_seconds") else f"총 {b['video_seconds']}초"]
        subtitles, at = [], 0
        demo = video_example.active(state)
        if demo:
            files["웹툰/콘티와대사.md"] = video_example.comic_script(demo)
        for i,s in enumerate(video_rows(b, scenes) if scenes else view["cuts"], 1):
            end = at + s["seconds"]
            shots.append(f"## {i}. {s['title']} · {stamp(at)}–{stamp(end)}\n\n화면 · {s['text']}\n\n내레이션 · {s['narration']}")
            subtitles.append(f"{i}\n{stamp(at)},000 --> {stamp(end)},000\n{clean(s['narration'])}\n")
            at = end
        files["영상/촬영대본.md"] = "\n\n".join(shots) + "\n\n편집 후 자막 길이와 실제 발화를 대조하고 초상권·음원 이용 조건을 확인하세요."
        files["영상/자막.srt"] = "\n".join(subtitles)
    if "code" in kinds:
        files["개발/README.md"] = goal + "\n\nPython 3에서 \x60python -m unittest -v\x60로 기본 테스트를 실행하세요. 프로젝트 설명을 읽어 입력을 검사하는 예제입니다. 팀의 실제 핵심 동작과 검증 조건으로 확장하세요."
        files["개발/작업요청.md"] = goal + "\n\n## GitHub Issue 초안\n- [ ] 사용자 행동 하나와 예상 결과 합의\n- [ ] 정상·빈 입력 처리 구현\n- [ ] 새 환경에서 재현 후 시연 장면 기록"
        files["개발/project.json"] = json.dumps({"title": title, "purpose": purpose, "acceptance": criteria}, ensure_ascii=False, indent=2)
        files["개발/main.py"] = '''import json
from pathlib import Path


def project_goal(data):
    if not all(isinstance(data.get(k), str) and data[k].strip() for k in ("title", "purpose", "acceptance")):
        raise ValueError("제목, 목표, 검증 조건이 필요합니다.")
    return data["title"] + " · " + data["purpose"] + " → " + data["acceptance"]


if __name__ == "__main__":
    print(project_goal(json.loads(Path(__file__).with_name("project.json").read_text(encoding="utf-8"))))
'''
        files["개발/test_main.py"] = '''import json
import unittest
from pathlib import Path
from main import project_goal


class ProjectTest(unittest.TestCase):
    def test_team_goal(self):
        data = json.loads(Path(__file__).with_name("project.json").read_text(encoding="utf-8"))
        self.assertIn(data["purpose"], project_goal(data))

    def test_missing_goal(self):
        with self.assertRaises(ValueError):
            project_goal({})
'''
    if "report" in kinds:
        files["보고서/보고서초안.md"] = goal + "\n\n## 문제와 근거\n\n## 조사 방법\n\n## 결과와 한계\n\n## 참고 자료\n" + "\n".join(
            "- " + r["name"] + " · 원문과 인용 위치 확인 필요" for r in state["references"])
    return files


def pptx_bytes(title, rows, speech):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt
    from pptx.enum.text import MSO_AUTO_SIZE
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    deck.core_properties.title = clean(title)
    deck.core_properties.author = "조선배"
    for i, row in enumerate(rows, 1):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        dark = i == 1
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor.from_string("152F42" if dark else "FAF9F4")

        def text(value, top, height, size, color, bold=False):
            frame = slide.shapes.add_textbox(Inches(.9), Inches(top), Inches(11.53), Inches(height)).text_frame
            frame.word_wrap = True
            frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
            frame.text = clean(value)
            font = frame.paragraphs[0].font
            font.name, font.size, font.bold = "맑은 고딕", Pt(size), bold
            font.color.rgb = RGBColor.from_string(color)

        text(f"{i:02}  /  {len(rows):02}     {clean(title)[:36]}", .55, .64, 16, "8DE2C1" if dark else "146354", True)
        text(row["title"], 1.65, 1.85, 35 if len(row["title"]) < 42 else 25, "FFFFFF" if dark else "152F42", True)
        text(row["point"][:155] + ("…" if len(row["point"]) > 155 else ""), 3.73, 3.08, 22 if len(row["point"]) < 100 else 19,
             "E2EAF1" if dark else "2C4458")
        notes = [row["point"]]
        if speech:
            if row.get("speaker"):
                notes.append(f"{row['speaker']} · {row['seconds']}초")
            notes.append(row["narration"])
        slide.notes_slide.notes_text_frame.text = "\n\n".join(notes)
    buf = BytesIO()
    deck.save(buf)
    return buf.getvalue()
