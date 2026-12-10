import test from "node:test";
import assert from "node:assert/strict";
import {importTeamEvent,newPersonalEvent,personalIcs,reminderRequest,restoreSchedule} from "../desktop/personalSchedule.js";

const team={schema:"joseonbae.team-event.v1",id:"a123456789abcd-abcde1234567",revision:8,title:"원화 검토",
  start:"2030-02-01T14:00:00+09:00",end:"2030-02-01T14:30:00+09:00",status:"confirmed"};
test("team updates, withdrawals and the student's own reminders survive a file round trip",()=>{
  const own=newPersonalEvent("내레이션 녹음","2030-02-01T10:00:00+09:00",20,5);
  const items=importTeamEvent(JSON.stringify(team),[own]);
  const saved=restoreSchedule(JSON.stringify({schema:"joseonbae.personal-schedule.v1",events:items}));
  assert.deepEqual(saved,items);
  const ics=personalIcs(saved);
  assert.equal((ics.match(/BEGIN:VEVENT/g)||[]).length,2);
  assert.match(ics,/20300201T050000Z/);
  assert.match(ics,/BEGIN:VALARM/);
  const later={...team,revision:9,status:"withdrawn"};
  const latest=importTeamEvent(JSON.stringify(later),items);
  assert.equal(latest.length,2);
  assert.equal((personalIcs(latest).match(/BEGIN:VEVENT/g)||[]).length,1);
  assert.throws(()=>importTeamEvent(JSON.stringify(team),latest));
  assert.match(reminderRequest(items[1],Date.parse("2029-01-01T00:00:00Z")),/13:50/);
  assert.throws(()=>reminderRequest(latest[1]));
});
test("invalid inputs and unwanted payload fields cannot become calendar data",()=>{
  assert.throws(()=>importTeamEvent(JSON.stringify({...team,start:"언젠가"}),[]));
  assert.throws(()=>importTeamEvent(JSON.stringify({...team,id:"another"}),[]));
  assert.throws(()=>restoreSchedule(JSON.stringify({events:[]})));
  const [event]=importTeamEvent(JSON.stringify({...team,privateNote:"수업",token:"fake"}),[]);
  assert.equal(event.privateNote,undefined);
  assert.doesNotMatch(personalIcs([{...event,remind:0}]),/BEGIN:VALARM/);
});
