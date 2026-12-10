import { useState } from "react";
import { ArrowRight, Check, ChevronRight, Copy, FileText, UsersRound } from "lucide-react";
import { MemberInvites, RoleSurvey, VoteList, MeetingPanel } from "./team.jsx";
import { TeamConnections } from "./team-connections.jsx";
import { AssignmentReview } from "./plan.jsx";
import { pollCalendar } from "./calendar.js";

const names = v => v.brief.members.map(m => m.name);
const choices = {
  "아이디어": "이 과제에서 가장 먼저 해결하고 싶은 문제는 뭔가요?",
  "회의": "이번 회의에서 꼭 결정하고 싶은 한 가지가 있나요?",
  "진행": "지금까지 한 일과 다음 작업을 막고 있는 게 있다면 알려 주세요.",
  "자료": "함께 볼 파일의 이름과 버전, 또는 공유 가능한 링크를 남겨 주세요.",
  "검토": "초안에서 목표와 가장 어긋나는 부분은 어디인가요?"
};

export function CopyNote({text,label}) {
  const [state,setState]=useState("");
  return <div className="stack">
    <button type="button" onClick={async()=>{
      try {await navigator.clipboard.writeText(text);setState("copied");}
      catch {setState("manual");}
    }}>{state==="copied"?<Check/>:<Copy/>}{state==="copied"?"복사했어요":label}</button>
    {state==="manual"&&<label>길게 눌러 복사해 주세요<textarea value={text} readOnly onFocus={e=>e.target.select()}/></label>}
  </div>;
}

function TextSource({label,value,onChange,limit,placeholder,required=false}) {
  const [err,error]=useState("");
  async function read(e) {
    const file=e.target.files?.[0];e.target.value="";
    if(!file)return;
    try{
      if(!/\.(txt|md|csv)$/i.test(file.name)||file.size>65536)throw Error("64KB 이하의 텍스트 파일을 골라 주세요.");
      const next=[value,(await file.text()).trim()].filter(Boolean).join("\n");
      if(next.length>limit)throw Error("내용이 길어요. 필요한 부분만 붙여 넣어 주세요.");
      onChange(next);error("");
    }catch(e){error(e.message);}
  }
  return <div className="stack g-text">
    <label>{label}<textarea rows={3} required={required} value={value} maxLength={limit}
      placeholder={placeholder} onChange={e=>{onChange(e.target.value);error("");}}/></label>
    <div className="sectionline">
      <label className="pdf-pick"><FileText/>텍스트 파일에서 가져오기<input aria-label={label+" 파일"} type="file" accept=".txt,.md,.csv" onChange={read}/></label>
      <small>{value.length} / {limit}자</small>
    </div>
    {err&&<small role="alert">{err}</small>}
  </div>;
}

function Roster({v,call}) {
  const [raw,edit]=useState("");
  const roster=raw.split(/[\n,，]/).map(x=>x.trim()).filter(Boolean);
  const dup=new Set(roster.map(x=>x.toLowerCase())).size!==roster.length;
  const long=roster.some(n=>n.length>60)||roster.length>40;
  return <form className="stack" onSubmit={async e=>{
    e.preventDefault();
    if(!dup&&!long&&roster.length)await call("update_brief",{fields:{members:roster.map(name=>({name})),member_review_required:true},expected_revision:v.revision});
  }}>
    <h2>같이할 팀원을 뭐라고 부를까요?</h2>
    <TextSource label="팀원 이름이나 별칭" value={raw} onChange={edit} placeholder="예) 하늘, 윤, 여름, 해솔" limit={2400} required/>
    <small>{dup?"같은 이름이 있어요. 다른 별칭으로 구분해 주세요.":long?"한 사람당 60자 이내로 최대 40명까지 적어 주세요.":"본인도 포함해 쉼표나 줄바꿈으로 구분해 주세요. 역할은 나중에 정할 수 있어요."}</small>
    <button className="primary" disabled={!roster.length||dup||long}>{roster.length?roster.length+"명으로 시작":"팀원 확인"}<ArrowRight/></button>
  </form>;
}

function Compose({v,call,cancel,kind}) {
  const [prompt,setPrompt]=useState(kind==="아이디어"&&v.video_example?
    "웹툰 첫 컷에 담고 싶은, 팀플에서 가장 답답했던 순간은 언제였어요?":choices[kind]);
  const [context,edit]=useState("");
  return <form className="stack" onSubmit={async e=>{
    e.preventDefault();
    if(await call("open_team_question",{kind,question:prompt.trim(),context:context.trim(),expected_revision:v.revision}))cancel();
  }}>
    <label>함께 답할 질문<textarea rows={3} required value={prompt} onChange={e=>setPrompt(e.target.value)} maxLength={400}/></label>
    <details><summary>기존 메모나 링크가 있으면 같이 보여 주기{context?" · 입력됨":""}</summary>
      <TextSource label="팀에 공개할 내용" value={context} onChange={edit} limit={2400} placeholder="필요한 문단만 붙여 넣으세요. 비공개 정보는 빼 주세요."/>
    </details>
    <small>질문과 답은 이 팀에만 보여요. 자료 없이 질문부터 열어도 돼요.</small>
    <div className="actions"><button className="primary" disabled={!prompt.trim()}>질문 열기</button><button type="button" className="quiet" onClick={cancel}>돌아가기</button></div>
  </form>;
}

function Answers({item}) {
  return <div className="g-answers">{Object.entries(item.answers).map(([name,reply])=>
    <div key={name}><strong>{name}</strong><span>{reply}</span></div>)}</div>;
}

function Current({v,call,item}) {
  const mine=item.answers[v.actor]||"",owner=v.access==="owner";
  const [reply,edit]=useState(mine),[editing,setEditing]=useState(false);
  const count=Object.keys(item.answers).length;
  const max=item.kind==="아이디어"?60:400;
  return <section className="stack">
    <div className="sectionline"><small>{item.kind} 모으기</small><small aria-live="polite">{count} / {names(v).length}명 답변</small></div>
    <h2>{item.question}</h2>
    {item.context&&<blockquote>{item.context}</blockquote>}
    {!owner&&(!mine||editing)?<form className="stack" onSubmit={async e=>{
      e.preventDefault();if(await call("answer_team_question",{question_id:item.id,answer:reply.trim()}))setEditing(false);
    }}>
      <TextSource label="내 답변" value={reply} onChange={edit} limit={max} required placeholder={item.kind==="아이디어"?"예) 편집 한 번 맡았다가 파일 취합까지 다 했어요.":"짧게 적거나 준비한 내용을 붙여 넣어 주세요."}/>
      <div className="actions"><button className="primary" disabled={!reply.trim()}>팀에 답변 공유</button>{mine&&<button type="button" onClick={()=>{setEditing(false);edit(mine);}}>취소</button>}</div>
      <small>내 이름과 함께 팀에 공개돼요. 마치기 전까지 바꿀 수 있어요.</small>
    </form>:null}
    {mine&&!editing&&!owner&&<button type="button" onClick={()=>{edit(mine);setEditing(true);}}>내 답변 수정</button>}
    {count>0&&<Answers item={item}/>}
    {owner&&<>
      {!count&&<p className="muted">{v.is_example?"오른쪽 위에서 가상 팀원을 골라 한 줄씩 답해 보세요.":"아직 응답이 없어요. 아래에서 각 팀원의 참여 코드를 발급할 수 있어요."}</p>}
      <div className="actions">
        <button className={count?"primary":""} onClick={()=>call("close_team_question",{question_id:item.id,expected_revision:v.revision})}>
          {count?"답변 모으기 마치기":"빈 질문 닫기"}</button>
        <CopyNote key={count} label="안내문 복사" text={item.question+"\n조선배 팀방에서 한 줄씩 부탁해요. 현재 "+count+"/"+names(v).length+"명 참여"}/>
      </div>
      {count<names(v).length&&<small>지금 마치면 새 답변을 받을 수 없어요. 응답하지 않은 분의 의견은 비워 둬요.</small>}
    </>}
  </section>;
}

function Ballot({v,call,options,cancel}) {
  const [text,edit]=useState(options.join("\n")),[due,setDue]=useState("");
  const opts=[...new Set(text.split("\n").map(x=>x.trim()).filter(Boolean))];
  const [title,setTitle]=useState(v.video_example?"웹툰 첫 장면 정하기":"주제 정하기");
  return <form className="stack" onSubmit={async e=>{
    e.preventDefault();if(await call("start_poll",{kind:"주제",title,options:opts,closes_at:due+":00+09:00"}))cancel();
  }}>
    <label>투표에서 정할 것<input required maxLength={60} value={title} onChange={e=>setTitle(e.target.value)}/></label>
    <label>후보를 한 줄에 하나씩 적어 주세요<textarea required rows={4} value={text} onChange={e=>edit(e.target.value)}/></label>
    <label>응답 마감 · 한국 시간<input type="datetime-local" required value={due} onChange={e=>setDue(e.target.value)}/></label>
    <small>같은 후보는 한 번만 넣어요. 팀원별 한 표씩, 마감 전에는 변경할 수 있어요.</small>
    <div className="actions"><button className="primary" disabled={opts.length<2||opts.length>20||opts.some(x=>x.length>60)||!title.trim()}>팀방에 투표 열기</button><button type="button" onClick={cancel}>취소</button></div>
  </form>;
}

function OpenVotes({v,call,polls,saveFile}) {
  return polls.map(p=>{
    const until=p.closes_at?.slice(0,16).replace("T"," ");
    const minutes=(Date.parse(p.closes_at)-Date.now())/60000;
    const notice=[p.title,...p.options.map((o,i)=>(i+1)+". "+o),
      until?"응답 기한 "+until+" (한국 시간)":"","조선배 팀방에서 본인 이름으로 한 표씩 부탁해요."].filter(Boolean).join("\n");
    return <section key={p.id} className="stack">
      <VoteList {...{v,call}} polls={[p]}/>
      {!p.expired&&<div className="actions">
        <CopyNote key={notice} text={notice} label="투표 안내문 복사"/>
        {minutes>10&&<button onClick={()=>saveFile("주제투표-마감.ics","text/calendar",()=>pollCalendar(v,p))}>10분 전 알림 받기</button>}
      </div>}
      {!p.expired&&minutes>10&&<small>받은 파일을 개인 캘린더에 추가해 주세요. 기한이 바뀌면 기존 알림도 직접 바꿔 주세요.</small>}
    </section>;
  });
}

function Invite({v,call,bridge}) {
  if(v.access!=="owner")return null;
  if(v.is_example)return <small>연습용 팀이에요. 상단에서 팀원으로 바꿔 직접 답한 뒤 팀 대표로 돌아오세요.</small>;
  const local=bridge.host||["127.0.0.1","localhost","[::1]"].includes(location.hostname);
  return <details className="g-invite"><summary><UsersRound/>팀원 초대</summary>
    <div className="stack">
      <p className="muted">코드는 한 사람에게만 따로 전달하세요. 대표도 의견을 내거나 투표할 때는 본인 이름의 코드로 참여해요.</p>
      <MemberInvites members={names(v)} call={call}/>
      {local?<small>{bridge.host?"같은 서버에 연결된 조선배에서 참여할 수 있어요.":"이 주소는 이 PC에서만 열려요. 다른 브라우저나 시크릿 창에서 ‘팀원으로 참여’를 선택하세요. 다른 기기에서는 공용 서버 주소가 필요해요."}</small>:
        <CopyNote label="참여 화면 주소만 복사" text={location.origin+"/#join"}/>}
    </div>
  </details>;
}

export function Gather({v,view,call,go,bridge,saveFile,syncWarning}) {
  const [step,choose]=useState("");
  const item=v.team_question, owner=view.owner;
  const options=[...new Set(item?.kind==="아이디어"?Object.values(item.answers):v.ideas)];
  const polls=v.polls.filter(p=>!p.closed);
  const last=v.polls.at(-1);
  const active=item&&!item.closed;
  const cancel=()=>choose("");
  const latest=[...(item?.closed?[item]:[]),...(v.recent_questions||[]).slice().reverse()];
  const actions=[
    ["아이디어","브레인스토밍"],["roles","희망 역할"],["dates","회의 시간"],
    ...(owner?[["vote","주제 투표"],["회의","회의 안건"],["진행","진행 확인"],["자료","파일 모으기"],["검토","초안 검토"]]:[]),
    ...(view.proposed?[["review","분담 확인"]]:[])
  ];
  const menuItems=items=><div className="g-menu">{items.map(([id,label])=>
    <button key={id} type="button" onClick={()=>choose(id)}>{label}<ChevronRight/></button>)}</div>;
  const menu=<>{menuItems(actions.slice(0,4))}{actions.length>4&&<details>
    <summary>회의·자료·진행 점검 더 보기</summary>{menuItems(actions.slice(4))}</details>}</>;
  const back=<button className="textbutton" onClick={cancel}>← 팀방으로</button>;
  const control=step==="roles"?<><RoleSurvey {...{v,call}}/>{back}</>:
    step==="dates"?<><MeetingPanel {...{v,call,saveFile}}/>{back}</>:
    step==="review"&&v.draft?<><AssignmentReview key={v.draft.id} v={v} call={call} draft={v.draft}/><button onClick={()=>go("plan")}>전체 분담안 보기</button>{back}</>:
    step==="vote"&&owner?<Ballot {...{v,call,options,cancel}}/>:
    step==="아이디어"&&!owner?<><p>팀 질문이 열리기 전에도 후보를 제안할 수 있어요.</p><button onClick={()=>go("team","ideas")}>아이디어 남기기</button>{back}</>:
    choices[step]&&owner&&!active?<Compose key={step} {...{v,call,cancel,kind:step}}/>:null;
  const voted=last?.closed&&last.kind==="주제"&&v.topic;
  const askNext=owner&&item?.closed&&item.kind==="아이디어"&&options.length>=2&&!polls.length&&!voted;
  return <div className="gather stack">
    {!names(v).length&&owner?<Roster {...{v,call}}/>:<>
      <div className="sectionline">
        <small>{names(v).join(" · ")}</small>
        <small role="status">{bridge.host?"새로고침으로 답변 확인":syncWarning||"열어 둔 동안 자동 갱신"}</small>
      </div>
      {control||<>
        {active?<Current key={item.id} {...{v,call,item}}/>:polls.length?
          <section className="stack"><h2>지금 투표하고 있어요</h2>
            <OpenVotes {...{v,call,polls,saveFile}}/></section>:<>
          {voted&&<p className="g-answer"><Check/>정한 주제 · {v.topic}</p>}
          {last?.closed&&last.kind==="조장"&&!last.accepted&&<VoteList {...{v,call}} polls={[last]}/>}
          {askNext?<><h2>모은 의견으로 투표할까요?</h2>
            <Answers item={item}/>
            <button className="primary" onClick={()=>choose("vote")}>후보와 마감 정하기<ArrowRight/></button></>:
            <h2>{owner?(voted?"이제 누가 무엇을 맡을까요?":item?.closed?"다음엔 무엇을 정할까요?":"무엇부터 같이 정할까요?"):
              view.proposed?"내 분담을 확인해 볼까요?":"무엇을 팀에 알려 줄까요?"}</h2>}
          {!owner&&view.proposed&&<button className="primary" onClick={()=>choose("review")}>내 분담 확인</button>}
          {!askNext&&!voted?menu:<details><summary>다른 일 정하기</summary>{menu}</details>}
          {voted&&<div className="actions"><button className="primary" onClick={()=>choose("roles")}>희망 역할 확인</button>
            <button onClick={()=>choose("dates")}>회의 시간 맞추기</button></div>}
        </>}
        {active&&polls.length>0&&<details><summary>진행 중인 투표 {polls.length}개</summary><OpenVotes {...{v,call,polls,saveFile}}/></details>}
        <Invite {...{v,call,bridge}}/>
        {!v.is_example&&<TeamConnections key={v.project_id+v.actor} v={v} call={call}/>}
        {latest.length>0&&<details><summary>최근 질문과 답변</summary>{latest.map(x=>
          <section key={x.id} className="stack g-past"><strong>{x.question}</strong>{x.context&&<blockquote>{x.context}</blockquote>}<Answers item={x}/></section>)}</details>}
        <div className="actions g-related">
          {view.videoDemo&&view.ready?<button className="textbutton" onClick={()=>go("week")}>일주일 일정과 알림</button>:
            <button className="textbutton" onClick={()=>go("info")}>요강과 과제 조건</button>}
          {view.ready&&<button className="textbutton" onClick={()=>go("plan")}>분담과 마감</button>}
          <button className="textbutton" onClick={()=>go("team","ideas")}>투표 기록</button>
        </div>
      </>}
    </>}
  </div>;
}
