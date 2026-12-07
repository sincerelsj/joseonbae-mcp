import asyncio
import base64
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
from zipfile import ZipFile

import httpx
from docx import Document
from icalendar import Calendar
from pptx import Presentation
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from joseonbae import notion, server as api, store, workspace
from joseonbae.references import extract_file, suggestions
from joseonbae.workflow import Brief, RolePreferences, Task, Window


def data(reply):
    return reply.structuredContent


def full(**changes):
    fields = dict(title="캠퍼스 다회용컵", purpose="학생들의 일회용컵 사용을 줄인다", start_date="2026-12-04",
                  due_date="2026-12-18", members=[{"name":"봄","role":"조사"},{"name":"달","role":"발표"}],
                  deliverables=["보고서","발표"], submission_format="LMS에 PDF 5쪽", presentation_minutes=8,
                  audience="수강생", reference_status="none")
    return Brief(**(fields | changes))


def setUpModule():
    from datetime import date
    unittest.enterModuleContext(patch("joseonbae.workflow.planning_today", return_value=date(2026, 12, 7)))


class ProjectTests(unittest.TestCase):
    def test_intake_allows_member_activity_and_keeps_conflicting_brief_edits_separate(self):
        key = data(api.create_project())["project_key"]
        before = data(api.get_project(key))
        api.add_idea(key, "요일별로 비교")
        with self.assertRaisesRegex(ValueError, "다른 변경"):
            api.update_brief(key, Brief(title="첫 제목"), before["revision"])
        saved = data(api.update_brief(key, Brief(title="첫 제목"), before["revision"], before["brief_version"]))
        self.assertIn("요일별로 비교", saved["ideas"])
        self.assertEqual(saved["brief"]["title"], "첫 제목")
        with self.assertRaisesRegex(ValueError, "다른 변경"):
            api.update_brief(key, Brief(title="다른 제목"), before["revision"], before["brief_version"])
        self.assertEqual(data(api.get_project(key))["brief"]["title"], "첫 제목")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, {"JOSEONBAE_DB": str(Path(tmp.name)/"test.sqlite3")})
        env.start()
        self.addCleanup(env.stop)

    def test_dates_keep_their_source_including_previously_stored_notices(self):
        k = store.create(Brief(due_date="2027-04-10"))
        notice = "기간: 2027.04.01 ~ 2027.04.30\n구두 발표일: 2027.04.09 / 제출 마감: 2027.04.16"
        ref = data(api.add_reference(k, "강의계획서", text=notice))["references"][0]
        dates = {"start_date": "2027-04-01", "presentation_date": "2027-04-09", "due_date": "2027-04-16"}
        self.assertEqual(ref["hints"], dates)
        self.assertEqual(suggestions("제출 마감: 2027년 4월 16일\n발표일: 2027-04-09\n기간: 2027.04.01 ~ 2027.04.30"), dates)
        with store.room(k, write=True) as room:
            old = room.state["references"][0]
            del old["hints_version"], old["date_candidates"]
            old["hints"] = {"due_date": "2027-04-09"}
        changed = data(api.add_reference(k, "수정 공지", text="제출 마감일: 2027-04-19"))
        self.assertEqual(changed["references"][0]["hints"], dates)
        self.assertEqual(api.read_reference(k, ref["id"])["suggested_fields"], dates)
        self.assertEqual(changed["date_conflicts"]["due_date"], {
            "current": "2027-04-10", "sources": {"2027-04-16": ["강의계획서"], "2027-04-19": ["수정 공지"]}})
        self.assertEqual(changed["brief"]["due_date"], "2027-04-10")
        chosen = data(api.update_brief(k, Brief(due_date="2027-04-19"), changed["revision"]))
        self.assertEqual(chosen["date_conflicts"]["due_date"]["current"], "2027-04-19")
        ambiguous = data(api.add_reference(k, "날짜 두 개", text="제출 마감: 2027.04.20 / 마감일: 2027.04.21"))["references"][-1]
        self.assertNotIn("due_date", ambiguous["hints"])
        self.assertEqual(ambiguous["date_candidates"]["due_date"], ["2027-04-20", "2027-04-21"])
        self.assertEqual(suggestions("시작일: 4월 1일, 제출 마감: 2027-02-30"), {})

    def test_intake_reuses_known_dates_and_explicit_oral_format(self):
        for missing, known, expected in [
            ("due_date", "start_date", "제출 마감일은 언제인가요?"),
            ("start_date", "due_date", "프로젝트 시작일은 언제인가요?")
        ]:
            k = store.create(full(**{missing: None}, deliverables=["PPT"]))
            view = store.view(k)
            self.assertTrue(view["brief"][known])
            self.assertEqual(view["intake"]["missing"], [{"key": "period", "prompt": expected}])
            self.assertTrue(view["presentation"])
        self.assertEqual(suggestions("제출물: PPT\n교양 수강생에게 8분 발표")["presentation_minutes"], 8)
        self.assertEqual(suggestions("제출물: 녹화 영상\n구두 발표: 없음\n영상 속 발표 시간: 8분")["presentation_required"], False)
        self.assertNotIn("presentation_minutes", suggestions("구두 발표 없음. 영상 속 발표 시간: 8분"))
        k = store.create(full(deliverables=["PPT"], presentation_required=False, presentation_date="2026-12-11"))
        draft = data(api.draft_plan(k))["draft"]
        self.assertFalse(draft["slides"])
        self.assertNotIn("presentation_date", draft)
        ics = data(api.export_project_folder(k, "read", "04-일정/팀일정.ics"))["text"]
        self.assertNotIn("구두 발표", ics)

    def test_prose_notice_keeps_separate_events_and_leaves_unclear_fields_open(self):
        text = ("2027년 3월 8일에는 심사위원 앞에서 5분 발표를 합니다. "
                "2027년 3월 10일까지 이메일로 DOCX 기획서 2장을 제출하세요.")
        self.assertEqual(suggestions(text), {
            "presentation_date": "2027-03-08", "due_date": "2027-03-10",
            "audience": "심사위원", "presentation_minutes": 5, "presentation_required": True,
            "submission_format": "이메일로 DOCX 기획서 2장",
        })
        self.assertEqual(suggestions("2027년 3월 8일까지 자료를 읽으세요. 다음 날 발표 자료를 제출하세요."), {})
        self.assertEqual(suggestions("2027년 3월 8일에는 발표 자료를 검토합니다. 구두 발표 없음."), {"presentation_required": False})
        self.assertNotIn("submission_format", suggestions("LMS에 PDF 보고서 4쪽과 PPTX 슬라이드를 제출하세요."))
        changed = suggestions(text + " 2027년 3월 11일까지 이메일로 DOCX 기획서 2장을 제출하세요.")
        self.assertNotIn("due_date", changed)

    def test_talk_before_and_after_submission_across_plan_and_calendar(self):
        for talk, rehearsal in [("2027-04-09", "2027-04-08"), ("2027-04-19", "2027-04-18")]:
            with self.subTest(talk=talk):
                k = store.create(full(start_date="2027-04-01", due_date="2027-04-16", presentation_date=talk,
                                      deliverables=["보고서", "발표 자료", "구두 발표"]))
                draft = data(api.draft_plan(k))["draft"]
                self.assertEqual(draft["presentation_date"], talk)
                self.assertEqual(sum(slide["seconds"] for slide in draft["slides"]), 480)
                due = {task["title"]: task["due"] for task in draft["tasks"]}
                self.assertEqual(due["발표 리허설과 예상 질문 정리"], rehearsal)
                self.assertEqual(due["제출 양식 대조 및 최종 제출"], "2027-04-16")
                self.assertLessEqual(due["발표 자료 초안 제작"], min(talk, "2027-04-16"))
                api.approve_plan(k, draft["id"])
                def exported(path):
                    return data(api.export_project_folder(k, "read", path))["text"]
                self.assertIn("구두 발표일 · " + talk, exported("05-발표/발표구성.md"))
                calendar = Calendar.from_ical(exported("04-일정/팀일정.ics"))
                events = {str(e["summary"]): e.decoded("dtstart").isoformat() for e in calendar.walk("VEVENT")}
                self.assertEqual(events["프로젝트 제출"], "2027-04-16")
                self.assertEqual(events["구두 발표"], talk)
                self.assertIn("구두 발표일 · " + talk, exported("01-과제자료/과제조건.md"))
                if talk > "2027-04-16":
                    action = Task(title="질문 답변 연습", owner="달", due="2027-04-18", output="답변 메모")
                    self.assertEqual(data(api.draft_plan(k, [action]))["draft"]["tasks"][0]["due"], "2027-04-18")
                with self.assertRaisesRegex(ValueError, "시작일"):
                    api.update_brief(k, Brief(presentation_date="2027-03-31"))

    def test_zero_minutes_and_opted_out_speakers_in_draft(self):
        k = store.create(full())
        members = {n: data(api.join_project(api.issue_invite(k, n)["invite_code"]))["project_key"] for n in ["봄", "달"]}
        api.set_role_preferences(members["달"], RolePreferences(preferred="발표", available_minutes=0))
        # 봄 has yet to state a time budget. Neither slide segments nor the cross-review fallback go to 달.
        draft = data(api.draft_plan(k))["draft"]
        self.assertEqual({t["owner"] for t in draft["tasks"]}, {"봄"})
        self.assertEqual({s["speaker"] for s in draft["slides"]}, {"봄"})
        api.set_role_preferences(members["봄"], RolePreferences(available_minutes=0))
        with self.assertRaisesRegex(ValueError, "0분"):
            api.draft_plan(k)
        self.assertIsNone(store.view(k)["plan"])
        api.set_role_preferences(members["봄"], RolePreferences(available_minutes=60, avoid="발표"))
        with self.assertRaisesRegex(ValueError, "발표자"):
            api.draft_plan(k)
        api.set_role_preferences(members["달"], RolePreferences(available_minutes=60, preferred="발표"))
        corrected = data(api.draft_plan(k))["draft"]
        self.assertEqual({s["speaker"] for s in corrected["slides"]}, {"달"})

    def test_changed_capacity_preserves_other_answers_and_reopens_personal_review(self):
        k = store.create(full(member_review_required=True))
        members = {n: data(api.join_project(api.issue_invite(k, n)["invite_code"]))["project_key"] for n in ["봄", "달"]}
        api.set_role_preferences(members["달"], RolePreferences(preferred="발표", strengths="디자인", available_minutes=60))
        draft_id = data(api.draft_plan(k))["draft"]["id"]
        for key in members.values():
            api.review_assignment(key, draft_id, "수락")
        changed = data(api.set_role_preferences(members["달"], RolePreferences(available_minutes=0)))
        self.assertEqual(changed["preferences"]["달"]["preferred"], "발표")
        self.assertEqual(changed["preferences"]["달"]["strengths"], "디자인")
        self.assertEqual(changed["preference_conflicts"], ["달"])
        self.assertNotIn("달", changed["draft"]["reviews"])
        self.assertEqual(changed["draft"]["reviews"]["봄"]["decision"], "수락")
        with self.assertRaisesRegex(ValueError, "달"):
            api.approve_plan(k, draft_id)
        self.assertIsNone(store.view(k)["plan"])
        api.review_assignment(members["달"], draft_id, "조정 요청", "발표를 가능한 팀원에게 부탁해요.")
        replacement = data(api.draft_plan(k))["draft"]
        self.assertNotEqual(replacement["id"], draft_id)
        self.assertFalse(any(s["speaker"] == "달" for s in replacement["slides"]))
        api.review_assignment(members["봄"], replacement["id"], "수락")
        approved = data(api.approve_plan(k, replacement["id"]))
        self.assertEqual(approved["plan"]["id"], replacement["id"])

    def test_no_reference_missing_once_then_presentation_and_approval(self):
        v = data(api.create_project()); k = v["project_key"]
        self.assertEqual(v["intake"]["next"]["key"], "references")
        v = data(api.update_brief(k, Brief(reference_status="none"), 0))
        self.assertEqual(v["intake"]["next"]["key"], "members")
        with self.assertRaises(ValueError): api.draft_plan(k)
        with self.assertRaises(ValueError): api.update_brief(k, Brief(title="오래된 편집"), 0)
        api.update_brief(k, full())
        draft = data(api.draft_plan(k))["draft"]
        self.assertEqual(sum(s["seconds"] for s in draft["slides"]), 480)
        self.assertEqual({t["owner"] for t in draft["tasks"]}, {"봄","달"})
        with self.assertRaises(ValueError): api.approve_plan(k, "이전 버전")
        v = data(api.approve_plan(k, draft["id"]))
        self.assertIsNone(v["draft"])
        self.assertEqual(v["revision"], data(api.approve_plan(k, draft["id"]))["revision"])
        api.set_task_status(k, draft["id"], "1", "완료")
        api.update_brief(k, Brief(submission_format="슬라이드도 LMS에 제출"))
        self.assertTrue(store.view(k)["plan_outdated"])
        new = data(api.draft_plan(k))["draft"]
        self.assertNotEqual(draft["id"], new["id"])
        approved = data(api.approve_plan(k, new["id"]))
        self.assertEqual(approved["plan"]["tasks"][0]["status"], "완료")
        with self.assertRaises(ValueError): api.set_task_status(k, draft["id"], "1", "대기")

    def test_submission_only_and_ambiguous_slides(self):
        k=store.create(full(deliverables=["PPT"], presentation_minutes=None))
        self.assertEqual(store.view(k)["intake"]["next"]["key"], "presentation_required")
        for kind in ["발표자료","발표용 PPT","presentation slides"]:
            ambiguous=store.create(full(deliverables=[kind],presentation_minutes=None))
            self.assertEqual(store.view(ambiguous)["intake"]["next"]["key"],"presentation_required")
        no_oral=store.create(full(deliverables=["발표 자료"],submission_format="PDF 제출, 구두 발표는 없음"))
        self.assertFalse(data(api.draft_plan(no_oral))["draft"]["slides"])
        api.update_brief(k, Brief(presentation_required=False))
        draft=data(api.draft_plan(k))["draft"]
        self.assertFalse(draft["slides"])
        self.assertFalse(any("리허설" in t["title"] for t in draft["tasks"]))
        k2=store.create(full(presentation_minutes=None))
        self.assertTrue(data(api.draft_plan(k2))["draft"]["timing_assumed"])

    def test_documents_hints_require_confirmation_and_duplicates(self):
        note="과제명: 캠퍼스 연구\n기간: 2026.12.04 ~ 2026.12.18\n제출물: 보고서, 발표\n제출 양식: PDF 5쪽\n발표 시간: 8분"
        k=store.create(); doc=Document(); doc.add_paragraph(note); buf=io.BytesIO(); doc.save(buf)
        encoded=base64.b64encode(buf.getvalue()).decode()
        v=data(api.add_reference(k,"과제.docx",file_base64=encoded))
        ref=v["references"][0]; self.assertNotIn("title",v["brief"])
        self.assertEqual((ref["hints"]["due_date"],ref["hints"]["presentation_minutes"]), ("2026-12-18",8))
        self.assertEqual(len(data(api.add_reference(k,"같은 공지",text=note))["references"]),1)
        api.update_brief(k,Brief(**ref["hints"]))
        self.assertEqual(store.view(k)["intake"]["next"]["key"],"members")
        self.assertIn("캠퍼스",api.read_reference(k,ref["id"])["source_text"])
        v=data(api.add_reference(k,"링크",url="https://example.org/class"))
        self.assertTrue(api.read_reference(k,v["references"][-1]["id"])["link_only"])
        for ext in ("pptx","hwpx","pdf","txt","md"):
            buf=io.BytesIO()
            if ext=="pptx":
                pres=Presentation(); pres.slides.add_slide(pres.slide_layouts[0]).shapes.title.text="test reference"; pres.save(buf)
            elif ext=="hwpx":
                with ZipFile(buf,"w") as archive: archive.writestr("Contents/section0.xml",'<doc xmlns:h="urn:example"><h:t>test reference</h:t></doc>')
            elif ext=="pdf":
                pdf=PdfWriter(); page=pdf.add_blank_page(width=300,height=300)
                font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
                page[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):font})})
                stream=DecodedStreamObject(); stream.set_data(b"BT /F1 12 Tf 20 200 Td (test reference) Tj ET")
                page[NameObject("/Contents")]=pdf._add_object(stream); pdf.write(buf)
            else: buf.write(b"test reference")
            self.assertIn("test reference",extract_file("f."+ext,base64.b64encode(buf.getvalue()).decode()))

    def test_members_votes_availability_and_team_isolation(self):
        k=store.create(full()); keys={}
        for n in ["봄","달"]:
            invite=api.issue_invite(k,n)["invite_code"]
            keys[n]=data(api.join_project(invite))["project_key"]
            with self.assertRaises(ValueError): api.join_project(invite)
        other=store.create(full()); foreign=data(api.start_poll(other,"다른 팀",["A","B"]))["polls"][0]["id"]
        with self.assertRaises(ValueError): api.cast_vote(keys["봄"],foreign,"A")
        with self.assertRaises(ValueError): api.update_brief(keys["봄"],Brief(title="권한 없음"))
        poll=data(api.start_poll(k,"주제",["A","B"]))["polls"][0]["id"]
        with self.assertRaises(ValueError): api.cast_vote(k,poll,"A")
        api.cast_vote(keys["봄"],poll,"A"); api.cast_vote(keys["봄"],poll,"B"); api.cast_vote(keys["달"],poll,"A")
        with self.assertRaises(ValueError): api.finalize_poll(k,poll)
        v=data(api.finalize_poll(k,poll,"B"))
        self.assertEqual((v["topic"],v["polls"][0]["total"]),("B",2))
        with self.assertRaises(ValueError): api.cast_vote(keys["봄"],poll,"A")
        election=data(api.start_poll(k,"조장 추천",["봄","달"],"조장"))["polls"][-1]["id"]
        api.cast_vote(keys["봄"],election,"달"); api.finalize_poll(k,election)
        with self.assertRaises(ValueError): api.accept_leadership(keys["봄"],election)
        self.assertEqual(data(api.accept_leadership(keys["달"],election))["brief"]["leader"],"달")
        for n,a,b in [("봄","10:00","11:30"),("달","10:30","12:00")]:
            api.set_availability(keys[n],[Window(start="2026-12-10T"+a+"+09:00",end="2026-12-10T"+b+"+09:00")])
        slot=api.find_meeting_slots(k,60)["slots"][0]
        self.assertEqual(slot["start"],"2026-12-10T10:30:00+09:00")
        self.assertEqual(api.find_meeting_slots(k,65)["slots"],[])

    def test_minutes_evidence_and_explicit_plan_revision(self):
        k=store.create(full()); first=data(api.draft_plan(k))["draft"]; api.approve_plan(k,first["id"])
        action=Task(title="설문 검토",owner="봄",due="2026-12-10",output="설문")
        v=data(api.record_meeting(k,"설문 문항 논의",["3문항으로 진행"],[action]))
        self.assertEqual(len(v["draft"]["tasks"]),len(first["tasks"])+1)
        self.assertEqual(v["plan"]["id"],first["id"])
        api.record_meeting(k,"설문 문항 논의",["3문항으로 진행"],[action])
        self.assertEqual(len(store.view(k)["minutes"]),1)
        item=data(api.record_deliverable(k,"보고서","https://example.org/final"))["checklist"]["items"][0]
        self.assertEqual(item["evidence"],"https://example.org/final")

    def test_upstream_drive_and_calendar_contract(self):
        k=store.create(full()); pid=store.view(k)["project_id"]
        env={"GOOGLE_TEAM_PROJECT":pid,"GOOGLE_TEAM_CALENDAR":"team-calendar","GOOGLE_MCP_ACCESS_TOKEN":"fake-for-test"}
        with patch.dict(os.environ,env), patch.object(workspace,"remote_tool",new_callable=AsyncMock) as remote:
            remote.return_value={"fileContent":"목적: 음식물 쓰레기 줄이기"}
            asyncio.run(workspace.import_drive(k,"demoFile42","수업 자료"))
            remote.assert_awaited_once_with(workspace.DRIVE,"read_file_content",{"fileId":"demoFile42","includeComments":False})
            self.assertIn("음식물",store.view(k)["references"][0]["excerpt"])
            with self.assertRaises(ValueError): asyncio.run(workspace.import_drive(store.create(full()),"demoFile42","다른 팀"))
            window=Window(start="2026-12-08T15:00:00+09:00",end="2026-12-08T16:00:00+09:00")
            for name in ["봄","달"]:
                member=data(api.join_project(api.issue_invite(k,name)["invite_code"]))["project_key"]
                api.set_availability(member,[window])
            remote.reset_mock(); remote.return_value={"id":"event1","htmlLink":"https://calendar.google.com/event?eid=demo"}
            asyncio.run(workspace.book(k,window.start,30)); asyncio.run(workspace.book(k,window.start,30))
            self.assertEqual(remote.await_count,1)
            self.assertEqual(remote.await_args.args[:2],(workspace.CALENDAR,"create_event"))
            self.assertEqual(store.view(k)["bookings"][0]["status"],"confirmed")

    def test_calendar_reconciles_lost_create_reply(self):
        k=store.create(full())
        window=Window(start="2027-01-09T15:00:00+09:00",end="2027-01-09T16:00:00+09:00")
        for name in ["봄","달"]:
            member=data(api.join_project(api.issue_invite(k,name)["invite_code"]))["project_key"]
            api.set_availability(member,[window])
        env={"GOOGLE_TEAM_PROJECT":store.view(k)["project_id"],"GOOGLE_TEAM_CALENDAR":"test","GOOGLE_MCP_ACCESS_TOKEN":"test"}
        with patch.dict(os.environ,env), patch.object(workspace,"remote_tool",new_callable=AsyncMock) as remote:
            remote.side_effect=ValueError("응답이 끊어졌습니다.")
            with self.assertRaises(ValueError): asyncio.run(workspace.book(k,window.start,30))
            description=remote.await_args.args[2]["description"]
            self.assertEqual(store.view(k)["bookings"][0]["status"],"needs_review")
            remote.reset_mock(); remote.side_effect=None
            remote.return_value={"events":[]}
            with self.assertRaises(ValueError): asyncio.run(workspace.book(k,window.start,30))
            remote.return_value={"events":[{"description":description,"id":"existing","htmlLink":"https://calendar.google.com/event?eid=existing"}]}
            asyncio.run(workspace.book(k,window.start,30,True))
            self.assertEqual([call.args[1] for call in remote.await_args_list],["list_events","list_events"])
            self.assertTrue(all(call.args[2]["startTime"]=="2027-01-09T15:00:00" for call in remote.await_args_list))
            self.assertEqual(store.view(k)["bookings"][0]["status"],"confirmed")

    def test_notion_approved_version_and_lost_reply(self):
        k=store.create(full()); draft=data(api.draft_plan(k))["draft"]
        api.approve_plan(k,draft["id"])
        title=[]; requests=[]
        def respond(request):
            requests.append(request.method)
            if request.method == "GET":
                existing=[{"id":"saved-page","child_page":{"title":title[0]}}] if title else []
                return httpx.Response(200,json={"results":existing})
            import json
            body=json.loads(request.content)
            self.assertTrue(any(x["type"]=="to_do" for x in body["children"]))
            title.append(body["properties"]["title"]["title"][0]["text"]["content"])
            raise httpx.ReadTimeout("응답이 중단되었습니다.")
        real_client=httpx.Client
        def client(**kwargs):
            return real_client(transport=httpx.MockTransport(respond),**kwargs)
        env={"NOTION_TEAM_PROJECT":store.view(k)["project_id"],"NOTION_TOKEN":"test","NOTION_PARENT_ID":"parent"}
        with patch.dict(os.environ,env),patch.object(notion.httpx,"Client",side_effect=client):
            with self.assertRaises(ValueError): notion.publish(k,"다른 버전")
            with self.assertRaises(ValueError): notion.publish(k,draft["id"])
            self.assertTrue(store.view(k)["notion_needs_review"])
            notion.publish(k,draft["id"]); notion.publish(k,draft["id"])
            self.assertEqual(requests,["GET","POST","GET"])
            self.assertEqual(store.view(k)["notion_url"],"https://www.notion.so/savedpage")
