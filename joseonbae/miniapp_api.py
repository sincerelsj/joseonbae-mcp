"""Versioned, bearer-only miniapp API on the same service and DB as the team MCP."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import FileResponse, JSONResponse, RedirectResponse, Response
from starlette.routing import Mount, Route

from . import alignment, store, team_access as access
from .tool_boundary import unsafe
from .workflow import Window
from .miniapp_package import ASSETS, FILES, starter_zip

NAME = Annotated[str, StringConstraints(min_length=1, max_length=60)]
REV = Annotated[int, Field(ge=0)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Pair(Input):
    pairing_code: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    app_name: NAME


class TaskChange(Input):
    expected_revision: REV
    plan_id: NAME
    status: Literal["대기", "진행 중", "완료"]


class Idea(Input):
    expected_revision: REV
    idea: NAME


class Availability(Input):
    expected_revision: REV
    windows: Annotated[list[Window], Field(max_length=30)]


class Work(Input):
    expected_revision: REV
    basis: NAME
    task_id: NAME
    version: REV
    summary: Annotated[str, StringConstraints(min_length=1, max_length=240)]
    sources: Annotated[str, Field(max_length=400)] = ""
    blocker: Annotated[str, Field(max_length=100)] = ""
    target: Annotated[str, Field(max_length=60)] = ""
    seconds: Annotated[int, Field(ge=0, le=86400)] = 0


OPS = (
    ("pair", "/teams/{team_code}/connections", "POST", Pair, "10분 1회용 코드를 개인 앱 연결로 교환"),
    ("getTeam", "/teams/{team_code}", "GET", None, "팀 목표·분담·일정·회의와 내 권한 조회"),
    ("setTask", "/teams/{team_code}/tasks/{task_id}", "PATCH", TaskChange, "확정한 내 업무의 상태 저장"),
    ("shareUpdate", "/teams/{team_code}/updates", "POST", Work, "내 업무의 선택한 결과 요약 공유"),
    ("shareIdea", "/teams/{team_code}/ideas", "POST", Idea, "팀에 아이디어 한 건 공유"),
    ("setAvailability", "/teams/{team_code}/availability", "PUT", Availability, "직접 선택한 내 회의 가능 시간 저장"),
    ("disconnect", "/teams/{team_code}/connections/current", "DELETE", None, "현재 앱 연결 해제"),
)


def execute(op, code, token, body, task):
    if op == "pair":
        if unsafe(body.app_name):
            raise access.AccessError(422, "앱 이름을 확인하세요.")
        return access.exchange(code, body.pairing_code, body.app_name)
    editing = op in ("setTask", "shareUpdate", "shareIdea", "setAvailability")
    with access.authorized(code, token, write=op != "getTeam", expected=getattr(body, "expected_revision", None),
                           contribute=editing) as (room, device):
        if op == "getTeam":
            return access.snapshot(room, device)
        if op == "disconnect":
            del room.state["miniapp"]["devices"][store.digest(token)]
        elif op == "setAvailability":
            room.set_availability(body.windows)
        elif op == "shareIdea":
            idea = alignment._line(body.idea, 60)
            if unsafe(idea):
                raise access.AccessError(422, "아이디어 내용을 확인하세요.")
            if idea not in room.state["ideas"]:
                room.state["ideas"].append(idea)
        else:
            plan = room.state.get("plan") or {}
            current_basis = alignment.basis(room.state)
            matches = body.plan_id == plan.get("id") if op == "setTask" else body.basis == current_basis
            if not current_basis or not matches:
                raise access.AccessError(409, "팀 목표나 계획이 바뀌었어요. 최신 계획을 열어 주세요.")
            tid = task if op == "setTask" else body.task_id
            if not any(t["id"] == tid and t["owner"] == room.actor for t in plan.get("tasks", [])):
                raise access.AccessError(403, "본인이 맡은 업무만 변경할 수 있어요.")
            if op == "setTask":
                room.set_task_status(body.plan_id, tid, body.status)
            else:
                if any(unsafe(value) for value in [body.summary, body.blocker, body.target]):
                    raise access.AccessError(422, "공유할 작업 내용을 확인하세요.")
                row = next(t for t in alignment.report(room.state, room.actor)["rows"] if t["id"] == tid)
                if row["version"] != body.version:
                    raise access.AccessError(409, store.REVISION_CONFLICT)
                alignment.share(room.state, room.actor, body.basis, tid, body.version, body.summary,
                                body.sources, body.blocker, body.target, body.seconds)
    return {"saved": True}


def endpoint(op, model):
    async def handle(request):
        headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
        try:
            auth = request.headers.get("authorization", "").split()
            token = auth[1] if len(auth) == 2 and auth[0].lower() == "bearer" else ""
            data = None
            if model:
                if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
                    raise access.AccessError(415, "application/json 형식으로 보내세요.")
                raw = bytearray()
                async for chunk in request.stream():
                    if len(raw) + len(chunk) > 8192:
                        raise access.AccessError(413, "한 번에 공유할 내용을 줄여 주세요.")
                    raw.extend(chunk)
                data = model.model_validate_json(bytes(raw))
            result = await run_in_threadpool(execute, op, request.path_params["team_code"], token, data,
                                             request.path_params.get("task_id"))
            return JSONResponse(result, status_code=201 if op == "pair" else 200, headers=headers)
        except access.AccessError as e:
            return JSONResponse({"error": str(e)}, status_code=e.status, headers=headers)
        except ValidationError:
            return JSONResponse({"error": "입력 필드와 형식을 확인하세요."}, status_code=422, headers=headers)
        except ValueError as e:
            return JSONResponse({"error": str(e)}, status_code=422, headers=headers)
    return handle


def specification():
    def obj(props, required=None):
        return {"type": "object", "properties": props, "required": list(props) if required is None else required}
    def arr(items):
        return {"type": "array", "items": items}
    string = {"type": "string"}
    integer = {"type": "integer"}
    maybe_string = {"type": ["string", "null"]}
    string_list = arr(string)
    scope = {"type": "string", "enum": ["read", "contribute"]}
    fields = lambda words: {word: string for word in words.split()}
    task = obj({**fields("id title owner due due_time status milestone output done_when meeting_id summary"), "version": integer,
                "mine": {"type": "boolean"}, "uses": {"type": "object", "additionalProperties": integer}},
               ["id", "title", "owner", "due", "mine", "version", "summary", "uses"])
    goal = obj({**fields("version topic purpose success_criteria target_user due_date due_time submission_format requirements presentation_date"),
                "deliverables": string_list, "details": {"type": "object", "additionalProperties": string}},
               ["version", "topic", "deliverables", "details"])
    meeting = obj({"held_at": maybe_string, "next_check_at": maybe_string, "same_goal": {"type": "boolean"},
                   "decisions": string_list, "open_questions": string_list,
                   "actions": arr(obj(fields("title owner due due_time")))})
    session = obj({**fields("id title start end kind owner status"), "warn": integer, "duration": integer})
    windows = arr(obj(fields("start end")))
    snapshot = obj({**fields("team_code title me member_id member_handle plan_state basis"), "schema": {"const": "joseonbae.miniapp.v1"},
                    "revision": integer, "scope": scope, "goal": goal, "members": arr(obj(fields("name role"), ["name"])),
                    "plan_id": maybe_string, "tasks": arr(task), "ideas": string_list, "meetings": arr(meeting),
                    "agenda": obj({"progress": {"type": "object", "additionalProperties": string}, "sessions": arr(session)}),
                    "availability": obj({"mine": windows, "answered": {"type":"boolean"}, "pending": integer, "candidates": windows}),
                    "issues": arr(obj(fields("reason suggestion")))})
    grant = obj({**fields("id member member_id app_name access_token token_type team_code"), "scope": scope,
                 "expires_at": {"type": "integer", "description": "Unix seconds (UTC)"}})
    def response(schema, description):
        return {"description": description, "content": {"application/json": {"schema": schema}}}
    paths = {}
    schemas = {"Team": snapshot, "Connection": grant, "Saved": obj({"saved":{"const":True}}), "Error": obj({"error":string})}
    def ref(name):
        return {"$ref": "#/components/schemas/"+name}
    errors = {"401": "연결 확인 또는 재발급", "403": "읽기 전용 또는 다른 담당자", "409": "최신 상태 조회 후 재확인",
              "413": "본문 크기 초과", "415": "JSON 필요", "422": "입력 확인"}
    for op, path, verb, model, summary in OPS:
        params = [{"in": "path", "name": k, "required": True, "schema": string}
                  for k in ("team_code", "task_id") if "{"+k+"}" in path]
        ok = ref("Connection" if op == "pair" else "Team" if op == "getTeam" else "Saved")
        entry = {"operationId": op, "summary": summary, "parameters": params, "security": [] if op == "pair" else [{"memberBearer": []}],
                 "responses": {"201" if op == "pair" else "200": response(ok, "성공")}}
        for code in errors:
            entry["responses"][code] = {"$ref":"#/components/responses/Error"+code}
        if model:
            schema = model.model_json_schema(ref_template="#/components/schemas/{model}")
            schemas.update(schema.pop("$defs", {}))
            schemas[model.__name__] = schema
            entry["requestBody"] = {"required": True, "content": {"application/json": {"schema": ref(model.__name__)}}}
        paths.setdefault(path, {})[verb.lower()] = entry
    return {"openapi": "3.1.0", "info": {"title": "조선배 팀 미니앱 API", "version": "1.0.0"},
            "servers": [{"url": "/api/v1"}], "paths": paths, "components": {"schemas": schemas,
                "responses":{"Error"+code:response(ref("Error"),meaning) for code,meaning in errors.items()}, "securitySchemes": {
                "memberBearer": {"type": "http", "scheme": "bearer", "description": "1인·1팀·1앱에 한정된 30일 토큰"}}}}


async def assets(request):
    name = request.path_params.get("asset", "index.html")
    if name == "starter.zip":
        return Response(await run_in_threadpool(starter_zip), media_type="application/zip",
                        headers={"Content-Disposition": 'attachment; filename="joseonbae-miniapp-starter.zip"'})
    if name not in FILES:
        return Response(status_code=404)
    return FileResponse(ASSETS / name, headers={"Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff",
                        "Access-Control-Allow-Origin": "*"})


def routes():
    api = Starlette(routes=[Route(path, endpoint(op, model), methods=[method])
                            for op, path, method, model, _ in OPS])
    return [Mount("/api/v1", app=CORSMiddleware(api, allow_origins=["*"], allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])),
            Route("/miniapp", lambda request: RedirectResponse("/miniapp/")), Route("/miniapp/", assets),
            Route("/miniapp/{asset}", assets)]
