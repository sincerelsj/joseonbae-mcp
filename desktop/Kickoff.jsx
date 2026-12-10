import { useRef, useState } from "react";
import { ArrowLeft, ArrowRight, BookOpenText, Check, ChevronRight } from "lucide-react";
import { Personal } from "../ui/personal.jsx";
import { demoBrief, demoNames, focusTasks, kickoffRequest, startModes } from "./kickoff.js";
import { modes } from "../ui/personal.js";
import { version } from "./manifest.json";
import { noticeFor } from "../ui/contest.js";
import { Rehearsal } from "./Rehearsal.jsx";
import { TeamMemory } from "./TeamMemory.jsx";

function Kickoff({bridge,params}) {
  const example=params.mode===startModes[1];
  const knownSize=example?undefined:params.teamSize;
  const [demo,setDemo]=useState(example);
  const [stage,setStage]=useState(example?2:0);
  const [team,setTeam]=useState(example?demoNames:"");
  const [brief,setBrief]=useState(params.brief||"");
  const [source,setSource]=useState("memo");
  const [focus,setFocus]=useState(Object.keys(focusTasks)[0]);
  const [info,setInfo]=useState("");
  const [busy,setBusy]=useState(false);
  const preview=useRef(null);
  const teamLabel=team.trim()||(knownSize?knownSize+"명 · 별칭은 나중에 정하기":"");
  const request=kickoffRequest({team:teamLabel,brief,source,focus,demo});
  const notice=noticeFor(brief);
  function go(n){setInfo("");setStage(n);}
  function pickDemo(on){
    setDemo(on);setTeam(on?demoNames:"");setBrief(on?demoBrief:(example?"":params.brief||""));
    setSource("memo");go(on?2:0);
  }
  async function send(copy){
    if(busy)return;
    setBusy(true);
    try{
      if(copy){await navigator.clipboard.writeText(request);setInfo("복사했어요. 현재 대화에 붙여넣어 주세요.");}
      else {await bridge.ask(request);setInfo("현재 대화에 요청했어요. 이어지는 질문에 답해 주세요.");}
    }catch{
      preview.current?.focus();preview.current?.select();
      setInfo("요청문을 선택했어요. Ctrl+C 또는 ⌘C로 복사해서 대화에 붙여넣으세요.");
    }finally{setBusy(false);}
  }
  return <section className="kickoff stack">
    <div className="sectionline">
      <span className="overline">{demo?"4인 영상팀 예시":"팀플 시작"} · {stage+1} / 4</span>
      {stage>0&&<button className="quiet" disabled={busy} onClick={()=>go(stage-1)}><ArrowLeft size={14}/> 이전</button>}
    </div>
    <h2 aria-live="polite">{[knownSize&&!demo?knownSize+"명은 어떤 이름으로 부를까요?":"누구와 함께하나요?","과제 안내나 정해 둔 내용이 있나요?","무엇부터 같이 할까요?",focus][stage]}</h2>
    {stage===0&&<>
      <label>팀원 별칭 또는 인원
        <input maxLength={220} value={team} onChange={e=>setTeam(e.target.value)} placeholder={knownSize&&!demo?"별칭은 나중에 정해도 돼요":"예) 하늘, 윤, 여름, 해솔 또는 4명"}/>
      </label>
      <div className="actions">
        <button className="primary" disabled={!teamLabel} onClick={()=>go(1)}>{team.trim()?"다음":"인원만으로 계속"}<ArrowRight size={15}/></button>
        {!demo&&!team.trim()&&!brief&&!knownSize&&<button className="quiet" onClick={()=>pickDemo(true)}>4인 영상팀 예시로 시작</button>}
      </div>
    </>}
    {stage===1&&<>
      <label>과제 메모나 공개 요강 링크
        <textarea rows={4} maxLength={3000} value={brief} onChange={e=>setBrief(e.target.value)} placeholder="목표, 산출물, 마감 중 아는 것만 적어 주세요."/>
      </label>
      {notice?<div className="kick-summary" role="status">{notice.split("\n").slice(0,3).map(x=><p key={x}>{x}</p>)}<p>최신 공지와 비교한 뒤 진행하세요.</p></div>:
        <p className="muted">비 마이 에이전트 공식 링크는 저장한 조건을 보여 줘요. 다른 요강은 본문을 붙여 넣거나 채팅에 PDF를 첨부하세요.</p>}
      <div className="actions">
        {brief.trim()&&<button className="primary" onClick={()=>{setSource("memo");go(2);}}>이 내용으로 계속</button>}
        <button onClick={()=>{setSource("attached");go(2);}}>채팅에 올린 자료 쓰기</button>
        <button className="quiet" onClick={()=>{setSource("none");go(2);}}>{brief.trim()?"추가 자료 없음":"자료 없이 시작"}</button>
      </div>
    </>}
    {stage===2&&<>
      <div className="kick-summary"><p>{teamLabel}</p>
        {brief.trim()&&<p>{notice?notice.split("\n").slice(0,2).join(" · "):brief.trim().slice(0,165)+(brief.trim().length>165?"…":"")}</p>}
        {source==="attached"&&<p>채팅에 올린 자료를 함께 검토해요.</p>}</div>
      <div className="kick-options">{Object.keys(focusTasks).filter(k=>!demo||k!=="Slack 기록 확인").map(k=>
        <button key={k} onClick={()=>{setFocus(k);go(3);}}>{k}<ChevronRight size={16}/></button>)}</div>
    </>}
    {stage===3&&<>
      <p className="muted">{focus==="Slack 기록 확인"?"Claude에서 본인의 Slack 연결이 필요해요. 읽을 범위는 채팅에서 직접 정해요.":"이 요청은 개인 대화에만 전달돼요. 팀 공지나 실제 투표는 별도로 진행하세요."}</p>
      <textarea readOnly aria-label="시작 요청문" ref={preview} rows={8} value={request}/>
      <div className="actions">
        {bridge.ask&&<button className="primary" disabled={busy||info.startsWith("현재 대화에 요청")} onClick={()=>send(false)}>{info.startsWith("현재 대화에 요청")?<><Check size={16}/> 전달했어요</>:"현재 채팅에서 시작"}</button>}
        <button disabled={busy} className={bridge.ask?"":"primary"} onClick={()=>send(true)}>요청문 복사</button>
      </div>
      {info&&<p role="status" className="muted">{info}</p>}
    </>}
    {demo&&<button className="textbutton" disabled={busy} onClick={()=>pickDemo(false)}>내 팀으로 시작하기</button>}
  </section>;
}

export function DesktopRoom({params,bridge,offline,notice}) {
  const [guided,setGuided]=useState(!offline&&startModes.includes(params.mode??startModes[0]));
  const [rehearsing,rehearse]=useState(false);
  return <main className="shell personal-shell">
    <header className="top">
      <div className="brand"><BookOpenText size={21}/>조선배<span className="wordmark">{offline?"오프라인":version}</span></div>
      {!rehearsing&&<button className="quiet" onClick={()=>setGuided(!guided)}>{guided?"개인 도구":"팀플 시작"}</button>}
    </header>
    <TeamMemory bridge={bridge} teamApiOrigin={offline?"":params.teamApiOrigin}/>
    {notice&&<p role="status" className="suggest">{notice}</p>}
    {rehearsing&&<Rehearsal exit={()=>rehearse(false)}/>}
    {offline&&!guided&&!rehearsing&&<div className="practice-entry"><span>처음이라면 로그인 없이 한 표부터 던져 보세요.</span><button onClick={()=>rehearse(true)}>4인 영상팀 체험하기</button></div>}
    <div hidden={!guided||rehearsing}><Kickoff bridge={bridge} params={params}/></div>
    <div hidden={guided||rehearsing}><Personal initial={params.mode===startModes[1]?"":params.brief} startMode={modes.includes(params.mode)?params.mode:modes[0]} bridge={bridge} standalone={offline}/></div>
  </main>;
}
