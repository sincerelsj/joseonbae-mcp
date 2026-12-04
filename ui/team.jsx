import { useState } from "react";
import { meetingCalendar } from "./calendar.js";

function RoleSurvey({v, call}) {
  const saved = v.preferences?.[v.actor] || {};
  const [form, setForm] = useState({
    strengths: saved.strengths || "", preferred: saved.preferred || "", avoid: saved.avoid || "",
    available_minutes: saved.available_minutes ?? ""
  });
  function edit(field, value) {
    setForm(previous => ({...previous, [field]: value}));
  }
  async function submit(event) {
    event.preventDefault();
    await call("set_role_preferences", {preferences: {
      ...form, available_minutes: form.available_minutes === "" ? null : Number(form.available_minutes)
    }});
  }
  return <section className="card stack"><h2>역할 설문</h2>
    {v.access === "member" && <form onSubmit={submit} className="stack">
      <p>팀과 공유할 항목만 적어 주세요.</p>
      {[["strengths","잘해 본 일"],["preferred","이번에 맡고 싶은 일"],["avoid","부담스러운 업무"]].map(([key,label]) =>
        <label key={key}>{label}<input maxLength="400" value={form[key]} onChange={e=>edit(key,e.target.value)}/></label>)}
      <label>프로젝트 전체 가용 시간(분)<input type="number" min="0" step="1" value={form.available_minutes}
        onChange={e=>edit("available_minutes",e.target.value)}/></label>
      <button>내 설문 공유</button></form>}
    {Object.entries(v.preferences || {}).map(([name,p]) => <div key={name}><strong>{name}</strong>
      <p>강점 {p.strengths || "미입력"} · 희망 {p.preferred || "미입력"} · 부담 {p.avoid || "미입력"}</p>
      {p.available_minutes != null && <small>가용 {p.available_minutes}분</small>}</div>)}
    {v.access === "owner" && !Object.keys(v.preferences || {}).length && <p>팀원이 각자의 참여 코드로 들어와 작성할 수 있습니다.</p>}
  </section>;
}

export function MemberInvites({members,call}) {
  const [member,setMember]=useState(""),[invite,setInvite]=useState("");
  if(!members.length) return <p>프로젝트에 팀원 이름을 먼저 등록해 주세요.</p>;
  const selected=members.includes(member) ? member : members[0];
  return <div className="stack"><label>참여할 팀원<select value={selected} onChange={e=>{setMember(e.target.value);setInvite("");}}>
    {members.map(n=><option key={n}>{n}</option>)}</select></label>
    <button onClick={async()=>{const result=await call("issue_invite",{member:selected});if(result)setInvite(result.invite_code);}}>
      1회용 참여 코드 발급</button>
    {invite&&<label>해당 팀원에게 전달할 코드<input readOnly value={invite} onFocus={e=>e.target.select()}/></label>}</div>;
}

export function Team({v,call,saveFile}) {
  const own=v.access==="owner", members=v.brief.members.map(m=>m.name);
  const [idea,setIdea]=useState(""),[title,setTitle]=useState(""),[options,setOptions]=useState(""),[kind,setKind]=useState("주제"),
    [tie,setTie]=useState({}),[from,setFrom]=useState(""),[to,setTo]=useState(""),[notes,setNotes]=useState(""),[decisions,setDecisions]=useState("");
  const [pollDue,setPollDue] = useState(""), [extensions,setExtensions] = useState({});
  return <div className="columns"><div className="stack"><section className="card stack"><h2>아이디어와 투표</h2>
    {v.topic&&<div className="suggest">합의한 주제 · <strong>{v.topic}</strong></div>}
    {v.ideas.length>0&&<ul className="plain">{v.ideas.map(x=><li key={x}>{x}</li>)}</ul>}
    <form className="inlineform" onSubmit={async e=>{e.preventDefault();if(await call("add_idea",{idea}))setIdea("");}}>
      <label>주제 아이디어<input required maxLength="60" value={idea} onChange={e=>setIdea(e.target.value)}/></label><button>추가</button></form>
    {own&&<details><summary>투표 열기</summary><form className="stack" onSubmit={async e=>{e.preventDefault();if(await call("start_poll",{title,kind,closes_at:pollDue?pollDue+":00+09:00":null,options:options.split(/[,\n]/).map(x=>x.trim()).filter(Boolean)})){setTitle("");setOptions("");setPollDue("");}}}>
      <label>투표 제목<input required value={title} onChange={e=>setTitle(e.target.value)}/></label><label>투표 종류<select value={kind} onChange={e=>setKind(e.target.value)}>{["주제","조장","기타"].map(x=><option key={x}>{x}</option>)}</select></label>
      <label>보기<textarea required value={options} placeholder="쉼표나 줄바꿈으로 구분" onChange={e=>setOptions(e.target.value)}/></label>
      <label>합의한 응답 시한(한국시간)<input type="datetime-local" value={pollDue} onChange={e=>setPollDue(e.target.value)}/></label>
      {!!(kind==="조장"?members:v.ideas).length&&<button type="button" onClick={()=>setOptions((kind==="조장"?members:v.ideas).join("\n"))}>후보 불러오기</button>}
      <button className="primary">투표 시작</button></form></details>}
    {v.polls.map(p=><div className="poll" key={p.id}><strong>{p.title}</strong><p className="muted">{p.kind} · {p.total}표 · {p.closed?"마감":p.expired?"시한 종료 · 결과 확인 대기":"진행 중"}{p.closes_at&&" · "+p.closes_at.slice(0,16).replace("T"," ")+" KST"}</p>
      {p.options.map(o=><div className="sectionline" key={o}><span>{o} · {p.counts[o]}표</span>{!own&&!p.closed&&!p.expired&&<button disabled={p.my_vote===o} onClick={()=>call("cast_vote",{poll_id:p.id,option:o})}>{p.my_vote===o?"내 선택":"선택"}</button>}</div>)}
      {own&&!p.closed&&<details><summary>응답 시한 연장</summary><form className="stack" onSubmit={e=>{
        e.preventDefault();call("extend_poll",{poll_id:p.id,closes_at:extensions[p.id]+":00+09:00"});
      }}><label>새 응답 시한(한국시간)<input required type="datetime-local" value={extensions[p.id]||""} onChange={e=>setExtensions({...extensions,[p.id]:e.target.value})}/></label>
        <button>합의한 시한으로 연장</button></form></details>}
      {p.closed?<><strong>{p.reopen_nominations?"조장 후보 재논의":(p.kind==="조장"?(p.accepted?"수락한 조장":"추천 후보"):"결과")+" · "+p.winner}</strong>
        {p.kind==="조장"&&!p.accepted&&!own&&v.actor===p.winner&&<button onClick={()=>call("accept_leadership",{poll_id:p.id})}>조장 수락</button>}</>:own&&<div className="actions"><select aria-label="동률 시 팀이 합의한 후보" value={tie[p.id]||""} onChange={e=>setTie({...tie,[p.id]:e.target.value})}><option value="">동률 시 합의한 후보</option>{p.options.map(o=><option key={o}>{o}</option>)}</select>
        <button disabled={!p.total} onClick={()=>call("finalize_poll",{poll_id:p.id,agreed_tie_choice:tie[p.id]||""})}>투표 마감</button></div>}</div>)}</section>
    <section className="card stack"><h2>회의 기록</h2>{own&&<form className="stack" onSubmit={async e=>{e.preventDefault();if(await call("record_meeting",{notes,decisions:decisions.split("\n").filter(Boolean),actions:[]})){setNotes("");setDecisions("");}}}>
      <label>회의 내용<textarea required value={notes} onChange={e=>setNotes(e.target.value)}/></label><label>합의한 결정<textarea value={decisions} onChange={e=>setDecisions(e.target.value)} placeholder="결정마다 한 줄"/></label><button>결정 기록</button></form>}
    {v.minutes.map(m=><details key={m.id}><summary>{m.notes.slice(0,48)}</summary><p className="excerpt">{m.notes}</p>{m.decisions.map((d,i)=><p key={i}>· {d}</p>)}{m.actions.map((a,i)=><p key={i}>{a.owner} · {a.title} · {a.due}</p>)}</details>)}</section><RoleSurvey v={v} call={call}/></div>
    <aside className="stack">{own&&<section className="card stack"><h2>팀원 초대</h2><MemberInvites members={members} call={call}/></section>}
      <section className="card stack"><h2>회의 시간 조율</h2><small>한국시간 · 30분 회의</small>
      {!own&&<form className="stack" onSubmit={async e=>{e.preventDefault();if(await call("set_availability",{windows:[...v.my_availability,{start:from+":00+09:00",end:to+":00+09:00"}]})){setFrom("");setTo("");}}}>
        <label>가능한 시작<input type="datetime-local" required value={from} onChange={e=>setFrom(e.target.value)}/></label><label>가능한 종료<input type="datetime-local" required min={from} value={to} onChange={e=>setTo(e.target.value)}/></label><button>가용 시간 추가</button></form>}
      {!own&&v.my_availability.map((w,i)=><div className="sectionline" key={i}><small>{w.start.slice(5,16).replace("T"," ")} ~ {w.end.slice(5,16).replace("T"," ")}</small><button className="quiet" onClick={()=>call("set_availability",{windows:v.my_availability.filter((_,n)=>n!==i)})}>제외</button></div>)}
      {!own&&v.meetings.missing.includes(v.actor)&&<button onClick={()=>call("set_availability",{windows:[]})}>이번에는 가능한 시간 없음</button>}
      {v.meetings.missing.length>0?<p>응답 대기 · {v.meetings.missing.join(", ")}</p>:v.meetings.slots.length===0?<p>아직 전원이 가능한 시간이 없습니다.</p>:v.meetings.slots.map(s=><div key={s.start}><strong>{s.start.slice(0,16).replace("T"," ")} ~ {s.end.slice(11,16)}</strong><div className="actions"><button className="textbutton" onClick={()=>saveFile("팀-회의.ics","text/calendar",()=>meetingCalendar(v,s))}>캘린더 파일 받기</button>
        {own&&!(v.team_meetings||[]).some(m=>m.start===s.start&&m.end===s.end)&&<button onClick={()=>call("confirm_team_meeting",{start:s.start,duration_minutes:30})}>팀 일정에 확정</button>}
        {own&&v.calendar_enabled&&<button onClick={()=>call("book_team_meeting",{start:s.start,duration_minutes:30})}>이 시간으로 Google 일정 확정</button>}</div></div>)}
      {(v.team_meetings||[]).map(m=><p key={m.start+m.end}>팀 회의 확정 · {m.start.slice(0,16).replace("T"," ")} ~ {m.end.slice(11,16)} KST</p>)}
      {v.bookings.map(b=><div className="sectionline" key={b.start+b.end}>{b.start.slice(0,16).replace("T"," ")} · {b.url?<a href={b.url} target="_blank" rel="noreferrer">등록된 일정 열기 ↗</a>:own&&v.calendar_enabled?<button onClick={()=>call("book_team_meeting",{start:b.start,duration_minutes:b.duration||(Date.parse(b.end)-Date.parse(b.start))/60000,retry_if_missing:true})}>기존 일정 확인 후 없으면 다시 만들기</button>:"캘린더에서 결과 확인 필요"}</div>)}</section></aside></div>;
}
