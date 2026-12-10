import asyncio
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from joseonbae import server, store, submission


class SubmissionRelease(unittest.TestCase):
    def test_rejected_settings(self):
        for key, value in (
            ("JOSEONBAE_STORAGE", "postgres"), ("JOSEONBAE_PG_URL", ""),
            ("JOSEONBAE_PG_ADMIN_URL", ""), ("JOSEONBAE_STORE_ID", "old"),
            ("JOSEONBAE_DB", "//host/data"), ("NOTION_TOKEN", "configured"),
            ("GOOGLE_MCP_ACCESS_TOKEN", "configured"), ("JOSEONBAE_SLACK_OAUTH", "1"),
            ("SLACK_EXTRA_CHANNEL_IDS", "C12345678"),
            ("BMA_AGENT_RUN_URL", "https://example.org/agent/v1/run"),
        ):
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                submission.validate_settings({key: value})

    def test_startup_opens_internal_database_and_exposes_only_submission_tools(self):
        # Use a separate registry so this test leaves the general-purpose MCP intact.
        tools = server.mcp._tool_manager._tools
        with TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True), patch.dict(tools):
            db = str(Path(folder, "projects.sqlite3"))
            with patch.object(submission, "DATABASE", db), patch.object(server.uvicorn, "run") as run:
                submission.main()
                run.assert_called_once()
                self.assertEqual(store.backend(), "sqlite")
                self.assertTrue(Path(db).is_file())
                names = {tool.name for tool in asyncio.run(server.mcp.list_tools())}
                self.assertIn("get_project", names)
                self.assertIn("slack_team_status", names)
                self.assertFalse(names.intersection(submission.EXCLUDED_TOOLS))
