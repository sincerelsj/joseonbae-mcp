import asyncio
import base64
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from zipfile import ZipFile

from icalendar import Calendar

from joseonbae import server, store, workspace
from joseonbae.folder import FIRST, STARTER, project_files
from joseonbae.workflow import Brief, Window, fresh_project


class FolderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from datetime import date
        cls.enterClassContext(patch("joseonbae.workflow.planning_today", return_value=date(2027, 4, 1)))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        env = patch.dict(os.environ, {"JOSEONBAE_DB": str(self.tmp / "test.db"), "GOOGLE_TEAM_PROJECT": "",
                                      "NOTION_TEAM_PROJECT": "", "GOOGLE_USER_CREDENTIALS": ""})
        env.start()
        self.addCleanup(env.stop)
        brief = Brief(title="../팀: 자료", purpose="인터뷰", members=[{"name":"봄"}], start_date="2027-04-01",
                      due_date="2027-04-10", deliverables=["보고서", "발표"], submission_format="PDF",
                      presentation_minutes=8, audience="학생", reference_status="none")
        self.key = server.create_project(brief).structuredContent["project_key"]
        code = server.issue_invite(self.key, "봄")["invite_code"]
        self.member = server.join_project(code).structuredContent["project_key"]
        self.pid = store.view(self.key)["project_id"]

    def test_portable_starter_and_snapshot(self):
        blank = project_files(fresh_project(), "starter")
        for relative, content in blank.items():
            self.assertEqual((STARTER / relative).read_text(encoding="utf-8"), content)
        self.assertIn(FIRST, blank)
        self.assertNotIn("04-일정/팀일정.ics", blank)
        text = "한글 근거\n" * 3000
        server.add_reference(self.key, "../CON", text=text)
        draft = server.draft_plan(self.key).structuredContent["draft"]
        original = server.export_project_folder(self.member).structuredContent
        path = "01-과제자료/자료-01.txt"
        self.assertIn(path, original["files"])
        self.assertNotIn("/", original["directory"])
        first = server.export_project_folder(self.member, "read", path, expected_revision=original["revision"]).structuredContent
        content = first["text"]
        page = first
        while page["next_offset"] is not None:
            page = server.export_project_folder(self.member, "read", path, page["next_offset"],
                                               expected_revision=original["revision"]).structuredContent
            content += page["text"]
        self.assertEqual(content, text.strip())
        with self.assertRaises(ValueError):
            server.export_project_folder(self.key, "read", "../private")
        server.approve_plan(self.key, draft["id"])
        with self.assertRaises(ValueError):
            server.export_project_folder(self.key, "read", path, expected_revision=original["revision"])
        server.record_deliverable(self.key, "보고서", local_path="06-제출/최종본.pdf")
        with self.assertRaises(ValueError):
            server.record_deliverable(self.key, "보고서", local_path="../외부.pdf")
        archive = server.export_project_folder(self.key, "zip", alarms=True)
        root = archive.structuredContent["directory"] + "/"
        with ZipFile(io.BytesIO(base64.b64decode(archive.content[1].resource.blob))) as pack:
            self.assertEqual(pack.testzip(), None)
            self.assertIn("최종본.pdf", pack.read(root + "06-제출/제출점검.md").decode())
            self.assertIn("480초", pack.read(root + "05-발표/발표구성.md").decode())
            joined = b"".join(pack.read(p) for p in pack.namelist())
            self.assertNotIn(self.key.encode(), joined)
            self.assertNotIn(self.member.encode(), joined)
            calendar = Calendar.from_ical(pack.read(root + "04-일정/팀일정.ics"))
            self.assertEqual(len(calendar.walk("VEVENT")), len(draft["tasks"]) + 1)
            self.assertEqual(len(calendar.walk("VALARM")), len(calendar.walk("VEVENT")))
        server.update_brief(self.key, Brief(submission_format="PDF 두 부"))
        changed = server.export_project_folder(self.key, "read", "04-일정/팀일정.ics").structuredContent["text"]
        self.assertEqual(len(Calendar.from_ical(changed).walk("VEVENT")), 1)
        self.assertNotIn("VALARM", changed)

    def test_confirm_meeting_and_automatic_external_writes(self):
        window = Window(start="2027-04-03T16:00:00+09:00", end="2027-04-03T17:00:00+09:00")
        server.set_availability(self.member, [window])
        with self.assertRaises(ValueError):
            asyncio.run(server.confirm_team_meeting(self.member, window.start))
        with self.assertRaises(ValueError):
            server.configure_connections(self.key, notion_on_approval=True)
        with patch.dict(os.environ, {"NOTION_TEAM_PROJECT": self.pid, "NOTION_PARENT_ID": "test", "NOTION_TOKEN": "test",
                                     "GOOGLE_TEAM_PROJECT": self.pid, "GOOGLE_TEAM_CALENDAR": "team",
                                     "GOOGLE_MCP_ACCESS_TOKEN": "test"}):
            server.configure_connections(self.key, True, True)
            with self.assertRaises(ValueError):
                server.configure_connections(self.member, False, False)
            with patch.object(server.notion, "publish", side_effect=ValueError("공유 확인")) as send:
                draft = server.draft_plan(self.key).structuredContent["draft"]
                v = server.approve_plan(self.key, draft["id"]).structuredContent
                self.assertEqual(v["plan"]["id"], draft["id"])
                self.assertIn("확인", v["connection_notice"])
                send.assert_called_once()
            with patch.object(workspace, "remote_tool", new_callable=AsyncMock) as google:
                google.return_value = {"id":"eid", "htmlLink":"https://calendar.google.com/event?eid=test"}
                for _ in range(2):
                    v = asyncio.run(server.confirm_team_meeting(self.key, window.start)).structuredContent
                self.assertEqual(len(v["team_meetings"]), 1)
                self.assertEqual(v["bookings"][0]["status"], "confirmed")
                self.assertEqual(google.await_count, 1)
            cal = server.export_project_folder(self.key, "read", "04-일정/팀일정.ics").structuredContent["text"]
            timed = [e for e in Calendar.from_ical(cal).walk("VEVENT") if hasattr(e.decoded("dtstart"), "hour")]
            self.assertEqual(len(timed), 1)
            self.assertEqual(timed[0].decoded("dtstart").hour, 7)
        with patch.object(workspace, "book", new_callable=AsyncMock) as none:
            server.configure_connections(self.key, calendar_on_confirmation=False)
            v = asyncio.run(server.confirm_team_meeting(self.key, window.start)).structuredContent
            none.assert_not_awaited()
            self.assertEqual(len(v["team_meetings"]), 1)

    def test_drive_link_routes_and_bound_scopes(self):
        url = "https://docs.google.com/document/d/school123/edit"
        self.assertIsNone(workspace.drive_file_id("https://drive.google.com.example.org/file/d/school123/view"))
        with patch.object(workspace, "remote_tool", new_callable=AsyncMock) as google:
            v = asyncio.run(server.add_reference_link(self.key, url)).structuredContent
            self.assertEqual(v["references"][0]["url"], url)
            google.assert_not_awaited()
            path = self.tmp / "credentials.json"
            path.write_text(json.dumps({"type":"authorized_user","scopes":["https://www.googleapis.com/auth/calendar.events"]}))
            with patch.dict(os.environ, {"GOOGLE_TEAM_PROJECT":self.pid, "GOOGLE_USER_CREDENTIALS":str(path),
                                         "GOOGLE_TEAM_CALENDAR":"team"}):
                self.assertEqual(workspace.capabilities(self.pid), {"drive_enabled":False,"calendar_enabled":True})
                path.write_text("[]")
                self.assertFalse(store.view(self.key)["drive_enabled"])
                path.write_text(json.dumps({"type":"authorized_user","scopes":["https://www.googleapis.com/auth/drive.readonly"]}))
                google.return_value = {"fileContent":"읽은 자료"}
                v = asyncio.run(server.add_reference_link(self.key, url, "과제")).structuredContent
                self.assertTrue(v["drive_enabled"])
                self.assertFalse(v["calendar_enabled"])
                self.assertTrue(any(ref["excerpt"] == "읽은 자료" for ref in v["references"]))
                google.assert_awaited_once()
                google.side_effect = ValueError("접근 불가")
                v = asyncio.run(server.add_reference_link(self.key, url + "?new")).structuredContent
                self.assertIn("링크를 보관", v["connection_notice"])
