import asyncio
import base64
from io import BytesIO
import os
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from joseonbae import personal_http, server, slack_bot


class AgentGuidance(unittest.TestCase):
    def test_agent_instructions_and_zip_on_both_services(self):
        for mcp in (server.mcp, personal_http.mcp):
            self.assertIn("모든 응답", mcp.instructions)
            self.assertIn("그럼 말 편하게 할게", mcp.instructions)
            result = asyncio.run(mcp.call_tool("get_miniapp_starter", {}))
            with ZipFile(BytesIO(base64.b64decode(result.content[1].resource.blob))) as archive:
                self.assertIn("client.js", archive.namelist())
                self.assertIsNone(archive.testzip())

    def test_starter_is_fetched_only_on_request(self):
        # The Builder agent fetched the 20KB starter after a plain question because every
        # answer mentions mini apps. Both the guidance and the tool say to call it only on request.
        for mcp in (server.mcp, personal_http.mcp):
            self.assertIn("직접 요청한 경우에만 get_miniapp_starter", mcp.instructions)
            tool = next(t for t in asyncio.run(mcp.list_tools()) if t.name == "get_miniapp_starter")
            self.assertIn("직접 요청했을 때만 호출", tool.description)
            self.assertIn("안내만 할 때는 호출하지 않습니다", tool.description)

    def test_tone_is_personal_and_reversible(self):
        a, b = ("student-1","room"), ("student-2","room")
        with patch.dict(slack_bot._casual_until, {}, clear=True), patch.dict(os.environ, {"BMA_AGENT_API_KEY":""}):
            self.assertEqual(slack_bot.consult({}, "말 놓자", a).splitlines()[0], "그럼 말 편하게 할게")
            self.assertIn("보자", slack_bot.consult({}, "기획이 막혀", a))
            self.assertIn("있어요", slack_bot.consult({}, "기획이 막혀", b))
            self.assertIn("존댓말", slack_bot.consult({}, "다시 존댓말로", a))
            self.assertIn("있어요", slack_bot.consult({}, "기획이 막혀", a))
