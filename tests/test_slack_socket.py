"""Replay Slack SDK envelopes against the real project store, with every network write stubbed."""
import asyncio
import json
import os
from contextlib import closing
from copy import deepcopy
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from slack_sdk.socket_mode.request import SocketModeRequest
from slack_sdk.errors import SlackApiError

from joseonbae import server as api, slack_bot, slack_cards, slack_room, slack_socket, store
from joseonbae.workflow import Brief

TEAM, CHANNEL, BOT = "T11111111", "C22222222", "U99999999"
USERS = ["U10000001", "U10000002", "U10000003", "U10000004"]


class SlackFlow(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(slack_bot, "_sessions", {}))
        self.enterContext(patch.dict(os.environ, {"JOSEONBAE_DB": str(Path(folder) / "test.db"),
            "JOSEONBAE_SLACK_SOCKET": "1", "SLACK_TEAM_ID": TEAM, "SLACK_CHANNEL_ID": CHANNEL,
            "SLACK_BOT_TOKEN": "test-bot", "SLACK_APP_TOKEN": "test-app", "BMA_AGENT_RUN_URL": "",
            "BMA_AGENT_API_KEY": "", "SLACK_TEAM_PROJECT": ""}))
        self.client = MagicMock()
        self.web = self.client.web_client
        self.bot = slack_socket.Listener(api, TEAM, CHANNEL, BOT)
        self.n = 0
        self.actor = lambda i: slack_room.Identity(TEAM, CHANNEL, USERS[i])
        self.enterContext(patch("joseonbae.workflow.planning_today", return_value=date(2030, 1, 1)))

    def feed(self, kind, payload, expected_attempts=1, expected_channel=CHANNEL):
        self.client.reset_mock()
        self.n += 1
        req = SocketModeRequest(type=kind, envelope_id=f"env-{self.n}", payload=payload)
        self.bot(self.client, req)
        self.assertEqual(self.client.mock_calls[0][0], "send_socket_mode_response")
        self.assertEqual(self.client.send_socket_mode_response.call_args.args[0].envelope_id, req.envelope_id)
        calls = self.web.method_calls
        if not calls:
            return None
        self.assertEqual(len(calls), expected_attempts)
        packet = calls[-1].kwargs
        if "view" in packet:
            return packet["view"]
        self.assertEqual(packet["channel"], expected_channel)
        self.assertNotIn("project_key", str(packet))
        self.assertNotIn("test-bot", str(packet))
        return packet

    def mention(self, i, text, event_id=None):
        return self.feed("events_api", {"team_id": TEAM, "event_id": event_id or f"ev{self.n}",
            "event": {"type": "app_mention", "channel": CHANNEL, "user": USERS[i], "text": f"<@{BOT}> {text}"}})

    def click(self, i, card, label, expected_attempts=1):
        button = next(btn for block in card["blocks"] for btn in block.get("elements", []) if btn["text"]["text"] == label)
        return self.feed("interactive", {"type": "block_actions", "team": {"id": TEAM},
            "channel": {"id": CHANNEL}, "user": {"id": USERS[i]}, "trigger_id": "trigger",
            "actions": [{**button, "action_ts": str(self.n)}]}, expected_attempts)

    def submit(self, i, view, **values):
        entries = {b["block_id"]: {"entry": {
            "selected_date" if b["element"]["type"] == "datepicker" else "value": values.get(b["block_id"], b["element"].get("initial_value","")) if b.get("optional") else values[b["block_id"]]}}
            for b in view["blocks"] if b["type"] == "input"}
        for block in view["blocks"]:
            if block.get("element", {}).get("type") == "multi_static_select":
                chosen = values[block["block_id"]].split(", ")
                entries[block["block_id"]] = {"entry": {"type": "multi_static_select",
                    "selected_options": [o for o in block["element"]["options"] if o["value"] in chosen]}}
        return self.feed("interactive", {"type": "view_submission", "team": {"id": TEAM},
            "user": {"id": USERS[i]}, "view": dict(view, id="V" + str(self.n), state={"values": entries})})

    def join(self, start, i, name):
        return self.submit(i, self.click(i, start, "참여하기"), value=name)

    def say(self, i, text, ts, **extra):
        """A plain channel message (not a mention). Joseonbae stores it silently or ignores it."""
        return self.feed("events_api", {"team_id": TEAM, "event_id": f"msg{self.n}", "event": dict(
            {"type": "message", "channel": CHANNEL, "user": USERS[i], "text": text, "ts": ts}, **extra)})

    def answered(self, post, text="좋아요. 발표와 자료 조사 담당을 먼저 확인해 볼까요?"):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"session_id": "s", "outputs": [{"outputs": [
            {"results": {"message": {"text": text}}}]}]}

    def test_channel_conversation_is_read_after_start_and_forgotten_when_off(self):
        from joseonbae import slack_conversation
        recent = lambda: slack_conversation.recent(TEAM, CHANNEL, self.actor(0).lookup()["project"])
        self.assertIsNone(self.say(0, "아직 팀 시작 전 대화", "100.1"))
        start = self.mention(0, "시작 컵 지도")
        self.assertIn("대화를 읽고 정리를 도와요", start["text"])
        self.join(start, 0, "하늘")
        self.join(start, 1, "바다")
        self.assertIsNone(self.say(0, "나는 발표 맡을게", "200.1"))
        self.assertIsNone(self.say(1, f"<@{USERS[0]}> 그럼 나는 자료 조사", "200.2"))
        self.assertIsNone(self.say(2, "봇 메시지", "200.3", bot_id="B1"))
        self.assertIsNone(self.say(2, "수정한 메시지", "200.4", subtype="message_changed"))
        # A message that calls Joseonbae is a command, answered on its own, not team conversation.
        self.assertIsNone(self.say(0, f"<@{BOT}> 현황", "200.5"))
        self.assertEqual(recent(), ["하늘: 나는 발표 맡을게", "바다: @하늘 그럼 나는 자료 조사"])

        with patch.dict(os.environ, {"BMA_AGENT_RUN_URL": "https://example.org/agent/v1/run",
                                    "BMA_AGENT_API_KEY": "test-key"}), patch.object(slack_bot.httpx, "post") as post:
            self.answered(post)
            self.mention(1, "그럼 다음엔 뭐 해?")
            prompt = post.call_args.kwargs["json"]["input_value"]
            self.assertIn("최근 채널 대화", prompt)
            self.assertIn("바다: ＠하늘 그럼 나는 자료 조사", prompt)  # clean() keeps @ from becoming a mention
            self.assertIn("제안은 결정이 아니고", prompt)
            for uid in USERS:
                self.assertNotIn(uid, prompt)
            summary = self.mention(0, "대화 정리")
            self.assertIn("대화 정리 · 확정 전 제안", summary["text"])
            labels = [b["text"]["text"] for block in summary["blocks"] for b in block.get("elements", [])]
            self.assertEqual(labels, ["회의록 작성", "분담 초안"])
            self.assertIn("결정 후보", post.call_args.kwargs["json"]["input_value"])
        # The minutes form opened from that card starts from the summary; nothing is saved until submitted.
        self.web.views_open.reset_mock()
        self.click(0, summary, "회의록 작성")
        form = {b["block_id"]: b["element"].get("initial_value") for b in self.web.views_open.call_args.kwargs["view"]["blocks"]}
        self.assertIn("확정 전 제안", form["notes"])
        self.assertIn("발표와 자료 조사 담당", form["notes"])
        self.assertEqual(form["attendees"], "하늘, 바다")
        self.assertIsNone(form["decisions"])
        # Summaries are proposals: nothing became a decision or a plan.
        with self.actor(0).access(self.actor(0).lookup()["project"]) as key:
            self.assertIsNone(api.get_project(key).structuredContent["plan"])

        self.assertIn("대화 읽기를 껐어요", self.mention(1, "대화 읽기 끄기")["text"])
        self.assertEqual(recent(), [])
        self.assertIsNone(self.say(0, "끈 뒤의 대화", "300.1"))
        self.assertEqual(recent(), [])
        self.assertIn("팀 대표가 켤 수 있어요", self.mention(1, "대화 읽기 켜기")["text"])
        self.assertIn("대화 읽기를 켰어요", self.mention(0, "대화 읽기 켜기")["text"])
        self.say(1, "다시 켠 뒤의 대화", "400.1")
        self.assertEqual(recent(), ["바다: 다시 켠 뒤의 대화"])

    def test_mention_in_a_thread_is_answered_in_that_thread(self):
        self.join(self.mention(0, "시작 팀"), 0, "하늘")
        reply = self.feed("events_api", {"team_id": TEAM, "event_id": "evt-thread", "event": {
            "type": "app_mention", "channel": CHANNEL, "user": USERS[0], "text": f"<@{BOT}> 현황",
            "ts": "500.2", "thread_ts": "500.1"}})
        self.assertEqual(reply["thread_ts"], "500.1")

    def test_summary_backfills_from_history_after_a_restart(self):
        from joseonbae import slack_conversation
        self.join(self.mention(0, "시작 팀"), 0, "하늘")
        self.web.conversations_history.return_value = {"messages": [
            {"type": "message", "user": USERS[0], "text": "재시작 전에 한 말", "ts": "600.2"},
            {"type": "message", "user": USERS[0], "text": f"<@{BOT}> 대화 정리", "ts": "600.3"},
            {"type": "message", "user": BOT, "bot_id": "B1", "text": "봇 카드", "ts": "600.1"}]}
        with patch.dict(os.environ, {"BMA_AGENT_RUN_URL": "https://example.org/agent/v1/run",
                                    "BMA_AGENT_API_KEY": "test-key"}), patch.object(slack_bot.httpx, "post") as post:
            self.answered(post)
            self.feed("events_api", {"team_id": TEAM, "event_id": "evt-sum", "event": {
                "type": "app_mention", "channel": CHANNEL, "user": USERS[0], "text": f"<@{BOT}> 대화 정리"}},
                expected_attempts=2)
            self.assertIn("하늘: 재시작 전에 한 말", post.call_args.kwargs["json"]["input_value"])
        self.assertNotIn("봇 카드", " ".join(slack_conversation.recent(TEAM, CHANNEL)))
        self.assertNotIn("대화 정리", " ".join(slack_conversation.recent(TEAM, CHANNEL)))

    def test_command_sent_as_a_bullet_item_is_still_a_command(self):
        # Slack's list mode sends "• <@bot> 대화 정리 ". The bullet must not turn it into a free question.
        self.join(self.mention(0, "시작 팀"), 0, "하늘")
        self.say(0, "나는 발표 맡을게", "800.1")
        with patch.dict(os.environ, {"BMA_AGENT_RUN_URL": "https://example.org/agent/v1/run",
                                    "BMA_AGENT_API_KEY": "test-key"}), patch.object(slack_bot.httpx, "post") as post:
            self.answered(post)
            card = self.feed("events_api", {"team_id": TEAM, "event_id": "evt-bullet", "event": {
                "type": "app_mention", "channel": CHANNEL, "user": USERS[0], "text": f"• <@{BOT}> 대화 정리 "}})
        self.assertIn("대화 정리 · 확정 전 제안", card["text"])
        self.assertIn("팀 목표", self.feed("events_api", {"team_id": TEAM, "event_id": "evt-bullet2", "event": {
            "type": "app_mention", "channel": CHANNEL, "user": USERS[0], "text": f"- <@{BOT}> 현황"}})["text"])

    def test_summary_explains_a_missing_history_scope(self):
        self.join(self.mention(0, "시작 팀"), 0, "하늘")
        self.web.conversations_history.side_effect = SlackApiError("missing", {"ok": False, "error": "missing_scope"})
        card = self.feed("events_api", {"team_id": TEAM, "event_id": "evt-scope", "event": {
            "type": "app_mention", "channel": CHANNEL, "user": USERS[0], "text": f"<@{BOT}> 대화 정리"}}, expected_attempts=2)
        self.assertIn("대화 읽기 권한이 필요해요", card["text"])
        self.assertIn("Reinstall", card["text"])

    def test_conversation_memory_keeps_only_the_latest_messages(self):
        from joseonbae import slack_conversation
        self.join(self.mention(0, "시작 팀"), 0, "하늘")
        with patch.object(slack_conversation, "KEEP_MESSAGES", 3):
            for n in range(6):
                self.say(0, f"메시지 {n}", f"700.{n}")
        self.assertEqual([line.split(": ")[1] for line in slack_conversation.recent(TEAM, CHANNEL)],
                         ["메시지 3", "메시지 4", "메시지 5"])

    def test_access_guidance_is_private_even_before_joining(self):
        query = ("다른 학교 4인 팀이야. 우리 Slack에는 조선배 앱이 없고 자료도 없어. "
                 "개인 Claude나 ChatGPT에 빌더 운영 주소만 넣으면 바로 팀 투표가 돼?")
        with patch("joseonbae.slack_bot.httpx.post") as post:
            for text in (query, "연습 " + query, "개인 AI 연결이 필요해?", "설치 방법"):
                card = self.mention(1, text)
                self.assertEqual(card["user"], USERS[1])
                self.assertIn("개인 Claude·ChatGPT 연결 없이", card["text"])
                self.assertIn("직접 설치할 수 없", card["text"])
                self.assertIn("운영 주소만으로는", card["text"])
            self.assertIsNone(self.actor(1).lookup())
            self.mention(0, "시작 영상팀")
            self.assertIn("참여하기", self.mention(1, query)["text"])
            post.assert_not_called()

    def test_contest_link_alone_prefills_before_start_without_fake_members(self):
        from joseonbae import video_example
        with patch.object(video_example, "_fetch", return_value=""):
            card = self.mention(0, "<" + video_example.OFFICIAL + "?from=slack|공식 요강>")
        self.assertIn("저장본", card["text"])
        self.assertEqual(card["user"], USERS[0])
        self.assertIsNone(self.actor(0).lookup())
        # This date is independent of the clock on a developer machine running the suite.
        self.assertIn("2026-12-11 15:00", card["text"])
        self.assertNotIn("from=slack", str(card))
        if "이 채널에서 영상팀 시작" not in str(card):
            self.assertIn("마감은 지났어요", card["text"])

    def test_contest_preview_commit_and_replay(self):
        from joseonbae import video_example
        notice = video_example.SNAPSHOT.replace("2026.12.11", "2031.12.11")
        with patch.object(video_example, "_fetch", return_value=notice):
            card = self.mention(0, "자료 <" + video_example.OFFICIAL + "|요강>")
        self.assertIsNone(self.actor(0).lookup())
        view = self.click(0, card, "이 채널에서 영상팀 시작")
        initial = {b["block_id"]: b["element"].get("initial_date") or b["element"].get("initial_value")
                   for b in view["blocks"] if b["type"] == "input"}
        self.assertEqual(initial["due_date"], "2031-12-11")
        self.assertIn("300초", initial["submission_format"])
        self.assertIsNone(self.actor(0).lookup())
        receipt = self.submit(0, view, **initial)
        self.assertIn("참여하기", str(receipt))
        pid = self.actor(0).lookup()["project"]
        with self.actor(0).access(pid, owner=True) as key:
            v = store.view(key)
            self.assertEqual(v["brief"]["members"], [])
            self.assertEqual(len(v["references"]), 1)
            self.assertEqual(v["brief"]["reference_status"], "provided")
            self.assertEqual(v["brief"]["due_date"], "2031-12-11")
            self.assertIn("바뀌었어요", self.submit(0, view, **initial)["text"])
            with patch.object(video_example, "_fetch", return_value=notice):
                self.assertIn("대표가", self.mention(1, video_example.OFFICIAL)["text"])
                review = self.click(0, self.mention(0, video_example.OFFICIAL), "영상팀 조건 확인")
            self.join(receipt, 1, "윤")
            self.assertIn("다른 변경", self.submit(0, review, **initial)["text"])
            form = self.click(0, self.mention(0, "목표"), "목표와 기간")
            self.assertIn("저장했어요", self.submit(0, form, **initial)["text"])
            self.assertEqual(store.view(key)["brief"]["reference_status"], "provided")

    def test_contest_never_fetches_unknown_hosts_or_accepts_conflicting_notices(self):
        from joseonbae import video_example
        with patch.object(video_example, "_fetch", return_value=video_example.SNAPSHOT+"\n작품 제출 마감 2026.12.13"):
            self.assertIn("여러 개", self.mention(0, video_example.OFFICIAL)["text"])
        self.assertIsNone(self.actor(0).lookup())
        with patch.object(video_example, "_fetch") as fetch:
            self.mention(0, "https://arena.aifactory.space.example.org/bemyagent")
            self.mention(0, "https://arena.aifactory.space@evil.test/bemyagent")
            fetch.assert_not_called()

    def test_extra_channel_is_explicit_and_isolated(self):
        other = "C33333333"
        with patch.dict(os.environ, {"SLACK_EXTRA_CHANNEL_IDS": "*"}), self.assertRaises(ValueError):
            slack_room.allowed_channels(CHANNEL)
        with patch.dict(os.environ, {"SLACK_EXTRA_CHANNEL_IDS": other}):
            self.bot = slack_socket.Listener(api, TEAM, slack_room.allowed_channels(CHANNEL), BOT)
        original = self.mention(0, "시작 기존 팀")
        self.join(original, 0, "하늘")
        def message(channel, ident, text):
            return self.feed("events_api", {"team_id": TEAM, "event_id": ident,
                            "event": {"type": "app_mention", "channel": channel,
                                      "user": USERS[0], "text": f"<@{BOT}> {text}"}},
                             expected_channel=channel)
        self.assertIsNone(message("C44444444", "unlisted", "현황"))
        self.assertIn("기본 채널", message(other, "trial", "연결")["text"])
        self.assertNotIn("하늘", str(message(other, "allowed", "시작 두번째 팀")))
        pid = self.actor(0).lookup()["project"]
        other_who = slack_room.Identity(TEAM, other, USERS[0])
        self.assertNotEqual(other_who.lookup()["project"], pid)
        with self.assertRaises(ValueError), other_who.access(pid, owner=True):
            pass

    def test_goal_first_meeting_without_poll(self):
        start = self.mention(0, "시작 회의팀")
        self.join(start, 0, "윤")
        self.join(start, 1, "여름")
        self.submit(0, self.click(0, start, "목표와 기간"), purpose="조별 과제 해결 과정을 보여 준다",
                    success_criteria="실제 분담 장면 포함", deliverables="시연 영상", submission_format="5분 이내 링크",
                    start_date="2030-01-01", due_date="2030-01-07", due_time="15:00")
        self.assertIn("실제 분담", self.mention(1, "팀 목표")["text"])
        form = self.click(0, self.mention(0, "회의록"), "회의록 작성")
        recorded = self.submit(0, form, notes="4컷 구성", attendees="윤, 여름", held_at="2030-01-02 10:00",
                               agenda="장면 선택", decisions="분담 장면 추가", open_questions="자막 색",
                               actions="윤 | 2030-01-03 14:30 | 원화 확인 | 4컷", next_check_at="2030-01-04 15:30")
        self.assertIn("분담 초안", recorded["text"])
        last = self.mention(1, "회의록")
        self.assertIn("자막 색", last["text"])
        self.assertIn("14:30", last["text"])
        self.assertIn("원화 확인", str(self.mention(1, "세부 일정")))
        self.assertIn("분담 장면 추가", self.mention(1, "내 AI 맥락")["text"])
        self.assertIn("대표만", self.click(1, self.mention(1, "회의 기록"), "회의록 작성")["text"])
        self.assertIn("바뀌", self.submit(0, form, notes="오래된 창")["text"])
        with self.actor(0).access(self.actor(0).lookup()["project"], owner=True) as key:
            view = store.view(key)
            self.assertFalse(view["polls"])
            self.assertEqual(view["draft"]["tasks"][-1]["meeting_id"], view["minutes"][0]["id"])
            self.assertEqual(len(view["draft"]["tasks"]), 1)
            self.assertFalse(view["plan"])

    def test_single_person_rehearsal_private_buttons_leave_no_team_or_vote(self):
        card = self.mention(0, "연습")
        self.assertNotIn("user", card)
        self.assertIn("가상 팀원", card["text"])
        first = self.click(0, card, "1번 · 업무 쏠림")
        self.assertEqual(first["user"], USERS[0])
        self.assertIn("1번 3표 · 2번 1표", first["text"])
        second = self.click(0, card, "2번 · 파일 혼선")
        self.assertIn("1번 2표 · 2번 2표", second["text"])
        self.assertIn("동률", second["text"])
        self.assertNotIn("역할 예시", str(second))
        outline = self.click(0, first, "큰 계획 보기")
        self.assertIn("통과 기준", outline["text"])
        roles = self.click(0, outline, "역할 예시")
        self.assertIn("해솔", roles["text"])
        week = self.click(0, roles, "일주일 일정")
        self.assertIn("7일차", week["text"])
        self.assertIn("알림은 등록되지", week["text"])
        progress = self.click(0, week, "진행 확인")
        delay = self.click(0, progress, "하루 지연")
        self.assertIn("다시 확인", delay["text"])
        done = self.click(0, delay, "원화 완료")
        self.assertIn("시작 가능", done["text"])
        for result in [outline, roles, week, progress, delay, done]:
            self.assertEqual(result["user"], USERS[0])
            self.assertIn("table", [b["type"] for b in result["blocks"]])
        self.assertEqual(self.click(0, week, "처음부터 보기")["user"], USERS[0])
        self.assertIn("통과 기준", self.click(0, card, "큰 계획 보기")["text"])
        self.assertIsNone(self.actor(0).lookup())
        start = self.mention(0, "시작 실제 팀")
        self.join(start, 0, "실제 팀원")
        with self.actor(0).access(self.actor(0).lookup()["project"], owner=True) as key:
            before = store.view(key)
            self.click(0, card, "2번 · 파일 혼선")
            with patch.object(slack_bot, "consult", return_value="먼저 한 컷을 골라요.") as consult:
                response = self.mention(0, "연습 영상 도입은 어떻게 해?")
                self.assertEqual(response["user"], USERS[0])
                self.assertIn("먼저 한 컷", response["text"])
                self.assertNotIn("실제 팀", str(consult.call_args))
            self.assertEqual(store.view(key)["revision"], before["revision"])
            self.assertEqual(store.view(key)["polls"], [])

    def test_private_ai_prompt_shares_only_chosen_answer_and_never_votes(self):
        self.assertIn("먼저 대표", self.mention(0, "개인 AI")["text"])
        start = self.mention(0, "시작 시연 영상")
        for i, name in enumerate(["하늘", "윤"]):
            self.join(start, i, name)
        question = self.mention(0, "질문 웹툰 첫 장면은?")
        self.submit(0, self.click(0, question, "내 의견 남기기"), value="비공개 초안 A")
        pid = self.actor(1).lookup()["project"]
        with self.actor(1).access(pid) as key, patch.object(slack_bot, "consult") as consult:
            before = store.view(key)
            unregistered = self.click(2, question, "개인 AI로 준비")
            self.assertNotIn("웹툰 첫 장면", str(unregistered))
            self.assertIn("참여하기", str(unregistered))
            prompt = self.click(1, question, "개인 AI로 준비")
            self.assertEqual(prompt["user"], USERS[1])
            self.assertIn("웹툰 첫 장면은?", prompt["text"])
            self.assertIn("60자", prompt["text"])
            self.assertNotIn("비공개 초안 A", str(prompt))
            self.assertEqual(self.mention(1, "개인 AI")["text"], prompt["text"])
            self.assertEqual(store.view(key)["revision"], before["revision"])
            view = self.click(1, prompt, "내 의견 남기기")
            self.submit(1, view, value="조장에게 편집까지 몰린 밤")
            now = store.view(key)
            self.assertEqual(now["team_question"]["answers"]["윤"], "조장에게 편집까지 몰린 밤")
            self.assertEqual(now["polls"], [])
            ideas = self.click(0, question, "의견 모으기")
            self.assertIn("마감", self.click(1, question, "개인 AI로 준비")["text"])
            self.assertIn("마친", self.submit(1, view, value="늦은 수정")["text"])
            self.click(0, ideas, "투표 열기 · 24시간")
            self.assertIn("투표가 열렸어요", self.mention(1, "개인 AI")["text"])
            self.assertEqual(store.view(key)["polls"][0]["total"], 0)
            consult.assert_not_called()

    def test_real_ballot_tie_vote_change_consent_and_final_totals(self):
        start = self.mention(0, "시작 웹툰 첫 장면")
        for i, name in enumerate(["하늘", "윤", "여름", "해솔"]):
            self.join(start, i, name)
        q = self.mention(0, "질문 웹툰의 첫 장면을 무엇으로 할까요?")
        for i in range(4):
            self.submit(i, self.click(i, q, "내 의견 남기기"), value=["업무 쏠림", "파일 혼선"][i % 2])
        ideas = self.click(0, q, "의견 모으기")
        poll = self.click(0, ideas, "투표 열기 · 24시간")
        self.assertIn("이미", self.click(0, ideas, "투표 열기 · 24시간")["text"])
        self.click(0, poll, "2번")
        for i, label in enumerate(["1번", "1번", "2번", "2번"]):
            self.click(i, poll, label)
        tie = self.click(0, poll, "결과 확정")
        self.assertIn("동률", tie["text"])
        self.assertEqual(tie["text"].count("2표"), 2)
        self.assertIn("대표", self.click(2, tie, "합의한 2번")["text"])
        with self.actor(0).access(self.actor(0).lookup()["project"], owner=True) as key:
            self.assertFalse(store.view(key)["polls"][0]["closed"])
            result = self.click(0, tie, "합의한 2번")
            self.assertIn("투표 결과\n파일 혼선", result["text"])
            self.assertEqual(result["text"].count("2표"), 2)
            self.assertEqual(store.view(key)["polls"][0]["total"], 4)
            self.assertEqual(store.view(key)["topic"], "파일 혼선")
            self.assertIn("이미", self.click(1, poll, "2번")["text"])

    def test_four_people_comic_to_video_in_one_channel(self):
        self.play_four_person_video_project()

    def play_four_person_video_project(self):
        start = self.mention(0, "시작 웹툰으로 시작하는 팀플 시연 영상")
        for i, actor in enumerate(["하늘", "윤", "여름", "해솔"]):
            joined = self.join(start, i, actor)
            self.assertIn(actor, joined["text"])
        self.assertIn("대표", self.click(1, start, "첫 질문")["text"])
        question = self.submit(0, self.click(0, start, "첫 질문"), value="웹툰 첫 장면은?")
        old = self.click(0, question, "내 의견 남기기")
        for i, answer in enumerate(["업무 쏠림", "최종본 혼선", "연락 두절", "업무 쏠림"]):
            res = self.submit(i, self.click(i, question, "내 의견 남기기"), value=answer)
            self.assertEqual(res["user"], USERS[i])
        ideas = self.click(0, question, "의견 모으기")
        self.assertIn("의견 4개", ideas["text"])
        self.assertIn("이미", self.submit(0, old, value="늦은 답")["text"])
        poll = self.click(0, ideas, "투표 열기 · 24시간")
        self.assertIn("한국 시간", poll["text"])
        self.click(0, poll, "2번")
        for i in range(3):
            res = self.click(i, poll, "1번")
            self.assertEqual(res["user"], USERS[i])
        self.assertIn("전원", self.click(0, poll, "결과 확정")["text"])
        self.click(3, poll, "3번")
        final = self.click(0, poll, "결과 확정")
        self.assertIn("업무 쏠림", final["text"])
        self.assertIn("이미", self.click(1, poll, "2번")["text"])
        brief = self.click(0, final, "목표와 기간")
        updated = self.submit(0, brief, purpose="팀플 문제를 웹툰으로 그리고 영상으로 보여 주기",
                              deliverables="웹툰, 시연 영상", submission_format="5분 이내 영상 링크",
                              start_date="2030-01-01", due_date="2030-01-07")
        overview = self.click(0, updated, "큰 계획")
        self.assertIn("업무 쏠림", overview["text"])
        self.assertLess(overview["text"].index("웹툰"), overview["text"].index("시연 영상"))
        self.assertNotIn("하늘", overview["text"])
        for i, role in enumerate(["대사", "웹툰 디자인", "영상 편집", "자막 검수"]):
            ans = self.submit(i, self.click(i, overview, "내 역할"), strengths="편집" if i == 0 else role, preferred=role)
            self.assertEqual(ans["user"], USERS[i])
        self.assertIn("아직", self.mention(1, "세부 일정")["text"])
        draft = self.click(0, overview, "분담 초안")
        self.assertIn("하늘 · 컷별 시나리오와 대사", draft["text"])
        self.assertIn("윤 · 웹툰 초안 제작", draft["text"])
        self.assertIn("여름 · 시연 영상 초안 제작", draft["text"])
        self.assertIn("해솔 · 자막·링크 교차 검토", draft["text"])
        self.assertLess(draft["text"].index("웹툰 초안"), draft["text"].index("화면 녹화"))
        self.assertLess(draft["text"].index("화면 녹화"), draft["text"].index("시연 영상 초안"))
        self.assertIn("분담 초안", draft["text"])
        self.assertIn("수락", self.click(0, draft, "분담 확정")["text"])
        for i in range(4):
            self.click(i, draft, "내 분담 수락")
        self.assertIn("대표", self.click(1, draft, "분담 확정")["text"])
        plan = self.click(0, draft, "분담 확정")
        self.assertIn("확정된 팀 일정", plan["text"])
        self.assertNotIn("코딩", plan["text"])
        mine = self.click(0, plan, "내 할 일")
        label = mine["blocks"][1]["elements"][0]["text"]["text"]
        self.assertIn("변경 가능한", self.click(1, mine, label)["text"])
        working = self.click(0, mine, label)
        self.assertIn("진행 중", working["text"])
        done = self.click(0, working, label.replace("시작", "완료"))
        self.assertIn("완료", done["text"])
        self.assertIn("완료 1 /", str(self.mention(1, "진행 관리")["blocks"]))
        self.assertIn("확정된 팀 일정", self.mention(0, "일정")["text"])
        self.assertIn("이미 처리", self.click(0, mine, label)["text"])
        with closing(store.db()) as con:
            data = json.loads(con.execute("SELECT state FROM projects").fetchone()[0])
            self.assertEqual(len(data["polls"][0]["votes"]), 4)
            self.assertEqual(len(data["preferences"]), 4)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM credentials").fetchone()[0], 0)

    def test_share_context_mediation_and_revised_cut(self):
        self.play_four_person_video_project()
        pid = self.actor(1).lookup()["project"]

        def form(i):
            card = self.mention(i, "통합 점검")
            self.assertEqual(card["user"], USERS[i])
            with self.actor(i).access(pid) as key:
                tid = next(r["id"] for r in api.read_team_context(key)["rows"] if r["mine"])
            return tid, self.click(i, card, f"{tid}번 작업 공유")

        def share(i, view, summary, sources="", target="웹툰", seconds=""):
            return self.submit(i, view, summary=summary, sources=sources, target=target, seconds=seconds, blocker="")

        art, first = form(1)
        self.assertIn("본인", share(2, first, "대신 쓰기")["text"])
        self.assertIn("연락처", share(1, first, "a@example.org")["text"])
        public = share(1, first, "조장에게 편집이 몰리는 원화")
        self.assertNotIn("조장에게", public["text"])
        self.assertNotIn("user", public)
        self.assertIn("바뀌", share(1, first, "늦게 도착한 원화")["text"])
        context = self.mention(2, "내 AI 맥락")
        self.assertEqual(context["user"], USERS[2])
        self.assertIn("편집이 몰리는 원화", context["text"])
        self.assertIn("업무 쏠림", context["text"])
        self.assertIn("내 일", context["text"])
        self.assertNotIn("해솔", context["text"])
        movie, edit = form(2)
        self.assertEqual(edit["blocks"][1]["element"]["type"], "multi_static_select")
        self.assertIn("공유", share(2, edit, "인트로 작업 중", art+"=v1", "시연 영상", "180")["text"])
        with patch.dict(os.environ, {"BMA_AGENT_RUN_URL":"https://pilot.example.org/agent/v1/run",
                                     "BMA_AGENT_API_KEY":"fake"}), patch("joseonbae.slack_bot.httpx.post") as post:
            post.return_value.json.return_value = {"outputs":[{"outputs":[{"results":{"message":{"text":"첫 장면의 전환을 확인해요."}}}]}]}
            answer = self.click(2, self.mention(2, "통합 점검"), "빌더 AI로 검토")
            self.assertEqual(answer["user"], USERS[2])
            prompt = post.call_args.kwargs["json"]["input_value"]
            self.assertIn("인트로 작업 중", prompt)
            for forbidden in [pid, USERS[1], "project_key", "해솔", "test-bot"]:
                self.assertNotIn(forbidden, prompt)
        changed = share(1, form(1)[1], "마지막 컷에서 취합도 분담")
        self.assertIn("v1 기준", changed["text"])
        self.assertNotIn("마지막 컷", changed["text"])
        original = self.click(2, changed, "통합 점검")
        self.assertIn("담당자", self.click(3, original, "조율안 수락")["text"])
        self.click(1, original, "조율안 수락")
        self.submit(2, self.click(2, original, "다른 안 제안"), value="네 번째 컷을 먼저 다시 녹화해요.")
        self.assertIn("변경", self.click(1, original, "조율안 수락")["text"])
        new = self.mention(1, "통합 점검")
        self.assertIn("0/2", new["text"])
        self.click(1, new, "조율안 수락")
        self.assertIn("반영 대기", self.click(2, new, "조율안 수락")["text"])
        self.assertIn("반영 대기", self.mention(2, "통합 점검")["text"])
        share(2, form(2)[1], "4컷 교체 후 편집", art+"=v2", "시연 영상", "180")
        with self.actor(2).access(pid) as key:
            result = api.read_team_context(key)
            self.assertEqual(result["issues"], [])
            self.assertEqual(result["shared"], 2)
            self.assertNotIn("인트로 작업 중", result["prompt"])
            self.assertIn("4컷 교체 후 편집", result["prompt"])
            self.assertIn("v2", self.mention(1, "개인 AI")["text"])

    def test_adjustment_requires_latest_consent_and_rejects_old_buttons(self):
        start = self.mention(0, "시작 단편 영상")
        self.join(start, 0, "하늘")
        self.join(start, 1, "윤")
        brief = self.click(0, start, "목표와 기간")
        ready = self.submit(0, brief, purpose="시연", deliverables="영상", submission_format="영상 링크",
                            start_date="2030-01-01", due_date="2030-01-07")
        draft = self.click(0, ready, "분담 초안")
        self.submit(0, self.click(0, draft, "조정 요청"), value="첫 업무 변경")
        self.assertIn("수락", self.click(0, draft, "분담 확정")["text"])
        self.assertIn("대표", self.click(1, draft, "담당 변경")["text"])
        newer = self.submit(0, self.click(0, draft, "담당 변경"), task="1", owner="윤")
        self.assertIn("1. 01-02  윤", newer["text"])
        self.assertIn("최신", self.click(1, draft, "내 분담 수락")["text"])
        self.assertIn("최신", self.click(0, draft, "분담 확정")["text"])

    def test_builder_link_expires_and_cannot_move_to_another_channel(self):
        owner = store.create(Brief(title="단편"))
        with patch.object(api.slack_runtime, "connected", return_value=True):
            link = api.prepare_slack_link(owner)["link_code"]
        with self.assertRaises(ValueError):
            slack_room.Identity(TEAM, "C20000000", USERS[0]).start(code=link)
        with patch("joseonbae.slack_room.time.time", return_value=9999999999), self.assertRaises(ValueError):
            self.actor(0).start(code=link)
        self.assertIsNone(self.actor(0).lookup())

    def test_no_private_traffic_no_replays(self):
        msg = self.mention(0, "시작 영상", "ev0")
        self.assertIsNone(self.mention(0, "시작 영상", "ev0"))
        self.join(msg, 0, "윤")
        self.assertIn("입력 확인", self.join(msg, 1, "윤")["text"])
        self.assertIn("먼저", self.mention(1, "왜 늦었지?")["text"])
        base = {"team_id": TEAM, "event_id": "evX", "event": {"type": "app_mention", "user": USERS[0],
                "text": f"<@{BOT}> 현황", "channel": CHANNEL}}
        for field, val in (("channel", "C22222223"), ("user", BOT), ("team", "T22222222"),
                           ("bot_id", "B99999999"), ("type", "message"), ("text", "그냥 대화")):
            payload = deepcopy(base)
            payload["event"][field] = val
            self.assertIsNone(self.feed("events_api", payload))
        self.assertIsNone(self.feed("events_api", dict(base, is_ext_shared_channel=True)))
        self.assertIsNone(self.feed("events_api", dict(base, team_id="T22222222")))
        self.assertIn("ChatGPT", self.mention(0, "개인 AI")["text"])
        self.assertIn("연결을 준비", self.mention(0, "뭘 해야 할까?")["text"])
        self.assertIn("북마크", self.mention(0, "자료 <https://example.org/brief|안내>")["text"])
        self.assertNotIn("<!", self.mention(0, "질문 <!channel> @everyone")["text"])

    def test_builder_handoff_uses_single_use_code_and_real_member_invite(self):
        owner = store.create(Brief(title="영상", members=[{"name": "윤"}]))
        with patch.object(api.slack_runtime, "connected", return_value=True):
            link = api.prepare_slack_link(owner)["link_code"]
        invite = api.issue_invite(owner, "윤")["invite_code"]
        form = self.click(0, self.mention(0, "연결"), "연결 코드 입력")
        linked = self.submit(0, form, value=link)
        self.assertNotIn(link, str(linked))
        self.assertIn("초대 코드", self.join(linked, 1, "윤")["text"])
        self.assertIn("윤 님", self.join(linked, 1, invite)["text"])
        with self.assertRaises(ValueError):
            store.redeem(invite)
        self.assertIn("덮어쓸", self.submit(0, form, value=link)["text"])
        q = self.mention(0, "질문 어떤 장면?")
        self.submit(1, self.click(1, q, "내 의견 남기기"), value="늦은 피드백")
        self.assertEqual(store.view(owner)["team_question"]["answers"], {"윤": "늦은 피드백"})
        self.assertIn("1명 응답", self.mention(1, "현황")["text"])

    def test_one_consultation_only_calls_builder_and_does_not_post_publicly(self):
        start = self.mention(0, "시작 영상")
        self.join(start, 0, "하늘")
        url = "https://example.org/agent/v1/run"
        with patch.dict(os.environ, {"BMA_AGENT_RUN_URL": url, "BMA_AGENT_API_KEY": "test-key"}), \
             patch.object(slack_bot.httpx, "post") as post:
            post.return_value.json.return_value = {"outputs": [{"outputs": [{"results": {
                "message": {"text": "첫 장면부터 고를까요?"}}}]}]}
            answer = self.mention(0, "회의를 어떻게 시작할까?")
            self.assertIn("첫 장면", answer["text"])
            self.assertEqual(answer["user"], USERS[0])
            post.assert_called_once()
            self.assertEqual(post.call_args.args[0], url)
            self.assertEqual(post.call_args.kwargs["headers"], {"x-api-key": "test-key"})
            for value in [USERS[0], TEAM, CHANNEL, "하늘", "test-key", "project_key"]:
                self.assertNotIn(value, str(post.call_args.kwargs["json"]))
            self.assertFalse(post.call_args.kwargs["follow_redirects"])
            post.return_value.json.return_value = {"outputs": [{"outputs": [{"results": {
                "message": {"text": "project_key=secret"}}}]}]}
            self.assertNotIn("secret", self.mention(0, "다른 방법은?")["text"])

    def test_socket_transport_and_manifest(self):
        manifest = json.loads((Path(__file__).parents[1] / "builder/slack-manifest.json").read_text(encoding="utf8"))
        self.assertEqual(manifest["display_information"]["name"], "조선배")
        self.assertEqual(manifest["features"]["bot_user"]["display_name"], "joseonbae")
        self.assertEqual(set(manifest["oauth_config"]["scopes"]["bot"]),
                         {"app_mentions:read", "chat:write", "channels:read", "groups:read", "files:read", "im:write", "channels:history", "groups:history"})
        # #10: channel history scopes and message events let Joseonbae read the team channel.
        self.assertEqual(set(manifest["settings"]["event_subscriptions"]["bot_events"]),
                         {"app_mention", "member_joined_channel", "message.channels", "message.groups"})
        self.assertTrue(manifest["settings"]["socket_mode_enabled"])
        self.assertTrue(manifest["settings"]["interactivity"]["is_enabled"])
        self.assertTrue(slack_room.enabled())
        with patch.dict(os.environ, {"SLACK_APP_TOKEN": ""}):
            self.assertFalse(slack_room.enabled())
        runtime = slack_socket.Runtime(api)
        with patch.object(slack_socket, "WebClient") as web, patch.object(slack_socket, "SocketModeClient") as socket:
            web.return_value.auth_test.return_value = {"team_id": TEAM, "user_id": BOT}
            socket.return_value.connect.side_effect = runtime.stop.set
            runtime.serve()
            socket.return_value.connect.assert_called_once()
            socket.return_value.close.assert_called_once()
            socket.return_value.socket_mode_request_listeners.append.assert_called_once()

    def test_builder_markdown_and_flattened_copy_render_as_native_tables(self):
        given = ("**3단계 큰 계획**\n| 단계 | 중간 산출물 | 통과 기준 |\n|:---|---|---:|\n"
                 "| 1. 웹툰 | **원화** | 여섯 컷 |\n| 2. 녹화 | 원본 | 시연 |\n"
                 "| 3. 편집 | 링크 | 다른 계정에서 재생 |\n**질문** 이대로 진행할까요?")
        for answer in (given, given.replace("\n", " ")):
            with patch.object(slack_bot, "consult", return_value=answer):
                result = self.mention(0, "연습 중간 산출물과 통과 기준을 알려줘")
            self.assertEqual(result["user"], USERS[0])
            tables = [b for b in result["blocks"] if b["type"] == "table"]
            self.assertEqual(len(tables), 1)
            table = tables[0]
            self.assertEqual(len(table["rows"]), 4)
            self.assertEqual(table["rows"][1][1], {"type": "raw_text", "text": "원화"})
            self.assertTrue(all(c["is_wrapped"] for c in table["column_settings"]))
            self.assertIn("다른 계정에서 재생", result["text"])
            self.assertIn("이대로 진행할까요?", result["text"])
            for raw in ("**", "|---", "| 단계", "||"):
                self.assertNotIn(raw, str(result))

    def test_ephemeral_table_rejection_only_falls_back_to_same_viewer(self):
        card = self.mention(0, "연습")
        won = self.click(0, card, "1번 · 업무 쏠림")
        self.web.chat_postEphemeral.side_effect = [SlackApiError("no table", {"error": "invalid_blocks"}), None]
        self.click(0, won, "큰 계획 보기", expected_attempts=2)
        calls = self.web.chat_postEphemeral.call_args_list
        self.assertEqual(len(calls), 2)
        first, second = [c.kwargs for c in calls]
        self.assertEqual(first["user"], second["user"])
        self.assertEqual(second["user"], USERS[0])
        self.assertNotIn("table", [b["type"] for b in second["blocks"]])
        self.assertIn("통과 기준", str(second["blocks"]))
        self.assertEqual(second["blocks"][-1], first["blocks"][-1])
        self.web.chat_postMessage.assert_not_called()
        self.web.chat_postEphemeral.side_effect = TimeoutError()
        with self.assertLogs(slack_socket.LOG, "WARNING"):
            self.click(0, won, "큰 계획 보기")
        self.web.chat_postEphemeral.assert_called_once()

    def test_advice_preserves_line_breaks_and_does_not_parse_mentions(self):
        response = slack_cards.advice("진행 관리", "**상태**\n- 완료\n- 막힘 <!channel> @here https://example.org\n- 확인")
        self.assertNotIn("<!", str(response))
        self.assertNotIn("@here", str(response))
        self.assertNotIn("example.org", str(response))
        self.assertIn("• 완료\n• 막힘", response["blocks"][1]["text"]["text"])
        self.assertTrue(response["blocks"][1]["text"]["verbatim"])

    def test_welcome_uses_the_right_object_particle(self):
        new_team = json.dumps(slack_cards.welcome("p1"), ensure_ascii=False)
        linked = json.dumps(slack_cards.welcome("p1", linked=True), ensure_ascii=False)
        self.assertIn("팀에서 부를 이름을 입력해 주세요", new_team)
        self.assertIn("내 초대 코드를 입력해 주세요", linked)
        self.assertNotIn("이름를", new_team)

    def test_clean_hides_keys_but_keeps_long_repository_names(self):
        import hashlib, secrets
        for _ in range(3000):
            self.assertEqual(slack_cards.clean(secrets.token_urlsafe(24)), "[가림]")
        # A key with "sk-" inside must be hidden whole, not from "sk-" onward.
        self.assertEqual(slack_cards.clean("4Lt388ah9EPZCLsk-Ab12Cd34Ef56Gh78"), "[가림]")
        self.assertEqual(slack_cards.clean(hashlib.sha256(b"x").hexdigest()), "[가림]")
        self.assertEqual(slack_cards.clean("xoxb-1234-abcd"), "[가림]")
        self.assertEqual(slack_cards.clean("fastapi/full-stack-fastapi-template"), "fastapi/full-stack-fastapi-template")

    def test_github_link_in_slack_shows_role_candidates(self):
        from test_github_repo import github
        self.join(self.mention(0, "시작 컵 지도"), 0, "하늘")
        with github():
            card = self.mention(0, "자료 <https://github.com/team/cups|cups>")
        self.assertIn("GitHub team/cups를 읽었어요", card["text"])
        body = json.dumps(card, ensure_ascii=False)
        for area in ("화면·프론트엔드", "서버·API", "테스트·품질"):
            self.assertIn(area, body)
        with github(404):
            card = self.mention(0, "자료 <https://github.com/team/secret>")
        self.assertIn("공개 저장소를 찾지 못했어요", json.dumps(card, ensure_ascii=False))

    def test_followups_reuse_only_the_same_person_and_practice_session(self):
        with patch.dict(os.environ, {"BMA_AGENT_RUN_URL": "https://example.org/agent/v1/run",
                                    "BMA_AGENT_API_KEY": "test-key"}), patch.object(slack_bot.httpx, "post") as post:
            self.mention(0, "연습")
            self.mention(1, "연습")
            post.return_value.json.return_value = {"session_id": "opaque-a", "outputs": [{"outputs": [
                {"results": {"message": {"text": "이 주제로 시작할까요?"}}}]}]}
            self.mention(0, "연습 첫 컷은?")
            self.assertNotIn("session_id", post.call_args.kwargs["json"])
            self.mention(0, "연습 다음은?")
            self.assertEqual(post.call_args.kwargs["json"]["session_id"], "opaque-a")
            self.mention(1, "연습 다른 제안은?")
            self.assertNotIn("session_id", post.call_args.kwargs["json"])
            self.join(self.mention(0, "시작 팀"), 0, "하늘")
            self.mention(0, "다음은?")
            self.assertNotIn("session_id", post.call_args.kwargs["json"])
            self.mention(0, "연습")
            self.mention(0, "연습 다시")
            self.assertNotIn("session_id", post.call_args.kwargs["json"])

    def test_ended_builder_session_is_dropped_and_retried_once(self):
        def answer(session, text):
            reply = MagicMock(status_code=200)
            reply.json.return_value = {"session_id": session, "outputs": [{"outputs": [
                {"results": {"message": {"text": text}}}]}]}
            return reply

        def ended():
            # Builder answers 409 "세션이 끝났습니다" for a session past its 6h idle / 24h life.
            reply = MagicMock(status_code=409)
            reply.raise_for_status.side_effect = slack_bot.httpx.HTTPStatusError(
                "409", request=MagicMock(), response=reply)
            return reply

        with patch.dict(os.environ, {"BMA_AGENT_RUN_URL": "https://example.org/agent/v1/run",
                                    "BMA_AGENT_API_KEY": "test-key"}), patch.object(slack_bot.httpx, "post") as post:
            self.mention(0, "연습")
            post.side_effect = [answer("old", "첫 답")]
            self.mention(0, "연습 첫 컷은?")

            post.side_effect = [ended(), answer("new", "새 세션 답")]
            reply = self.mention(0, "연습 다음은?")
            first, retry = post.call_args_list[-2:]
            self.assertEqual(first.kwargs["json"]["session_id"], "old")
            self.assertNotIn("session_id", retry.kwargs["json"])
            self.assertIn("새 세션 답", str(reply))

            post.side_effect = [answer("new", "이어진 답")]
            self.mention(0, "연습 그다음은?")
            self.assertEqual(post.call_args.kwargs["json"]["session_id"], "new")

            # A second 409 is not retried again: two calls, then the usual fallback.
            calls = post.call_count
            post.side_effect = [ended(), ended()]
            reply = self.mention(0, "연습 또 다음은?")
            self.assertEqual(post.call_count, calls + 2)
            self.assertIn("빌더 답변을 확인할 수 없어요", str(reply))

    def _socket_runtime(self, connections):
        """A Runtime whose fake Socket Mode client says hello with the given connection count."""
        runtime = slack_socket.Runtime(api)
        client = MagicMock(message_listeners=[], socket_mode_request_listeners=[])
        client.connect.side_effect = lambda: [listener(client, {"type": "hello", "num_connections": connections}, "")
                                              for listener in list(client.message_listeners)]
        waits = []

        def wait(timeout):
            waits.append(timeout)
            runtime.stop.set()
        self.enterContext(patch.object(api, "slack_runtime", runtime))
        web = self.enterContext(patch.object(slack_socket, "WebClient"))
        web.return_value.auth_test.return_value = {"team_id": TEAM, "user_id": BOT}
        self.enterContext(patch.object(slack_socket, "SocketModeClient", return_value=client))
        self.enterContext(patch.object(runtime.stop, "wait", side_effect=wait))
        return runtime, client, waits

    def test_another_connected_instance_keeps_this_one_off_slack(self):
        runtime, client, waits = self._socket_runtime(connections=2)
        with patch.object(slack_socket.slack_delivery, "tick") as tick, self.assertLogs(slack_socket.LOG, "WARNING"):
            runtime.serve()
        tick.assert_not_called()
        self.assertEqual(client.socket_mode_request_listeners, [])
        client.close.assert_called()
        self.assertTrue(20 <= waits[0] <= 60)
        status = api.slack_team_status()
        self.assertFalse(status["connected"])
        self.assertEqual(status["stage"], "other_instance_connected")
        self.assertEqual(status["slack_connections"], 2)

    def test_single_instance_listens_and_warns_only_beyond_refresh_overlap(self):
        runtime, client, waits = self._socket_runtime(connections=1)
        hello = lambda n: client.message_listeners[0](client, {"type": "hello", "num_connections": n}, "")
        with patch.object(slack_socket.slack_delivery, "tick") as tick:
            # Slack refreshes a connection by opening the new one before closing the old: 2 is normal.
            tick.side_effect = lambda *a, **k: hello(2)
            with self.assertNoLogs(slack_socket.LOG, "WARNING"):
                runtime.serve()
        tick.assert_called_once()
        self.assertEqual(len(client.socket_mode_request_listeners), 1)
        self.assertEqual(runtime.stage, "socket_started")
        self.assertEqual(waits[0], 15)
        with self.assertLogs(slack_socket.LOG, "WARNING"):
            hello(3)
        self.assertEqual(runtime.connections, 3)

    def test_status_shows_when_the_server_started_and_how_many_teams_it_holds(self):
        # A redeploy starts from an empty SQLite file. These two values make that visible.
        before = api.slack_team_status()
        self.assertEqual(before["projects"], 0)
        api.create_project()
        api.create_project()
        status = api.slack_team_status()
        self.assertEqual(status["projects"], 2)
        self.assertEqual(status["server_started_at"], api.STARTED_AT)
        started = datetime.fromisoformat(api.STARTED_AT)
        self.assertIsNotNone(started.tzinfo)
        health = json.loads(asyncio.run(api.health(None)).body)
        self.assertEqual(health["started_at"], api.STARTED_AT)
        self.assertNotIn("projects", health)  # /health is unauthenticated

    def test_wrong_workspace_fails_closed_without_token_in_status(self):
        runtime = slack_socket.Runtime(api)
        with patch.object(api, "slack_runtime", runtime), patch.object(slack_socket, "WebClient") as web, \
             patch.object(slack_socket, "SocketModeClient") as socket, self.assertLogs(slack_socket.LOG, "ERROR"):
            web.return_value.auth_test.return_value = {"team_id": "T99999999", "user_id": BOT}
            runtime.serve()
            status = api.slack_team_status()
            self.assertFalse(status["connected"])
            self.assertEqual(status["stage"], "workspace_mismatch")
            for private in [TEAM, CHANNEL, BOT, "test-app", "test-bot"]:
                self.assertNotIn(private, str(status))
            socket.assert_not_called()
