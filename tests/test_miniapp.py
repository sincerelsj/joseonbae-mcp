import asyncio
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from jsonschema import Draft202012Validator
from starlette.testclient import TestClient

from joseonbae import miniapp_api, miniapp_demo, recovery, server, slack_room, slack_socket, store, team_access


class Miniapp(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"JOSEONBAE_STORAGE":"sqlite","JOSEONBAE_DB":str(self.folder/"team.sqlite3"),
                                                 "JOSEONBAE_REQUIRE_EXISTING_DB":""}))
        self.owner = miniapp_demo.seed()
        self.web = TestClient(server.app)
        self.base = "/api/v1/teams/"

    def issue(self, member="윤", scope="contribute", owner=None):
        with store.room(owner or self.owner, write=True) as r:
            return team_access.issue(r, member, scope)

    def exchange(self, item):
        return self.web.post(self.base+item["team_code"]+"/connections",
                             json={"pairing_code":item["pairing_code"],"app_name":"팀플 보드"})

    def connect(self, member="윤", scope="contribute"):
        item = self.issue(member, scope)
        response = self.exchange(item)
        self.assertEqual(response.status_code,201,response.text)
        return self.base+item["team_code"], {"Authorization":"Bearer "+response.json()["access_token"]}

    def test_independent_members_same_database_scope_and_conflicts(self):
        path, yun = self.connect()
        _, summer = self.connect("여름")
        _, viewer = self.connect("해솔","read")
        snapshot = self.web.get(path,headers=yun).json()
        task = next(t for t in snapshot["tasks"] if t["mine"])
        change = {"expected_revision":snapshot["revision"],"plan_id":snapshot["plan_id"],"status":"진행 중"}
        taskpath = path+"/tasks/"+task["id"]
        self.assertEqual(self.web.patch(taskpath,json=change,headers=summer).status_code,403)
        self.assertEqual(self.web.patch(taskpath,json=change,headers=viewer).status_code,403)
        self.assertEqual(self.web.patch(taskpath,json=change,headers=yun).status_code,200)
        self.assertEqual(self.web.patch(taskpath,json=change,headers=yun).status_code,409)
        s = self.web.get(path,headers=summer).json()
        self.assertEqual(next(t["status"] for t in s["tasks"] if t["id"]==task["id"]),"진행 중")
        body = {"basis":s["basis"],"task_id":task["id"],"version":0,"expected_revision":s["revision"],"summary":"원화 여섯 컷 완성"}
        self.assertEqual(self.web.post(path+"/updates",headers=yun,json=body).status_code,200)
        updated=self.web.get(path,headers=viewer).json()
        self.assertEqual(next(t["summary"] for t in updated["tasks"] if t["id"]==task["id"]),body["summary"])
        self.assertIn(body["summary"],server.read_team_context(self.owner)["prompt"])
        self.assertTrue(self.web.post(path+"/ideas",headers=summer,json={"idea":"새 장면","expected_revision":updated["revision"]}).is_success)
        server.add_idea(self.owner,"팀방에서 추가한 장면")
        self.assertIn("팀방에서 추가한 장면", self.web.get(path,headers=yun).json()["ideas"])
        self.assertEqual(self.web.delete(path+"/connections/current",headers=viewer).status_code,200)
        self.assertEqual(self.web.get(path,headers=viewer).status_code,401)

    def test_availability_updates_canonical_schedule_but_only_returns_my_windows(self):
        window={"start":"2030-02-01T18:00:00+09:00","end":"2030-02-01T20:00:00+09:00"}
        for name in ("윤","여름","하늘","해솔"):
            path,auth=self.connect(name)
            state=self.web.get(path,headers=auth).json()
            self.assertEqual(state["availability"]["mine"],[])
            response=self.web.put(path+"/availability",json={"expected_revision":state["revision"],"windows":[window]},headers=auth)
            self.assertEqual(response.status_code,200,response.text)
        merged=self.web.get(path,headers=auth).json()["availability"]
        self.assertEqual(merged["pending"],0)
        self.assertEqual(merged["candidates"],server.find_meeting_slots(self.owner)["slots"])
        self.assertEqual(len(merged["candidates"]),1)
        from datetime import datetime
        asyncio.run(server.confirm_team_meeting(self.owner,datetime.fromisoformat(window["start"])))
        sessions=self.web.get(path,headers=auth).json()["agenda"]["sessions"]
        self.assertTrue(any(s["start"]==window["start"] and s["status"]=="확정" for s in sessions))

    def test_one_time_and_project_boundary_and_reissue(self):
        other = miniapp_demo.seed()
        first = self.issue()
        ticket = self.issue()
        foreign = self.issue(owner=other)
        self.assertNotEqual(foreign["team_code"],ticket["team_code"])
        self.assertEqual(self.exchange(first).status_code,401)
        self.assertEqual(self.exchange({**ticket,"team_code":foreign["team_code"]}).status_code,401)
        with ThreadPoolExecutor(2) as pool:
            responses=list(pool.map(self.exchange,[ticket,ticket]))
        self.assertEqual(sorted(r.status_code for r in responses),[201,401])
        grant=next(r.json() for r in responses if r.status_code==201)
        auth={"Authorization":"Bearer "+grant["access_token"]}
        self.assertEqual(self.web.get(self.base+foreign["team_code"],headers=auth).status_code,401)
        self.assertEqual(self.web.get(self.base+ticket["team_code"]).status_code,401)
        self.assertEqual(self.web.get(self.base+ticket["team_code"],headers={"Authorization":"Bearer "+self.owner}).status_code,401)
        with store.room(self.owner) as r:
            self.assertNotIn(ticket["pairing_code"],json.dumps(r.state))
            self.assertNotIn(grant["access_token"],json.dumps(r.state))
        self.assertFalse("miniapp" in store.view(self.owner))
        with self.assertRaises(ValueError):
            store.view(grant["access_token"])
        with patch.object(team_access.time,"time",return_value=grant["expires_at"]+1):
            self.assertEqual(self.web.get(self.base+ticket["team_code"],headers=auth).status_code,401)
        fresh=self.issue()
        with patch.object(team_access.time,"time",return_value=fresh["expires_at"]+1):
            self.assertEqual(self.exchange(fresh).status_code,401)

    def test_rotate_pause_revoke_roster_removal_and_recovery(self):
        path, auth = self.connect()
        ticket=self.issue()
        with store.room(self.owner, write=True) as r:
            new=team_access.manage(r,"rotate")
        self.assertNotEqual(path,self.base+new["team_code"])
        self.assertEqual(self.web.get(path,headers=auth).status_code,401)
        self.assertEqual(self.exchange({**ticket,"team_code":new["team_code"]}).status_code,401)
        path, auth=self.connect()
        with store.room(self.owner,write=True) as r:
            team_access.manage(r,"pause")
        self.assertEqual(self.web.get(path,headers=auth).status_code,401)
        with store.room(self.owner,write=True) as r:
            team_access.manage(r,"resume")
        self.assertEqual(self.web.get(path,headers=auth).status_code,401)
        path, auth=self.connect()
        with store.room(self.owner,write=True) as r:
            yun=next(x for x in r.state["brief"]["members"] if x["name"]=="윤")
            r.state["brief"]["members"].remove(yun)
        with store.room(self.owner,write=True) as r:
            r.state["brief"]["members"].append(yun)
        self.assertEqual(self.web.get(path,headers=auth).status_code,401)
        path, auth=self.connect()
        ticket=self.issue()
        restored=self.folder/"restored.sqlite3"
        recovery.copy_database(store.database_path(),restored,restore=True)
        with patch.dict(os.environ,{"JOSEONBAE_DB":str(restored)}):
            self.assertEqual(self.web.get(path,headers=auth).status_code,401)
            self.assertEqual(self.exchange(ticket).status_code,401)
            with store.room(self.owner) as r:
                self.assertEqual(team_access.public_info(r.pid,r.state)["team_code"],ticket["team_code"])
        self.assertEqual(self.web.get(path,headers=auth).status_code,200)

    def test_management_member_identity_widget_secret_and_contract(self):
        member=store.redeem(server.issue_invite(self.owner,"윤")["invite_code"])
        with self.assertRaises(ValueError):
            server.issue_personal_connection(member,"여름")
        with self.assertRaises(ValueError):
            server.manage_personal_connections(member,"rotate")
        result=asyncio.run(server.mcp.call_tool("issue_personal_connection",{"project_key":member}))
        packet=result.meta["personal_connection"]
        self.assertNotIn(packet["pairing_code"],str(result.content))
        self.assertFalse(result.structuredContent)
        grant=self.exchange(packet).json()
        otherpath, other=self.connect("여름")
        listing=server.list_personal_connections(member)
        self.assertEqual([d["member"] for d in listing["connections"]],["윤"])
        others=server.list_personal_connections(self.owner)["connections"]
        with self.assertRaises(ValueError):
            server.manage_personal_connections(member,"revoke",next(d["id"] for d in others if d["member"]=="여름"))
        server.manage_personal_connections(member,"revoke",grant["id"])
        self.assertEqual(self.web.get(otherpath,headers=other).status_code,200)
        spec=self.web.get("/miniapp/openapi.json").json()
        self.assertEqual(spec,miniapp_api.specification())
        for op, obj, route, method, status in [
            ("getTeam",self.web.get(otherpath,headers=other).json(),"/teams/{team_code}","get","200"),
            ("pair",grant,"/teams/{team_code}/connections","post","201")]:
            endpoint=spec["paths"][route][method]
            self.assertEqual(op,endpoint["operationId"])
            schema=endpoint["responses"][status]["content"]["application/json"]["schema"]["$ref"].split("/")[-1]
            Draft202012Validator(spec["components"]["schemas"][schema]).validate(obj)
        with ZipFile(BytesIO(self.web.get("/miniapp/starter.zip").content)) as bundle:
            self.assertEqual(json.loads(bundle.read("openapi.json")),spec)
            self.assertIn("client.js",bundle.namelist())
        self.assertEqual(self.web.get("/demo/members").status_code,404)
        cors=self.web.options(otherpath,headers={"Origin":"https://app.example","Access-Control-Request-Method":"PATCH",
            "Access-Control-Request-Headers":"Authorization,Content-Type"})
        self.assertEqual(cors.headers.get("access-control-allow-origin"),"*")
        self.assertNotIn("access-control-allow-credentials",cors.headers)
        self.assertEqual(self.web.post(otherpath+"/ideas",headers=other,json={"idea":"장면","expected_revision":0,"member":"윤"}).status_code,422)

    def test_slack_identity_and_ephemeral_pairing(self):
        team, channel = "T10000001","C10000001"
        one=slack_room.Identity(team,channel,"U10000001")
        two=slack_room.Identity(team,channel,"U10000002")
        pid=one.start("Slack 팀")
        one.join(pid,"윤");two.join(pid,"여름")
        listener=slack_socket.Listener(server,team,channel,"B10000001")
        card,private=listener.respond(None,two,None,"mention",[],{"value":"개인 메모리 연결"})
        self.assertTrue(private)
        btn=next(b for block in card["blocks"] for b in block.get("elements",[]) if b["text"]["text"]=="내 개인 연결 코드")
        secret,private=listener.respond(None,two,None,"minilink",json.loads(btn["value"]),None)
        self.assertTrue(private)
        fields=secret["blocks"][1]["text"]["text"].splitlines()
        grant=self.exchange({"team_code":fields[1],"pairing_code":fields[-1]}).json()
        self.assertEqual(grant["member"],"여름")
        self.assertNotIn(fields[-1],secret["text"])
        with self.assertRaises(ValueError):
            listener.respond(None,two,None,"minilink",[pid,"pause",fields[1]],None)
        card,private=listener.respond(None,one,None,"mention",[],{"value":"팀 코드"})
        self.assertIn(grant["id"],str(card))
        listener.respond(None,one,None,"minilink",[pid,"revoke",grant["id"]],None)
        self.assertEqual(self.web.get(self.base+fields[1],headers={"Authorization":"Bearer "+grant["access_token"]}).status_code,401)

    def test_slack_role_handle_follows_verified_member_across_apps(self):
        from unittest.mock import Mock
        team, channel = "T10000001", "C10000001"
        one = slack_room.Identity(team, channel, "U10000001")
        two = slack_room.Identity(team, channel, "U10000002")
        pid = one.start("영상팀")
        one.join(pid, "민지")
        two.join(pid, "준")
        listener = slack_socket.Listener(server, team, channel, "B10000001")
        def submit(who, handle):
            return listener.respond(None, who, None, "prefs", [pid],
                                    {"strengths": "편집", "preferred": "자막", "member_handle": handle})
        card, private = submit(one, "Minji_Edit")
        self.assertTrue(private)
        self.assertIn("개인 메모리 연결", str(card))
        with self.assertRaisesRegex(ValueError, "이미 사용하는"):
            submit(two, "minji_edit")
        web = Mock()
        listener.respond(web, one, "trigger", "prefs", [pid], None)
        field = next(b for b in web.views_open.call_args.kwargs["view"]["blocks"] if b["block_id"] == "member_handle")
        self.assertTrue(field["optional"])
        self.assertEqual(field["element"]["initial_value"], "Minji_Edit")
        grants = []
        for app in ("Claude", "GPT"):
            with one.access(pid) as key, store.room(key, write=True) as room:
                packet = team_access.issue(room)
            base = self.base + packet["team_code"]
            response = self.web.post(base+"/connections", json={"app_name": app, "pairing_code": packet["pairing_code"]})
            self.assertEqual(response.status_code, 201)
            grants.append(response.json())
        self.assertEqual(grants[0]["member_id"], grants[1]["member_id"])
        self.assertNotEqual(grants[0]["access_token"], grants[1]["access_token"])
        submit(one, "자막담당")
        for grant in grants:
            result = self.web.get(base, headers={"Authorization": "Bearer "+grant["access_token"]}).json()
            self.assertEqual((result["me"], result["member_handle"], result["member_id"]),
                             ("민지", "자막담당", grant["member_id"]))
