"""Loopback-only sandbox. No demo identities or routes are mounted by the production server."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, RedirectResponse
from starlette.routing import Route

from . import miniapp_api, store, team_access, video_example, workflow


def seed():
    facts = {"due": "2026-12-12", "time": "15:00", "limit": 300}
    brief, tasks, _ = video_example.build_example(facts, "영상팀 모의 프로젝트")
    brief.due_time = "15:00"
    key = store.create(brief)
    with store.room(key, write=True) as r:
        state = r.state
        state["topic"] = "조장에게 몰린 편집을 팀이 다시 나누는 밤"
        state["ideas"] = ["조장이 편집 타임라인을 혼자 채우는 첫 장면", "역할을 바꾼 뒤의 같은 단체방"]
        workflow.save_draft(state, workflow.build_plan(state, tasks))
        for name in workflow.names(state):
            state["draft"].setdefault("reviews", {})[name] = {"decision": "수락"}
        workflow.approve(state, state["draft"]["id"])
        state["minutes"].append(dict(id="kickoff", notes="첫 제작 회의", held_at="2026-12-06T19:00:00+09:00",
            goal_version=state["plan"]["inputs_id"], decisions=["웹툰 여섯 컷으로 팀플 문제를 소개하고 실제 조선배 화면을 이어 붙인다."],
            open_questions=["마지막 컷의 대사를 어떻게 줄일까?"], actions=[], next_check_at="2026-12-11T19:00:00+09:00"))
        people = {str(i): member for i, member in enumerate(workflow.names(state))}
        state["facilitation"] = {"dm": {}, "sessions": {"review": dict(id="review", title="웹툰과 영상 연결 검토",
            start="2026-12-11T19:00:00+09:00", end="2026-12-11T19:20:00+09:00", duration=20, warn=5,
            owner="", assignee="", kind="회의", status="확정", people=people, jobs=[])}}
    return key


def demo_app(owner):
    members = [{"name": n, "role": role} for n, role, _ in video_example.MEMBERS]

    async def people(request):
        return JSONResponse(members)

    async def pair(request):
        if (request.headers.get("origin") != str(request.base_url).rstrip("/")
                or request.headers.get("content-type") != "application/json"):
            return JSONResponse({"error": "로컬 데모 페이지에서 선택하세요."}, status_code=403)
        try:
            data = await request.json()
            member = data["member"]
            if not isinstance(member, str) or member not in [p["name"] for p in members]:
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            return JSONResponse({"error": "예시 팀원을 선택하세요."}, status_code=422)

        def issue():
            with store.room(owner, write=True) as r:
                return team_access.issue(r, member)

        return JSONResponse(await run_in_threadpool(issue), headers={"Cache-Control": "no-store"})

    app = Starlette(routes=[Route("/", lambda req: RedirectResponse("/miniapp/?demo=1")),
        Route("/demo/members", people), Route("/demo/pair", pair, methods=["POST"]), *miniapp_api.routes()])
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]"])
    return app


def main():
    parser = argparse.ArgumentParser(description="조선배 4인 영상팀 로컬 데모")
    parser.add_argument("--port", type=int, default=7864)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="joseonbae-miniapp-demo-") as tmp:
        for name in ("JOSEONBAE_PG_URL", "JOSEONBAE_STORE_ID", "JOSEONBAE_REQUIRE_EXISTING_DB", "JOSEONBAE_PUBLIC_ORIGIN"):
            os.environ.pop(name, None)
        os.environ.update(JOSEONBAE_STORAGE="sqlite", JOSEONBAE_DB=str(Path(tmp)/"demo.sqlite3"))
        uvicorn.run(demo_app(seed()), host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
