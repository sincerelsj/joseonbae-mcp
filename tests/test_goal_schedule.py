from datetime import datetime
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from icalendar import Calendar
from joseonbae import folder, server, store
from joseonbae.workflow import Brief, KST, Task


class GoalScheduleTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"JOSEONBAE_DB": str(Path(tmp) / "test.db")}))
        self.key = store.create(Brief(title="협업 시연", purpose="업무 쏠림을 줄이는 과정을 보여 준다",
            members="이름\t역할\n윤\t원화\n여름\t영상", team_size=2, start_date="2030-01-01",
            due_date="2030년 1월 7일 오후 3시", deliverables="웹툰, 영상", submission_format="5분 이내 영상 링크",
            details={"컷 수":6,"해상도":"1080p"}, reference_status="none", success_criteria="실제 분담 장면 포함"))

    def test_partial_update_preserves_roles_and_details_without_poll(self):
        v = server.update_brief(self.key, Brief(members=["윤","여름"], details={"해상도":"4K","자막":"한국어"})).structuredContent
        self.assertEqual(v["brief"]["members"][0]["role"], "원화")
        self.assertEqual(v["brief"]["details"], {"컷 수":"6","해상도":"4K","자막":"한국어"})
        self.assertEqual(v["brief"]["due_time"], "15:00")
        server.update_brief(self.key, Brief(details={"자막":None}))
        self.assertNotIn("자막", store.view(self.key)["brief"]["details"])
        self.assertFalse(v["polls"])
        ctx = server.read_team_context(self.key)
        self.assertFalse(ctx["ready"])
        self.assertIn("실제 분담", ctx["prompt"])
        self.assertIn("4K", ctx["prompt"])
        self.assertIn("15:00", ctx["prompt"])
        with self.assertRaises(ValueError):
            Brief(details={"API_KEY":"저장 안 됨"})
        with self.assertRaises(ValueError):
            Brief(due_date="2030-01-07T15:00:00+09:00", due_time="16:00")
        with self.assertRaises(ValueError):
            Brief(members="윤, 윤")
        with self.assertRaises(ValueError):
            server.draft_plan(self.key, [Task(title="검토", owner="윤", due="2030-01-07 15:30")])

    def test_notes_link_schedule_and_export_keep_minute_precision(self):
        action = Task(title="4컷 교체",owner="윤",due="2030-01-04T02:30:00Z",output="수정 원화",
                      milestone="중간 검토", done_when="새 대사 반영")
        args = dict(notes="중간 검토",actions=[action], decisions=["4컷 교체"], agenda=["부담 확인"],
                    attendees=["윤","여름"], open_questions=["자막 색"], held_at=datetime(2030,1,2,10,tzinfo=KST),
                    next_check_at=datetime(2030,1,5,17,30,tzinfo=KST))
        server.record_meeting(self.key, **args)
        v = server.record_meeting(self.key, **args).structuredContent
        self.assertEqual(len(v["minutes"]),1)
        self.assertIsNone(v["plan"])
        self.assertEqual([t["title"] for t in v["draft"]["tasks"]], ["4컷 교체"])
        self.assertEqual(v["draft"]["tasks"][-1]["meeting_id"],v["minutes"][0]["id"])
        self.assertIn("자막 색", server.read_team_context(self.key)["prompt"])
        server.approve_plan(self.key,v["draft"]["id"])
        with store.room(self.key) as r:
            files = folder.project_files(r.state, r.pid, True)
        text = files["03-회의/회의록.md"]
        for thing in ("당시 팀 목표","부담 확인","자막 색","새 대사 반영","11:30"):
            self.assertIn(thing,text)
        # Readers treat an unknown TZID as their own local time, so timed events must be UTC.
        self.assertNotIn("TZID=", files["04-일정/팀일정.ics"])
        events = Calendar.from_ical(files["04-일정/팀일정.ics"]).walk("VEVENT")
        for title,expected in (("프로젝트 제출","15:00"), ("4컷 교체","11:30"), ("회의 후속","17:30")):
            e = next(e for e in events if title in str(e["SUMMARY"]))
            self.assertEqual(e.decoded("DTSTART").astimezone(KST).strftime("%H:%M"), expected)
            self.assertEqual(len(e.walk("VALARM")),1)

    def test_first_meeting_adds_only_agreed_task_without_choosing_speakers(self):
        server.update_brief(self.key, Brief(presentation_required=True, presentation_minutes=5))
        task = Task(title="새 대사", owner="윤", due="2030-01-04 11:00")
        v = server.record_meeting(self.key, "대사 검토", actions=[task]).structuredContent
        self.assertEqual([t["title"] for t in v["draft"]["tasks"]], ["새 대사"])
        self.assertEqual(v["draft"]["slides"], [])
        self.assertIsNone(v["plan"])
        server.record_meeting(self.key, "표현 검토", open_questions=["자막 색"])
        new = server.update_brief(self.key, Brief(purpose="수락 과정 설명")).structuredContent
        v = server.record_meeting(self.key, "표현 검토", open_questions=["자막 색"]).structuredContent
        self.assertEqual(len(v["minutes"]), len(new["minutes"]) + 1)
        self.assertNotEqual(v["minutes"][-2]["id"], v["minutes"][-1]["id"])

    def test_goal_change_rejects_stale_updates_and_preserves_minutes(self):
        server.record_meeting(self.key, "초안 회의", ["이전 목표의 결정"])
        draft = server.draft_plan(self.key).structuredContent["draft"]
        plan = server.approve_plan(self.key, draft["id"]).structuredContent["plan"]
        ctx = server.read_team_context(self.key)
        server.update_brief(self.key, Brief(purpose="수정된 팀 목표"))
        latest = server.read_team_context(self.key)
        self.assertEqual(latest["plan_state"], "재검토")
        self.assertFalse(latest["recent_meetings"][0]["same_goal"])
        self.assertNotIn("이전 목표의 결정", latest["prompt"])
        self.assertIn("수정된 팀 목표", latest["prompt"])
        with self.assertRaises(ValueError):
            server.record_meeting(self.key, "오래된 대화", expected_revision=ctx["revision"])
        with self.assertRaises(ValueError):
            server.set_task_status(self.key, plan["id"], plan["tasks"][0]["id"], "완료")
        self.assertEqual(len(store.view(self.key)["minutes"]),1)

    def test_invalid_meeting_rolls_back_and_members_cannot_change_goal(self):
        member = store.redeem(server.issue_invite(self.key, "윤")["invite_code"])
        with self.assertRaises(ValueError):
            server.update_brief(member, Brief(purpose="일방 수정"))
        with self.assertRaises(ValueError):
            server.record_meeting(member, "대신 기록")
        with self.assertRaises(ValueError):
            server.record_meeting(self.key, "대상 오류", attendees=["등록되지 않은 팀원"])
        with self.assertRaises(ValueError):
            server.record_meeting(self.key, "기한 오류", actions=[Task(title="시안",owner="윤",due="2031-01-03")])
        self.assertEqual(store.view(self.key)["minutes"],[])
