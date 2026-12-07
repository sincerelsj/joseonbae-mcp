import asyncio
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from zipfile import ZipFile
from unittest.mock import patch

import httpx
from icalendar import Calendar
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
import uvicorn

from joseonbae.server import app, MIME, WIDGET


@contextmanager
def live():
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"JOSEONBAE_DB":str(Path(tmp)/"e2e.db"),"JOSEONBAE_API_KEY":""}):
        sock=socket.socket(); sock.bind(("127.0.0.1",0)); sock.listen()
        origin="http://127.0.0.1:"+str(sock.getsockname()[1])
        server=uvicorn.Server(uvicorn.Config(app,log_level="error",access_log=False))
        thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started: break
                time.sleep(.05)
            if not server.started: raise RuntimeError("테스트 서버를 시작할 수 없습니다.")
            yield origin
        finally:
            server.should_exit=True; thread.join(6); sock.close()


def setUpModule():
    global origin
    unittest.enterModuleContext(patch("joseonbae.workflow.planning_today", return_value=datetime(2026,12,7).date()))
    runner = live()
    origin = runner.__enter__()
    unittest.addModuleCleanup(runner.__exit__, None, None, None)


class TransportTests(unittest.TestCase):
    def test_four_member_project_over_mcp(self):
        async def check():
            async with streamablehttp_client(origin + "/mcp") as (rx, tx, _):
                async with ClientSession(rx, tx) as session:
                    await session.initialize()

                    async def call(tool_name, **args):
                        reply = await session.call_tool(tool_name, args)
                        self.assertFalse(reply.isError, tool_name)
                        return reply.structuredContent or json.loads(reply.content[0].text)

                    roster = ["봄", "달", "별", "솔"]
                    view = await call("create_project", initial={
                        "title": "다회용컵", "purpose": "이용 장벽 조사", "members": [{"name": n} for n in roster],
                        "start_date": "2026-12-04", "due_date": "2026-12-11", "deliverables": ["보고서", "발표"],
                        "presentation_minutes": 8, "audience": "수강생", "submission_format": "LMS PDF 4쪽",
                        "member_review_required": True})
                    owner = view["project_key"]
                    view = await call("add_reference", project_key=owner, name="과제 공지", text="12월 11일 8분 발표, PDF 4쪽")
                    reference = await call("read_reference", project_key=owner, reference_id=view["references"][0]["id"])
                    self.assertIn("PDF 4쪽", reference["source_text"])
                    keys = []
                    for name in roster:
                        invite = await call("issue_invite", project_key=owner, member=name)
                        member = await call("join_project", invite_code=invite["invite_code"])
                        keys.append(member["project_key"])
                    await call("set_role_preferences", project_key=keys[1], preferences={"strengths": "디자인", "preferred": "발표"})
                    for idea in ["보증금", "반납 장소"]:
                        await call("add_idea", project_key=keys[0], idea=idea)
                    view = await call("start_poll", project_key=owner, title="조사 주제", options=["보증금", "반납 장소"],
                                      closes_at=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat())
                    poll_id = view["polls"][0]["id"]
                    for index, key in enumerate(keys):
                        await call("cast_vote", project_key=key, poll_id=poll_id, option="보증금" if index < 3 else "반납 장소")
                    view = await call("finalize_poll", project_key=owner, poll_id=poll_id)
                    self.assertEqual(view["topic"], "보증금")
                    tasks = [{"title": name + " 초안", "owner": name, "due": "2026-12-08", "output": "중간 검토 자료",
                              "work_minutes": 30, "coordination_minutes": 10 if name == "봄" else 0} for name in roster]
                    view = await call("draft_plan", project_key=owner, tasks=tasks)
                    draft_id = view["draft"]["id"]
                    self.assertEqual(sum(s["seconds"] for s in view["draft"]["slides"]), 480)
                    for key in keys:
                        await call("review_assignment", project_key=key, draft_id=draft_id, decision="수락")
                    approved = await call("approve_plan", project_key=owner, draft_id=draft_id)
                    self.assertEqual({t["owner"] for t in approved["plan"]["tasks"]}, set(roster))
                    first = approved["plan"]["tasks"][0]
                    updated = await call("set_task_status", project_key=keys[0], plan_id=draft_id, task_id=first["id"], status="진행 중")
                    self.assertIsNotNone(updated["first_task_started_at"])
        repetitions = int(os.getenv("JOSEONBAE_E2E_REPEATS", "1"))
        self.assertGreaterEqual(repetitions, 1)
        for run in range(1, repetitions + 1):
            with self.subTest(run=run):
                asyncio.run(check())

    def test_streamable_http_widget_text_fallback_and_api_key(self):
        async def check(origin):
            async with streamablehttp_client(origin+"/mcp",headers={"X-API-Key":"test-api-key"}) as (rx,tx,_):
                async with ClientSession(rx,tx) as session:
                    init=await session.initialize()
                    self.assertIn("intake.next",init.instructions)
                    prompt=await session.get_prompt("start_team_project")
                    self.assertIn("참고 자료",prompt.messages[0].content.text)
                    tools={t.name:t for t in (await session.list_tools()).tools}
                    self.assertEqual(tools["create_project"].meta["ui"]["resourceUri"],WIDGET)
                    self.assertTrue(tools["read_team_guide"].annotations.readOnlyHint)
                    self.assertIn("review_assignment", tools)
                    self.assertIn("extend_poll", tools)
                    guide_root = Path(__file__).resolve().parents[1] / "builder" / "knowledge"
                    guide_files = sorted(guide_root.glob("*.md"))
                    self.assertEqual(len(guide_files), 10)
                    for guide_file in guide_files:
                        answer = await session.call_tool("read_team_guide", {"topic": guide_file.stem})
                        self.assertFalse(answer.isError)
                        payload = json.loads(answer.content[0].text)
                        self.assertEqual(payload["text"], guide_file.read_text(encoding="utf-8"))
                    invalid = await session.call_tool("read_team_guide", {"topic": "../builder-instructions"})
                    self.assertTrue(invalid.isError)
                    resource=(await session.read_resource(WIDGET)).contents[0]
                    self.assertEqual(resource.mimeType,MIME)
                    self.assertIn('<html lang="ko">',resource.text)
                    self.assertNotIn('src="https://',resource.text)
                    created=await session.call_tool("create_project",{})
                    self.assertFalse(created.isError)
                    key=created.structuredContent["project_key"]
                    self.assertIn("자료",created.content[0].text)
                    updated=await session.call_tool("update_brief",{"project_key":key,"fields":{"reference_status":"none"}})
                    self.assertEqual(updated.structuredContent["intake"]["next"]["key"],"members")
                    await session.call_tool("update_brief", {"project_key":key, "fields":{"members":[{"name":"이솔"}]}})
                    invite = await session.call_tool("issue_invite", {"project_key":key, "member":"이솔"})
                    invite_data = invite.structuredContent or json.loads(invite.content[0].text)
                    member = await session.call_tool("join_project", {"invite_code":invite_data["invite_code"]})
                    self.assertFalse(member.isError)
                    self.assertIn("맡고 싶은 역할", member.content[0].text)
                    self.assertNotIn(member.structuredContent["intake"]["next"]["prompt"], member.content[0].text)
                    bad=await session.call_tool("get_project",{"project_key":"wrong"})
                    self.assertTrue(bad.isError)
        with patch.dict(os.environ,{"JOSEONBAE_API_KEY":"test-api-key"}):
            self.assertEqual(httpx.post(origin+"/mcp",json={}).status_code,401)
            asyncio.run(check(origin))


class BrowserTests(unittest.TestCase):
    @contextmanager
    def chromium(self):
        try:
            from playwright.sync_api import sync_playwright, expect
        except ImportError:
            self.skipTest("브라우저 테스트에는 Playwright가 필요합니다.")
        with sync_playwright() as pw:
            browser_path=os.getenv("JOSEONBAE_TEST_CHROME")
            if not browser_path:
                browser_path=next((str(p) for p in [Path(pw.chromium.executable_path),
                    Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                    Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")] if p.is_file()),None)
            if not browser_path: self.skipTest("Chrome 또는 Chromium 설치가 필요합니다.")
            browser=pw.chromium.launch(executable_path=browser_path,headless=True)
            try:
                yield browser, expect
            finally:
                browser.close()

    def test_studio_from_phone_without_external_accounts(self):
        from joseonbae import server as api
        from joseonbae.workflow import Brief, KST
        today = datetime.now(KST).date()
        project = api.create_project(Brief(title="버스 도착 안내", purpose="통학 대기 줄이기", members=[{"name":"솔","role":"개발"},{"name":"봄","role":"영상"}],
            start_date=today, due_date=today+timedelta(days=7), deliverables=["PPT","영상","웹앱"],
            submission_format="LMS", reference_status="none", presentation_required=False)).structuredContent
        key = project["project_key"]
        plan = api.draft_plan(key).structuredContent["draft"]
        api.approve_plan(key, plan["id"])
        with self.chromium() as (browser, expect), browser.new_context(viewport={"width":390,"height":844}) as context:
            page=context.new_page()
            errors=[]
            page.on("pageerror", lambda e:errors.append(str(e)))
            page.goto(origin)
            page.evaluate("key => localStorage.setItem('joseonbae-local-project',key)",key)
            page.reload()
            def button(text):
                return page.get_by_role("button", name=text, exact=True)
            button("4인 팀 예시로 둘러보기").click()
            expect(page.get_by_role("heading", name="빈 강의실 찾기 · 예시", exact=True)).to_be_visible()
            expect(button("제작 파일 ZIP 받기")).to_be_visible()
            self.assertEqual(page.evaluate("localStorage.getItem('joseonbae-local-project')"),key)
            button("처음으로").click()
            button("지난 프로젝트 열기").click()
            button("제작·연결").click()
            expect(page.get_by_role("heading", name="산출물별 제작 순서")).to_be_visible()
            expect(page.get_by_text("1. 웹앱",exact=True)).to_be_visible()
            page.get_by_text("영상 컷·자막 편집",exact=False).click()
            seconds = page.get_by_label("장면 길이(초)").first
            original=seconds.input_value()
            seconds.fill("1")
            expect(button("제작 파일 ZIP 받기")).to_be_disabled()
            seconds.fill(original)
            page.get_by_label("자막·내레이션").first.fill("테스트 장면")
            with page.expect_download(timeout=7000) as dl:
                button("제작 파일 ZIP 받기").click()
            with ZipFile(dl.value.path()) as z:
                self.assertTrue(any(n.endswith(".pptx") for n in z.namelist()))
                self.assertIn("테스트 장면",z.read(next(n for n in z.namelist() if n.endswith(".srt"))).decode())
            button("Slack 공지 미리보기").click()
            expect(page.get_by_label("공지 본문")).to_be_visible()
            expect(button("이 공지를 Slack에 전송")).to_have_count(0)
            button("내 Claude").click()
            summary=page.get_by_label("과제 요약").input_value()
            self.assertIn("버스 도착 안내",summary)
            self.assertIn("개발",summary)
            for private in (key, project["project_id"], "솔", "봄"):
                self.assertNotIn(private,summary)
            page.get_by_label("회의 메모").fill("모형부터 검증")
            button("팀 활동").click()
            button("내 Claude").click()
            self.assertIn("모형부터 검증",page.get_by_label("Claude 요청문").input_value())
            button("내 앱 연결").click()
            page.get_by_label("본인 Claude에서 쓸 앱").select_option("Slack")
            self.assertIn("보내지 말고",page.get_by_label("Claude 요청문").input_value())
            expect(button("현재 채팅에 요청하기")).to_have_count(0)
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=window.innerWidth"))
            self.assertFalse(errors)

    def test_personal_desktop_bundle_and_chat(self):
        from mcp.client.stdio import StdioServerParameters, stdio_client
        package = Path(__file__).resolve().parents[1] / "build" / "joseonbae.mcpb"
        async def inspect(directory):
            with ZipFile(package) as z:
                self.assertEqual(set(z.namelist()),{"manifest.json","server.cjs","personal.html","THIRD-PARTY-NOTICES.txt"})
                manifest=json.loads(z.read("manifest.json"))
                z.extractall(directory)
            cfg=manifest["server"]["mcp_config"]
            args=[s.replace("$"+"{__dirname}",directory) for s in cfg["args"]]
            self.assertEqual(cfg["command"],"node")
            async with stdio_client(StdioServerParameters(command="node",args=args)) as (rx,tx):
                async with ClientSession(rx,tx) as session:
                    await session.initialize()
                    tool,=(await session.list_tools()).tools
                    self.assertEqual(tool.name,"open_joseonbae")
                    self.assertTrue(tool.annotations.readOnlyHint)
                    resource,=(await session.read_resource(tool.meta["ui"]["resourceUri"])).contents
                    self.assertEqual(resource.mimeType,"text/html;profile=mcp-app")
                    self.assertTrue((await session.call_tool(tool.name,{"mode":"전송"})).isError)
                    self.assertTrue((await session.call_tool(tool.name,{"brief":"x"*3001})).isError)
                    self.assertIn("20분",(await session.call_tool(tool.name,{})).content[0].text)
                    reply=await session.call_tool(tool.name,{"mode":"브레인스토밍","brief":"통학 시간 절약"})
                    self.assertFalse(reply.isError)
                    return resource.text,reply.model_dump(mode="json",by_alias=True,exclude_none=True)
        with tempfile.TemporaryDirectory() as tmp:
            html,reply=asyncio.run(inspect(tmp))
        script=subprocess.check_output(["node","--input-type=module","-e",
            "import {build} from 'esbuild'; const r=await build({entryPoints:['tests/personal-host.js'],format:'esm',bundle:true,write:false,minify:true}); process.stdout.write(r.outputFiles[0].text);"],encoding="utf-8")
        js="window.reply="+json.dumps(reply)+";window.resource="+json.dumps(html)+";\n"+script
        body='<iframe style="width:580px;height:850px"></iframe><div id="chat"></div><div id="file"></div><script type="module">'+js.replace("</script","<\\/script")+'</script>'
        with self.chromium() as (browser,expect),browser.new_context() as context:
            page=context.new_page()
            page.route("**/personal-host",lambda r:r.fulfill(content_type="text/html",body=body))
            page.goto(origin+"/personal-host")
            frame=page.frame_locator("iframe")
            expect(frame.get_by_label("과제 요약")).to_have_value("통학 시간 절약")
            frame.get_by_label("아이디어를 한 줄에 하나씩").fill("첫차 지도\n도보 길찾기\n첫차 지도")
            frame.get_by_role("button",name="도보 길찾기",exact=True).click()
            expect(page.locator("#chat")).to_be_empty()
            frame.get_by_role("button",name="현재 채팅에 요청하기").click()
            expect(page.locator("#chat")).to_contain_text("개인 검토 후보 · 도보 길찾기")
            frame.get_by_role("button",name="아티팩트",exact=True).click()
            frame.get_by_label("만들 화면").select_option("발표 리허설 타이머")
            frame.get_by_role("button",name="요청문 받기",exact=True).click()
            expect(page.locator("#file")).to_contain_text("발표 리허설 타이머")
            frame.get_by_role("button",name="예약",exact=True).click()
            frame.get_by_role("button",name="Claude 예약 목록 열기").click()
            expect(page.locator("#file")).to_have_text("https://claude.ai/scheduled-task")
            frame.get_by_role("button",name="내 앱 연결",exact=True).click()
            frame.get_by_role("button",name="Claude 커넥터 열기").click()
            expect(page.locator("#file")).to_have_text("https://claude.ai/customize/connectors")

    def test_offline_without_any_account(self):
        out=Path(__file__).resolve().parents[1]/"build"
        with ZipFile(out/"joseonbae-personal.zip") as z:
            self.assertEqual(set(z.namelist()),{"joseonbae.mcpb","joseonbae-offline.html","시작하기.md"})
            self.assertEqual(z.read("joseonbae.mcpb"),(out/"joseonbae.mcpb").read_bytes())
        with self.chromium() as (browser,expect),browser.new_context(offline=True,viewport={"width":360,"height":800}) as context:
            page=context.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:errors.append(r.url) if r.url.startswith("http") else None)
            page.goto((out/"joseonbae-offline.html").as_uri())
            page.get_by_label("과제 요약").fill("스터디 공간")
            page.get_by_label("확인한 결정").fill("금요일까지 화면 준비")
            self.assertEqual(page.get_by_role("link",name="Claude 새 대화 열기").get_attribute("href"),"https://claude.ai/new")
            with page.expect_download() as minutes:
                page.get_by_role("button",name="회의록 받기",exact=True).click()
            record=minutes.value.path().read_text(encoding="utf-8")
            self.assertIn("금요일까지 화면 준비",record)
            self.assertNotIn("만들어 줘",record)
            page.get_by_role("button",name="브레인스토밍",exact=True).click()
            page.get_by_label("아이디어를 한 줄에 하나씩").fill("책상 | 지도\n도보 길찾기")
            with page.expect_download() as ideas:
                page.get_by_role("button",name="아이디어 비교표 받기").click()
            table=ideas.value.path().read_text(encoding="utf-8")
            self.assertIn(r"책상 \| 지도",table)
            self.assertIn("팀 결정 · 미확정",table)
            page.get_by_role("button",name="회의 준비",exact=True).click()
            with page.expect_download() as dl:
                page.get_by_role("button",name="요청문 받기",exact=True).click()
            self.assertIn("금요일까지 화면 준비",dl.value.path().read_text(encoding="utf-8"))
            page.get_by_role("button",name="예약",exact=True).click()
            save=page.get_by_role("button",name="개인 점검 일정 받기 (.ics)",exact=True)
            date=page.get_by_label("첫 점검일")
            for invalid in ["2001-01-01","2099-01-03",""]:
                date.fill(invalid)
                expect(save).to_be_disabled()
            date.fill("2099-01-05")
            page.get_by_label("한국 시간").fill("08:30")
            with page.expect_download() as dl:
                save.click()
            event=Calendar.from_ical(dl.value.path().read_bytes()).walk("VEVENT")[0]
            self.assertEqual(event.decoded("dtstart"),datetime(2099,1,4,23,30,tzinfo=timezone.utc))
            self.assertEqual(event["rrule"]["COUNT"],[4])
            self.assertEqual(len(event["rrule"]["BYDAY"]),5)
            self.assertEqual(event.walk("VALARM")[0].decoded("trigger"),timedelta(minutes=-10))
            self.assertIn("08:30(Asia/Seoul)",page.get_by_label("Claude 요청문").input_value())
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=window.innerWidth"))
            self.assertFalse(errors)

    def test_guided_preview_and_official_host_bridge(self):
        with self.chromium() as (browser, expect):
            with browser.new_context(viewport={"width":1024,"height":800}) as context:
                page=context.new_page(); errors=[]
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.add_init_script("window.showDirectoryPicker = async () => navigator.storage.getDirectory()")
                page.goto(origin); page.get_by_role("button",name="새 프로젝트 시작").click()
                page.get_by_role("button",name="본문",exact=True).click()
                page.get_by_label("자료 이름").fill("강의계획서")
                page.get_by_label("자료 본문").fill("과제명: 교내 설문\n기간: 2026-12-04 ~ 2026-12-18\n구두 발표일: 2026.12.11 / 제출 마감: 2026.12.18\n목적: 학생 의견 반영\n제출물: 보고서, 발표\n제출 형식: PDF\n발표 시간: 6분\n청중: 교양 수강생")
                page.get_by_role("button",name="자료 등록",exact=True).click()
                roster = page.get_by_role("textbox", name="팀원과 희망 역할", exact=True)
                roster.fill("봄 / 조사\n달 / 발표")
                page.get_by_role("button",name="확인한 조건 반영").click()
                expect(page.get_by_role("heading",name="교내 설문",exact=True)).to_be_visible()
                expect(roster).to_have_value("봄 / 조사\n달 / 발표")
                page.get_by_role("button",name="저장하고 계속").click()
                page.get_by_role("button",name="계획과 발표 열기").click()
                page.get_by_role("button",name="계획 초안 만들기").click()
                expect(page.get_by_role("heading",name="발표 구성")).to_be_visible()
                expect(page.get_by_text("구두 발표일 2026-12-11", exact=False)).to_be_visible()
                page.get_by_role("button",name="초안 수정").click()
                page.get_by_label("예상 실무(분)",exact=True).first.fill("60")
                page.get_by_label("예상 조율·취합(분)",exact=True).first.fill("15")
                page.get_by_role("button",name="수정안 저장").click()
                expect(page.get_by_text("실무 60분 · 조율 15분", exact=False).first).to_be_visible()
                page.get_by_role("button",name="이 계획 승인").click()
                expect(page.get_by_role("heading",name="확정한 역할과 일정")).to_be_visible()
                page.get_by_label("마감 하루 전 알림 포함").check()
                with page.expect_download() as downloaded:
                    page.get_by_role("button",name="마감 캘린더 받기").click()
                calendar=Path(downloaded.value.path()).read_text(encoding="utf-8")
                self.assertIn("BEGIN:VEVENT",calendar)
                self.assertIn("BEGIN:VALARM",calendar)
                self.assertIn("TRIGGER:-P1D",calendar)
                def milestones(content):
                    return {str(e["summary"]): e.decoded("dtstart").isoformat() for e in Calendar.from_ical(content).walk("VEVENT")}
                events = milestones(calendar)
                self.assertEqual(events["구두 발표"], "2026-12-11")
                self.assertEqual(events["프로젝트 제출"], "2026-12-18")
                page.get_by_role("button",name="프로젝트 폴더",exact=True).click()
                with page.expect_download() as project_zip:
                    page.get_by_role("button",name="프로젝트 ZIP 받기").click()
                with ZipFile(project_zip.value.path()) as pack:
                    cal_path = next(name for name in pack.namelist() if name.endswith("04-일정/팀일정.ics"))
                    self.assertEqual(milestones(pack.read(cal_path)), events)
                page.get_by_role("button",name="PC 폴더에 저장").click()
                expect(page.get_by_role("status")).to_contain_text("저장했습니다", timeout=20000)
                plan_text=page.evaluate("""async () => {
                  const parent=await navigator.storage.getDirectory();
                  for await (const [,dir] of parent.entries()) {
                    const section=await dir.getDirectoryHandle('02-팀계획');
                    const handle=await section.getFileHandle('팀계획.md');
                    return (await handle.getFile()).text();
                  }
                }""")
                self.assertIn("확정한 업무",plan_text)
                page.get_by_role("button", name="알림 요청문 보기").click()
                expect(page.get_by_role("textbox",name="예약 기능이 있는 대화에 붙여 넣을 내용")).to_contain_text("KST")
                page.get_by_role("button",name="프로젝트",exact=True).click()
                expect(page.get_by_role("heading",name="교내 설문")).to_be_visible()
                page.reload(); page.get_by_role("button",name="지난 프로젝트 열기").click()
                expect(page.get_by_role("heading",name="교내 설문")).to_be_visible()
                page.get_by_role("button",name="자료 추가").click()
                page.get_by_role("button",name="본문",exact=True).click()
                page.get_by_label("자료 이름").fill("수정 공지")
                page.get_by_label("자료 본문").fill("제출 마감: 2026.12.19")
                page.get_by_role("button",name="자료 등록",exact=True).click()
                compare = page.get_by_text("제출 마감일 출처 대조 · 2026-12-18", exact=True)
                expect(compare).to_be_visible()
                compare.click()
                expect(page.get_by_text("2026-12-18 · 강의계획서", exact=True)).to_be_visible()
                expect(page.get_by_text("2026-12-19 · 수정 공지", exact=True)).to_be_visible()
                page.get_by_role("button",name="2026-12-19로 반영").click()
                expect(page.get_by_text("제출 마감일 출처 대조 · 2026-12-19", exact=True)).to_be_visible()
                page.get_by_role("button",name="계획·발표",exact=True).click()
                with page.expect_download() as updated_ics:
                    page.get_by_role("button",name="마감 캘린더 받기").click()
                events = milestones(Path(updated_ics.value.path()).read_text(encoding="utf-8"))
                self.assertEqual(events, {"구두 발표": "2026-12-11", "프로젝트 제출": "2026-12-19"})
                page.set_viewport_size({"width":375,"height":760})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                script=subprocess.check_output(["node","--input-type=module","-e",
                    "import {build} from 'esbuild'; const r=await build({entryPoints:['tests/host.js'],bundle:true,write:false,minify:true}); process.stdout.write(r.outputFiles[0].text);"],encoding="utf-8")
                page.route("**/test-host",lambda route:route.fulfill(content_type="text/html",body='<iframe title="팀플 위젯" style="width:100%;height:850px"></iframe><p id="chat"></p><script type="module">'+script.replace("</script","<\\/script")+'</script>'))
                page.goto(origin+"/test-host")
                frame=page.frame_locator("iframe")
                frame.get_by_role("button",name="자료 없이 계속").click()
                expect(frame.get_by_label("팀원과 희망 역할",exact=True)).to_be_visible()
                frame.get_by_role("button",name="대화창에서 이어가기").click()
                expect(page.locator("#chat")).to_contain_text("빠진 내용")
                frame.get_by_role("button",name="프로젝트 폴더",exact=True).click()
                frame.get_by_role("button",name="프로젝트 ZIP 받기").click()
                expect(page.locator("#chat")).to_contain_text("application/zip UEs")
                self.assertEqual(errors,[])

    def test_first_use_notice_member_review_and_representative_return(self):
        def button(page, name):
            return page.get_by_role("button", name=name, exact=True)

        def invite(page, name):
            page.get_by_label("참여할 팀원").select_option(name)
            button(page, "1회용 참여 코드 발급").click()
            return page.get_by_label("해당 팀원에게 전달할 코드").input_value()

        def join(page, code):
            button(page, "팀원으로 참여").click()
            page.get_by_label("대표에게 받은 1회용 코드").fill(code)
            button(page, "참여").click()

        notice = ("이번 과제의 주제는 빈 강의실 찾기입니다. 수업 사이에 학생들이 공부할 공간을 쉽게 찾도록 안내 지도를 만드세요. "
                  "2026년 12월 4일부터 2026년 12월 18일까지 진행합니다. 2026년 12월 15일에는 수강생 앞에서 8분 발표를 합니다. "
                  "2026년 12월 18일까지 LMS에 PDF 보고서 4쪽을 제출하세요.")
        with self.chromium() as (browser, expect), browser.new_context() as owner, browser.new_context(viewport={"width":390,"height":844}) as student:
            page=owner.new_page()
            page.goto(origin)
            page.get_by_role("button",name="새 프로젝트 시작").click()
            button(page,"본문").click()
            page.get_by_label("자료 본문").fill(notice)
            button(page,"자료 등록").click()
            for fact in ["프로젝트 이름 · 빈 강의실 찾기", "시작일 · 2026-12-04", "제출 마감일 · 2026-12-18",
                         "구두 발표일 · 2026-12-15", "제출 양식 · LMS에 PDF 보고서 4쪽", "발표 청중 · 수강생"]:
                expect(page.get_by_text(fact,exact=True)).to_be_visible()
            button(page,"확인한 조건 반영").click()
            for field, value in [("팀원과 희망 역할","다온 / 조사\n수빈 / 발표"),("프로젝트 목적","수업 사이 공부할 공간을 안내한다"),
                                 ("산출물 종류","안내 지도, 보고서, 발표")]:
                page.get_by_label(field,exact=True).fill(value)
                button(page,"저장하고 계속").click()
            button(page,"계획과 발표 열기").click()
            review_option=page.get_by_label("팀원별 수락 후 확정")
            review_option.click()
            expect(review_option).to_be_checked()
            button(page,"계획 초안 만들기").click()
            expect(button(page,"이 계획 승인")).to_be_disabled()
            page.get_by_text("수락을 기다리는 팀원 초대하기").click()
            own_code=invite(page,"다온")
            other_code=invite(page,"수빈")

            mobile=student.new_page()
            mobile.goto(origin)
            join(mobile,other_code)
            button(mobile,"내 분담 확인하기").click()
            expect(mobile.get_by_role("heading",name="내 분담 확인")).to_be_visible()
            expect(button(mobile,"내 분담 수락")).to_be_in_viewport()
            button(mobile,"내 분담 수락").click()
            expect(button(mobile,"수락 완료")).to_be_disabled()
            expect(button(mobile,"대표 화면으로 돌아가기")).to_have_count(0)
            expect(button(mobile,"이 계획 승인")).to_have_count(0)

            button(page,"처음으로").click()
            join(page,own_code)
            button(page,"내 분담 확인하기").click()
            button(page,"내 분담 수락").click()
            expect(button(page,"수락 완료")).to_be_disabled()
            button(page,"대표 화면으로 돌아가기").click()
            expect(button(page,"이 계획 승인")).to_be_enabled()
            page.reload()
            button(page,"지난 프로젝트 열기").click()
            expect(page.get_by_text("팀 대표",exact=True)).to_be_visible()
            button(page,"다온 팀원 화면 열기").click()
            expect(page.get_by_text("다온 · 팀원",exact=True)).to_be_visible()
            button(page,"대표 화면으로 돌아가기").click()
            button(page,"계획·발표").click()
            button(page,"이 계획 승인").click()
            expect(page.get_by_role("heading",name="확정한 역할과 일정")).to_be_visible()
            expect(page.get_by_text("구두 발표일 2026-12-15 · 수강생",exact=True)).to_be_visible()
            button(page, "제출 점검").click()
            report = page.get_by_label("보고서", exact=True)
            report.fill("06-제출/보고서.pdf")
            report_row = page.locator("form").filter(has=report)
            button(report_row, "파일 위치 저장").click()
            expect(button(report_row, "위치 저장됨")).to_be_disabled()
            expect(page.get_by_role("status")).to_contain_text("파일 위치 1/3개 저장")
            report.fill("06-제출/보고서-수정본.pdf")
            expect(button(report_row, "파일 위치 저장")).to_be_enabled()
            button(page,"프로젝트 폴더").click()
            with page.expect_download() as downloaded:
                button(page,"프로젝트 ZIP 받기").click()
            with ZipFile(downloaded.value.path()) as archive:
                self.assertTrue(any(path.endswith("02-팀계획/팀계획.md") for path in archive.namelist()))

            # A member invitation for a different team must not carry over the first team's owner access.
            button(mobile,"처음으로").click()
            mobile.get_by_role("button",name="새 프로젝트 시작").click()
            button(mobile,"자료 없이 계속").click()
            mobile.get_by_label("팀원과 희망 역할",exact=True).fill("모아")
            button(mobile,"저장하고 계속").click()
            button(mobile,"팀 활동").click()
            foreign_code=invite(mobile,"모아")
            button(page,"처음으로").click()
            join(page,foreign_code)
            expect(page.get_by_text("모아 · 팀원",exact=True)).to_be_visible()
            expect(button(page,"대표 화면으로 돌아가기")).to_have_count(0)
            expect(button(page,"아이디어·희망 역할 남기기")).to_be_visible()
            button(page,"계획·발표").click()
            button(page,"아이디어·희망 역할 남기기").click()
            expect(page.get_by_label("주제 아이디어")).to_be_visible()

    def test_first_use_date_controls_and_invite_error(self):
        with self.chromium() as (browser, expect), browser.new_context() as context:
            page = context.new_page()
            page.goto(origin)
            page.get_by_role("button", name="팀원으로 참여").click()
            page.get_by_label("대표에게 받은 1회용 코드").fill("잘못-입력한-코드")
            page.get_by_role("button", name="참여", exact=True).click()
            alert = page.get_by_role("alert")
            expect(alert).to_contain_text("팀 대표에게 새 코드를 요청해 주세요")
            expect(alert).not_to_contain_text("join_project")
            expect(alert).to_be_focused()
            page.get_by_role("button", name="새 프로젝트 시작").click()
            page.get_by_role("button", name="프로젝트 기간 수정").click()
            start = page.get_by_label("시작일", exact=True)
            end = page.get_by_label("제출 마감일", exact=True)
            # Some embedded date pickers update the native value before React sees a change event.
            start.evaluate("(input) => { input.value = '2026-12-07'; }")
            end.evaluate("(input) => { input.value = '2026-12-18'; }")
            page.get_by_role("button", name="저장하고 계속").click()
            expect(page.get_by_text("2026-12-07 ~ 2026-12-18", exact=True)).to_be_visible()
            page.reload()
            page.get_by_role("button", name="지난 프로젝트 열기").click()
            expect(page.get_by_text("2026-12-07 ~ 2026-12-18", exact=True)).to_be_visible()
