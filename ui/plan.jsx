import { useState } from "react";
import { deadlineCalendar } from "./calendar.js";
import { MemberInvites } from "./team.jsx";
function planMarkdown(v, plan) {
  return ["# " + v.brief.title, v.brief.purpose, "## 제출 조건", plan.submission_format, plan.requirements,
    "## 역할과 일정", ...plan.tasks.map(t=>"- "+[t.due,t.due_time,t.owner,t.title,t.output,t.done_when].filter(Boolean).join(" · ")),
    ...(plan.slides.length?["## 발표 구성",plan.presentation_date && "구두 발표일 · "+plan.presentation_date,
      ...plan.slides.map(s=>"- "+s.title+" · "+s.speaker+" · "+s.seconds+"초 — "+s.point)]:[])].filter(Boolean).join("\n\n");
}
function DraftEditor({plan, members, call, close,revision}) {
  const [baseRevision]=useState(revision);
  const [tasks,setTasks]=useState(plan.tasks.map(({id,status,...fields})=>fields)), [slides,setSlides]=useState(plan.slides.map(s=>({...s})));
  const change=(list,set,i,k,v)=>set(list.map((x,n)=>i===n?{...x,[k]:v}:x));
  const select=(value,onChange,label)=><select aria-label={label} value={value} onChange={e=>onChange(e.target.value)}>{members.map(n=><option key={n}>{n}</option>)}</select>;
  return <form className="card stack editor" onSubmit={async e=>{e.preventDefault(); if(await call("draft_plan",{tasks,slides:slides.length?slides:null,expected_revision:baseRevision}))close();}}>
    <h2>초안 수정</h2>{tasks.map((t,i)=><fieldset key={i}><legend>업무 {i+1}</legend><label>업무 이름<input required maxLength="60" value={t.title} onChange={e=>change(tasks,setTasks,i,"title",e.target.value)}/></label>
      <div className="pair"><label>담당자{select(t.owner,x=>change(tasks,setTasks,i,"owner",x),"업무 담당자")}</label>
      <label>기한<input required type="date" value={t.due} onChange={e=>change(tasks,setTasks,i,"due",e.target.value)}/></label></div>
      <details><summary>시각과 완료 기준{t.meeting_id?" · 회의 후속 업무":""}</summary>
        <label>한국 시간<input type="time" value={t.due_time||""} onChange={e=>change(tasks,setTasks,i,"due_time",e.target.value||undefined)}/></label>
        <label>단계<input value={t.milestone||""} onChange={e=>change(tasks,setTasks,i,"milestone",e.target.value||undefined)}/></label>
        <label>완료 기준<input value={t.done_when||""} onChange={e=>change(tasks,setTasks,i,"done_when",e.target.value||undefined)}/></label>
      </details>
      <label>결과물<input value={t.output} onChange={e=>change(tasks,setTasks,i,"output",e.target.value)}/></label>
      <div className="pair">{[["work_minutes","예상 실무(분)"],["coordination_minutes","예상 조율·취합(분)"]].map(([field,label])=>
        <label key={field}>{label}<input type="number" min="0" step="1" placeholder="미정" value={t[field]??""}
          onChange={e=>change(tasks,setTasks,i,field,e.target.value===""?undefined:Number(e.target.value))}/></label>)}</div>
      <button type="button" className="textbutton" disabled={tasks.length===1} onClick={()=>setTasks(tasks.filter((_,n)=>n!==i))}>업무 제외</button></fieldset>)}
    <button type="button" onClick={()=>setTasks([...tasks,{title:"",owner:members[0],due:tasks.at(-1)?.due,output:""}])}>업무 추가</button>
    {slides.map((s,i)=><fieldset key={i}><legend>발표 구간 {i+1}</legend><label>구간 이름<input required value={s.title} onChange={e=>change(slides,setSlides,i,"title",e.target.value)}/></label>
      <div className="pair"><label>발표자{select(s.speaker,x=>change(slides,setSlides,i,"speaker",x),"발표자")}</label><label>배정 시간(초)<input type="number" min="1" required value={s.seconds} onChange={e=>change(slides,setSlides,i,"seconds",Number(e.target.value))}/></label></div>
      <label>설명할 내용<input value={s.point} onChange={e=>change(slides,setSlides,i,"point",e.target.value)}/></label>
      <label>발표자가 읽을 문장<textarea rows={2} maxLength={400} value={s.narration||""} placeholder="발표 대본과 PPT 발표자 노트에 함께 들어갑니다." onChange={e=>change(slides,setSlides,i,"narration",e.target.value)}/></label></fieldset>)}
    <div className="actions"><button className="primary">수정안 저장</button><button type="button" onClick={close}>취소</button></div>
  </form>;
}

export function AssignmentReview({v, call, draft}) {
  const [note,setNote]=useState(draft.reviews?.[v.actor]?.note || "");
  const [met,answer]=useState(""),[reflected,respond]=useState("");
  const request=v.team_check?.changes?.[v.actor];
  const yn=s=>s===""?null:s==="yes";
  const affected=v.assignment_members || [];
  const mine=v.access==="member" && affected.includes(v.actor);
  const accepted=draft.reviews?.[v.actor]?.decision==="수락";
  return <section className="card stack"><h2>{mine ? "내 분담 확인" : "분담안 확인"}</h2>
    {v.preference_conflicts?.length>0 && <p>가용 시간·발표 의사·조정 요청 확인 필요 · {v.preference_conflicts.join(", ")}. 현재 조건으로 맡을 수 있는지 본인이 확인해 주세요.</p>}
    {mine && <>
      <ul>{draft.tasks.filter(t=>t.owner===v.actor).map((t,i)=><li key={i}>{[t.title,t.due,t.due_time,t.done_when].filter(Boolean).join(" · ")}</li>)}
        {draft.slides.filter(s=>s.speaker===v.actor).map((s,i)=><li key={"slide-"+i}>발표 · {s.title} · {s.seconds}초</li>)}</ul>
      {!accepted&&<div className="pair">
        <label>희망 업무를 맡았나요?<select value={met} onChange={e=>answer(e.target.value)}><option value="">응답 선택</option><option value="yes">예</option><option value="no">아니요</option></select></label>
        {request&&!request.answered_on&&request.requested_on!==draft.id&&<label>조정 요청이 반영됐나요?<select value={reflected} onChange={e=>respond(e.target.value)}><option value="">응답 선택</option><option value="yes">반영</option><option value="no">미반영</option></select></label>}
      </div>}
      <label>팀에 공유할 조정 의견<input maxLength="400" value={note} onChange={e=>setNote(e.target.value)}/></label>
      <div className="actions"><button disabled={accepted} onClick={()=>call("review_assignment",{draft_id:draft.id,decision:"수락",note:"",preference_met:yn(met),change_reflected:yn(reflected)})}>{accepted?"수락 완료":"내 분담 수락"}</button>
      <button disabled={!note.trim()} onClick={()=>call("review_assignment",{draft_id:draft.id,decision:"조정 요청",note})}>분담 조정 요청</button></div></>}
    {affected.map(name=><div key={name} className="sectionline"><span>{name}</span>
      <span>{draft.reviews?.[name]?.decision || "확인 대기"} {draft.reviews?.[name]?.note}</span></div>)}
    {Object.entries(v.team_check?.changes||{}).filter(([n,r])=>r.requested_on!==draft.id).map(([n,r])=><small key={n}>{n}의 이전 요청 · {r.note} · {r.outcome}</small>)}
  </section>;
}

export function Plan({v,call,ask,goIntake,saveFile,onTeam,initialPart,go}) {
  const [editing,setEditing]=useState(false),[remind,setRemind]=useState(false);
  const own=v.access==="owner", plan=v.draft || v.plan, draft=!!v.draft;

  if (!plan && !own) return <section className="card empty"><h2>대표가 분담 초안을 준비하고 있어요.</h2>
    <p>지금 팀과 아이디어나 맡고 싶은 역할을 나눌 수 있어요.</p><button onClick={onTeam}>아이디어·희망 역할 남기기</button></section>;
  if (!plan) return <section className="card empty"><h2>{v.intake.next?"먼저 프로젝트 조건을 알려 주세요":"역할과 일정을 제안할 준비가 됐어요"}</h2>
    <p>{v.intake.next?v.intake.next.prompt:"팀원별 역할과 기간을 반영한 업무 계획을 만듭니다."}</p>
    {own&&!v.intake.next&&<label><input type="checkbox" disabled={v.member_review_started} checked={!!v.brief.member_review_required}
      onChange={e=>call("update_brief",{fields:{member_review_required:e.target.checked},expected_revision:v.revision})}/> 팀원별 수락 후 확정</label>}
    {v.intake.next?<button onClick={goIntake}>프로젝트 정보 열기</button>:own&&<button className="primary" onClick={()=>call("draft_plan",{})}>계획 초안 만들기</button>}</section>;
  if(editing && own) return <DraftEditor plan={plan} revision={v.revision} members={v.brief.members.map(m=>m.name)} call={call} close={()=>setEditing(false)}/>;
  const talk=v.presentation && plan.slides.length>0;
  const part=(initialPart==="talk"&&talk)||(initialPart==="load"&&v.workload)?initialPart:"tasks";
  return <div className="stack">
    {(talk||v.workload)&&<div className="seg" role="group" aria-label="계획 보기">
      <button aria-pressed={part==="tasks"} onClick={()=>go("plan")}>역할·일정</button>
      {v.workload&&<button aria-pressed={part==="load"} onClick={()=>go("plan","load")}>업무량</button>}
      {talk&&<button aria-pressed={part==="talk"} onClick={()=>go("plan","talk")}>발표 구성</button>}
    </div>}
    <div className="stack" hidden={part!=="tasks"}>
    {draft&&!own&&<AssignmentReview key={plan.id} v={v} call={call} draft={plan}/>}
    <section className="card"><div className="sectionline"><h2>{draft?"역할·일정 초안":"확정한 역할과 일정"}</h2>
    {own&&<button onClick={()=>setEditing(true)}>{draft?"초안 수정":"수정안 만들기"}</button>}</div>
    <p className="muted">{plan.topic} · {plan.tasks.length}개 업무</p>
    {draft&&own&&v.video_example&&<small>오른쪽 위 ‘팀 대표’를 눌러 가상 팀원별로 분담을 검토해 보세요. 네 명이 수락하면 대표가 승인할 수 있어요.</small>}
    {draft&&own&&!v.video_example&&v.assignment_members?.some(n=>(v.brief.member_review_required || v.preference_conflicts?.includes(n)) && !plan.reviews?.[n])&&
      <details><summary>수락을 기다리는 팀원 초대하기</summary><MemberInvites members={v.brief.members.map(m=>m.name)} call={call}/></details>}
    {!draft&&v.plan_outdated&&<div className="suggest">확정 이후 프로젝트 조건이 바뀌었습니다. {own&&<button onClick={()=>call("draft_plan",{})}>현재 조건으로 새 초안 만들기</button>}</div>}
    <div className="tasklist">{plan.tasks.map((t,i)=><div key={i}><div><strong>{t.title}</strong><small>{t.output}</small></div>
      <span>{t.owner}<small>{t.due} {t.due_time}</small>{t.done_when&&<small>{t.done_when}</small>}</span>{!draft&&<select aria-label={t.title+" 상태"} value={t.status} disabled={v.plan_outdated||(!own && v.actor!==t.owner)}
      onChange={e=>call("set_task_status",{plan_id:plan.id,task_id:t.id,status:e.target.value})}>{["대기","진행 중","완료"].map(x=><option key={x}>{x}</option>)}</select>}</div>)}</div>
    {draft&&own&&<button className="primary" disabled={(v.assignment_members||[]).some(n=>
      plan.reviews?.[n]?.decision==="조정 요청" || ((v.brief.member_review_required || v.preference_conflicts?.includes(n)) && plan.reviews?.[n]?.decision!=="수락"))}
      onClick={()=>call("approve_plan",{draft_id:plan.id})}>이 계획 승인</button>}
    {!draft&&<><div className="actions"><button onClick={()=>saveFile("조선배-팀-계획.md","text/markdown",()=>planMarkdown(v,plan))}>계획 내려받기</button>
      {v.notion_url?<a href={v.notion_url} target="_blank" rel="noreferrer">Notion 페이지 열기 ↗</a>:own&&v.notion_enabled&&!v.plan_outdated&&<button onClick={()=>call("sync_notion",{plan_id:plan.id,retry_if_missing:v.notion_needs_review})}>{v.notion_needs_review?"기존 페이지 확인 후 없으면 다시 만들기":"Notion에 기록"}</button>}</div>
      <div className="actions calendar"><label><input type="checkbox" checked={remind} onChange={e=>setRemind(e.target.checked)}/> 마감 하루 전 알림 포함</label>
        <button onClick={()=>saveFile("조선배-업무-마감.ics","text/calendar",()=>deadlineCalendar(v,plan,remind))}>마감 캘린더 받기</button></div></>}
    {ask&&<button className="textbutton" onClick={()=>ask("현재 초안과 프로젝트 목적을 보고, 업무량이 한 명에게 몰렸다면 수정안을 제안해 줘.")}>대화에서 분담안 검토 ↗</button>}</section>
    {draft&&own&&<AssignmentReview key={plan.id} v={v} call={call} draft={plan}/>}
    </div>
    {part==="load"&&v.workload&&<section className="card stack"><h2>팀원별 예상 업무량</h2>
      {v.workload.members.map(row=><div className="load-row" key={row.name}><div className="sectionline"><strong>{row.name}</strong><span>
        실무 {row.work_minutes}분 · 조율 {row.coordination_minutes}분{row.available_minutes!=null&&" / 가용 "+row.available_minutes+"분"}
        {row.unestimated_tasks>0&&" · 추정 미완료 "+row.unestimated_tasks+"건"}</span>
        <strong>{v.team_check?.prior_load?.[row.name]!=null&&v.team_check.prior_load[row.name]!==row.share_percent&&v.team_check.prior_load[row.name]+"% → "}{row.share_percent!=null?row.share_percent+"%":"비율 미정"}</strong></div>
        {row.share_percent!=null&&<progress aria-label={row.name+"의 업무 비중"} max="100" value={row.share_percent}/>}
        {row.over_capacity&&<p className="late">가능한 시간보다 {row.work_minutes+row.coordination_minutes-row.available_minutes}분 많아요.</p>}
      </div>)}
      {v.workload.max_share_percent!=null&&<small>한 사람이 맡은 최대 비율 {v.workload.max_share_percent}%</small>}
      <small>공지는 조율 시간에, 편집은 실무 시간에 포함하세요. 이전 안이 있으면 변경 전후를 함께 보여 줘요.</small>
      <div className="actions">{own&&<button onClick={()=>setEditing(true)}>분담과 시간 조정</button>}
        <button onClick={()=>go("team","progress")}>진행 확인과 공지</button></div>
    </section>}
    {part==="talk"&&<Talk plan={plan}/>}</div>;
}

function Talk({plan}) {
  return <section className="card"><div className="sectionline"><h2>발표 구성</h2><strong>{plan.slides.reduce((a,s)=>a+s.seconds,0)/60}분{plan.timing_assumed?" 가정":""}</strong></div>
      <p className="muted">{plan.presentation_date && "구두 발표일 " + plan.presentation_date + " · "}{plan.audience || "청중 미정"}</p><ol className="slides">{plan.slides.map((s,i)=><li key={i}><div><strong>{s.title}</strong><p>{s.point}</p></div><span>{s.speaker}<small>{Math.floor(s.seconds/60)}분 {s.seconds%60}초</small></span></li>)}</ol></section>;
}

function DeliverableLocation({item, call}) {
  const [draft, setDraft] = useState(null);
  const saved = item.evidence || item.local_path || "";
  const value = draft ?? saved;
  const unchanged = value.trim() === saved;

  async function submit(event) {
    event.preventDefault();
    const location = value.trim();
    if (!location || unchanged) return;
    const fields = /^https?:\/\//i.test(location) ? {evidence_url: location} : {local_path: location};
    if (await call("record_deliverable", {deliverable: item.name, ...fields})) setDraft(null);
  }

  return <form className="evidence" onSubmit={submit}>
    <label>{item.name}<input required placeholder={item.name.includes("영상")?"확인한 영상 공유 URL":"06-제출/최종보고서.pdf 또는 공유 URL"}
      value={value} onChange={event=>setDraft(event.target.value)} /></label>
    <button disabled={!value.trim() || unchanged}>{saved && unchanged ? "위치 저장됨" : "파일 위치 저장"}</button>
    {item.evidence && unchanged && <a target="_blank" rel="noreferrer" href={item.evidence}>등록한 자료 열기 ↗</a>}
  </form>;
}

export function Checklist({v,call}) {
  const items = v.checklist.items;
  const missing = items.filter(item=>!item.evidence && !item.local_path);
  return <section className="card stack"><h2>제출 점검</h2><p>{v.checklist.format||"제출 양식을 입력하면 여기에 표시됩니다."}</p>
    {v.checklist.requirements&&<p className="suggest">{v.checklist.requirements}</p>}
    {v.plan&&<p>남은 업무 <strong>{v.checklist.open_tasks}개</strong></p>}
    {items.length ? <p className="suggest" role="status">
      파일 위치 {items.length - missing.length}/{items.length}개 저장
      {missing.length ? " · 남은 항목은 " + missing.map(item=>item.name).join(", ") : " · 지정된 제출처에서 접수 여부를 확인해 주세요."}
    </p> : <p className="muted">프로젝트에 산출물 종류를 먼저 알려 주세요.</p>}
    {items.map(item=><DeliverableLocation key={item.name} item={item} call={call}/>)}
  </section>;
}
