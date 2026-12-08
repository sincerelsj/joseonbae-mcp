import { useState } from "react";
import { Archive, ChevronRight, Code2, FileText, Mic2, Presentation, Video, NotebookPen, Paperclip } from "lucide-react";
import { Person, When } from "./workspace.jsx";
import { clockText, durationText } from "./example.js";

function ProductionDownload({v,call,bridge,view,go}) {
  const [cuts,setCuts]=useState(v.production.cuts);
  const [status,setStatus]=useState("");
  const [busy,setBusy]=useState(false);
  const [stage,setStage]=useState("comic"), [opened,setOpened]=useState(null);
  const demo=view.videoDemo;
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
  return <form className="stack production-download" onSubmit={download}>
    {demo&&<>
      <div className="sectionline">
        <div className="seg" role="group" aria-label="제작 단계">
          {[["comic","웹툰 콘티"],["movie","영상·자막"]].map(([key,label])=><button key={key} type="button"
            aria-pressed={stage===key} onClick={()=>{setStage(key);setOpened(null);}}>{label}</button>)}
        </div>
        <button type="button" className="quiet" onClick={()=>go("files")}>파일 관리 <ChevronRight size={14}/></button>
      </div>
      <p className="muted">{stage==="comic"?"시나리오를 6컷으로 나눴어요. 장면을 누르면 그림 설명과 대사, 이어서 찍을 화면이 열려요.":
        "편집 목표 "+durationText(target)+" · 공모전 제한 "+durationText(demo.limit)+" · 편집 내용은 이번 제작 ZIP에 반영돼요."}</p>
      <div className="records">{cuts.map((cut,i)=>{
        const p=demo.panels[i], start=cuts.slice(0,i).reduce((n,c)=>n+Number(c.seconds),0);
        const comic=stage==="comic";
        return <div key={i} className="record">
          <button type="button" className="record-button cut-row" aria-expanded={opened===i} onClick={()=>setOpened(opened===i?null:i)}>
            <span className="cut-start">{comic?(i+1)+"컷":clockText(start)}</span>
            <span className="row-title">{cut.title}</span>
            <small>{comic?p.speaker:cut.seconds+"초"}</small><ChevronRight className="chev" size={15}/>
          </button>
          {opened===i&&(comic?<div className="row-more">
            <p><b>그림</b>{p.comic}</p><p><b>{p.speaker}</b>“{p.line}”</p><p><b>실제 시연</b>{p.capture}</p>
          </div>:<fieldset className="cut">
            <legend>{clockText(start)} – {clockText(start+cut.seconds)}</legend>
            <label>장면 길이(초)<input type="number" required min={1} max={target} value={cut.seconds} onChange={e=>edit(i,"seconds",Number(e.target.value))}/></label>
            <label>화면<textarea rows={3} required maxLength={400} value={cut.text} onChange={e=>edit(i,"text",e.target.value)}/></label>
            <label>자막·내레이션<textarea rows={2} required maxLength={400} value={cut.narration} onChange={e=>edit(i,"narration",e.target.value)}/></label>
          </fieldset>)}
        </div>;
      })}</div>
      {cuts.some(c=>!c.text.trim()||!c.narration.trim()||!Number.isInteger(c.seconds)||c.seconds<1)&&<p role="alert">영상·자막에서 각 장면의 길이와 화면, 대사를 확인하세요.</p>}
    </>}
    {!demo&&!!cuts.length&&<details><summary>영상 컷·자막 편집 · {total}/{target}초{!v.brief.video_seconds?" (60초 가정)":""}</summary>
      <small>이 편집은 이번 다운로드에만 반영돼요. 프로젝트 정보에서 영상 길이를 바꿀 수 있어요.</small>
      {cuts.map((c,i)=><fieldset key={i} className="cut"><legend>{i+1} · {c.title}</legend>
        <label>장면 길이(초)<input type="number" required min={1} max={target} value={c.seconds} onChange={e=>edit(i,"seconds",Number(e.target.value))}/></label>
        <label>화면<input required maxLength={400} value={c.text} onChange={e=>edit(i,"text",e.target.value)}/></label>
        <label>자막·내레이션<textarea required rows={2} maxLength={400} value={c.narration} onChange={e=>edit(i,"narration",e.target.value)}/></label>
      </fieldset>)}
    </details>}
    {!!cuts.length&&total!==target&&<p role="alert">총 {target}초에 맞춰 {Math.abs(total-target)}초를 {total>target?"줄여":"늘려"} 주세요.</p>}
    <div className="actions"><button className="primary" disabled={busy||!!cuts.length&&total!==target||cuts.some(c=>!c.text.trim()||!c.narration.trim()||!Number.isInteger(c.seconds)||c.seconds<1)}><Archive/>제작 파일 ZIP 받기</button></div>
    {demo?<small>제작 계획, 웹툰 콘티와 대사, 촬영 대본, SRT 자막 초안을 담아요. 원화와 영상은 팀이 제작해요.</small>:
      <small>편집할 수 있는 초안이에요.{cuts.length>0&&" 영상은 촬영 대본과 자막 파일을 포함해요."}{v.production.items.some(i=>i.kind==="code")&&" 코드는 실행 예제와 테스트를 포함해요."}</small>}
    {status&&<p role="status">{status}</p>}
  </form>;
}

export function Sharing({v,call,go,saveFile}) {
  const [preview,set]=useState(null);
  const owner=v.access==="owner";
  const approved=!!v.plan&&!v.draft&&!v.plan_outdated;
  const services=[["Notion",v.notion_enabled],["Slack",v.slack_enabled],["Google Drive",v.drive_enabled],["Google Calendar",v.calendar_enabled]];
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
  return <section className="card stack"><h2>내 앱에서 이어가기</h2>
    <p>회의 준비와 자료 정리는 계정 연결 없이 가능해요. Notion·Slack·Google은 필요할 때 본인 Claude에서 연결하세요.</p>
    <button onClick={()=>go("personal")}>내 Claude에서 할 일 고르기</button>
    {services.some(([,enabled])=>enabled)&&<small>기존 팀 공용 연결 · {services.filter(([,enabled])=>enabled).map(([name])=>name).join(", ")}. 개인 Claude와 별도예요.</small>}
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

  </section>;
}

const itemIcons={code:Code2,video:Video,slides:Presentation,script:NotebookPen,talk:Mic2,report:FileText};

export function Studio(props) {
  const {v,view,go,ask}=props;
  const [opened,setOpened]=useState(null);
  if(view.videoDemo)return <section className="studio work-board"><ProductionDownload key={view.plan.id} {...props}/></section>;
  return <section className="studio work-board">
    <div className="board-bar"><h2>산출물별 제작 순서</h2>
      {view.talk&&view.plan.slides.length>0&&<button className="quiet" onClick={()=>go("plan","talk")}><Presentation/>발표 구성</button>}
    </div>
    <div className="records">
      <div className="row-labels task-grid" aria-hidden="true"><span>산출물</span><span>담당</span><span>기한</span><span/></div>
      {view.items.map((i,n)=>{
        const Icon=itemIcons[i.kind]||Paperclip;
        return <div className="record" key={n}>
          <button className="record-button task-grid" aria-expanded={opened===n} onClick={()=>setOpened(opened===n?null:n)}>
            <span className="row-title"><Icon/>{i.name}{i.kind==="video"&&v.brief.video_seconds&&<small>{v.brief.video_seconds}초</small>}</span>
            <Person v={v} name={i.owner}/><When date={i.due} today={v.production.today}/><ChevronRight className="chev" size={15}/>
          </button>
          {opened===n&&<div className="row-more">
            <p><b>첫 작업</b>{i.first}</p><p><b>사용 도구</b>{i.tool}</p><p><b>완료 기준</b>{i.check}</p>
            {ask&&<button className="textbutton" onClick={()=>ask("지금 팀이 정한 목적과 근거로 "+i.name+" 초안을 만들어 줘. "+i.check+" 기준으로 검토하고, 모르는 결과는 표시해 줘. 외부에는 보내지 마.")}>대화에서 초안 만들기</button>}
          </div>}
        </div>;
      })}
    </div>
    <ProductionDownload key={view.plan.id} {...props}/>
  </section>;
}
