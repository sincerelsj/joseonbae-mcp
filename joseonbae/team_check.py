"""Keep team decisions separate from suggestions and inferred matches."""
from datetime import date, datetime, timedelta
import re

from . import workflow
from .workflow import KST, names, presentation, stable_id


def checkpoints(state):
    b = state["brief"]
    if not b.get("start_date") or not b.get("due_date"):
        return None
    target = b.get("presentation_date") if presentation(b) else None
    anchor = min(target or b["due_date"], b["due_date"])
    start = max(date.fromisoformat(b["start_date"]), workflow.planning_today())
    end = date.fromisoformat(anchor)
    if start > end:
        return None
    length = (end - start).days
    # Reserve the day before the first deliverable for fixes if there's time.
    draft = max(start, end - timedelta(days=4))
    review = max(draft + timedelta(days=1 if length else 0), end - timedelta(days=3))
    return {"basis": "발표" if target == anchor else "제출", "target": anchor,
            "draft": draft.isoformat(), "review": review.isoformat(), "tight": length < 3}


def elapsed(start, end):
    if not start or not end:
        return None
    seconds = (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()
    return int(seconds) if seconds >= 0 else None


def summary(state):
    created = state.get("created_at")
    first_topic = min((p["closed_at"] for p in state["polls"]
                       if p["kind"] == "주제" and p.get("closed_at") and p.get("winner")), default=None)
    plan = state["draft"] or state["plan"] or {}
    reviews = plan.get("reviews", {})
    answers = [r["preference_met"] for r in reviews.values()
               if r.get("decision") == "수락" and isinstance(r.get("preference_met"), bool)]
    checks = state.get("draft_checks", [])
    changes = state.get("change_requests", {})
    return {
        "topic_seconds": elapsed(created, first_topic),
        "start_seconds": elapsed(created, state.get("first_task_started_at")),
        "checkpoints": checkpoints(state),
        "prior_load": state.get("prior_load", {}),
        "preferred": {"yes": sum(answers), "answered": len(answers), "team": len(names(state))},
        "changes": changes,
        "outline": state.get("review_outline"),
        "checks": checks,
        "mid_fixed": sum(x["first_stage"] == "중간" and x["status"] == "수정 완료" and
                         x["fixed_at_stage"] == "중간" for x in checks),
        "final_new": sum(x["first_stage"] == "최종" for x in checks),
    }


def set_outline(state, question, outline):
    question, outline = question.strip(), [x.strip() for x in outline if x.strip()]
    if not question or not outline or len(outline) > 12 or len(set(outline)) != len(outline):
        raise ValueError("공통 질문과 서로 다른 목차를 1~12개 적어 주세요.")
    updated = {"question": question, "sections": outline}
    if state.get("alignment") and state.get("review_outline") != updated:
        state["alignment_epoch"] = state.get("alignment_epoch", 0) + 1
    state["review_outline"] = updated


def add_check(state, stage, section, evidence, conclusion, issue):
    basis = state.get("review_outline")
    if not basis or section not in basis["sections"]:
        raise ValueError("합의한 공통 질문과 목차를 먼저 저장해 주세요.")
    evidence, conclusion, issue = (x.strip() for x in (evidence, conclusion, issue))
    if not evidence or not conclusion or not issue:
        raise ValueError("근거와 결론 원문, 두 문장에서 확인할 점을 모두 적어 주세요.")
    # Revisiting the same pair at final assembly is not a second discovery.
    key = stable_id([re.sub(r"\s+", "", x).casefold() for x in (section, evidence, conclusion)])
    items = state.setdefault("draft_checks", [])
    if any(x["id"] == key for x in items):
        return "이미 기록한 두 문장입니다. 기존 검토에서 수정 결과를 남겨 주세요."
    if len(items) >= 40:
        raise ValueError("검토는 40건까지 기록할 수 있습니다.")
    items.append(dict(id=key, question=basis["question"], section=section, evidence=evidence,
                      conclusion=conclusion, issue=issue, first_stage=stage, status="수정 대기",
                      created_at=datetime.now(KST).isoformat()))
    return "팀이 확인한 불일치를 기록했습니다."


def resolve(state, check_id, stage, revision):
    item = next((x for x in state.get("draft_checks", []) if x["id"] == check_id), None)
    if not item or not revision.strip() or item["status"] == "수정 완료":
        raise ValueError("미해결 항목과 작성자가 확인한 수정 내용을 입력해 주세요.")
    if item["first_stage"] == "최종" and stage == "중간":
        raise ValueError("최종 취합에서 발견한 항목은 최종 단계에서만 수정할 수 있어요.")
    item.update(status="수정 완료", revision=revision.strip(), fixed_at_stage=stage,
                fixed_at=datetime.now(KST).isoformat())


def review_text(state):
    data = summary(state)
    basis = data["outline"]
    if not basis:
        return ""
    parts = ["# 팀 초안 검토", "공통 질문 · " + basis["question"], "목차 · " + " → ".join(basis["sections"]),
             f"중간에 수정한 불일치 {data['mid_fixed']}건 · 최종 취합에서 처음 발견한 불일치 {data['final_new']}건"]
    for x in data["checks"]:
        parts += [f"## {x['section']} · {x['first_stage']} 발견 · {x['status']}",
                  "당시 질문 · " + x["question"], "근거 · " + x["evidence"], "결론 · " + x["conclusion"],
                  "확인할 점 · " + x["issue"]]
        if x.get("revision"):
            parts.append(x["fixed_at_stage"] + " 수정 · " + x["revision"])
    return "\n\n".join(parts) + "\n"
