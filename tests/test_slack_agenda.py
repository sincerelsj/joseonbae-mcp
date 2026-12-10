"""Exercise Socket Mode's public entry point against a real team DB and a recording Slack client."""

from datetime import datetime, timedelta
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from slack_sdk.models.blocks import Block
from slack_sdk.models.views import View
from slack_sdk.socket_mode.request import SocketModeRequest

from joseonbae import server, slack_agenda, slack_delivery, slack_intake, slack_room, slack_socket, store
from joseonbae.workflow import Brief, KST, Task


T, C, B = "T10000001", "C10000001", "U99999999"
USERS = ["U10000001", "U10000002", "U10000003", "U10000004"]
NAMES = ["하늘", "윤", "여름", "해솔"]


class ChannelAgenda(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "JOSEONBAE_DB": str(Path(folder) / "room.sqlite3"),
                    "JOSEONBAE_STORAGE": "sqlite",
                    "SLACK_TEAM_ID": T,
                    "SLACK_CHANNEL_ID": C,
                    "JOSEONBAE_SLACK_OAUTH": "0",
                },
            )
        )
        self.now = datetime(2030, 2, 1, 10, 0, tzinfo=KST)
        self.enterContext(patch.object(slack_agenda, "clock", side_effect=lambda: self.now))
        self.channels = slack_room.InvitedChannels()
        self.listener = slack_socket.Listener(server, T, self.channels, B)
        self.client = MagicMock()
        self.web = self.client.web_client
        self.web.conversations_info.return_value = {
            "channel": {"id": C, "is_member": True, "is_shared": False}
        }
        self.web.conversations_members.return_value = {"members": USERS}
        self.web.conversations_open.return_value = {"channel": {"id": "D10000001"}}
        self.n = 0

    def send(self, kind, payload):
        self.client.reset_mock()
        self.n += 1
        self.listener(self.client, SocketModeRequest(type=kind, payload=payload, envelope_id=str(self.n)))
        self.assertEqual(self.client.mock_calls[0][0], "send_socket_mode_response")
        for method in (self.web.views_open, self.web.chat_postMessage, self.web.chat_postEphemeral):
            if method.called:
                data = method.call_args.kwargs
                if "view" in data:
                    View(**data["view"]).to_dict()
                else:
                    for block in Block.parse_all(data.get("blocks", [])):
                        block.to_dict()
                return data.get("view", data)

    def invite(self, inviter=USERS[3], eid="first"):
        return self.send(
            "events_api",
            {
                "team_id": T,
                "event_id": eid,
                "event": {"type": "member_joined_channel", "user": B, "channel": C, "inviter": inviter},
            },
        )

    def click(self, who, card, label):
        button = next(
            x for b in card["blocks"] for x in b.get("elements", []) if x["text"]["text"] == label
        )
        return self.send(
            "interactive",
            {
                "type": "block_actions",
                "team": {"id": T},
                "channel": {"id": C},
                "user": {"id": USERS[who]},
                "trigger_id": "trigger",
                "actions": [{**button, "action_ts": str(self.n)}],
            },
        )

    def submit(self, who, view, fields):
        values = {}
        for block in view["blocks"]:
            name = block["block_id"]
            e = block["element"]
            typ = e["type"]
            key = {
                "static_select": "selected_option",
                "datepicker": "selected_date",
                "timepicker": "selected_time",
                "file_input": "files",
            }.get(typ, "value")
            value = fields.get(name, e.get("initial_value", ""))
            if typ == "static_select":
                value = {"value": value}
            values[name] = {"entry": {"type": typ, key: value}}
        return self.send(
            "interactive",
            {
                "type": "view_submission",
                "team": {"id": T},
                "user": {"id": USERS[who]},
                "view": {**view, "id": str(self.n), "state": {"values": values}},
            },
        )

    def mention(self, i, cmd):
        return self.send(
            "events_api",
            {
                "team_id": T,
                "event_id": str(self.n),
                "event": {"type": "app_mention", "channel": C, "user": USERS[i], "text": f"<@{B}> {cmd}"},
            },
        )

    def team(self):
        invite = self.invite()
        self.assertIsNone(self.invite())
        guide = self.submit(0, self.click(0, invite, "이 채널에서 팀 시작"), {"title": "웹툰 영상팀"})
        for i, name in enumerate(NAMES):
            self.submit(i, self.click(i, guide, "팀원 참여"), {"value": name})
        self.ident = slack_room.Identity(T, C, USERS[0])
        self.pid = self.ident.lookup()["project"]
        return guide

    def schedule(self, when, assignee="meeting", title="웹툰 여섯 컷 검토", original=None):
        if original is None:
            view = self.click(0, self.mention(0, "팀 일정"), "새 활동 제안")
        else:
            view = self.click(0, original, "수정안 제안")
        self.assertEqual([b["element"]["type"] for b in view["blocks"]][1:3], ["datepicker", "timepicker"])
        return self.submit(
            0,
            view,
            {
                "title": title,
                "date": when.strftime("%Y-%m-%d"),
                "time": when.strftime("%H:%M"),
                "duration": "30",
                "assignee": assignee,
                "count": "4",
            },
        )

    def run_clock(self, now):
        self.now = now
        self.web.reset_mock()
        slack_delivery.tick(self.web, T, self.channels, self.now, primary_bot=B)
        return [x.kwargs for x in self.web.chat_postMessage.call_args_list]

    def test_invite_intake_four_approvals_countdown_and_copy(self):
        guide = self.team()
        with slack_room.transaction() as con:
            self.assertEqual(
                con.execute("SELECT inviter FROM slack_agenda_rooms").fetchone()["inviter"], USERS[3]
            )
        self.assertEqual(self.ident.lookup()["creator"], USERS[0])
        form = self.click(1, guide, "링크·본문")
        card = self.submit(
            1, form, {"url": "https://school.example/notice", "body": "원화 6컷 완료\n편집 회의 예정"}
        )
        draft = self.click(0, card, "진행 상황 검토")
        fields = {b["block_id"]: b["element"] for b in draft["blocks"]}
        self.assertIn("원화 6컷", fields["done"]["initial_value"])
        self.assertIn("편집", fields["remaining"]["initial_value"])
        self.submit(
            0, draft, {"done": "원화 6컷 완료", "remaining": "편집 회의\n음향 검토", "next": "편집 회의"}
        )
        start = self.now + timedelta(hours=2)
        card = self.schedule(start, title="편집 회의")
        for i in range(3):
            reply = self.click(i, card, "이 활동·시간에 동의")
        self.assertIn("3 / 4", reply["text"])
        self.assertEqual(self.run_clock(start - timedelta(minutes=40)), [])
        last = self.click(3, card, "이 활동·시간에 동의")
        self.assertIn("확정", last["text"])
        packet = json.loads(self.click(1, last, "개인 메모리로 가져가기")["blocks"][-1]["text"]["text"])
        self.assertEqual(packet["status"], "confirmed")
        self.assertNotIn(USERS[0], str(packet))
        with self.ident.access(self.pid, owner=True) as key:
            context = server.read_team_context(key)
            self.assertIn("원화 6컷 완료", context["prompt"])
            self.assertEqual(context["channel_agenda"]["sessions"][0]["status"], "확정")
        for offset, expected in [(0, "오늘 정할"), (25, "5분 남았어요"), (30, "예정 시간이 끝")]:
            at = start + timedelta(minutes=offset)
            sent = self.run_clock(at)
            self.assertEqual(len(sent), 1)
            self.assertEqual(sent[0]["channel"], C)
            self.assertIn(expected, sent[0]["text"])
            self.assertEqual(self.run_clock(at), [])

    def test_withdrawal_replacement_and_stale_buttons(self):
        self.team()
        t = self.now + timedelta(hours=1)
        old = self.schedule(t)
        for i in range(4):
            agreed = self.click(i, old, "이 활동·시간에 동의")
        a = json.loads(self.click(0, agreed, "개인 메모리로 가져가기")["blocks"][-1]["text"]["text"])
        picker = next(b for b in old["blocks"] if b.get("accessory", {}).get("type") == "datepicker")
        form = self.send(
            "interactive",
            {
                "type": "block_actions",
                "team": {"id": T},
                "user": {"id": USERS[2]},
                "channel": {"id": C},
                "trigger_id": "picker",
                "actions": [
                    {
                        "action_id": "jb_alternative_date",
                        "block_id": picker["block_id"],
                        "selected_date": t.strftime("%Y-%m-%d"),
                        "action_ts": str(self.n),
                    }
                ],
            },
        )
        declined = self.submit(2, form, {"date": t.strftime("%Y-%m-%d"), "time": "12:00"})
        self.assertIn("조정 요청", declined["text"])
        self.assertIn("다른 시간 후보", declined["text"])
        fresh = self.schedule(t + timedelta(hours=1), original=declined)
        self.assertIn("0 / 4", fresh["text"])
        self.assertIn("최신", self.click(2, old, "이 활동·시간에 동의")["text"])
        b = json.loads(self.click(0, agreed, "개인 메모리로 가져가기")["blocks"][-1]["text"]["text"])
        self.assertEqual((b["id"], b["status"]), (a["id"], "withdrawn"))
        self.assertGreater(b["revision"], a["revision"])
        self.assertEqual(self.run_clock(t), [])

    def test_checkins_are_private_conditional_and_once_only(self):
        self.team()
        self.click(3, self.mention(3, "알림"), "개인 확인 DM 받기")
        start = self.now + timedelta(hours=2)
        card = self.schedule(start, USERS[3])
        self.click(0, card, "이 활동·시간에 동의")
        sent = self.run_clock(start - timedelta(hours=1))
        self.assertEqual([x["channel"] for x in sent], ["D10000001"])
        self.web.conversations_open.assert_called_once_with(users=USERS[3])
        button = next(
            b
            for block in sent[0]["blocks"]
            for b in block.get("elements", [])
            if b["text"]["text"] == "도움이 필요해요"
        )

        def answer(i, direct):
            return self.send(
                "interactive",
                {
                    "type": "block_actions",
                    "team": {"id": T},
                    "user": {"id": USERS[i]},
                    "channel": {"id": direct},
                    "actions": [{**button, "action_ts": str(self.n)}],
                },
            )

        self.assertIsNone(answer(0, "D10000001"))
        self.assertIsNone(answer(3, "D10000002"))
        private = answer(3, "D10000001")
        self.assertEqual(private["channel"], "D10000001")
        self.assertIn("도움", private["text"])
        self.assertEqual(self.run_clock(self.now), [])
        for i in (1, 2, 3):
            confirmed = self.click(i, card, "이 활동·시간에 동의")
        self.run_clock(start + timedelta(minutes=30))
        self.click(3, confirmed, "내 업무 완료")
        self.assertEqual(self.run_clock(start + timedelta(hours=1)), [])

    def test_quiet_hours_and_overdue_opt_out(self):
        self.team()
        self.click(1, self.mention(1, "알림"), "개인 확인 DM 받기")
        start = self.now.replace(hour=20, minute=15)
        card = self.schedule(start, USERS[1])
        for i in range(4):
            self.click(i, card, "이 활동·시간에 동의")
        self.assertEqual(self.run_clock(start + timedelta(hours=1)), [])
        tomorrow = (start + timedelta(days=1)).replace(hour=9, minute=0)
        sent = self.run_clock(tomorrow)
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0]["channel"], "D10000001")
        self.assertIn("예정 시간이 지났", sent[0]["text"])
        new = self.schedule(tomorrow + timedelta(hours=2), USERS[1])
        for i in range(4):
            self.click(i, new, "이 활동·시간에 동의")
        self.click(1, self.mention(1, "알림"), "DM 끄기")
        self.assertEqual(self.run_clock(tomorrow + timedelta(hours=3)), [])

    def test_file_modal_only_selected_files_and_atomic_failures(self):
        guide = self.team()
        view = self.click(2, guide, "파일 올리기")
        self.assertEqual(view["blocks"][0]["element"]["type"], "file_input")
        self.web.token = "fake"
        file = {
            "id": "F12345678",
            "source_team": T,
            "user": USERS[2],
            "mode": "hosted",
            "size": 20,
            "name": "팀 과제.txt",
            "url_private": "https://files.slack.com/files-pri/T-F/file",
        }
        self.web.files_info.return_value = {"file": file}
        with patch.object(slack_intake.httpx, "stream") as stream:
            stream.return_value.__enter__.return_value.iter_bytes.return_value = ["원화 완료".encode()]
            card = self.submit(2, view, {"files": [{"id": "F12345678"}]})
            self.assertIn("팀 과제.txt", card["text"])
            self.assertFalse(stream.call_args.kwargs["follow_redirects"])
            self.web.files_info.return_value = {
                "file": {**file, "url_private": "https://unrelated.example/file"}
            }
            self.assertIn("직접 올린", self.submit(2, view, {"files": [{"id": "F12345678"}]})["text"])
            stream.assert_called_once()
        with self.ident.access(self.pid, owner=True) as key:
            self.assertEqual(len(store.view(key)["references"]), 1)

    def test_does_not_send_if_membership_or_channel_changes(self):
        self.team()
        self.click(3, self.mention(3, "알림"), "개인 확인 DM 받기")
        start = self.now + timedelta(hours=2)
        card = self.schedule(start)
        self.web.conversations_members.return_value = {"members": USERS[:3]}
        self.assertEqual(self.run_clock(start - timedelta(hours=1)), [])
        for i in range(4):
            self.click(i, card, "이 활동·시간에 동의")
        self.web.conversations_info.return_value = {
            "channel": {"id": C, "is_member": True, "is_shared": True}
        }
        self.assertEqual(self.run_clock(start), [])

    def test_official_link_in_intake_requires_current_conditions(self):
        from unittest.mock import AsyncMock
        from joseonbae import video_example

        fields = {"due": "2030-02-07", "time": "15:00", "limit": 300}
        data = {"url": video_example.OFFICIAL}
        for label, expected in (("공식 페이지", True), ("이전 저장본", False)):
            ref = video_example.notice_reference(fields, label)
            with patch.object(
                video_example, "official_reference", new=AsyncMock(return_value=(ref, fields))
            ):
                (item,) = slack_intake.collect(self.web, None, data)
                self.assertEqual(bool(item["text"]), expected)
        with patch.object(video_example, "official_reference", new=AsyncMock()) as fetch:
            refs = slack_intake.collect(self.web, None, {**data, "body": "새 마감 공지가 있어요"})
            fetch.assert_not_awaited()
            self.assertEqual(refs[0]["text"], "새 마감 공지가 있어요")

    def test_marking_a_plan_task_complete_in_builder_suppresses_slack_followup(self):
        self.team()
        self.click(1, self.mention(1, "알림"), "개인 확인 DM 받기")
        member = slack_room.Identity(T, C, USERS[1])
        with self.ident.access(self.pid, owner=True) as key, member.access(self.pid) as personal:
            server.update_brief(
                key,
                Brief(
                    purpose="영상 제작",
                    start_date="2030-02-01",
                    due_date="2030-02-07",
                    deliverables="영상",
                    submission_format="영상 링크",
                    reference_status="none",
                ),
            )
            draft = server.record_meeting(
                key, "웹툰부터 제작", actions=[Task(title="원화", owner="윤", due="2030-02-04")]
            ).structuredContent["draft"]
            server.review_assignment(personal, draft["id"], "수락")
            plan = server.approve_plan(key, draft["id"]).structuredContent["plan"]
            tid = plan["tasks"][0]["id"]
            start = self.now + timedelta(hours=2)
            card = self.schedule(start, f"task:{plan['id']}:{tid}", title="원화 작업")
            for i in range(4):
                self.click(i, card, "이 활동·시간에 동의")
            server.set_task_status(personal, plan["id"], tid, "완료")
            self.assertEqual(
                server.read_team_context(key)["channel_agenda"]["sessions"][0]["status"], "완료"
            )
            self.assertEqual(self.run_clock(start + timedelta(hours=1)), [])

    def test_no_delivery_on_unknown_outcome_or_new_roster(self):
        self.team()
        start = self.now + timedelta(hours=2)
        card = self.schedule(start)
        for i in range(4):
            self.click(i, card, "이 활동·시간에 동의")
        self.web.chat_postMessage.side_effect = TimeoutError()
        self.run_clock(start)
        self.web.chat_postMessage.side_effect = None
        self.assertEqual(self.run_clock(start), [])
        other = slack_room.Identity(T, C, "U50000001")
        other.join(self.pid, "봄")
        self.assertEqual(self.run_clock(start + timedelta(minutes=25)), [])
        with self.ident.access(self.pid, owner=True) as key:
            self.assertEqual(
                server.read_team_context(key)["channel_agenda"]["sessions"][0]["status"], "인원 변경"
            )

    def test_restored_snapshot_keeps_records_and_requires_fresh_contact_consent(self):
        from joseonbae import recovery

        self.team()
        self.click(1, self.mention(1, "알림"), "개인 확인 DM 받기")
        start = self.now + timedelta(hours=1)
        card = self.schedule(start)
        for i in range(4):
            self.click(i, card, "이 활동·시간에 동의")
        source = store.database_path()
        restored = source.with_name("restored.db")
        recovery.copy_database(source, restored, restore=True)
        with patch.dict(os.environ, {"JOSEONBAE_DB": str(restored)}):
            with self.ident.access(self.pid, owner=True) as key, store.room(key) as r:
                data = r.state["facilitation"]
                s = next(iter(data["sessions"].values()))
                self.assertEqual((s["status"], len(s["replies"])), ("복원 후 재확인", 4))
                self.assertFalse(data["dm"])
            self.assertEqual(self.run_clock(start), [])
