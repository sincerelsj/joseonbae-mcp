from datetime import datetime, timedelta
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from joseonbae import server as api, store
from joseonbae.workflow import Brief, KST, RolePreferences, Task


class CoordinationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(patch("joseonbae.workflow.planning_today", return_value=datetime(2026, 12, 7).date()))

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, {"JOSEONBAE_DB": str(Path(temp.name) / "project.sqlite3")})
        env.start()
        self.addCleanup(env.stop)
        self.names = ["봄", "달", "별", "솔"]
        brief = Brief(title="교내 다회용컵", members=[{"name": name} for name in self.names],
                      reference_status="none", start_date="2026-12-04", due_date="2026-12-11",
                      purpose="이용 장벽 확인", deliverables=["보고서", "발표"], submission_format="LMS PDF 4쪽",
                      presentation_minutes=8, audience="수강생", member_review_required=True)
        self.owner = api.create_project(brief).structuredContent["project_key"]
        self.keys = {}
        for name in self.names:
            code = api.issue_invite(self.owner, name)["invite_code"]
            self.keys[name] = api.join_project(code).structuredContent["project_key"]

    def test_four_members_review_version_and_workload(self):
        survey = RolePreferences(strengths="디자인", preferred="발표", avoid="그림 작업", available_minutes=80)
        with self.assertRaises(ValueError):
            api.set_role_preferences(self.owner, survey)
        api.set_role_preferences(self.keys["달"], survey)
        tasks = [Task(title=name + " 조사", owner=name, due="2026-12-08", output="초안",
                      work_minutes=60 if name == "봄" else 20, coordination_minutes=0) for name in self.names]
        tasks.append(Task(title="공지와 취합", owner="봄", due="2026-12-10", output="합본", coordination_minutes=40))
        incomplete = api.draft_plan(self.owner, tasks).structuredContent
        self.assertIsNone(incomplete["workload"]["max_share_percent"])
        tasks[-1] = tasks[-1].model_copy(update={"work_minutes": 0})
        original = api.draft_plan(self.owner, tasks).structuredContent
        self.assertEqual(original["workload"]["max_share_percent"], 62.5)
        self.assertEqual({s["speaker"] for s in original["draft"]["slides"]}, {"달"})
        self.assertEqual(sum(s["seconds"] for s in original["draft"]["slides"]), 480)
        first_id = original["draft"]["id"]
        api.review_assignment(self.keys["봄"], first_id, "조정 요청", "취합을 나누고 싶어요")
        with self.assertRaisesRegex(ValueError, "당사자 확인"):
            api.update_brief(self.owner, Brief(member_review_required=False))
        api.review_assignment(self.keys["솔"], first_id, "수락")
        retried = api.draft_plan(self.owner, tasks).structuredContent["draft"]
        self.assertEqual(retried["reviews"]["봄"]["decision"], "조정 요청")
        with self.assertRaisesRegex(ValueError, "조정 요청"):
            api.approve_plan(self.owner, first_id)
        tasks[-1] = tasks[-1].model_copy(update={"owner": "달"})
        revised = api.draft_plan(self.owner, tasks).structuredContent
        self.assertEqual(revised["workload"]["max_share_percent"], 37.5)
        new_id = revised["draft"]["id"]
        self.assertNotEqual(first_id, new_id)
        self.assertFalse(revised["draft"].get("reviews"))
        with self.assertRaises(ValueError):
            api.review_assignment(self.keys["솔"], first_id, "수락")
        with self.assertRaises(ValueError):
            api.review_assignment(self.owner, new_id, "수락")
        for name in self.names[:-1]:
            api.review_assignment(self.keys[name], new_id, "수락")
        with self.assertRaisesRegex(ValueError, "솔"):
            api.approve_plan(self.owner, new_id)
        api.review_assignment(self.keys["솔"], new_id, "수락")
        approved = api.approve_plan(self.owner, new_id).structuredContent
        api.set_task_status(self.keys["봄"], new_id, approved["plan"]["tasks"][0]["id"], "진행 중")
        self.assertIsNotNone(store.view(self.owner)["first_task_started_at"])
        self.assertIsNotNone(approved["created_at"])

    def test_timed_vote_extension_and_legacy_state(self):
        due = datetime.now(KST) + timedelta(hours=2)
        options = ["보증금", "반납 장소"]
        poll = api.start_poll(self.owner, "주제", options, closes_at=due).structuredContent["polls"][0]
        pid = poll["id"]
        self.assertEqual(api.start_poll(self.owner, "주제", options, closes_at=due).structuredContent["polls"][0]["id"], pid)
        api.cast_vote(self.keys["봄"], pid, options[0])
        with self.assertRaisesRegex(ValueError, "시한"):
            api.finalize_poll(self.owner, pid)
        with self.assertRaises(ValueError):
            api.extend_poll(self.keys["봄"], pid, due + timedelta(hours=1))
        with self.assertRaises(ValueError):
            api.extend_poll(self.owner, pid, due - timedelta(hours=1))
        # Exercise expiration without depending on wall-clock sleeps.
        with store.room(self.owner, write=True) as r:
            r.state["polls"][0]["closes_at"] = (due - timedelta(days=1)).isoformat()
        self.assertTrue(store.view(self.owner)["polls"][0]["expired"])
        with self.assertRaisesRegex(ValueError, "시한"):
            api.cast_vote(self.keys["달"], pid, options[1])
        extended = api.extend_poll(self.owner, pid, due).structuredContent["polls"][0]
        self.assertFalse(extended["expired"])
        self.assertEqual(extended["total"], 1)
        for name in self.names[1:]:
            api.cast_vote(self.keys[name], pid, options[1])
        closed = api.finalize_poll(self.owner, pid).structuredContent
        self.assertEqual(closed["topic"], "반납 장소")
        self.assertIsNotNone(closed["polls"][0]["closed_at"])
        with self.assertRaises(ValueError):
            api.extend_poll(self.owner, pid, due + timedelta(days=1))
        with store.room(self.owner, write=True) as r:
            del r.state["created_at"]
            del r.state["polls"][0]["closes_at"]
        legacy = store.view(self.owner)
        self.assertIsNone(legacy["created_at"])
        self.assertFalse(legacy["polls"][0]["expired"])

    def test_reference_evidence_and_guidance_have_separate_scope(self):
        sources = {"공통 질문": "교내 다회용컵 이용 장벽은 무엇인가?", "조사 초안": "보증금이 부담스럽다.",
                   "결론 초안": "컵 무늬를 바꾸자."}
        for name, text in sources.items():
            api.add_reference(self.owner, name, text=text)
        view = store.view(self.owner)
        for ref in view["references"]:
            found = api.read_reference(self.keys["별"], ref["id"])
            self.assertEqual(found["source_text"], sources[found["name"]])
        another = api.create_project().structuredContent["project_key"]
        with self.assertRaises(ValueError):
            api.read_reference(another, view["references"][0]["id"])
        recorded = api.record_meeting(self.owner, "작성자가 확인한 수정 사유", ["보증금 대안을 비교하기로 합의"], [])
        self.assertEqual(len(recorded.structuredContent["minutes"]), 1)
        self.assertEqual(len(recorded.structuredContent["references"]), 3)

    def test_only_volunteer_and_explicit_unavailability(self):
        for choice in ("후보 다시 논의", "봄"):
            vote = api.start_poll(self.owner, "조장 자원 의견", ["봄"], "조장").structuredContent["polls"][-1]
            self.assertEqual(vote["options"], ["봄", "후보 다시 논의"])
            for key in self.keys.values():
                api.cast_vote(key, vote["id"], choice)
            poll = api.finalize_poll(self.owner, vote["id"]).structuredContent["polls"][-1]
            if choice == "봄":
                self.assertEqual(poll["winner"], "봄")
                self.assertEqual(api.accept_leadership(self.keys["봄"], vote["id"]).structuredContent["brief"]["leader"], "봄")
            else:
                self.assertTrue(poll["reopen_nominations"])
                self.assertIsNone(poll["winner"])
                with self.assertRaises(ValueError):
                    api.accept_leadership(self.keys["봄"], vote["id"])
        api.set_availability(self.keys["별"], [])
        self.assertNotIn("별", api.find_meeting_slots(self.owner)["missing"])
        for key in self.keys.values():
            api.set_availability(key, [])
        self.assertEqual(api.find_meeting_slots(self.owner), {"missing": [], "slots": []})
