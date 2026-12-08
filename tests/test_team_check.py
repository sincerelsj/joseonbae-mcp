import asyncio
from datetime import datetime, timedelta
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from joseonbae import server as api, store, video_example
from joseonbae.workflow import Brief, KST, Task, RolePreferences


def data(result):
    return result.structuredContent


class VideoTeamCheck(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"JOSEONBAE_DB": str(Path(root) / "team.db")}))
        self.enterContext(patch("joseonbae.workflow.planning_today", return_value=datetime(2026, 12, 7).date()))
        with patch.object(video_example, "_fetch", return_value=""):
            self.v = data(asyncio.run(api.start_video_example(url=video_example.OFFICIAL)))
        self.owner = self.v["project_key"]
        self.keys = {n: data(api.open_example_member(self.owner, n))["project_key"] for n, _, _ in video_example.MEMBERS}

    def test_a_real_consent_and_hidden_work(self):
        owner, keys = self.owner, self.keys
        pid = data(api.start_poll(owner, "조장 자원", ["하늘"], "조장"))["polls"][-1]["id"]
        for key in keys.values():
            api.cast_vote(key, pid, "하늘")
        closed = data(api.finalize_poll(owner, pid))
        self.assertNotIn("leader", closed["brief"])
        with self.assertRaises(ValueError):
            api.accept_leadership(keys["윤"], pid)
        accepted = data(api.accept_leadership(keys["하늘"], pid))
        self.assertEqual(accepted["brief"]["leader"], "하늘")
        self.assertEqual(accepted["draft"]["tasks"], self.v["draft"]["tasks"])
        self.assertNotEqual(accepted["draft"]["id"], self.v["draft"]["id"])
        def tasks(rows):
            return [Task(title=label, owner=name, due="2026-12-10", work_minutes=work,
                         coordination_minutes=coord) for name, label, work, coord in rows]
        previous = tasks([("하늘","공지·진행",0,30),("하늘","취합",0,40),("하늘","편집",60,0),
                          ("하늘","대사",50,0),("윤","원화",70,0),("여름","녹화",40,0),("해솔","자막",30,0)])
        before = data(api.draft_plan(owner, previous))
        self.assertEqual(before["workload"]["known_minutes"], 320)
        self.assertTrue(before["workload"]["members"][0]["over_capacity"])
        self.assertIn("하늘", before["preference_conflicts"])
        self.assertEqual(before["workload"]["max_share_percent"], 56.3)
        revised = tasks([("하늘","공지·진행·취합",0,70),("하늘","최종 확인",10,0),("윤","원화와 정리",80,0),
                         ("여름","녹화와 편집",80,0),("해솔","대사와 자막",80,0)])
        after = data(api.draft_plan(owner, revised))
        self.assertEqual(after["workload"]["known_minutes"], 320)
        self.assertEqual(after["team_check"]["prior_load"]["하늘"], before["workload"]["max_share_percent"])
        self.assertEqual([x["share_percent"] for x in after["workload"]["members"]], [25] * 4)

    def test_b_vote_and_actual_start_are_distinct_and_preserve_work(self):
        poll = self.v["polls"][0]
        self.assertEqual(poll["kind"], "주제")
        self.assertTrue(poll["closes_at"])
        self.assertFalse(poll["expired"])
        self.assertIsNone(self.v["team_check"]["start_seconds"])
        self.assertIsNone(self.v["team_check"]["topic_seconds"])
        self.assertEqual(self.v["team_check"]["checkpoints"]["draft"], "2026-12-07")
        self.assertEqual(self.v["team_check"]["checkpoints"]["review"], "2026-12-08")
        first = poll["options"][2]
        pid = poll["id"]
        for i,key in enumerate(self.keys.values()):
            api.cast_vote(key, pid, first if i%2 else poll["options"][1])
            if not i:
                with self.assertRaisesRegex(ValueError, "시한"):
                    api.finalize_poll(self.owner, pid)
        with self.assertRaisesRegex(ValueError, "동률"):
            api.finalize_poll(self.owner, pid)
        with store.room(self.owner, write=True) as room:
            room.state["created_at"] = (datetime.now(KST)-timedelta(minutes=30)).isoformat()
        v = data(api.finalize_poll(self.owner, pid, first))
        self.assertEqual(v["topic"], first)
        self.assertIn(first, v["production"]["cuts"][1]["narration"])
        self.assertEqual(v["draft"]["tasks"], self.v["draft"]["tasks"])
        self.assertGreaterEqual(v["team_check"]["topic_seconds"], 1800)
        draft = v["draft"]["id"]
        with self.assertRaises(ValueError):
            api.approve_plan(self.owner, draft)
        for key in self.keys.values():
            api.review_assignment(key, draft, "수락")
        approved = data(api.approve_plan(self.owner, draft))
        self.assertIsNone(approved["team_check"]["start_seconds"])
        started = data(api.set_task_status(self.keys["하늘"], draft, "1", "진행 중"))
        self.assertGreaterEqual(started["team_check"]["start_seconds"], 1800)
        api.set_task_status(self.keys["하늘"], draft, "1", "대기")
        self.assertEqual(data(api.set_task_status(self.keys["하늘"], draft, "1", "진행 중"))["first_task_started_at"],
                         started["first_task_started_at"])
        # Approval is immutable when a later decision starts a new draft.
        election = data(api.start_poll(self.owner, "조장", ["여름"], "조장"))["polls"][-1]["id"]
        api.cast_vote(self.keys["윤"], election, "여름")
        api.finalize_poll(self.owner, election)
        result = data(api.accept_leadership(self.keys["여름"], election))
        self.assertEqual(result["plan"], started["plan"])
        self.assertNotEqual(result["draft"]["id"], result["plan"]["id"])
        self.assertFalse(result["draft"].get("reviews"))

    def test_b_earlier_presentation_and_tight_window(self):
        owner = self.owner
        result = data(api.update_brief(owner, Brief(presentation_required=True, presentation_date="2026-12-10")))
        cp = result["team_check"]["checkpoints"]
        self.assertEqual((cp["basis"],cp["target"]), ("발표","2026-12-10"))
        self.assertLess(cp["draft"],cp["review"])
        self.assertLess(cp["review"],cp["target"])
        result = data(api.update_brief(owner, Brief(presentation_date="2026-12-07")))
        cp = result["team_check"]["checkpoints"]
        self.assertTrue(cp["tight"])
        self.assertEqual(cp["draft"],cp["review"])
        self.assertEqual(cp["target"],cp["review"])

    def test_c_deduplicate_and_count_first_discovery_and_fixes(self):
        key = self.owner
        with self.assertRaises(ValueError):
            api.set_review_outline(self.keys["윤"], "왜?", ["문제"], self.v["revision"])
        v = data(api.set_review_outline(key, "어떤 기능이 파일 혼선을 줄일까?", ["문제","결과"], self.v["revision"]))
        args = ("결과","윤 · 파일 버전 혼동","해솔 · 알람으로 해결","알림 효과 근거 없음")
        with self.assertRaisesRegex(ValueError, "새로고침"):
            api.record_draft_check(key, "중간", *args, self.v["revision"])
        v = data(api.record_draft_check(key, "중간", *args, v["revision"]))
        item = v["team_check"]["checks"][0]
        v = data(api.resolve_draft_check(key, item["id"], "중간", "해솔이 원화 2판을 대조하는 장면으로 수정", v["revision"]))
        v = data(api.record_draft_check(key,"최종", *args, v["revision"]))
        self.assertEqual(len(v["team_check"]["checks"]), 1)
        self.assertEqual(v["team_check"]["mid_fixed"], 1)
        self.assertEqual(v["team_check"]["final_new"], 0)
        v = data(api.record_draft_check(key, "최종", "문제", "녹화본 1판", "대사 2판", "버전 대조", v["revision"]))
        self.assertEqual(v["team_check"]["final_new"], 1)
        with self.assertRaises(ValueError):
            api.resolve_draft_check(key, v["team_check"]["checks"][1]["id"], "중간", "역순", v["revision"])
        body = data(api.export_project_folder(key, "read", "03-회의/초안검토.md"))["text"]
        self.assertIn("해솔이 원화 2판",body)
        self.assertIn("최종 취합에서 처음 발견한 불일치 1건",body)
        self.assertNotIn(key, body)

    def test_d_feedback_survives_revision_with_explicit_answers_only(self):
        key, member = self.owner, self.keys["윤"]
        survey = RolePreferences(strengths="작화",preferred="대사")
        api.set_role_preferences(member, survey)
        draft = self.v["draft"]["id"]
        api.review_assignment(member, draft, "조정 요청", "대사로 옮겨 주세요")
        with self.assertRaisesRegex(ValueError,"변경되지"):
            api.review_assignment(member, draft, "수락", change_reflected=True)
        tasks = [Task(**t) for t in self.v["draft"]["tasks"]]
        tasks[1].owner, tasks[2].owner = "윤", "하늘"
        v = data(api.draft_plan(key, tasks))
        self.assertEqual(v["team_check"]["preferred"]["answered"], 0)
        self.assertEqual(v["team_check"]["changes"]["윤"]["outcome"], "본인 확인 대기")
        for i, actor in enumerate(self.keys.values()):
            api.review_assignment(actor,v["draft"]["id"],"수락",preference_met=[None,True,False,True][i],
                                  change_reflected=True if actor==member else None)
        final = data(api.approve_plan(key, v["draft"]["id"]))
        self.assertEqual(final["team_check"]["preferred"], {"yes":2,"answered":3,"team":4})
        self.assertEqual(final["team_check"]["changes"]["윤"]["outcome"], "반영")

    def test_practice_roles_never_grant_real_team_or_owner_access(self):
        other = store.create(Brief(members=[{"name":"윤"}]))
        for key in [self.keys["윤"],other]:
            with self.assertRaises(ValueError):
                api.open_example_member(key,"하늘" if key!=other else "윤")
        with self.assertRaises(ValueError):
            api.open_example_member(self.owner,"가짜")
        with self.assertRaises(ValueError):
            api.issue_invite(self.keys["윤"],"하늘")
        self.assertNotIn("votes", self.v["polls"][0])
