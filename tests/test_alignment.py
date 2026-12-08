from copy import deepcopy
import json
import unittest

from joseonbae import alignment, team_check, workflow


class ContextChecks(unittest.TestCase):
    def setUp(self):
        s = self.state = workflow.fresh_project()
        s["brief"].update(purpose="조별 과제 갈등을 해결하는 과정", deliverables=["웹툰", "시연 영상"],
                          submission_format="영상 링크 300초 이내", due_date="2030-01-07",
                          members=[{"name": x} for x in ["하늘", "윤", "여름", "해솔"]])
        s["topic"] = "편집 쏠림"
        s["plan"] = dict(id="plan-one", inputs_id=workflow.stable_id([s["brief"], s["topic"]]),
                         tasks=[dict(id=str(i), title=t, owner=o, due="2020-01-04", status="진행 중")
                                for i, (t, o) in enumerate([("대사","하늘"), ("원화","윤"), ("녹화","여름")], 1)])
        self.stamp = alignment.basis(s)

    def test_scope_help_duration_and_kakao_minimal_projection(self):
        s = self.state
        alignment.share(s, "여름", self.stamp, "3", 0, "개인용 편집 요약", blocker="도움이 필요해요",
                        target="별도 홍보물", seconds=301)
        r = alignment.report(s, "윤")
        self.assertEqual({x["kind"] for x in r["issues"]}, {"duration", "target", "help"})
        self.assertEqual(r["unassigned"], ["해솔"])
        self.assertEqual(r["waiting"], ["윤", "하늘"])
        self.assertEqual(r["overdue"], ["1","2","3"])
        card = alignment.kakao_preview(r)
        self.assertEqual(card["buttons"], ["팀 기준 보기", "조율안 보기"])
        self.assertIn("3건", card["body"])
        for text in ("여름", "해솔", "개인용", "도움이 필요", self.stamp, "별도 홍보물"):
            self.assertNotIn(text, json.dumps(card, ensure_ascii=False))
        alignment.share(s, "여름", self.stamp, "3", 1, "편집 완료", target="시연 영상", seconds=300)
        self.assertEqual(alignment.report(s)["issues"], [])
        self.assertEqual(s["plan"]["tasks"][2]["status"], "진행 중")

    def test_invalid_references_and_new_outline_revoke_previous_actions(self):
        s = self.state
        alignment.share(s, "윤", self.stamp, "2", 0, "원화 첫 판")
        before = deepcopy(s)
        for ref in ("2=v2", "3=v1", "2=v0", "2=v1,2=v1", "99=v1", "2"):
            with self.assertRaises(ValueError):
                alignment.share(s, "여름", self.stamp, "3", 0, "참조 작업", sources=ref)
        self.assertEqual(s, before)
        alignment.share(s, "여름", self.stamp, "3", 0, "녹화 첫 판", sources="2번 v1")
        alignment.share(s, "윤", self.stamp, "2", 1, "원화 두 번째")
        original = alignment.report(s)["issues"][0]
        with self.assertRaises(ValueError):
            alignment.share(s, "여름", self.stamp, "3", 1, "다른 장면만 수정")
        team_check.set_outline(s, "다른 팀도 이해할 수 있나?", ["시연", "결과"])
        changed = alignment.report(s, "여름")
        self.assertTrue(changed["stale"])
        self.assertNotIn("녹화 첫 판", changed["prompt"])
        self.assertIn("다른 팀도", changed["prompt"])
        with self.assertRaises(ValueError):
            alignment.respond(s, "윤", original["id"], 1)
        with self.assertRaises(ValueError):
            alignment.share(s, "윤", self.stamp, "2", 2, "늦은 응답")
        s["topic"] = "바뀐 주제"
        self.assertFalse(alignment.report(s)["ready"])

    def test_redaction_no_member_credentials_or_unrelated_fields(self):
        s = self.state
        s["brief"]["purpose"] += " qa@example.org https://invalid.example.org 010-0000-0000"
        s["plan"]["inputs_id"] = workflow.stable_id([s["brief"], s["topic"]])
        s["references"] = [{"text": "비공개 원문"}]
        s["availability"] = {"윤": ["private-window"]}
        prompt = alignment.report(s, "윤")["prompt"]
        self.assertIn("원화", prompt)
        for token in ["example.org", "비공개 원문", "private-window", "010-0000-0000"]:
            self.assertNotIn(token, prompt)
        for token in ["010-0000-0000", "https://example.org", "xoxb-test-token", "project_key=hidden"]:
            with self.assertRaises(ValueError):
                alignment.share(s, "윤", alignment.basis(s), "2", 0, token)
        self.assertNotIn("alignment", s)
