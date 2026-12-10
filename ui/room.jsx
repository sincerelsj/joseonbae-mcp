import { useCallback, useEffect, useRef, useState } from "react";
import { Intake } from "./intake.jsx";
import { Checklist, Plan } from "./plan.jsx";
import { Team } from "./team.jsx";
import { ProjectFolder } from "./folder.jsx";
import { Studio, Sharing } from "./studio.jsx";
import { Personal } from "./personal.jsx";
import { projectBrief } from "./personal.js";
import { layoutFor, TopBar, PageHead, WorkList, Welcome } from "./workspace.jsx";
import { X } from "lucide-react";
import { noticeURL, noticeFile } from "./example.js";
import { Week } from "./week.jsx";
import { Gather } from "./gather.jsx";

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
  if (result._meta?.personal_connection) return result._meta.personal_connection;
  try { return JSON.parse(text); } catch { return {text}; }
}
const memoryKey = "joseonbae-local-project";
const roleMemoryKey = "joseonbae-local-tab-roles";

function readTabRoles() {
  try { return JSON.parse(sessionStorage.getItem(roleMemoryKey)); }
  catch { return null; }
}

export function ProjectRoom({ bridge }) {
  const [v,setV]=useState(null),[route,setRoute]=useState({page:"info"}),[busy,setBusy]=useState(false),[error,setError]=useState(""),
    [join,setJoin]=useState(()=>!bridge.host&&location.hash==="#join"),[code,setCode]=useState(""),[savedKey,setSavedKey]=useState(()=>bridge.host?"":localStorage.getItem(memoryKey)||"");
  const current=useRef(null), locked=useRef(false), errorBox=useRef(null);
  const sample=useRef(false);
  const [syncWarning,warn]=useState("");
  const practice=useRef(null);
  const [localRoles,setLocalRoles]=useState(()=>bridge.host ? null : readTabRoles());
  const accept=useCallback(value=>{
    if(!value?.project_key) return;
    if(current.current?.project_key===value.project_key && current.current.revision>value.revision) return;
    if(current.current?.project_id!==value.project_id) setRoute({page:value.team_question?"gather":layoutFor(value).main});
    current.current=value; setV(value);
    sample.current=!!value.is_example;
    if(practice.current?.id!==value.project_id)practice.current=null;
    if(value.video_example&&value.access==="owner"&&!practice.current)
      practice.current={id:value.project_id,owner:value.project_key,keys:new Map()};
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
      const withKey=!["create_project","join_project","start_video_example"].includes(name)&&current.current;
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
      accept(value);
      if(name==="join_project"&&!bridge.host&&location.hash==="#join")setRoute({page:"gather"});
      return value;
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
  function home(){
    if(!bridge.host && ["#example","#together","#join"].includes(location.hash))history.replaceState(null,"",location.pathname+location.search);
    sample.current=false;practice.current=null;current.current=null;setV(null);setError("");setJoin(false);setCode("");}
  useEffect(()=>{
    if(bridge.host||current.current||locked.current)return;
    if(location.hash==="#example")trySample();
    if(location.hash==="#together")trySample(undefined,"gather");

  },[bridge]);
  async function startGroup(){
    if(await call("create_project",{initial:{member_review_required:true}}))setRoute({page:"gather"});
  }
  // Background reads must never replace another participant or interrupt typing.
  useEffect(()=>{
    warn("");
    if(bridge.host||route.page!=="gather"||!v?.project_key)return;
    let alive=true,fetching=false;
    const key=v.project_key;
    const sync=async()=>{
      if(!alive||fetching||locked.current||document.hidden)return;
      fetching=true;
      try{
        const next=await bridge.call("get_project",{project_key:key});
        if(!alive||locked.current||current.current?.project_key!==key||next.project_key!==key)return;
        const changed=next.polls.some((p,i)=>p.expired!==current.current.polls[i]?.expired);
        if(next.revision>current.current.revision||(changed&&next.revision===current.current.revision))accept(next);
        warn("");
      }catch{if(alive)warn("연결 확인 중 · 다시 시도할게요");}
      finally{fetching=false;}
    };
    const timer=setInterval(sync,5000);
    document.addEventListener("visibilitychange",sync);
    return ()=>{alive=false;clearInterval(timer);document.removeEventListener("visibilitychange",sync);};
  },[bridge,route.page,v?.project_key,accept]);
  async function trySample(source={url:noticeURL},destination="work"){
    if(locked.current)return;
    try {
      const args=source.file?await noticeFile(source.file):source;
      const result=await call("start_video_example",destination==="gather"?{...args,guided:true}:args);
      if(result)setRoute({page:destination});
    } catch(e){setError(e.message);}
  }
  async function saveFile(name,type,make) {
    try {setError("");await bridge.saveFile(name,type,make());}
    catch(e){setError(e.message||"파일을 내려받지 못했습니다.");}
  }
  const view=v&&layoutFor(v);
  const requested=route.page;
  const available=view&&(view.stages[requested]||view.tabs.some(([id])=>id===requested));
  const page=available?requested:(view?.main??"home");
  function go(page,part){
    setRoute({page,part});
    setError("");
    if(!bridge.host)window.scrollTo(0,0);
  }
  const shared=v?{v,view,call,trySample,ask:bridge.ask?ask:null,saveFile,go,bridge,onTeam:()=>go("team","ideas")}:{};
  async function practiceAs(name) {
    const demo=practice.current;
    if (!demo||demo.id!==v.project_id)return;
    const key=name?demo.keys.get(name):demo.owner;
    const next=key?await call("get_project",{project_key:key}):
      await call("open_example_member",{project_key:demo.owner,member:name});
    if(next&&name)demo.keys.set(name,next.project_key);
  }
  const switchRole=localRoles&&v&&localRoles.projectId===v.project_id?
    <button disabled={busy} onClick={()=>call("get_project",{project_key:view.owner?localRoles.member:localRoles.owner})}>
      {view.owner?localRoles.actor+" 팀원 화면 열기":"대표 화면으로 돌아가기"}</button>:null;
  return <main className={bridge.host?"shell embedded":"shell"}>
    <TopBar inGather={page==="gather"} v={v} view={view} bridge={bridge} sample={!!v?.is_example} busy={busy} home={home} go={go}
      refresh={()=>call("get_project")} changeRole={switchRole} practiceAs={practice.current&&practiceAs}/>
    <div className="sheet">
      {error&&<div ref={errorBox} role="alert" tabIndex={-1} className="error">{error}<button className="quiet" onClick={()=>setError("")} aria-label="오류 닫기"><X/></button></div>}
      {v?.connection_notice && <p className="suggest" role="status">{v.connection_notice}</p>}
      {busy&&<div className="progressline" role="status" aria-label="처리 중"/>}
      {!v?<Welcome {...{call,join,setJoin,code,setCode,busy,savedKey,bridge,trySample,startGroup}}/>:
        <fieldset disabled={busy} className="workspace" key={v.project_key}>
          <PageHead {...shared} page={page} sample={!!v?.is_example}/>
          {page==="work"&&<WorkList {...shared} key={view.plan.id}/>}
          {page==="week"&&view.ready&&<Week {...shared}/>}
          {page==="info"&&<Intake {...shared} onPlan={()=>go("plan")}/>}
          {page==="plan"&&<Plan {...shared} initialPart={route.part} goIntake={()=>go("info")}/>}
          {page==="team"&&<Team {...shared} initialPart={route.part}/>}
          {page==="gather"&&<Gather {...shared} syncWarning={syncWarning}/>}
          {page==="check"&&<Checklist {...shared}/>}
          {page==="files"&&<div className="stack"><ProjectFolder v={v} callProject={call} bridge={bridge}/>
            {view.ready&&!view.proposed&&<Sharing {...shared}/>}</div>}
          {page==="make"&&<Studio {...shared}/>}
          <div hidden={page!=="personal"}><Personal initial={projectBrief(v)} project={view} schedule={page==="personal"&&route.part==="schedule"}
            bridge={{saveFile:bridge.saveFile.bind(bridge),openLink:bridge.openLink}}/></div>
        </fieldset>}
    </div>
  </main>;
}
