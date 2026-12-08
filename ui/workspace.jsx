import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft, ArrowRight, BookOpenText, CalendarDays, Check, ChevronDown,
  ChevronRight, Circle, CircleCheck, CircleDashed, CircleDot, ClipboardCheck, Ellipsis, Files,
  FolderOpen, ListFilter, ListTodo, NotebookPen, PencilLine, Presentation, RefreshCw,
  School, Settings2, UsersRound, FileText, ClipboardList, Video, Code2, Image as ImageIcon
} from "lucide-react";

import { noticeURL } from "./example.js";

const shortDate = (s, weekday=false) => {
  if (!s) return "기한 미정";
  const date=new Date(s+"T00:00:00Z");
  return date.getUTCMonth()+1+"월 "+date.getUTCDate()+"일"+(weekday?" ("+"일월화수목금토"[date.getUTCDay()]+")":"");
};

export function layoutFor(v) {
  const owner=v.access==="owner", proposed=!!v.draft, plan=v.draft||v.plan;
  const ready=!!plan && (proposed || !v.plan_outdated);
  const items=v.production?.items || [];
  const videoDemo=v.video_example;
  const team=!!v.brief.members.length;
  const outputs=ready && items.length>0;
  const check=!!v.checklist?.items?.length && (!!v.plan||v.checklist.items.some(i=>i.evidence||i.local_path));
  const main=ready?"work":"info";
  const tabs = [
    [main,ready?"할 일":"프로젝트",ready?ListTodo:FileText],
    ...(outputs?[videoDemo?["make","웹툰·영상",Video]:["make","산출물",Files]]:[]),
    ...(team?[["team","팀 활동",UsersRound]]:[]),
    ...(check?[["check","제출 점검",ClipboardCheck]]:[])
  ];
  const review=!owner&&proposed&&v.assignment_members?.includes(v.actor);
  const action=proposed ? (owner?"분담안 검토":review?"내 분담 확인하기":"분담안 보기") : "전체 계획";
  const stages = {
    gather:"팀방", info:"프로젝트 정보", plan:v.presentation?"계획·발표":"역할과 일정",
    files:"프로젝트 폴더", personal:"개인 도구", ...(videoDemo&&ready?{week:"7일 일정과 알림"}:{})
  };
  return {owner,proposed,plan,ready,main,tabs,action,stages,items,videoDemo,
    talk:!!v.presentation,video:items.some(i=>i.kind==="video")};
}

// A normal disclosure keeps its links in keyboard order and works in embedded hosts.
export function Popover({label,icon:Icon,children,caption,disabled,align="right"}) {
  const [open,setOpen]=useState(false);
  const root=useRef(null),trigger=useRef(null);
  useEffect(()=>{
    if(!open)return;
    const dismiss=e=>{if(!root.current?.contains(e.target))setOpen(false);};
    const key=e=>{if(e.key==="Escape"){setOpen(false);trigger.current?.focus();}};
    document.addEventListener("pointerdown",dismiss);
    document.addEventListener("focusin",dismiss);
    document.addEventListener("keydown",key);
    return ()=>{
      document.removeEventListener("pointerdown",dismiss);
      document.removeEventListener("focusin",dismiss);
      document.removeEventListener("keydown",key);
    };
  },[open]);
  return <div ref={root} className="popover">
    <button type="button" ref={trigger} className={"quiet "+(caption?"filter-button":"icon-button")}
      disabled={disabled} aria-expanded={open} aria-label={label} title={label} onClick={()=>setOpen(!open)}>
      <Icon size={caption?15:19}/>{caption}
    </button>
    {open&&<div className={"flyout "+align} onClick={e=>{if(e.target.closest("button")){setOpen(false);trigger.current?.focus();}}}>{children}</div>}
  </div>;
}

export function TopBar({v,view,bridge,sample,busy,home,refresh,go,changeRole,practiceAs,inGather}) {
  const name=<> <BookOpenText size={21} strokeWidth={2.1}/>조선배</>;
  return <header className="top">
    <div className="crumbs">
      {v&&!bridge.host?<button className="brand" aria-label="처음으로" title="처음으로" onClick={home} disabled={busy}>{name}</button>:<div className="brand">{name}</div>}
      <ChevronRight size={13}/><span>팀 프로젝트</span>
      {sample&&<span className="demo-label" title="기존 프로젝트와 별개로 연습할 수 있어요">가상 팀</span>}
    </div>
    {v&&<div className="top-tools">
      {sample&&practiceAs?<select className="practice-role" aria-label="가상 팀 역할 전환" title="가상 팀원으로 투표하고 분담을 검토하세요"
          value={view.owner?"":v.actor} disabled={busy} onChange={e=>practiceAs(e.target.value)}>
        <option value="">팀 대표</option>{v.brief.members.map(m=><option key={m.name} value={m.name}>{m.name} · 팀원</option>)}
      </select>:<span className="role-label">{view.owner?"팀 대표":v.actor+" · 팀원"}</span>}
      <button className="quiet icon-button" aria-label="새로고침" title="새로고침" onClick={refresh} disabled={busy}><RefreshCw size={16}/></button>
      {!inGather&&<button className="quiet g-door" disabled={busy} onClick={()=>go("gather")}><UsersRound/>팀방</button>}
      <Popover label="프로젝트 도구" icon={Ellipsis} disabled={busy}>
        <button onClick={()=>go("info")}><Settings2/>프로젝트 정보</button>
        {view.videoDemo&&view.ready&&<button onClick={()=>go("week")}><CalendarDays/>7일 일정과 알림</button>}
        {(view.plan||!v.intake.next||!view.owner)&&<button onClick={()=>go("plan")}><ClipboardList/>{view.stages.plan}</button>}
        <button onClick={()=>go("files")}><FolderOpen/>프로젝트 폴더</button>
        <button onClick={()=>go("personal")}><NotebookPen/>개인 도구</button>
        {!bridge.host&&<><hr/><button onClick={home}><ArrowLeft/>시작 화면으로</button></>}
      </Popover>
    </div>}
    {changeRole&&<div className="role-switch">{changeRole}</div>}
  </header>;
}

function ProjectIcon({v,view}) {
  const single=view.items.length===1&&view.items[0].kind;
  const Icon=({video:Video,code:Code2,script:NotebookPen,talk:Presentation,slides:ImageIcon,report:FileText})[single]||
    (/강의실|캠퍼스|학교/.test(v.brief.title||"")?School:FolderOpen);
  return <span className="page-glyph"><Icon size={31} strokeWidth={1.65}/></span>;
}

export function PageHead({v,view,page,go,sample}) {
  const b=v.brief;
  const overview=view.tabs.some(([key])=>key===page);
  const onBoard=overview&&view.ready;
  const title=sample ? b.title?.replace(/ · 예시$/,"") : b.title;
  const showTitle=overview;
  const review=onBoard && page==="work";
  return <>
    {!overview&&<button className="quiet back" onClick={()=>go(view.main)}><ArrowLeft/>{title||"프로젝트"}</button>}
    <div className={"page-head"+(onBoard?" on-board":"")}>
      <div className="title-line">
        {onBoard&&<ProjectIcon v={v} view={view}/>}
        <div className="title-copy">
          <h1>{showTitle?(title||"새 팀 프로젝트"):view.stages[page]}</h1>
          {onBoard&&b.purpose&&<p className="purpose">{b.purpose}</p>}
        </div>
        {review&&<button className={view.proposed?"primary action-plan":"action-plan"} onClick={()=>go("plan")}>{view.action}<ArrowRight size={15}/></button>}
      </div>
      {onBoard&&<div className="properties">
        <button title="과제 조건과 자료 확인" onClick={()=>go("info")}><CalendarDays/>{b.due_date?shortDate(b.due_date)+(view.videoDemo?" "+view.videoDemo.time:"")+" 마감":"마감 미정"}</button>
        {view.videoDemo&&<button title="일주일 일정과 알림 받기" onClick={()=>go("week")}><ListTodo/>7일 일정</button>}
        {view.talk&&view.plan.slides?.length>0&&<button title="발표 구성과 일정" onClick={()=>go("plan","talk")}><Presentation/>{b.presentation_date?shortDate(b.presentation_date)+" ":""}발표{b.presentation_minutes?" · "+b.presentation_minutes+"분":""}</button>}
        {!!b.members.length&&<button onClick={()=>go("team","people")}><UsersRound/>팀원 {b.members.length}명</button>}
        <button className="edit-info" onClick={()=>go("info")}><PencilLine/>조건 보기</button>
      </div>}
    </div>
    {overview&&(view.tabs.length>1||view.ready)&&<nav aria-label="프로젝트 메뉴" className="views">
      {view.tabs.map(([key,text,Icon])=><button key={key} aria-current={page===key?"page":undefined} onClick={()=>go(key)}>
        <Icon/>{text}{key==="make"&&!view.videoDemo&&<span aria-hidden="true" className="count">{view.items.length}</span>}
      </button>)}
    </nav>}
  </>;
}

const icons={"대기":Circle,"진행 중":CircleDot,"완료":CircleCheck,"제안":CircleDashed};
export function Person({v,name}) {
  const index=Math.max(0,v.brief.members.findIndex(m=>m.name===name));
  return <span className="person">{name&&<span aria-hidden="true" className={"avatar tint"+index%5}>{Array.from(name)[0]}</span>}{name||"미정"}</span>;
}
export function When({date,today,done}) {
  return <time className={date&&!done&&date<today?"late":""} dateTime={date||undefined}>{shortDate(date,true)}</time>;
}

export function WorkList({v,view,go,call}) {
  const {plan,proposed,owner}=view;
  const [filter,setFilter]=useState(()=>!owner&&plan.tasks.some(t=>t.owner===v.actor)?v.actor:"");
  const [all,setAll]=useState(false),[opened,setOpened]=useState(null);
  const names=Array.from(new Set(plan.tasks.map(t=>t.owner).filter(Boolean)));
  const person=names.includes(filter)?filter:"";
  const sorted=plan.tasks.filter(t=>!person||t.owner===person).sort((a,b)=>
    Number(a.status==="완료")-Number(b.status==="완료")||a.due.localeCompare(b.due));
  const next=sorted.filter(t=>t.status!=="완료");
  const current=all?sorted:next.slice(0,4);
  const today=view.videoDemo&&proposed?null:v.production?.today;
  const late=next.filter(t=>today&&t.due<today).length;
  const choose=name=>{setFilter(name);setOpened(null);setAll(false);};
  return <section className="work-board">
    <div className="board-bar">
      <h2>{all?"전체 업무":next.length?(view.videoDemo&&proposed?"제작 순서":"다가오는 업무"):"남은 업무"}{proposed&&<span className="badge draft">초안</span>}</h2>
      {names.length>1&&<Popover icon={ListFilter} label="담당자 필터" caption={<>{person||"담당자"}<ChevronDown size={14}/></>}>
        {["",...names].map(n=><button key={n} aria-pressed={person===n} onClick={()=>choose(n)}>
          {n?<Person name={n} v={v}/>:<span>전체 담당자</span>}{person===n&&<Check/>}</button>)}
      </Popover>}
    </div>
    {view.videoDemo&&proposed&&view.videoDemo.days[0]<v.production.today&&<small className="rehearsal">마감에서 거꾸로 잡은 7일 예시예요. 지난 날짜도 연습용으로 표시해요.</small>}
    {late>0&&<p className="late warning-note">기한이 지난 업무 {late}개가 있어요. 담당자와 새 기한을 정해 주세요.</p>}
    {current.length>0&&<div className="records">
      <div className="row-labels task-grid" aria-hidden="true"><span>업무</span><span>담당</span><span>기한</span><span></span></div>
      {current.map(t=>{
        const id=t.id??plan.tasks.indexOf(t), expanded=opened===id, state=proposed?"제안":(t.status||"대기");
        const Icon=icons[state]||Circle;
        return <div key={id} className="record">
          <button className="record-button task-grid" aria-expanded={expanded} onClick={()=>setOpened(expanded?null:id)}>
            <span className="row-title"><Icon className={state==="완료"?"finished":state==="진행 중"?"active-task":""}/><span>{t.title}</span><span className="sr">{state}</span></span>
            <Person v={v} name={t.owner}/><When date={t.due} today={today} done={state==="완료"}/>
            <ChevronRight className="chev" size={15}/>
          </button>
          {expanded&&<div className="row-more">
            {t.output&&<p><b>결과물</b>{t.output}</p>}
            {t.work_minutes!=null&&<p><b>예상 시간</b>실무 {t.work_minutes}분{t.coordination_minutes!=null?" · 조율 "+t.coordination_minutes+"분":""}</p>}
            {view.videoDemo&&<button className="textbutton" onClick={()=>t.title.includes("브레인스토밍")?go("team","ideas"):
              /파일|버전/.test(t.title)?go("files"):go("make")}>
              {t.title.includes("브레인스토밍")?"아이디어 모으기":/파일|버전/.test(t.title)?"파일 관리":"웹툰과 촬영 대본 보기"}<ArrowRight/></button>}
            {proposed?<button className="textbutton" onClick={()=>go("plan")}>{view.action}<ArrowRight/></button>:
              owner||t.owner===v.actor?<label className="status-select">진행 상태<select value={state} onChange={e=>call("set_task_status",{plan_id:plan.id,task_id:id,status:e.target.value})}>{["대기","진행 중","완료"].map(s=><option key={s}>{s}</option>)}</select></label>:<p><b>진행 상태</b>{state}</p>}
          </div>}
        </div>;
      })}
    </div>}
    {!current.length&&<div className="empty"><p>{person?person+" 님의 남은 업무가 없어요.":"모든 업무를 마쳤어요."}</p>
      {person?<button onClick={()=>choose("")}>팀 전체 보기</button>:view.tabs.some(([k])=>k==="check")&&<button onClick={()=>go("check")}>제출물 확인하기</button>}</div>}
    {(all||sorted.length>current.length)&&<button className="quiet expand-list" aria-expanded={all} onClick={()=>{setAll(!all);setOpened(null);}}><ChevronDown/>{all?"간단히 보기":"전체 업무 "+sorted.length+"개 보기"}</button>}
  </section>;
}

export function Welcome({call,join,setJoin,code,setCode,busy,savedKey,bridge,trySample,startGroup}) {
  const [url,setURL]=useState("");
  return <section className="welcome">
    <h1>팀 프로젝트</h1><p>과제 안내문이 있으면 먼저 읽고, 필요한 것만 물어볼게요.</p>
    {!bridge.host&&<section className="notice-start stack">
      <h2>비 마이 에이전트 · 영상 팀플</h2>
      <p>공식 링크나 PDF 하나로 가상 4명의 웹툰과 시연 영상 제작 일정을 만들어요.</p>
      <form className="notice-form" onSubmit={e=>{e.preventDefault();trySample({url:url.trim()||noticeURL});}}>
        <input aria-label="공식 요강 링크" type="url" placeholder={noticeURL} value={url} onChange={e=>setURL(e.target.value)} disabled={busy}/>
        <button className="primary" disabled={busy}>{busy?"준비 중…":"요강으로 시작"}</button>
      </form>
      <label className="pdf-pick"><FileText/>요강 PDF로 시작<input aria-label="요강 PDF" type="file" accept="application/pdf,.pdf" disabled={busy} onChange={e=>{
        const file=e.target.files?.[0];e.target.value="";if(file)trySample({file});
      }}/></label>
    </section>}
    <div className="start-options">
      <button onClick={startGroup} disabled={busy}><UsersRound/>새 팀방 만들기<ChevronRight/></button>
      {!bridge.host&&<button onClick={()=>trySample(undefined,"gather")} disabled={busy}><Video/>4인 영상팀으로 팀방 체험<ChevronRight/></button>}
      {savedKey&&<button onClick={()=>call("get_project",{project_key:savedKey})}><FolderOpen/>지난 프로젝트 열기<ChevronRight/></button>}
      <button onClick={()=>call("create_project")} disabled={busy}><PencilLine/>새 프로젝트 시작<ChevronRight/></button>
      <button aria-expanded={join} onClick={()=>setJoin(!join)}><UsersRound/>팀원으로 참여<ChevronRight/></button>
      {join&&<form className="inlineform" onSubmit={e=>{e.preventDefault();call("join_project",{invite_code:code.trim()});}}>
        <label>대표에게 받은 1회용 코드<input autoFocus required value={code} onChange={e=>setCode(e.target.value)}/></label><button className="primary">참여</button></form>}
      {!bridge.host&&<button onClick={()=>trySample()} disabled={busy} title="비 마이 에이전트 · 조선배 시연 영상 제작"><Video/>4인 팀 예시로 둘러보기<ChevronRight/></button>}
    </div>
    {!bridge.host&&<a className="starter" href="/starter.zip" download><FolderOpen/>일반 채팅에서 쓸 시작 폴더 받기</a>}
  </section>;
}
