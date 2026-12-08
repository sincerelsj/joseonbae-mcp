import asyncio
from unittest import TestCase
from unittest.mock import AsyncMock, patch

from joseonbae import video_example as studio
from joseonbae.production import production_files
from joseonbae.workflow import fresh_project, merge_brief


class VideoExampleTests(TestCase):
    def test_official_url_and_hidden_markup(self):
        for url in (studio.OFFICIAL+"?from=share", "https://aifactory.space/ko/competitions/9323/"):
            self.assertTrue(studio.official_url(url))
        for url in ("http://127.0.0.1/", "https://evil.invalid/bemyagent", studio.OFFICIAL+"/other",
                    "https://arena.aifactory.space@evil.invalid/bemyagent", "http://arena.aifactory.space/bemyagent"):
            self.assertFalse(studio.official_url(url))
        parser = studio.VisibleText()
        parser.feed("<script>작품 제출 마감 2026.11.01</script><main>"+studio.SNAPSHOT+"</main>")
        self.assertEqual(studio.conditions(" ".join(parser.parts)),dict(due="2026-12-11",time="15:00",limit=300))

    def test_pdf_facts_set_the_entire_week_and_cut_budget(self):
        notice = ("2026 비 마이 에이전트 공모전\n참가 신청 마감 2026.11.30\n"
                  "작품 제출 마감일시 2026년 12월 18일(금) 오후 2시 30분\n시연 영상 링크 · 90초 이내")
        with patch.object(studio,"reference",return_value={"text":notice}), patch.object(studio,"_fetch",new_callable=AsyncMock) as get:
            refs,facts,label=asyncio.run(studio.source(pdf_base64="test"))
            get.assert_not_awaited()
        self.assertEqual(facts,dict(due="2026-12-18",time="14:30",limit=90))
        brief,tasks,meta=studio.build_example(facts,label)
        self.assertEqual(meta["days"][0],"2026-12-12")
        self.assertEqual(len({t.due for t in tasks}),7)
        self.assertEqual(sum(s["seconds"] for s in studio.cuts(meta)),90)
        state=fresh_project()
        merge_brief(state,brief)
        studio.seed(state,refs,tasks,meta)
        self.assertEqual(state["draft"]["slides"],[])
        self.assertFalse(state["polls"][0]["votes"])
        self.assertIsNone(state["plan"])
        self.assertEqual(set(production_files(state)),{"제작계획.md","웹툰/콘티와대사.md","영상/촬영대본.md","영상/자막.srt"})
        self.assertIn("00:01:30,000",production_files(state)["영상/자막.srt"])

    def test_missing_fields_offline_and_conflicting_input(self):
        with patch.object(studio,"_fetch",side_effect=TimeoutError):
            refs, facts, label = asyncio.run(studio.source(url=studio.OFFICIAL))
        self.assertIn("저장본",label)
        self.assertEqual(facts["due"],"2026-12-11")
        with self.assertRaises(ValueError):
            studio.conditions(studio.SNAPSHOT+"\n작품 제출 마감 2026.12.15 15:00")
        with self.assertRaises(ValueError):
            asyncio.run(studio.source(url=studio.OFFICIAL,pdf_base64="test"))
        with patch.object(studio,"reference",return_value={"text":"다른 대회의 시연 영상 30초"}):
            with self.assertRaises(ValueError):
                asyncio.run(studio.source(pdf_base64="test"))
