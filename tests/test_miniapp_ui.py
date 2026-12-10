"""Two real browser contexts and a third MCP Apps widget share one disposable team DB."""
import json
import os
from pathlib import Path
import socket
import subprocess
import threading
import time
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

import uvicorn
from starlette.responses import HTMLResponse
from starlette.routing import Route
from joseonbae import miniapp_demo, store, team_access

ROOT=Path(__file__).resolve().parents[1]


class MiniappUI(unittest.TestCase):
    def test_web_and_personal_widget_share_by_consent(self):
        try:
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("requires Playwright")
        with sync_playwright() as pw:
            chrome=next((p for p in [os.getenv("JOSEONBAE_TEST_CHROME"),pw.chromium.executable_path,
                "C:/Program Files/Google/Chrome/Application/chrome.exe",
                "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"] if p and Path(p).is_file()), None)
            if not chrome:
                self.skipTest("requires Chromium")
            with TemporaryDirectory() as tmp, patch.dict(os.environ,{"JOSEONBAE_STORAGE":"sqlite","JOSEONBAE_DB":str(Path(tmp)/"test.db")}):
                owner=miniapp_demo.seed()
                sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen()
                base="http://127.0.0.1:"+str(sock.getsockname()[1])
                documents={}
                app=miniapp_demo.demo_app(owner)
                app.router.routes.append(Route("/widget-test",lambda req:HTMLResponse(documents["host"])))
                service=uvicorn.Server(uvicorn.Config(app,access_log=False,log_level="error"))
                thread=threading.Thread(target=service.run,kwargs={"sockets":[sock]},daemon=True);thread.start()
                try:
                    for _ in range(100):
                        if service.started: break
                        time.sleep(.05)
                    with pw.chromium.launch(headless=True,executable_path=chrome) as browser:
                        with browser.new_context(viewport={"width":390,"height":844}) as first, browser.new_context() as second:
                            yun=first.new_page();summer=second.new_page()
                            for page,alias in [(yun,"윤"),(summer,"여름")]:
                                failures=[]
                                page.on("pageerror",lambda error:failures.append(str(error)))
                                page.on("response",lambda res:failures.append((res.request.method,res.status)) if res.status>=400 else None)
                                page.goto(base+"/miniapp/?demo=1")
                                page.get_by_role("button",name=alias+"로 체험",exact=True).click()
                                page.wait_for_function("document.querySelector('#identity').textContent || document.querySelector('#message').textContent")
                                self.assertFalse(failures,(failures,page.locator("#message").inner_text()))
                                self.assertEqual(page.locator("#message").inner_text(),"")
                                expect(page.locator("#identity")).to_contain_text(alias)
                            yun.get_by_role("button",name="업무",exact=True).click()
                            task=yun.locator("article").filter(has=yun.locator("select")).first
                            task.get_by_role("combobox").select_option("진행 중")
                            task.get_by_role("button",name="상태 저장").click()
                            expect(yun.get_by_role("status")).to_contain_text("저장했어요")
                            task.get_by_text("작업 요약 공유",exact=True).click()
                            task.get_by_label("팀이 볼 작업 요약").fill("첫 컷 대사를 두 줄로 정리")
                            task.get_by_role("button",name="이 내용만 팀에 공유").click()
                            expect(yun.get_by_role("status")).to_contain_text("공유했어요")
                            summer.get_by_role("button",name="새로고침").click()
                            summer.get_by_role("button",name="업무",exact=True).click()
                            expect(summer.get_by_text("v1 · 첫 컷 대사를 두 줄로 정리")).to_be_visible()
                            yun.reload()
                            expect(yun.locator("#identity")).to_contain_text("윤")
                            yun.get_by_role("button",name="일정",exact=True).click()
                            yun.get_by_text("내 가능 시간 입력",exact=True).click()
                            yun.get_by_label("시작 · 한국 시간").fill("2030-02-01T18:00")
                            yun.get_by_label("종료 · 한국 시간").fill("2030-02-01T19:00")
                            yun.get_by_role("button",name="이 시간 공유").click()
                            expect(yun.get_by_text("내가 공유한 시간",exact=True)).to_be_visible()
                            self.assertTrue(yun.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                            yun.get_by_role("button",name="회의록",exact=True).click()
                            expect(yun.get_by_text("결정 · 웹툰 여섯 컷",exact=False)).to_be_visible()

                            host=first.new_page()
                            network=[]
                            host.on("console",lambda msg:network.append(msg.text[:550]) if msg.type=="error" else None)
                            host.on("requestfailed",lambda req:network.append((req.method,req.failure)))
                            host.on("response",lambda res:network.append((res.request.method,res.status)) if "/api/v1/" in res.url else None)
                            host_js=subprocess.check_output(["node","--input-type=module","-e",
                                "import {build} from 'esbuild'; const r=await build({entryPoints:['tests/personal-host.js'],format:'esm',bundle:true,write:false,minify:true});process.stdout.write(r.outputFiles[0].text)"],cwd=ROOT,encoding="utf8")
                            reply={"content":[{"type":"text","text":"팀플 시작"}],"structuredContent":{"mode":"팀플 시작","teamApiOrigin":base}}
                            js="window.reply="+json.dumps(reply)+";window.resource="+json.dumps((ROOT/"build/personal.html").read_text(encoding="utf8"))+";"+host_js
                            html='<iframe style="width:375px;height:900px"></iframe><div id="chat"></div><div id="file"></div><script type="module">'+js.replace("</script","<\\/script")+"</script>"
                            documents["host"]=html
                            # Different origin exercises the widget's real CORS preflight and bearer requests.
                            host.goto(base.replace("127.0.0.1","localhost")+"/widget-test")
                            frame=host.frame_locator("iframe")
                            frame.get_by_text("팀 기록 저장 · 이어가기",exact=True).click()
                            frame.get_by_label("기록 위치").select_option("team")
                            with store.room(owner,write=True) as r: packet=team_access.issue(r,"하늘")
                            frame.get_by_label("팀 코드",exact=True).fill(packet["team_code"])
                            frame.get_by_label("개인 연결 코드",exact=True).fill(packet["pairing_code"])
                            frame.get_by_role("button",name="팀 기록 열기").click()
                            try:
                                expect(frame.get_by_role("heading",name="하늘",exact=False)).to_be_visible()
                            except AssertionError:
                                self.fail((network,frame.locator("section[aria-label='내 팀 연결'] [role=status]").all_text_contents()))
                            frame.get_by_text("내 AI 대화로 가져오기",exact=True).click()
                            frame.get_by_role("button",name="이 내용으로 내 AI와 작업").click()
                            expect(host.locator("#chat")).to_contain_text("내 별칭 · 하늘")
                            self.assertNotIn(packet["pairing_code"],host.locator("#chat").inner_text())
                            self.assertNotIn("jba_",host.locator("#chat").inner_text())
                            frame.get_by_label("팀원이 볼 내용").fill("첫 장면에 마감 알림을 넣자")
                            expect(host.locator("#chat")).not_to_contain_text("마감 알림")
                            frame.get_by_role("button",name="이 내용만 팀에 공유").click()
                            expect(frame.get_by_role("status").filter(has_text="팀에 공유했어요")).to_be_visible()
                            summer.get_by_role("button",name="새로고침").click()
                            summer.get_by_role("button",name="개요",exact=True).click()
                            expect(summer.get_by_text("첫 장면에 마감 알림을 넣자",exact=True)).to_be_visible()
                            with browser.new_context() as personal_device:
                                page=personal_device.new_page()
                                with store.room(owner,write=True) as r: ticket=team_access.issue(r,"해솔","read")
                                page.goto(base+"/miniapp/")
                                page.get_by_label("팀 코드",exact=True).fill(ticket["team_code"])
                                page.get_by_label("개인 연결 코드",exact=False).fill(ticket["pairing_code"])
                                page.get_by_label("내 기기에서 30일간 팀 연결 기억").check()
                                page.get_by_role("button",name="팀 열기",exact=True).click()
                                expect(page.locator("#identity")).to_contain_text("해솔 · 읽기 전용")
                                page.close()
                                page=personal_device.new_page();page.goto(base+"/miniapp/")
                                expect(page.locator("#identity")).to_contain_text("해솔 · 읽기 전용")
                                page.get_by_text("팀 연결",exact=True).click()
                                page.get_by_role("button",name="이 앱 연결 해제").click()
                                expect(page.get_by_role("heading",name="내 팀에 연결하기")).to_be_visible()
                                page.reload()
                                expect(page.get_by_label("팀 코드",exact=True)).to_be_visible()
                finally:
                    service.should_exit=True;thread.join(8);sock.close()
