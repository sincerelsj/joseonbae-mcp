"""One approved plan becomes one child page of the configured Notion parent."""
import os
import time
import uuid

import httpx

from .store import room
from .production import board
from .workflow import stable_id


def enabled(pid):
    return bool(os.getenv("NOTION_TOKEN") and os.getenv("NOTION_PARENT_ID") and os.getenv("NOTION_TEAM_PROJECT") == pid)


def rich(text):
    return [{"type": "text", "text": {"content": text[i:i+1900]}} for i in range(0, len(text), 1900)]


def block(kind, text):
    return {"object": "block", "type": kind, kind: {"rich_text": rich(text)}}


def publish(key, plan_id, retry_if_missing=False):
    token, parent = os.getenv("NOTION_TOKEN"), os.getenv("NOTION_PARENT_ID")
    if not token or not parent:
        raise ValueError("이 팀에는 공용 Notion 연결이 없어요. 작업표를 받거나 내 Claude에서 Notion을 선택하세요.")
    attempt = uuid.uuid4().hex
    with room(key, write=True) as r:
        r.owner()
        if os.getenv("NOTION_TEAM_PROJECT") != r.pid:
            raise ValueError("이 프로젝트에 연결된 Notion 상위 페이지가 없습니다.")
        plan = r.state["plan"]
        if not plan or plan["id"] != plan_id:
            raise ValueError("현재 승인된 계획만 Notion에 보낼 수 있습니다.")
        if plan.get("inputs_id") != stable_id([r.state["brief"], r.state["topic"]]):
            raise ValueError("프로젝트 조건이 바뀌었습니다. 새 계획을 승인해 주세요.")
        exports = r.state["exports"]
        old = exports.get(plan_id, {})
        if old.get("url"):
            return
        if old.get("busy_until", 0) > time.time():
            raise ValueError("이 버전의 Notion 전송을 확인하고 있습니다. 잠시 후 상태를 조회해 주세요.")
        uncertain = bool(old.get("uncertain") or old.get("attempt"))
        exports[plan_id] = {"attempt": attempt, "busy_until": time.time() + 120, "uncertain": uncertain}
        title = f"{r.state['brief']['title'][:120]} · 조선배 {r.pid[:7]}-{plan_id}"
        brief = r.state["brief"]
        items = board({**r.state, "draft": None})["items"]
    url = None
    try:
        with httpx.Client(base_url="https://api.notion.com/v1/", headers={"Authorization": "Bearer " + token,
                          "Notion-Version": "2025-09-03"}, timeout=12) as client:
            cursor = None
            while True:
                response = client.get(f"blocks/{parent}/children", params={"start_cursor": cursor} if cursor else {})
                response.raise_for_status()
                page = response.json()
                match = next((x for x in page["results"] if x.get("child_page", {}).get("title") == title), None)
                if match:
                    url = "https://www.notion.so/" + match["id"].replace("-", "")
                    break
                cursor = page.get("next_cursor")
                if not cursor:
                    break
            if not url and uncertain and not retry_if_missing:
                raise ValueError("직전 전송 결과가 불확실합니다. 상위 페이지를 확인한 뒤 새로고침하고 필요하면 페이지 다시 만들기를 선택해 주세요.")
            if not url:
                children = [block("heading_2", plan["topic"]), block("paragraph", "목표 · " + brief["purpose"]),
                            block("paragraph", f"제출 {brief['due_date']} · {plan['submission_format']}")]
                for label, field in (("사용 대상", "target_user"), ("성공 기준", "success_criteria"), ("평가 기준", "requirements")):
                    if brief.get(field):
                        children.append(block("paragraph", label + " · " + brief[field]))
                children.append(block("heading_2", "산출물별 도구와 검토 기준"))
                children.extend(block("paragraph", f"{i['name']} · {i['tool']}\n{i['check']}") for i in items)
                children.append(block("heading_2", "담당과 기한 · 내보낸 시점의 진행 상황"))
                for t in sorted(plan["tasks"], key=lambda x: x["due"]):
                    item = block("to_do", f"{t['title']} | {t['owner']} | {t['due']} | {t['output']}")
                    item["to_do"]["checked"] = t["status"] == "완료"
                    children.append(item)
                if plan["slides"]:
                    children.append(block("heading_2", "발표 구성"))
                    if plan.get("presentation_date"):
                        children.append(block("paragraph", "구두 발표일 · " + plan["presentation_date"]))
                    children.append(block("paragraph", "\n".join(f"{s['title']} · {s['speaker']} · {s['seconds']}초" for s in plan["slides"])))
                uncertain = True
                response = client.post("pages", json={"parent": {"type": "page_id", "page_id": parent},
                    "properties": {"title": {"type": "title", "title": rich(title)}}, "children": children})
                if 400 <= response.status_code < 500:
                    uncertain = False
                response.raise_for_status()
                url = response.json()["url"]
    except httpx.HTTPStatusError as e:
        raise ValueError(f"Notion이 HTTP {e.response.status_code}을 반환했습니다. 연결 권한과 상위 페이지를 확인해 주세요.") from None
    except (httpx.HTTPError, KeyError) as e:
        raise ValueError("Notion 응답을 확인할 수 없습니다. 다시 요청하면 기존 페이지부터 확인합니다.") from None
    finally:
        with room(key, write=True) as r:
            entry = r.state["exports"].get(plan_id, {})
            if entry.get("attempt") == attempt:
                r.state["exports"][plan_id] = {"url": url, "uncertain": bool(uncertain and not url)}
