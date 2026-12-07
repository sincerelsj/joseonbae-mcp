import base64
from datetime import datetime, timedelta
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import httpx
from pptx import Presentation

from joseonbae import notion, server as api, slack, store
from joseonbae.production import Scene, classify
from joseonbae.workflow import Brief, KST, Slide


class ProductionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        env = patch.dict(os.environ, {"JOSEONBAE_DB": str(self.tmp / "test.db"), "SLACK_TEAM_PROJECT": ""})
        env.start()
        self.addCleanup(env.stop)
        self.today = datetime.now(KST).date()
        self.brief = Brief(title="빈 강의실 찾기", purpose="공강에 공부할 장소 찾기", target_user="통학생",
            success_criteria="처음 쓰는 학생이 도움 없이 검색 성공", start_date=self.today-timedelta(days=4),
            due_date=self.today+timedelta(days=12), reference_status="none",
            members=[{"name": n,"role": r} for n,r in zip("가나다라",["개발","영상","디자인","발표"])],
            deliverables=["PPT","발표 대본","웹앱","시연 영상","보고서"], submission_format="LMS ZIP",
            presentation_required=True, presentation_minutes=4, audience="학생", video_seconds=37)
        self.key = store.create(self.brief)
        self.pid = store.view(self.key)["project_id"]
        self.env = {"SLACK_TEAM_PROJECT": self.pid, "SLACK_CHANNEL_ID": "C12345678", "SLACK_BOT_TOKEN": "test-only"}
        self.member = store.redeem(api.issue_invite(self.key, "가")["invite_code"])

    def approve(self):
        draft = api.draft_plan(self.key).structuredContent["draft"]
        return api.approve_plan(self.key, draft["id"]).structuredContent

    def package(self, result):
        root = result.structuredContent["directory"] + "/"
        with ZipFile(BytesIO(base64.b64decode(result.content[1].resource.blob))) as z:
            self.assertIsNone(z.testzip())
            return {k.removeprefix(root): z.read(k) for k in z.namelist()}

    def test_order_workload_speaker_notes_and_runnable_files(self):
        v = api.draft_plan(self.key).structuredContent
        by_kind = {i["kind"]: i for i in v["production"]["items"]}
        self.assertEqual([by_kind[k]["owner"] for k in ("code","video","slides","script")], list("가나다라"))
        self.assertEqual(sorted(by_kind[k]["due"] for k in ("code","video","slides","script")),
                         [by_kind[k]["due"] for k in ("code","video","slides","script")])
        self.assertTrue(all(t["due"] >= self.today.isoformat() for t in v["draft"]["tasks"]))
        slides = [Slide(**s) for s in v["draft"]["slides"]]
        slides[0].narration = "공강 한 시간, 어디서 공부하시나요?"
        v = api.draft_plan(self.key, slides=slides).structuredContent
        files = self.package(api.export_production(self.member, v["revision"]))
        self.assertIn("통학생", files["제작계획.md"].decode())
        self.assertIn(slides[0].narration, files["발표/발표대본.md"].decode())
        self.assertIn("합계 240초", files["발표/발표대본.md"].decode())
        deck = Presentation(BytesIO(files["발표/슬라이드초안.pptx"]))
        self.assertEqual(len(deck.slides), len(slides))
        self.assertIn(slides[0].narration, deck.slides[0].notes_slide.notes_text_frame.text)
        for slide in deck.slides:
            for shape in slide.shapes:
                self.assertLessEqual(shape.left + shape.width, deck.slide_width)
                self.assertLessEqual(shape.top + shape.height, deck.slide_height)
        self.assertIn("00:00:37,000", files["영상/자막.srt"].decode())
        self.assertNotIn(self.key.encode(), b"".join(files.values()))
        for path, body in files.items():
            if path.startswith("개발/"):
                (self.tmp / Path(path).name).write_bytes(body)
        cmd = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "-v"], cwd=self.tmp,
                             capture_output=True, timeout=15)
        self.assertEqual(cmd.returncode, 0, cmd.stderr)
        self.assertIn(b"Ran 2 tests", cmd.stderr)

    def test_material_only_and_changed_conditions(self):
        api.update_brief(self.key, Brief(presentation_required=False, deliverables=["발표 자료"]))
        v = self.approve()
        files = self.package(api.export_production(self.key, v["revision"]))
        self.assertIn("발표/슬라이드초안.pptx", files)
        self.assertNotIn("발표/발표대본.md", files)
        self.assertFalse(any(k.startswith(("개발/", "영상/")) for k in files))
        self.assertFalse(v["plan"]["slides"])
        api.update_brief(self.key, Brief(purpose="바뀐 목표"))
        with self.assertRaisesRegex(ValueError, "다른 변경"):
            api.export_production(self.key, v["revision"])
        new = store.view(self.key)
        self.assertFalse(new["production"]["next"])
        with self.assertRaisesRegex(ValueError, "계획 초안"):
            api.export_production(self.key, new["revision"])

    def test_custom_video_timing_and_subtitle_injection(self):
        v = self.approve()
        cut = Scene(title="시작", text="화면", narration="첫 장면\n\n2\n00:01 --> 00:04", seconds=36)
        with self.assertRaisesRegex(ValueError, "37초"):
            api.export_production(self.key, v["revision"], [cut])
        cut.seconds = 37
        files = self.package(api.export_production(self.key, v["revision"], [cut]))
        self.assertEqual(files["영상/자막.srt"].decode().count("-->"), 1)
        self.assertNotIn("첫 장면", api.export_project_folder(self.key, "read", "07-제작/영상/자막.srt").structuredContent["text"])

    def test_approved_notion_snapshot(self):
        v = self.approve()
        api.set_task_status(self.key, v["plan"]["id"], "1", "완료")
        requests = []
        def respond(request):
            if request.method == "GET":
                return httpx.Response(200, json={"results":[]})
            requests.append(json.loads(request.content))
            return httpx.Response(200, json={"url":"https://www.notion.so/test"})
        client = httpx.Client
        env = {"NOTION_TEAM_PROJECT":self.pid,"NOTION_TOKEN":"test","NOTION_PARENT_ID":"parent"}
        with patch.dict(os.environ, env), patch.object(notion.httpx, "Client", side_effect=lambda **kw:client(transport=httpx.MockTransport(respond),**kw)):
            api.sync_notion(self.key, v["plan"]["id"])
            api.sync_notion(self.key, v["plan"]["id"])
        self.assertEqual(len(requests), 1)
        self.assertIn(self.brief.success_criteria, json.dumps(requests, ensure_ascii=False))
        self.assertTrue(any(x.get("to_do",{}).get("checked") for x in requests[0]["children"]))
        self.assertLessEqual(len(requests[0]["children"]), 100)
        self.assertNotIn(self.key, str(requests))

    def test_slack_confirmed_exact_target_and_replay(self):
        api.update_brief(self.key, Brief(title="<!channel> @everyone https://example.org " + self.key))
        v = self.approve()
        with patch.dict(os.environ, self.env), patch.object(slack.httpx, "post") as post:
            with self.assertRaises(ValueError):
                api.preview_slack(self.member)
            self.assertFalse(store.view(store.create(self.brief))["slack_enabled"])
            p = api.preview_slack(self.key).structuredContent
            self.assertEqual(p["status"], "preview")
            for marker in ("<!channel>", "@everyone", "https://", self.key, "test-only"):
                self.assertNotIn(marker, p["text"])
            with self.assertRaises(ValueError):
                api.send_slack(self.key, p["confirmation"], False)
            with patch.dict(os.environ, {"SLACK_CHANNEL_ID": "C87654321"}), self.assertRaises(ValueError):
                api.send_slack(self.key, p["confirmation"], True)
            api.set_task_status(self.key, v["plan"]["id"], "1", "완료")
            with self.assertRaises(ValueError):
                api.send_slack(self.key, p["confirmation"], True)
            p = api.preview_slack(self.key).structuredContent
            with self.assertRaises(ValueError):
                api.send_slack(self.member, p["confirmation"], True)
            post.assert_not_called()
            post.return_value = httpx.Response(200,json={"ok":True,"channel":p["channel"],"ts":"1.23"},
                                               request=httpx.Request("POST","https://slack.com/api/chat.postMessage"))
            api.send_slack(self.key, p["confirmation"], True)
            self.assertEqual(post.call_args.kwargs["json"]["text"], p["text"])
            self.assertEqual(post.call_args.kwargs["json"]["channel"], p["channel"])
            self.assertFalse(post.call_args.kwargs["json"]["mrkdwn"])
            with self.assertRaises(ValueError):
                api.send_slack(self.key, p["confirmation"], True)
            self.assertEqual(api.preview_slack(self.key).structuredContent["status"], "sent")
            post.assert_called_once()

    def test_slack_unconfigured_and_lost_reply(self):
        with self.assertRaises(ValueError):
            api.preview_slack(self.key)
        self.approve()
        self.assertEqual(api.preview_slack(self.key).structuredContent["status"], "copy")
        with patch.dict(os.environ, self.env), patch.object(slack.httpx, "post", side_effect=httpx.ReadTimeout("secret")) as post:
            p = api.preview_slack(self.key).structuredContent
            with patch.object(slack.time, "time", return_value=9999999999), self.assertRaises(ValueError):
                api.send_slack(self.key, p["confirmation"], True)
            with self.assertRaisesRegex(ValueError, "불확실"):
                api.send_slack(self.key, p["confirmation"], True)
            self.assertEqual(api.preview_slack(self.key).structuredContent["status"], "uncertain")
            post.assert_called_once()

    def test_overdue_and_role_aliases(self):
        from joseonbae.references import suggestions
        fields = suggestions("사용 대상: 통학생\n성공 기준: 1분 이내 검색\n제출물: PPT, 60초 시연 영상\n구두 발표 없음")
        self.assertEqual((fields["target_user"], fields["success_criteria"], fields["video_seconds"]), ("통학생", "1분 이내 검색", 60))
        self.assertFalse(fields["presentation_required"])
        self.assertNotIn("video_seconds", suggestions("영상 길이: 30초\n영상 길이: 60초"))
        self.assertEqual([classify(x) for x in ("발표대본","피피티","코딩","프로토타입","숏폼","보고서","전시물")],
                         ["script","slides","code","code","video","report","other"])
        api.update_brief(self.key, Brief(due_date=self.today-timedelta(days=1)))
        with self.assertRaisesRegex(ValueError, "지난 마감일"):
            api.draft_plan(self.key)
