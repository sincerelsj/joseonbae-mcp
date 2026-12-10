"""Replay events for the default workspace with the same routing policy as the release."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from slack_sdk.socket_mode.request import SocketModeRequest

from joseonbae import server, slack_room, slack_socket


class InvitedChannelRouting(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict("os.environ", {"JOSEONBAE_DB": str(Path(folder) / "teams.db"),
                                                   "SLACK_EXTRA_CHANNEL_IDS": ""}))
        self.team, self.bot, self.user = "T12345678", "U12345678", "U23456789"
        self.first, self.second = "C12345678", "G23456789"
        self.client = MagicMock()
        self.web = self.client.web_client
        self.listener = slack_socket.Listener(server, self.team, slack_room.allowed_channels(self.first), self.bot)

    def mention(self, channel, command, event_id, **flags):
        self.web.reset_mock()
        self.web.conversations_info.return_value = {"channel": {
            "id": channel, "is_member": True, "is_shared": False, **flags}}
        self.listener(self.client, SocketModeRequest(type="events_api", envelope_id=event_id, payload={
            "team_id": self.team, "event_id": event_id, "event": {"type": "app_mention", "user": self.user,
            "channel": channel, "text": f"<@{self.bot}> {command}"}}))

    def test_two_invited_channels_have_distinct_teams_and_onboarding(self):
        self.mention(self.first, "시작 영상팀", "start1")
        self.mention(self.second, "현황", "preview", is_private=True)
        self.assertIn("이 채널에서 팀 시작", str(self.web.chat_postEphemeral.call_args.kwargs["blocks"]))
        other = slack_room.Identity(self.team, self.second, self.user)
        self.assertIsNone(other.lookup())
        self.mention(self.second, "시작 발표팀", "start2", is_private=True)
        self.web.chat_postMessage.assert_called_once()
        pid = slack_room.Identity(self.team, self.first, self.user).lookup()["project"]
        self.assertNotEqual(other.lookup()["project"], pid)
        with self.assertRaises(ValueError), other.access(pid, owner=True):
            pass
        self.mention(self.second, "시작 발표팀", "left", is_member=False)
        self.web.chat_postMessage.assert_not_called()
        self.web.chat_postEphemeral.assert_not_called()

    def test_uninvited_shared_and_direct_channels_cannot_create_teams(self):
        cases = [(self.second, {"is_member": False}), (self.second, {"is_shared": True}),
                 (self.second, {"is_pending_ext_shared": True}), (self.second, {"is_mpim": True}),
                 (self.second, {"is_archived": True}), ("D12345678", {})]
        for index, (channel, flags) in enumerate(cases):
            with self.subTest(channel=channel, flags=flags):
                self.mention(channel, "시작 차단", str(index), **flags)
                self.assertIsNone(slack_room.Identity(self.team, channel, self.user).lookup())
                self.web.chat_postMessage.assert_not_called()
                self.web.chat_postEphemeral.assert_not_called()
