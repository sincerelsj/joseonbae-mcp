"""Opt-in integration suite. Uses only a disposable loopback PostgreSQL container and synthetic data."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import secrets
import subprocess
from tempfile import TemporaryDirectory
from threading import Barrier
import time
import unittest
from unittest.mock import MagicMock, patch

from joseonbae import recovery, slack_room, store


class StorageGuard(unittest.TestCase):
    def test_session_pooler_pins_ca_and_rejects_transaction_mode(self):
        import ssl
        from joseonbae import postgres
        uri = "postgresql://jb_runtime.example@aws-0-ap-northeast-2.pooler.supabase.com:5432/postgres?sslmode=disable"
        with patch.dict(os.environ, {"TEST_URL": uri}), patch.object(postgres.psycopg, "connect") as connect:
            postgres.connect("TEST_URL")
            settings = connect.call_args.kwargs
            self.assertEqual(settings["sslmode"], "verify-full")
            self.assertNotIn("options", settings)
            cert = Path(settings["sslrootcert"])
            self.assertEqual(cert.name, "supabase-root.crt")
            self.assertEqual(ssl.create_default_context(cafile=str(cert)).cert_store_stats()["x509_ca"], 1)
            os.environ["TEST_URL"] = uri.replace(":5432/", ":6543/")
            with self.assertRaises(RuntimeError):
                postgres.connect("TEST_URL")
            connect.assert_called_once()

    def test_bad_configuration_never_creates_a_local_team(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"JOSEONBAE_DB": str(Path(tmp)/"team.sqlite3")}):
            for cfg in ({"JOSEONBAE_STORAGE": "postgre"}, {"JOSEONBAE_STORAGE": "sqlite", "JOSEONBAE_PG_URL": ""},
                        {"JOSEONBAE_STORAGE": "postgres", "JOSEONBAE_PG_URL": "", "JOSEONBAE_STORE_ID": "wrong"}):
                with patch.dict(os.environ, cfg), self.assertRaises(RuntimeError):
                    store.create()
            self.assertFalse(store.database_path().exists())


@unittest.skipUnless(os.getenv("JOSEONBAE_TEST_POSTGRES") == "1", "requires a disposable Docker database")
class PostgresFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql
        password = secrets.token_hex(20)
        app_password = secrets.token_hex(20)
        cid = subprocess.check_output(
            ["docker", "run", "--rm", "-d", "--env", "POSTGRES_PASSWORD", "-p", "127.0.0.1::5432",
             "--tmpfs", "/var/lib/postgresql/data", "postgres:17-bookworm"],
            text=True, env={**os.environ, "POSTGRES_PASSWORD": password}).strip()
        cls.cid = cid
        cls.addClassCleanup(subprocess.run, ["docker", "stop", "-t", "1", cid], check=True, stdout=subprocess.DEVNULL)
        port = subprocess.check_output(["docker", "port", cid, "5432/tcp"], text=True).strip().split(":")[-1]
        cls.admin = f"postgresql://postgres:{password}@127.0.0.1:{port}"
        cls.app = f"postgresql://jb_runtime:{app_password}@127.0.0.1:{port}"
        for _ in range(60):
            try:
                with psycopg.connect(cls.admin + "/postgres", connect_timeout=2) as db:
                    db.execute(sql.SQL("CREATE ROLE jb_runtime LOGIN PASSWORD {}").format(sql.Literal(app_password)))
                break
            except psycopg.OperationalError:
                time.sleep(0.35)
        else:
            raise RuntimeError("임시 PostgreSQL을 시작하지 못했습니다.")

    def setUp(self):
        import psycopg
        self.temp = Path(self.enterContext(TemporaryDirectory()))
        dbname = "integration_" + secrets.token_hex(6)
        self.dbname = dbname
        with psycopg.connect(self.admin + "/postgres", autocommit=True) as db:
            db.execute("CREATE DATABASE " + dbname)
        self.url = self.app + "/" + dbname
        self.enterContext(patch.dict(os.environ, {"JOSEONBAE_DB": str(self.temp/"before.sqlite3"),
            "JOSEONBAE_PG_ADMIN_URL": self.admin + "/" + dbname, "JOSEONBAE_STORAGE": "sqlite",
            "JOSEONBAE_REQUIRE_EXISTING_DB": "", "SLACK_TEAM_ID": "T11111111", "SLACK_CHANNEL_ID": "C22222222",
            "SLACK_APP_TOKEN": "test", "SLACK_BOT_TOKEN": "test", "JOSEONBAE_SLACK_SOCKET": "1"}))
        for name in ("JOSEONBAE_PG_URL", "JOSEONBAE_STORE_ID"):
            os.environ.pop(name, None)
        self.actors = [slack_room.Identity("T11111111", "C22222222", f"U1000000{i}") for i in range(4)]

    def switch(self, result):
        os.environ.update(JOSEONBAE_STORAGE="postgres", JOSEONBAE_STORE_ID=result["store_id"],
                          JOSEONBAE_PG_URL=self.url, JOSEONBAE_REQUIRE_EXISTING_DB=str(int(bool(result["projects"]))))

    def test_goal_minutes_schedule_views_respect_project_scope(self):
        from datetime import datetime
        from joseonbae import pg_admin, server
        from joseonbae.workflow import Brief, Task
        self.switch(pg_admin.provision("jb_runtime"))
        a = store.create(Brief(title="웹툰", purpose="협업 문제를 해결한다", team_size=2, members="윤,여름",
            due_date="2030-01-07T06:00Z", start_date="2030-01-01", reference_status="none",
            success_criteria="분담 화면", deliverables="웹툰,시연 영상", submission_format="영상 링크",
            details={"컷 수": 6}))
        b = store.create(Brief(title="다른 팀", purpose="다른 목표", members="다른 사람"))
        server.add_idea(a, "쟁점")
        server.record_meeting(a, "새 원화", ["원화 교체"], [Task(title="대사", owner="윤", due="2030-01-04 11:30",
            done_when="6컷 전부 확인")], attendees=["윤"], agenda=["초안"], open_questions=["색"],
            next_check_at=datetime.fromisoformat("2030-01-05T10:00:00+09:00"))
        v = store.view(a)
        mid = v["minutes"][0]["id"]
        member = store.redeem(server.issue_invite(a, "윤")["invite_code"])
        server.review_assignment(member, v["draft"]["id"], "수락")
        server.approve_plan(a, v["draft"]["id"])
        ctx = server.read_team_context(member)
        task = next(r for r in ctx["rows"] if r["mine"])
        server.share_work_update(member, ctx["basis"], task["id"], 0, "공유한 원화", target="웹툰")
        with store.room(a) as room:
            con = room.con
            for name in ("project_goals", "team_members", "team_ideas", "meeting_minutes", "meeting_actions",
                         "project_tasks", "project_schedule", "shared_work", "project_outputs"):
                rows = con.execute("SELECT * FROM " + name).fetchall()
                self.assertEqual({r["project_id"] for r in rows}, {room.pid}, name)
            self.assertTrue(con.execute("SELECT matches_plan FROM shared_work").fetchone()["matches_plan"])
            self.assertEqual(con.execute("SELECT assignment_response->>'decision' AS choice FROM team_members WHERE member='윤'").fetchone()["choice"], "수락")
            self.assertEqual(con.execute("SELECT status FROM project_schedule WHERE kind='follow_up'").fetchone()["status"], "checkpoint")
            self.assertEqual(con.execute("SELECT count(*) AS n FROM project_tasks WHERE meeting_id=? AND matches_goal", (mid,)).fetchone()["n"], 1)
            schedule = con.execute("SELECT * FROM project_schedule").fetchall()
            self.assertEqual({x["kind"] for x in schedule}, {"task","submission","follow_up"})
            self.assertEqual(str(next(x["due_kst"] for x in schedule if x["kind"]=="submission")), "15:00:00")
        with store.room(b) as room:
            self.assertEqual(room.con.execute("SELECT * FROM meeting_minutes").fetchall(), [])
            self.assertEqual(room.con.execute("SELECT * FROM shared_work").fetchall(), [])
        with closing(store.db()) as con, store.transaction(con):
            self.assertEqual(con.execute("SELECT * FROM project_goals").fetchall(), [])
        server.update_brief(a, Brief(purpose="바뀐 목표"))
        with store.room(a) as room:
            self.assertFalse(room.con.execute("SELECT matches_plan FROM shared_work").fetchone()["matches_plan"])
            self.assertFalse(room.con.execute("SELECT matches_goal FROM project_tasks").fetchone()["matches_goal"])
            self.assertEqual(room.con.execute("SELECT status FROM project_schedule WHERE kind='follow_up'").fetchone()["status"], "review")

    def test_one_week_video_team_continues_from_approved_schedule(self):
        from joseonbae import pg_admin, server
        from test_slack_socket import SlackFlow
        replay = SlackFlow()
        self.addCleanup(replay.doCleanups)
        replay.setUp()
        replay.play_four_person_video_project()
        who = replay.actor(1)
        pid = who.lookup()["project"]
        with who.access(pid) as key:
            data = server.read_team_context(key)
            task = next(r for r in data["rows"] if r["mine"])
            server.share_work_update(key, data["basis"], task["id"], 0, "웹툰 여섯 컷 초안", target="웹툰")
        with who.access(pid) as key, store.room(key) as room:
            original = room.state
            revision = room.revision
        snapshot = self.temp / "video.sqlite3"
        recovery.copy_database(store.database_path(), snapshot)
        result = pg_admin.provision("jb_runtime", snapshot)
        self.assertEqual(result["members"], 4)
        self.switch(result)
        with who.access(pid) as key, store.room(key) as room:
            self.assertEqual(room.revision, revision)
            self.assertEqual(room.state, original)
        self.assertIn("완료 1 /", str(replay.mention(1, "진행 관리")["blocks"]))
        self.assertIn("확정된 팀 일정", replay.mention(0, "일정")["text"])
        self.assertIn("웹툰", str(replay.mention(1, "내 할 일")["blocks"]))
        with who.access(pid) as key:
            self.assertIn("웹툰 여섯 컷 초안", server.read_team_context(key)["prompt"])

    def test_supabase_setup_and_verified_seed(self):
        import psycopg
        from joseonbae import pg_admin, supabase_setup
        # Simulate the Supabase SQL editor on a fresh DB. The test cluster already owns jb_runtime.
        script = supabase_setup.setup_sql().replace("jb_runtime", "jb_supabase")
        with psycopg.connect(os.environ["JOSEONBAE_PG_ADMIN_URL"], autocommit=True) as pg:
            pg.execute(script)
            sid = pg.execute("SELECT store_id FROM joseonbae.storage_status").fetchone()[0]
            self.assertEqual(len(sid), 32)
            pg.execute("SET ROLE jb_supabase")
            self.assertEqual(pg.execute("SELECT store_id FROM joseonbae.storage_status").fetchone()[0], sid)
            self.assertTrue(pg.execute("SELECT row_security_active('joseonbae.projects')").fetchone()[0])
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                pg.execute("SELECT * FROM joseonbae.store_identity")
        self.actors[0].start("조선배 이전 연습")
        snapshot = self.temp / "seed.sqlite3"
        recovery.copy_database(store.database_path(), snapshot)
        with self.assertRaises(ValueError):
            pg_admin.provision("jb_supabase", snapshot, seed_empty=True, expected_store="wrong")
        result = pg_admin.provision("jb_supabase", snapshot, seed_empty=True, expected_store=sid)
        self.assertEqual(result["projects"], 1)
        self.assertEqual(result, pg_admin.provision("jb_supabase", snapshot, verify_only=True, expected_store=sid))
        with self.assertRaises(ValueError):
            pg_admin.provision("jb_supabase", snapshot, seed_empty=True, expected_store=sid)

    def test_snapshot_migration_reconnect_and_row_security(self):
        from joseonbae import pg_admin, server
        a = self.actors[0]
        b = slack_room.Identity(a.team, "C33333333", a.user)
        options = ["업무 쏠림", "파일 혼선"]
        ids = []
        for who, option in zip((a,b), options):
            pid = who.start("영상팀")
            ids.append(pid)
            who.join(pid, "윤")
            with who.access(pid, owner=True) as key:
                poll = server.start_poll(key, "첫 장면", options).structuredContent["polls"][0]
            with who.access(pid) as key:
                server.cast_vote(key, poll["id"], option)
        with slack_room.transaction() as con:
            invite = store.new_key(con, ids[0], "invite", "윤")
            con.execute("INSERT INTO slack_links VALUES (?,?,?,?)", (ids[0],"unused",a.channel,9900000000))
        self.assertTrue(slack_room.first_delivery("first"))
        snap = self.temp / "verified.sqlite3"
        recovery.copy_database(store.database_path(), snap)
        result = pg_admin.provision("jb_runtime", snap)
        self.assertEqual(result, pg_admin.provision("jb_runtime", snap, verify_only=True))
        self.assertEqual([result[k] for k in ("projects","channels","members")], [2,2,2])
        with self.assertRaises(ValueError):
            pg_admin.provision("jb_runtime", snap)
        self.switch(result)
        self.assertFalse(slack_room.first_delivery("first"))
        with self.assertRaises(ValueError):
            store.redeem(invite)
        for i, who in enumerate((a,b)):
            self.assertEqual(who.lookup()["project"], ids[i])
            with who.access(ids[i]) as key:
                self.assertEqual(store.view(key)["polls"][0]["my_vote"], options[i])
            with self.assertRaises(ValueError), who.access(ids[1-i], owner=True):
                self.fail("cross-channel access")
        with closing(store.db()) as con:
            with store.transaction(con):
                for table in ("projects", "credentials", "slack_rooms", "slack_members"):
                    self.assertEqual(con.execute(f"SELECT * FROM {table}").fetchall(), [])
                store.bind(con, project=ids[0])
                self.assertEqual(con.execute("SELECT id FROM projects").fetchall(), [{"id": ids[0]}])
                self.assertEqual(con.execute("UPDATE projects SET revision=0 WHERE id=?", (ids[1],)).rowcount, 0)
            with store.transaction(con):
                self.assertIsNone(con.execute("SELECT id FROM projects").fetchone())
        with patch.dict(os.environ, {"JOSEONBAE_STORE_ID": "wrong"}), self.assertRaises(RuntimeError):
            store.db()
        with patch.dict(os.environ, {"JOSEONBAE_PG_URL": os.environ["JOSEONBAE_PG_ADMIN_URL"]}), self.assertRaises(RuntimeError):
            store.db()
        # Restore a PostgreSQL archive into an independent DB. No host files or production credentials.
        archive = subprocess.check_output(["docker", "exec", self.cid, "pg_dump", "-U", "postgres",
                                           "--format=custom", "--schema=joseonbae", self.dbname])
        clone = self.dbname + "_restored"
        subprocess.run(["docker", "exec", self.cid, "createdb", "-U", "postgres", clone], check=True)
        subprocess.run(["docker", "exec", "-i", self.cid, "pg_restore", "-U", "postgres", "--exit-on-error",
                        "-d", clone], input=archive, check=True)
        with patch.dict(os.environ, {"JOSEONBAE_PG_URL": self.app + "/" + clone}):
            with a.access(ids[0]) as key:
                self.assertEqual(store.view(key)["polls"][0]["my_vote"], options[0])
            with self.assertRaises(ValueError), b.access(ids[0]):
                self.fail("restored cross-channel access")

    def test_concurrent_votes_and_rollback(self):
        from joseonbae import pg_admin, server
        self.switch(pg_admin.provision("jb_runtime"))
        with patch.dict(os.environ, {"JOSEONBAE_REQUIRE_EXISTING_DB": "1"}), self.assertRaises(RuntimeError):
            store.db()
        lead = self.actors[0]
        pid = lead.start("시연 영상")
        for who, alias in zip(self.actors, ["윤", "봄", "솔", "해"]):
            who.join(pid, alias)
        choices = ["업무 쏠림", "파일 혼선"]
        with lead.access(pid, owner=True) as owner:
            poll = server.start_poll(owner, "첫 장면", choices).structuredContent["polls"][0]
        gate = Barrier(4)
        def vote(i):
            with self.actors[i].access(pid) as key:
                gate.wait(timeout=12)
                server.cast_vote(key, poll["id"], choices[i % 2])
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(vote, range(4)))
        with lead.access(pid) as key:
            self.assertEqual(store.view(key)["polls"][0]["total"], 4)
            server.cast_vote(key, poll["id"], choices[1])
            with self.assertRaises(ValueError), store.room(key, write=True) as r:
                r.state["polls"] = []
                raise ValueError("abort")
            with store.room(key) as r:
                self.assertEqual(r.state["polls"][0]["votes"], {"윤":choices[1],"봄":choices[1],"솔":choices[0],"해":choices[1]})
        self.assertFalse(store.database_path().exists())

    def test_link_and_invitation_only_once(self):
        from joseonbae import pg_admin
        from joseonbae.workflow import Brief, Member
        self.switch(pg_admin.provision("jb_runtime"))
        owner = store.create(Brief(members=[Member(name="윤"), Member(name="솔")]))
        with store.room(owner, write=True) as r:
            first = store.new_key(r.con, r.pid, "invite", "윤")
            second = store.new_key(r.con, r.pid, "invite", "솔")
        old = slack_room.prepare_link(owner)
        live = slack_room.prepare_link(owner)
        who = self.actors[0]
        with self.assertRaises(ValueError):
            who.start(code=old["link_code"])
        pid = who.start(code=live["link_code"])
        self.assertEqual(who.join(pid, first), "윤")
        self.assertEqual(store.view(store.redeem(second))["actor"], "솔")
        for code in [first, second]:
            with self.assertRaises(ValueError):
                store.redeem(code)

    def test_pilot_install_channel_scope_replay_and_revocation(self):
        from urllib.parse import parse_qs, urlsplit
        from cryptography.fernet import Fernet
        from starlette.testclient import TestClient
        from slack_sdk.socket_mode.request import SocketModeRequest
        from joseonbae import pg_admin, server, slack_bot, slack_oauth, slack_socket
        self.switch(pg_admin.provision("jb_runtime"))
        client = TestClient(server.app, base_url="https://pilot.example.org", follow_redirects=False)
        self.addCleanup(client.close)
        self.assertEqual(client.get("/slack/install").status_code, 404)
        app, team, bot, user = "A55555555", "T77777777", "U77777777", "U88888888"
        self.enterContext(patch.dict(os.environ, {"JOSEONBAE_SLACK_OAUTH":"1",
            "SLACK_OAUTH_CONFIG":json.dumps({"app_id":app,"client_id":"11.22","client_secret":"dummy-client",
                                             "encryption_key":Fernet.generate_key().decode()}),
            "JOSEONBAE_PUBLIC_ORIGIN":"https://pilot.example.org", "JOSEONBAE_API_KEY":"dummy-mcp"}))
        self.assertEqual(client.post("/mcp").status_code, 401)
        with patch.dict(os.environ, {"JOSEONBAE_API_KEY":""}):
            self.assertEqual(client.get("/slack/install").status_code, 404)
            self.assertEqual(client.post("/mcp").status_code, 503)
        with patch.dict(os.environ, {"SLACK_OAUTH_CONFIG":"{}"}):
            self.assertEqual(client.get("/slack/install").status_code, 404)
        self.assertIn("채널 연결", slack_bot.access_guide())
        auth = self.enterContext(patch.object(slack_oauth.httpx, "post"))
        auth.return_value.json.return_value = {"ok":True, "app_id":app, "team":{"id":team},
                    "authed_user":{"id":user}, "bot_user_id":bot, "token_type":"bot", "access_token":"xoxb-test-team",
                    "scope":",".join(slack_oauth.SCOPES)}
        def authorize():
            redirect = client.get("/slack/install")
            self.assertEqual(redirect.status_code, 302)
            self.assertIn("HttpOnly", redirect.headers["set-cookie"])
            self.assertIn("Secure", redirect.headers["set-cookie"])
            dest = urlsplit(redirect.headers["location"])
            self.assertEqual(dest.hostname, "slack.com")
            self.assertNotIn("dummy-client", dest.query)
            state = parse_qs(dest.query)["state"][0]
            cookie = redirect.cookies[slack_oauth.COOKIE]
            params = {"state":state, "code":"synthetic"}
            callback = "/slack/oauth/callback"
            result = client.get(callback, params=params)
            self.assertEqual(result.status_code, 200, result.text)
            self.assertNotIn("xoxb", result.text)
            again = client.get(callback, params=params, headers={"cookie":slack_oauth.COOKIE+"="+cookie})
            self.assertEqual(again.status_code, 400)
        client.get("/slack/install")
        self.assertEqual(client.get("/slack/oauth/callback?state=" + "a"*43 + "&code=fake").status_code,400)
        auth.assert_not_called()
        authorize()
        auth.assert_called_once()
        with slack_room.transaction() as con:
            store.bind(con, team="T11111111")
            self.assertIsNone(con.execute("SELECT * FROM slack_installations").fetchone())
            store.bind(con, team=team)
            self.assertNotIn("xoxb", str(con.execute("SELECT * FROM slack_installations").fetchone()))
        socket = MagicMock()
        listener = slack_socket.Listener(server,"T11111111","C22222222","U99999999")
        web = self.enterContext(patch.object(slack_oauth,"WebClient")).return_value
        channel = "C22222222"
        who = slack_room.Identity(team,channel,user)
        actual = {"id":channel, "is_member":True, "is_shared":False}
        web.conversations_info.return_value = {"channel":actual}
        def emit(text="", actor=user, kind="app_mention", **extra):
            event = {"type":kind, "user":actor, "team":team, "channel":channel, "text":f"<@{bot}> {text}", **extra}
            payload = {"team_id":team, "api_app_id":app, "event_id":secrets.token_hex(8), "event":event}
            listener(socket,SocketModeRequest(type="events_api",envelope_id="stub",payload=payload))
        emit("시작 인가 전")
        emit("채널 연결",actor="U00000007")
        emit("시작 다른 사람")
        self.assertIsNone(who.lookup())
        emit("채널 연결")
        web.chat_postEphemeral.assert_called_once()
        actual["is_shared"] = True
        emit("시작 외부 공유 차단")
        self.assertIsNone(who.lookup())
        actual["is_shared"] = False
        emit("시작 별도 학교")
        self.assertIsNotNone(who.lookup())
        self.assertIsNone(self.actors[0].lookup())
        web.chat_postMessage.assert_called_once()
        socket.web_client.chat_postMessage.assert_not_called()
        self.assertIn("시범", slack_bot.consult({}, "일정 추천", (who, "practice")))
        auth.assert_called_once()
        emit("채널 해제")
        emit("시작 수신 중지")
        web.chat_postMessage.assert_called_once()
        emit(kind="tokens_revoked", tokens={"bot":[bot]})
        emit("채널 연결")
        self.assertEqual(web.chat_postEphemeral.call_count, 2)
        authorize()
        emit(kind="app_uninstalled")
        with slack_room.transaction() as con:
            store.bind(con, team=team)
            self.assertIsNone(con.execute("SELECT * FROM slack_installations").fetchone())
        self.assertIsNotNone(who.lookup())
