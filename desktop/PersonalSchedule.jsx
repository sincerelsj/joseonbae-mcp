import {useState} from "react";
import {importTeamEvent,newPersonalEvent,personalIcs,reminderRequest,restoreSchedule} from "./personalSchedule.js";

const kst = new Intl.DateTimeFormat("ko-KR",{timeZone:"Asia/Seoul",month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit",hour12:false});

export function PersonalSchedule({bridge}) {
  const [events,setEvents]=useState([]);
  const [title,setTitle]=useState(""), [time,setTime]=useState(""), [length,setLength]=useState("30");
  const [packet,setPacket]=useState(""), [status,setStatus]=useState("");
  async function run(fn, message) {
    try { await fn();setStatus(message); }
    catch(e) { setStatus(e instanceof SyntaxError?"JSON 내용을 다시 확인해 주세요.":e.message||"처리하지 못했어요."); }
  }
  function replace(id,props) { setEvents(events.map(e=>e.id===id?{...e,...props}:e)); }
  const ordered=[...events].sort((a,b)=>Date.parse(a.start)-Date.parse(b.start));
  return <details><summary>내 일정과 알림</summary>
    <p>팀 일정과 개인 작업을 한국 시간으로 모아 봐요. 화면을 닫기 전에 내 일정 파일을 받으세요.</p>
    {ordered.map(e=><div className="schedule-item" key={e.id}>
      <strong>{e.title}</strong><p>{e.source==="team"?"팀 일정":"개인 일정"} · {kst.format(new Date(e.start))} ~ {kst.format(new Date(e.end))}{e.status==="withdrawn"?" · 팀에서 변경 또는 취소":""}</p>
      {e.status==="confirmed"&&<label>알림<select value={e.remind} onChange={v=>replace(e.id,{remind:Number(v.target.value)})}>
        {[[0,"끄기"],[5,"5분 전"],[10,"10분 전"],[30,"30분 전"],[60,"1시간 전"],[1440,"하루 전"]].map(([v,t])=><option key={v} value={v}>{t}</option>)}
      </select></label>}
      {bridge.ask&&e.status==="confirmed"&&e.remind>0&&Date.parse(e.start)-e.remind*60000>Date.now()&&
        <button className="textbutton" onClick={()=>run(()=>bridge.ask(reminderRequest(e)),"현재 대화에 요청했어요. 앱이 보여 주는 등록 결과를 확인하세요.")}>내 AI에 알림 요청</button>}
      <button className="textbutton" onClick={()=>setEvents(events.filter(x=>x.id!==e.id))}>내 목록에서 빼기</button>
    </div>)}
    <details><summary>개인 일정 추가</summary>
      <label>할 일<input value={title} maxLength={90} onChange={e=>setTitle(e.target.value)}/></label>
      <label>개인 일정의 시작 (KST)<input type="datetime-local" value={time} onChange={e=>setTime(e.target.value)}/></label>
      <label>진행 시간(분)<input type="number" min="1" max="1440" value={length} onChange={e=>setLength(e.target.value)}/></label>
      <button disabled={!title.trim()||!time||events.length>=200} onClick={()=>run(()=>{
        const e=newPersonalEvent(title,time+":00+09:00",Number(length),10);
        setEvents([...events,e]);setTitle("");setTime("");
      },"내 목록에 추가했어요. 알림 시각을 확인하세요.")}>추가</button>
    </details>
    <details><summary>팀 일정 가져오기</summary>
      <label>Slack 일정의 ‘개인 메모리로 가져가기’에서 복사한 JSON<textarea rows={3} value={packet} onChange={e=>setPacket(e.target.value)} maxLength={4000}/></label>
      <button disabled={!packet.trim()} onClick={()=>run(()=>{const next=importTeamEvent(packet,events);
        if(next.length>200)throw Error("내 목록에는 200개까지 담을 수 있어요.");
        setEvents(next);setPacket("");
      },"팀 일정 상태를 반영했어요. 기존 캘린더 알림도 변경 사항을 확인하세요.")}>내 목록에 반영</button>
    </details>
    {bridge.saveFile&&events.length>0&&<div className="actions">
      <button onClick={()=>run(()=>bridge.saveFile("조선배-내-일정.json","application/json",
        JSON.stringify({schema:"joseonbae.personal-schedule.v1",events},null,2)),"내 일정 백업을 요청했어요.")}>내 일정 파일 받기</button>
      <button disabled={!events.some(e=>e.status==="confirmed")} onClick={()=>run(()=>bridge.saveFile("조선배-내-알림.ics","text/calendar",personalIcs(events)),
        "캘린더에서 ICS를 가져오고 기기 알림을 켜 주세요. 팀에서 취소된 기존 일정은 캘린더에서도 지워 주세요.")}>캘린더 알림 파일 받기</button>
    </div>}
    <label>내 일정 파일 다시 열기<input type="file" accept=".json,application/json" onChange={e=>{
      const f=e.target.files?.[0];e.target.value="";if(!f)return;
      if(events.length&&!window.confirm("현재 내 일정 목록을 이 파일로 바꿀까요?"))return;
      run(async()=>{if(f.size>180000)throw Error("180KB 이하의 내 일정 파일을 선택해 주세요.");
        setEvents(restoreSchedule(await f.text()));},"내 일정을 열었어요.");
    }}/></label>
    {status&&<p role="status">{status}</p>}
  </details>;
}
