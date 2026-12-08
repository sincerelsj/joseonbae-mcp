from contextlib import closing
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from joseonbae import recovery, slack_room, store


class Recovery(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.source = self.root / "팀 DB.sqlite3"
        self.snapshot = self.root / "backup" / "copy.sqlite3"
        self.target = self.root / "fresh.sqlite3"
        self.enterContext(patch.dict(os.environ, {"JOSEONBAE_DB": str(self.source),
                                                "JOSEONBAE_REQUIRE_EXISTING_DB": ""}))

    def test_two_channels_same_member_and_alias_keep_separate_votes_after_restore(self):
        from joseonbae import server

        identities = [slack_room.Identity("T11111111", channel, "U33333333")
                      for channel in ("C22222222", "C44444444")]
        options = ["업무 쏠림", "파일 혼선"]
        ids, polls = [], []
        for who, answer in zip(identities, options):
            pid = who.start("영상팀")
            ids.append(pid)
            who.join(pid, "윤")
            with who.access(pid, owner=True) as key:
                poll = server.start_poll(key, "첫 장면", options).structuredContent["polls"][0]["id"]
                polls.append(poll)
            with who.access(pid) as key:
                server.cast_vote(key, poll, answer)
        self.assertNotEqual(*ids)
        recovery.copy_database(self.source, self.snapshot)
        self.assertEqual(recovery.copy_database(self.snapshot, self.target, restore=True),
                         {"projects": 2, "channels": 2, "members": 2})
        with patch.dict(os.environ, {"JOSEONBAE_DB": str(self.target), "JOSEONBAE_REQUIRE_EXISTING_DB": "1"}):
            for i, who in enumerate(identities):
                self.assertEqual(who.lookup()["project"], ids[i])
                with self.assertRaises(ValueError), who.access(ids[1-i], owner=True):
                    self.fail("another channel authorized a project")
                with who.access(ids[i]) as key:
                    with self.assertRaises(ValueError):
                        server.cast_vote(key, polls[1-i], options[i])
                    view = store.view(key)
                    self.assertEqual(len(view["polls"]), 1)
                    self.assertEqual(view["polls"][0]["my_vote"], options[i])
                    self.assertEqual(view["polls"][0]["total"], 1)
                stranger = slack_room.Identity(who.team, who.channel, "U55555555")
                with self.assertRaises(ValueError), stranger.access(ids[i]):
                    self.fail("unregistered Slack user could read a project")

    def test_roundtrip_channel_identity_votes_and_one_time_codes(self):
        actor = slack_room.Identity("T11111111", "C22222222", "U33333333")
        pid = actor.start("4인 영상팀")
        actor.join(pid, "윤")
        with actor.access(pid, owner=True) as key, store.room(key, write=True) as room:
            room.state["ideas"] = ["편집 몰림", "버전 혼선"]
            room.state["polls"] = [{"options": room.state["ideas"], "votes": {"윤": "편집 몰림"}}]
            room.state["topic"] = "웹툰으로 보는 팀플"
            invite = store.new_key(room.con, pid, "invite", "윤")
            room.con.execute("INSERT INTO slack_links VALUES (?,?,?,?)", (pid, "hash", actor.channel, 9000000000))
        with closing(store.db()) as live:
            live.execute("PRAGMA journal_mode=WAL")
            live.execute("UPDATE projects SET revision=12 WHERE id=?", (pid,))
            counts = recovery.copy_database(self.source, self.snapshot)
            live.execute("UPDATE projects SET revision=13 WHERE id=?", (pid,))
        self.assertEqual(counts, {"projects": 1, "channels": 1, "members": 1})
        self.assertEqual(recovery.copy_database(self.snapshot, self.target, restore=True), counts)
        with patch.dict(os.environ, {"JOSEONBAE_DB": str(self.target), "JOSEONBAE_REQUIRE_EXISTING_DB": "1"}):
            self.assertEqual(actor.lookup()["project"], pid)
            with actor.access(pid) as key, store.room(key) as room:
                self.assertEqual(room.actor, "윤")
                self.assertEqual(room.revision, 12)
                self.assertEqual(room.state["polls"][0]["votes"], {"윤": "편집 몰림"})
                self.assertEqual(room.state["topic"], "웹툰으로 보는 팀플")
                self.assertIsNone(room.con.execute("SELECT 1 FROM slack_links").fetchone())
            with self.assertRaises(ValueError):
                store.redeem(invite)
        with closing(store.db()) as live:
            self.assertEqual(live.execute("SELECT revision FROM projects").fetchone()[0], 13)

    def test_missing_and_empty_volumes_do_not_create_replacement_teams(self):
        with patch.dict(os.environ, {"JOSEONBAE_REQUIRE_EXISTING_DB": "1"}):
            with self.assertRaises(sqlite3.OperationalError):
                store.create()
            self.assertFalse(self.source.exists())
        store.db().close()
        with patch.dict(os.environ, {"JOSEONBAE_REQUIRE_EXISTING_DB": "1"}), self.assertRaises(RuntimeError):
            store.create()
        with self.assertRaises(ValueError):
            recovery.copy_database(self.source, self.snapshot)
        self.assertFalse(self.snapshot.exists())

    def test_refuse_overwrite_incomplete_or_corrupt_snapshot(self):
        store.create()
        self.target.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            recovery.copy_database(self.source, self.target, restore=True)
        self.assertEqual(self.target.read_bytes(), b"existing")
        with self.assertRaises(sqlite3.DatabaseError):
            recovery.copy_database(self.target, self.snapshot, restore=True)
        self.assertFalse(self.snapshot.exists())
        with closing(store.db()) as live:
            live.execute("UPDATE projects SET state='{}'")
        with self.assertRaises(ValueError):
            recovery.copy_database(self.source, self.snapshot)
        self.assertFalse(self.snapshot.exists())
