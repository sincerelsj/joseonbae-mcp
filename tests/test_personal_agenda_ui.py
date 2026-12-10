import json
import os
from pathlib import Path
import unittest


class PersonalAgendaUI(unittest.TestCase):
    def test_offline_private_and_team_schedule_on_phone_width(self):
        try:
            from playwright.sync_api import sync_playwright, expect
        except ImportError:
            self.skipTest("requires Playwright")
        with sync_playwright() as pw:
            choices = [
                os.getenv("JOSEONBAE_TEST_CHROME"),
                pw.chromium.executable_path,
                "C:/Program Files/Google/Chrome/Application/chrome.exe",
                "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
            ]
            chrome = next((p for p in choices if p and Path(p).is_file()), None)
            if not chrome:
                self.skipTest("requires Chromium")
            browser = pw.chromium.launch(headless=True, executable_path=chrome)
            try:
                page = browser.new_page(viewport={"width": 375, "height": 800}, offline=True)
                page.goto((Path(__file__).resolve().parents[1] / "build/joseonbae-offline.html").as_uri())
                page.get_by_text("팀 기록 저장 · 이어가기", exact=True).click()
                page.get_by_text("내 일정과 알림", exact=True).click()
                page.get_by_text("개인 일정 추가", exact=True).click()
                page.get_by_label("할 일", exact=True).fill("내레이션 녹음")
                page.get_by_label("개인 일정의 시작 (KST)").fill("2030-02-01T10:00")
                page.get_by_role("button", name="추가", exact=True).click()
                expect(page.get_by_text("내레이션 녹음", exact=True)).to_be_visible()
                page.get_by_text("팀 일정 가져오기", exact=True).click()
                packet = {
                    "schema": "joseonbae.team-event.v1",
                    "id": "a123456789abcd-abcde1234567",
                    "revision": 4,
                    "title": "원화 검토",
                    "start": "2030-02-01T14:00:00+09:00",
                    "end": "2030-02-01T14:30:00+09:00",
                    "status": "confirmed",
                }
                page.get_by_label("Slack 일정의", exact=False).fill(json.dumps(packet, ensure_ascii=False))
                page.get_by_role("button", name="내 목록에 반영").click()
                expect(page.get_by_text("원화 검토", exact=True)).to_be_visible()
                with page.expect_download() as dl:
                    page.get_by_role("button", name="캘린더 알림 파일 받기").click()
                self.assertEqual(dl.value.path().read_text(encoding="utf-8").count("BEGIN:VALARM"), 2)
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            finally:
                browser.close()
