"""Web stand-in for a group conversation. Uses disposable teams and no third-party accounts."""
import os
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from joseonbae import server as api, store
from joseonbae.workflow import Brief, KST


class QuestionTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"JOSEONBAE_DB": str(Path(folder) / "local.db")}))
        self.names = ["하늘", "윤", "여름", "해솔"]
        self.owner = store.create(Brief(members=[{"name": x} for x in self.names]))
        self.keys = [store.redeem(api.issue_invite(self.owner, x)["invite_code"]) for x in self.names]

    def test_individual_replies_and_real_votes_are_separate(self):
        o = self.owner
        created = api.open_team_question(o, "가장 답답했던 순간은?", 0, context="웹툰 첫 컷").structuredContent
        q = created["team_question"]["id"]
        for key, reply in zip(self.keys, ["편집 쏠림", "파일 혼란", "편집 쏠림", "역할 충돌"]):
            api.answer_team_question(key, q, reply)
        v = api.answer_team_question(self.keys[3], q, "연락 지연").structuredContent
        self.assertEqual(len(v["team_question"]["answers"]), 4)
        self.assertEqual(v["team_question"]["answers"]["해솔"], "연락 지연")
        self.assertEqual(v["ideas"], [])
        with self.assertRaises(ValueError):
            api.close_team_question(o, q, created["revision"])
        closed = api.close_team_question(o, q, v["revision"]).structuredContent
        self.assertEqual(closed["ideas"], ["편집 쏠림", "파일 혼란", "연락 지연"])
        self.assertFalse(closed["polls"])
        self.assertFalse(closed["topic"])
        with self.assertRaises(ValueError):
            api.answer_team_question(self.keys[0], q, "늦은 변경")
        poll = api.start_poll(o, "웹툰 첫 컷", closed["ideas"], closes_at=datetime.now(KST)+timedelta(hours=1)).structuredContent["polls"][0]
        for key in self.keys:
            api.cast_vote(key, poll["id"], "파일 혼란")
        api.cast_vote(self.keys[0], poll["id"], "편집 쏠림")
        final = api.finalize_poll(o, poll["id"]).structuredContent
        self.assertEqual(final["polls"][0]["total"], 4)
        self.assertEqual(final["topic"], "파일 혼란")
        self.assertNotIn("votes", final["polls"][0])

    def test_authority_replay_isolation_and_nonidea(self):
        o, m = self.owner, self.keys[0]
        with self.assertRaises(ValueError):
            api.open_team_question(m, "대표 권한 확인", 0)
        with self.assertRaises(ValueError):
            api.open_team_question(o, " ", 0)
        v = api.open_team_question(o, "어디까지 했나요?", 0, kind="진행").structuredContent
        q = v["team_question"]["id"]
        with self.assertRaises(ValueError):
            api.open_team_question(o, "동시 질문", v["revision"])
        with self.assertRaises(ValueError):
            api.answer_team_question(o, q, "본인 대리")
        other = store.create(Brief(members=[{"name": "하늘"}]))
        key = store.redeem(api.issue_invite(other, "하늘")["invite_code"])
        with self.assertRaises(ValueError):
            api.answer_team_question(key, q, "다른 팀")
        v = api.answer_team_question(m, q, "초안 검토 중").structuredContent
        with self.assertRaises(ValueError):
            api.close_team_question(m, q, v["revision"])
        done = api.close_team_question(o, q, v["revision"]).structuredContent
        self.assertFalse(done["ideas"])
        new = api.open_team_question(o, "다음 주제는?", done["revision"]).structuredContent
        self.assertEqual(new["recent_questions"][0]["id"], q)
        self.assertEqual(new["team_question"]["answers"], {})
        with self.assertRaises(ValueError):
            api.answer_team_question(m, q, "이전 질문에 대한 답")
        with self.assertRaises(ValueError):
            api.answer_team_question(m, new["team_question"]["id"], "가"*61)
