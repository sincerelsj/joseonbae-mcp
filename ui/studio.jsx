import { useState } from "react";

function ProductionDownload({v,call,bridge}) {
  const [cuts,setCuts]=useState(v.production.cuts);
  const [status,setStatus]=useState("");
  const [busy,setBusy]=useState(false);
  const target=v.brief.video_seconds || 60;
  const total=cuts.reduce((n,s)=>n+Number(s.seconds),0);
  function edit(i,key,value) {
    setCuts(cuts.map((c,j)=>i===j?{...c,[key]:value}:c));
  }
  async function download(e) {
    e.preventDefault();
    setBusy(true);setStatus("");
    try {
      const value=await call("export_production",{expected_revision:v.revision,...(cuts.length?{scenes:cuts}:{})});
      if(!value)return;
      if(!value.archive?.blob) throw Error("파일을 받지 못했습니다. 프로젝트 폴더에서 원고를 확인해 주세요.");
      await bridge.saveArchive(value.archive,value.filename);
      setStatus(value.files.length+"개 파일의 다운로드를 요청했어요. 제출 전에 원고와 실제 결과를 대조하세요.");
    } catch(e){setStatus(e.message);} finally{setBusy(false);}
  }
  return <form className="stack" onSubmit={download}>
    {!!cuts.length&&<details><summary>영상 컷·자막 편집 · {total}/{target}초{!v.brief.video_seconds?" (60초 가정)":""}</summary>
      <small>이 편집은 이번 다운로드에만 반영돼요. 프로젝트 정보에서 영상 길이를 바꿀 수 있어요.</small>
      {cuts.map((c,i)=><fieldset key={i} className="cut"><legend>{i+1} · {c.title}</legend>
        <label>장면 길이(초)<input type="number" required min={1} max={target} value={c.seconds} onChange={e=>edit(i,"seconds",Number(e.target.value))}/></label>
        <label>화면<input required maxLength={400} value={c.text} onChange={e=>edit(i,"text",e.target.value)}/></label>
        <label>자막·내레이션<textarea required rows={2} maxLength={400} value={c.narration} onChange={e=>edit(i,"narration",e.target.value)}/></label>
      </fieldset>)}
    </details>}
    {!!cuts.length&&total!==target&&<p role="alert">총 {target}초에 맞춰 {Math.abs(total-target)}초를 {total>target?"줄여":"늘려"} 주세요.</p>}
    <div className="actions"><button className="primary" disabled={busy||!!cuts.length&&total!==target}>제작 파일 ZIP 받기</button></div>
    <small>선택한 과제에 맞춰 편집 가능한 초안을 만들어요. 영상은 촬영 대본과 SRT, 코드는 실행 예제와 테스트를 받아요.</small>
    {status&&<p role="status">{status}</p>}
  </form>;
}

function Sharing({v,call,go,saveFile}) {
  const [preview,set]=useState(null);
  const owner=v.access==="owner";
  const approved=!!v.plan&&!v.draft&&!v.plan_outdated;
  const services=[["Notion",v.notion_enabled,"작업표 받기"],["Slack",v.slack_enabled,"공지 복사"],["Google Drive",v.drive_enabled,"파일 직접 등록"],["Google Calendar",v.calendar_enabled,"일정 파일 받기"]];
  async function previewPost() {
    const next=await call("preview_slack");
    if(next?.status==="preview") await call("get_project");
    set(next);
  }
  async function send(){
    const confirmation=preview.confirmation;
    set(null);
    await call("send_slack",{confirmed:true,confirmation});
  }
  const taskList=()=>["# "+v.brief.title,v.brief.purpose,v.brief.success_criteria,...v.plan.tasks.map(t=>
    "- ["+(t.status==="완료"?"x":" ")+"] "+[t.due,t.owner,t.title,t.output].join(" · "))].filter(Boolean).join("\n\n");
  return <section className="card stack"><h2>팀 도구 연결</h2>
    <div className="connections">{services.map(([name,enabled,alt])=><div key={name}><strong>{name}</strong>
      <small>{enabled?"팀 설정 있음":"미연결 · "+alt}</small></div>)}</div>
    <small>계정이 없어도 로컬 파일로 계속할 수 있어요. 설정된 서비스의 실제 권한은 요청할 때 확인합니다.</small>
    {owner&&<details><summary>팀 전용 연결 설정</summary>
      <p>서버 관리자는 이 프로젝트 ID와 공유 대상을 지정하세요. 토큰은 서버 시크릿에만 보관하세요.</p><code>{v.project_id}</code>
      <p>Notion은 연결에 공유한 상위 페이지, Slack은 봇을 초대한 채널이 필요해요. 개인 계정 정보는 입력하지 마세요.</p>
    </details>}
    {!approved?<p>대표가 최신 계획을 승인하면 공지와 작업표를 준비해요.</p>:<>
      <div className="actions">
        {v.notion_url?<a href={v.notion_url} target="_blank" rel="noreferrer">Notion에서 열기 ↗</a>:owner&&v.notion_enabled&&
          <button onClick={()=>call("sync_notion",{plan_id:v.plan.id,retry_if_missing:v.notion_needs_review})}>{v.notion_needs_review?"상위 페이지 확인 후 다시 시도":"Notion에 승인 계획 기록"}</button>}
        <button onClick={()=>saveFile("팀작업표.md","text/markdown",taskList)}>작업표 받기</button>
        {owner&&<button onClick={previewPost}>Slack 공지 미리보기</button>}
      </div>
      {preview&&<section className="suggest stack">
        <strong>{preview.channel?"Slack 채널 "+preview.channel:"Slack 미연결 · 복사용 공지"}</strong>
        <textarea aria-label="공지 본문" rows={7} readOnly value={preview.text} onFocus={e=>e.target.select()}/>
        {preview.status==="preview"&&<><small>10분 안에 이 채널로 위 내용을 보낼 때만 눌러 주세요.</small>
          <div className="actions"><button className="primary" onClick={send}>이 공지를 Slack에 전송</button><button onClick={()=>set(null)}>취소</button></div></>}
        {preview.status==="uncertain"&&<p>전송 결과를 확인할 수 없어 다시 보내지 않았어요. 채널에서 확인하세요.</p>}
        {preview.status==="sent"&&<p>이미 보낸 공지예요.</p>}
      </section>}
    </>}
    <button onClick={()=>go(4)}>일정 파일과 알림 설정 열기</button>
  </section>;
}

export function Studio(props) {
  const {v,go,ask}=props;
  const p=v.production, b=v.brief;
  if(!p)return <p>이 화면을 지원하는 최신 서버로 프로젝트를 다시 열어 주세요.</p>;
  const ready=["초안","확정"].includes(p.phase);
  return <div className="columns studio"><div className="stack">
    <section className="card stack"><div className="sectionline"><h2>팀의 목표</h2><button className="quiet" onClick={()=>go(0)}>조건 확인</button></div>
      <p>{b.purpose||"누구의 어떤 문제를 풀지 정해 보세요."}</p>
      <p>사용 대상 · {b.target_user||"미정"}<br/>성공 기준 · {b.success_criteria||"무엇을 확인하면 목표를 이뤘다고 볼까요?"}</p>
      {!!p.unassigned_roles.length&&<div><small>희망 역할 미정 · {p.unassigned_roles.join(", ")}</small> <button className="textbutton" onClick={()=>go(2)}>팀 활동 열기</button></div>}
    </section>
    <section className="card stack"><div className="sectionline"><h2>산출물별 제작 순서</h2><small>{p.phase}</small></div>
      {!p.items.length&&<p>프로젝트 정보에서 산출물을 선택해 주세요.</p>}
      {p.items.map((i,n)=><div key={n} className="studio-line">
        <div className="sectionline"><h3>{n+1}. {i.name}</h3><small>{i.owner||"담당 협의"} · {i.due||"기한 협의"}</small></div>
        <small>{i.tool}</small><p>{i.first}</p><small>완료 기준 · {i.check}</small>
        {ask&&<div><button className="textbutton" onClick={()=>ask("지금 팀이 정한 목적과 근거로 "+i.name+" 초안을 만들어 줘. "+i.check+" 기준으로 검토하고, 모르는 결과는 표시해 줘. 외부에는 보내지 마.")}>대화에서 초안 만들기 ↗</button></div>}
      </div>)}
      {ready?<ProductionDownload key={(v.draft||v.plan).id} {...props}/>:<button className="primary" onClick={()=>go(v.intake.next?0:1)}>{v.intake.next?"과제 조건 이어서 입력":"계획 초안 만들러 가기"}</button>}
    </section>
  </div><div className="stack">
    <section className="card stack"><h2>다가오는 업무</h2><small>{p.today} 한국시간 · {p.phase} 일정</small>
      {p.late>0&&<p className="late">기한이 지난 업무 {p.late}건 · 범위와 새 기한을 협의하세요.</p>}
      {p.next.map((t,i)=><div className="studio-line" key={i}><strong>{t.title}</strong><small>{t.owner} · {t.due} · {t.status||"제안"}</small></div>)}
      {!p.next.length&&<p>{ready?"남은 업무가 없어요. 실제 제출 여부를 확인하세요.":"계획을 만들면 기한순으로 보여 드려요."}</p>}
      <button onClick={()=>go(1)}>분담과 진행 상황 보기</button>
    </section><Sharing {...props}/></div></div>;
}
