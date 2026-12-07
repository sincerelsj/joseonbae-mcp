import { useCallback, useEffect, useRef, useState } from "react";
import { Intake } from "./intake.jsx";
import { Checklist, Plan } from "./plan.jsx";
import { Team } from "./team.jsx";
import { ProjectFolder } from "./folder.jsx";
import { Studio } from "./studio.jsx";
import { Personal } from "./personal.jsx";
import { projectBrief } from "./personal.js";

export function unpack(result) {
  const text = (result.content || []).filter(x=>x.type==="text").map(x=>x.text).join("\n");
  if (result.isError) {
    if (/\bvalidation errors? for \w+/i.test(text)) throw Error("입력한 값의 형식이 맞지 않아요. 날짜·숫자와 필수 항목을 확인한 뒤 다시 저장해 주세요.");
    throw Error(text.replace(/^Error executing tool [\w.-]+:\s*/i, "") || "처리하지 못했어요. 다시 시도해 주세요.");
  }
  if (result.structuredContent) {
    const archive = (result.content || []).find(item => item.type === "resource" && item.resource.mimeType === "application/zip");
    return archive ? {...result.structuredContent, archive: archive.resource} : result.structuredContent;
  }
  try { return JSON.parse(text); } catch { return {text}; }
}
const tabs = ["프로젝트","계획·발표","팀 활동","제출 점검","프로젝트 폴더","제작·연결","내 Claude"];
const memoryKey = "joseonbae-local-project";
const roleMemoryKey = "joseonbae-local-tab-roles";

function sampleTeam() {
  const start=Date.now()+9*3600000;
  const date=day=>new Date(start+day*86400000).toISOString().slice(0,10);
  return {title:"빈 강의실 찾기 · 예시",reference_status:"none",purpose:"공강 시간에 공부할 장소를 찾는 시간을 줄인다.",
    target_user:"수업 사이에 빈 강의실을 찾는 통학생",success_criteria:"첫 이용자 5명 중 4명이 도움 없이 1분 안에 찾는지 검증",
    members:[{name:"하늘",role:"기획·발표"},{name:"윤",role:"개발"},{name:"여름",role:"영상"},{name:"해솔",role:"디자인"}],
    start_date:date(0),due_date:date(7),presentation_date:date(8),deliverables:["웹앱","시연 영상","PPT","발표 대본"],
    video_seconds:60,presentation_required:true,presentation_minutes:7,audience:"수강생",submission_format:"LMS에 시연 링크, MP4, PPTX, 대본 제출"};
}

function readTabRoles() {
  try { return JSON.parse(sessionStorage.getItem(roleMemoryKey)); }
  catch { return null; }
}

export function ProjectRoom({ bridge }) {
  const [v,setV]=useState(null),[tab,setTab]=useState(tabs[0]),[busy,setBusy]=useState(false),[error,setError]=useState(""),
    [join,setJoin]=useState(false),[code,setCode]=useState(""),[savedKey,setSavedKey]=useState(()=>bridge.host?"":localStorage.getItem(memoryKey)||"");
  const current=useRef(null), locked=useRef(false), errorBox=useRef(null);
  const sample=useRef(false);
  const [localRoles,setLocalRoles]=useState(()=>bridge.host ? null : readTabRoles());
  const accept=useCallback(value=>{
    if(!value?.project_key) return;
    if(current.current?.project_key===value.project_key && current.current.revision>value.revision) return;
    if(current.current?.project_id!==value.project_id) setTab(tabs[0]);
    current.current=value; setV(value);
    if(!bridge.host&&!sample.current){
      const roles=readTabRoles();
      const sameRoles=roles?.projectId===value.project_id &&
        (roles.owner===value.project_key || roles.member===value.project_key);
      const bookmark=sameRoles ? roles.owner : value.project_key;
      if(!sameRoles) sessionStorage.removeItem(roleMemoryKey);
      setLocalRoles(sameRoles ? roles : null);
      localStorage.setItem(memoryKey,bookmark);
      setSavedKey(bookmark);
    }
  },[bridge]);
  useEffect(()=>bridge.subscribe(accept),[bridge,accept]);
  useEffect(()=>{if(error) errorBox.current?.focus();},[error]);
  async function call(name,args={}) {
    if(locked.current)return null;
    locked.current=true;setBusy(true);setError("");
    try {
      const withKey=!["create_project","join_project"].includes(name)&&current.current;
      let previousOwner;
      if(name==="join_project" && !bridge.host){
        const previousKey=localStorage.getItem(memoryKey);
        if(previousKey){
          // A previously saved project may have expired. Its key must not block a new invitation.
          try { previousOwner=await bridge.call("get_project",{project_key:previousKey}); } catch {}
        }
      }
      const value=await bridge.call(name,withKey?{project_key:current.current.project_key,...args}:args);
      if(previousOwner?.access==="owner" && value.access==="member" && previousOwner.project_id===value.project_id){
        sessionStorage.setItem(roleMemoryKey,JSON.stringify({projectId:value.project_id,
          owner:previousOwner.project_key,member:value.project_key,actor:value.actor}));
      }
      accept(value);return value;
    } catch(e) {
      setError(e.message||"저장하지 못했습니다. 잠시 후 다시 시도해 주세요.");
      if(current.current && ["sync_notion","book_team_meeting","send_slack"].includes(name)){
        try {accept(await bridge.call("get_project",{project_key:current.current.project_key}));} catch {}
      }
      return null;
    }
    finally {locked.current=false;setBusy(false);}
  }
  async function ask(message) {
    try{setError("");await bridge.ask(message);}catch(e){setError(e.message);}
  }
  function home(){sample.current=false;current.current=null;setV(null);setError("");setJoin(false);setCode("");}
  async function trySample(){
    sample.current=true;
    const created=await call("create_project",{initial:sampleTeam()});
    if(!created){sample.current=false;return;}
    const slides=[
      ["공강 한 시간","수업 사이 빈 강의실을 찾기 어렵다.","수업까지 한 시간, 어디에서 공부하시나요? 오늘은 빈 강의실을 찾는 과정에 집중했습니다.",60],
      ["선택 기준","건물과 사용할 시간을 먼저 고른다.","현재 위치와 수업 시간을 기준으로 후보를 좁히는 방법을 제안합니다.",90],
      ["검색부터 결과까지","시연 영상과 함께 빈 강의실 검색과 결과가 없는 경우를 확인한다.","지금부터 검색 과정을 보겠습니다. 결과가 없을 때는 다른 시간대를 선택할 수 있습니다.",180],
      ["검증 계획","첫 이용자 5명 중 4명이 1분 안에 찾는지 확인할 예정이다.","아직 검증 전입니다. 처음 쓰는 학생이 도움을 요청하는 지점도 관찰하겠습니다.",60],
      ["질문과 다음 단계","시간표가 바뀌면 빈 강의실 정보도 달라질 수 있다.","시간표가 바뀌었을 때 어떻게 알려 주면 좋을까요? 의견을 듣겠습니다.",30]
    ].map(([title,point,narration,seconds])=>({title,point,narration,seconds,speaker:"하늘"}));
    if(await call("draft_plan",{slides,expected_revision:created.revision}))setTab(tabs[5]);
  }
  async function saveFile(name,type,make) {
    try {setError("");await bridge.saveFile(name,type,make());}
    catch(e){setError(e.message||"파일을 내려받지 못했습니다.");}
  }
  const shared=v?{v,call,ask:bridge.ask?ask:null,saveFile,onTeam:()=>setTab(tabs[2])}:{};
  return <main className={bridge.host?"shell embedded":"shell"}>
    <header className="top"><div className="brand"><span className="book" aria-hidden="true">조</span>조선배<span className="wordmark">팀 프로젝트</span></div>
      {v ? <div className="actions"><button className="quiet" onClick={()=>call("get_project")} disabled={busy}>새로고침</button>
        {!bridge.host&&<button className="quiet" onClick={home}>처음으로</button>}</div> : <small>{bridge.host?"팀 프로젝트":"로컬 미리보기"}</small>}</header>
    {error&&<div ref={errorBox} role="alert" tabIndex={-1} className="error">{error}<button className="quiet" onClick={()=>setError("")} aria-label="오류 닫기">×</button></div>}
    {v?.connection_notice && <p className="suggest" role="status">{v.connection_notice}</p>}
    {busy&&<div className="progressline" role="status" aria-label="처리 중"/>}
    {!v ? <section className="welcome"><div className="welcome-main"><h1>팀플, 어디부터<br/>시작할까요?</h1>
      <p>과제 안내문이 있으면 먼저 읽고, 빠진 조건만 물어볼게요. 팀원과 역할, 마감까지 한곳에서 정리해요.</p>
      <div className="actions"><button className="primary" disabled={busy} onClick={()=>call("create_project")}>새 프로젝트 시작 <span aria-hidden="true">→</span></button>
        {savedKey&&<button disabled={busy} onClick={()=>call("get_project",{project_key:savedKey})}>지난 프로젝트 열기</button>}
        <button className="quiet" onClick={()=>setJoin(!join)}>팀원으로 참여</button></div>
      {!bridge.host&&<><button className="textbutton" disabled={busy} onClick={trySample}>4인 팀 예시로 둘러보기</button>
        <p><a href="/starter.zip" download>일반 채팅에서 쓸 시작 폴더 받기</a></p></>}
      {join&&<form className="inlineform" onSubmit={e=>{e.preventDefault();call("join_project",{invite_code:code.trim()});}}><label>대표에게 받은 1회용 코드<input required value={code} onChange={e=>setCode(e.target.value)} /><small>각자 본인 브라우저에서 참여해 주세요.</small></label><button>참여</button></form>}
      </div><div className="welcome-side"><h2>팀 프로젝트에서 정리할 것</h2><ul><li><strong>과제 조건</strong><span>목적 · 기간 · 제출 양식</span></li>
      <li><strong>팀원과 역할</strong><span>희망 역할 · 담당 업무 · 기한</span></li><li><strong>결과물</strong><span>제출 점검 · 발표 구성과 시간</span></li></ul></div></section>
      : <><div className="projecthead"><div><p className="overline">{v.access==="owner"?"팀 대표":v.actor+" · 팀원"}</p><h1>{v.brief.title||"새 팀 프로젝트"}</h1></div>
        <div className="facts"><span>팀원 <b>{v.brief.members.length}명</b></span><span>마감 <b>{v.brief.due_date||"미정"}</b></span></div></div>
        {sample.current&&<p className="suggest">연습용 팀이에요. 처음으로 돌아가면 이전 프로젝트를 다시 열 수 있어요.</p>}
        {localRoles?.projectId===v.project_id && <div className="actions"><button disabled={busy}
          onClick={()=>call("get_project",{project_key:v.access==="owner"?localRoles.member:localRoles.owner})}>
          {v.access==="owner" ? localRoles.actor+" 팀원 화면 열기" : "대표 화면으로 돌아가기"}</button></div>}
        <nav aria-label="프로젝트 메뉴">{[0,1,2,5,6,3,4].map(i=><button key={tabs[i]} aria-current={tabs[i]===tab?"page":undefined} onClick={()=>setTab(tabs[i])}>{tabs[i]}</button>)}</nav>
        <fieldset disabled={busy} className="workspace" key={v.project_key}>
          {tab===tabs[0]&&<Intake {...shared} onPlan={()=>setTab(tabs[1])}/>}
          {tab===tabs[1]&&<Plan {...shared} goIntake={()=>setTab(tabs[0])}/>}
          {tab===tabs[2]&&<Team {...shared}/>}
          {tab===tabs[3]&&<Checklist {...shared}/>}
          {tab===tabs[4]&&<ProjectFolder key={v.project_key} v={v} callProject={call} bridge={bridge}/>}
          {tab===tabs[5]&&<Studio {...shared} bridge={bridge} go={i=>setTab(tabs[i])}/>}
          <div hidden={tab!==tabs[6]}><Personal initial={projectBrief(v)} bridge={{saveFile:bridge.saveFile.bind(bridge),openLink:bridge.openLink}}/></div>
        </fieldset></>}
  </main>;
}
