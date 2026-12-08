import { useEffect, useRef, useState } from "react";
import { noticeFor } from "./contest.js";
import { boards, connectors, localRecord, modes, nextDate, periods, personalCalendar, requestText, scheduleIssue } from "./personal.js";

function ShareIdea({idea}){
  const [line,setLine]=useState(idea);
  const [status,report]=useState("");
  const field=useRef(null);
  const value=line.trim(), length=Array.from(value).length;
  const sensitive=/(?:https?:\/\/|[\w.+-]+@[\w.-]+\.|(?:xox[baprs]|xapp|sk)-\S+|[A-Za-z0-9_-]{24,})/i.test(value);
  async function copy(){
    try{
      await navigator.clipboard.writeText(value);
      report("이 한 줄만 복사했어요. 팀에 아직 제출되지 않았어요.");
    }catch{
      field.current?.focus();field.current?.select();
      report("선택한 한 줄을 Ctrl+C 또는 ⌘C로 복사하세요.");
    }
  }
  return <section className="kick-summary stack">
    <label>Slack에 가져갈 한 줄<input ref={field} value={line} onChange={e=>{setLine(e.target.value);report("");}}/></label>
    <small>{length} / 60자{length>60?" · 60자 이내로 줄여 주세요.":sensitive?" · 링크, 이메일, 키를 지워 주세요.":""}</small>
    <div className="actions"><button type="button" className="primary" disabled={!length||length>60||sensitive} onClick={copy}>이 의견만 복사</button></div>
    {status&&<small role="status">{status}</small>}
    <small>조선배가 있는 Slack 채널에서 질문의 ‘내 의견 남기기’에 붙여 넣고 제출하세요. 질문이 보이지 않으면 @joseonbae 현황을 보내세요. 투표는 따로 열려요.</small>
  </section>;
}

export function Personal({initial="",startMode=modes[0],bridge={},standalone=false,project,schedule=false}) {
  const [mode,setMode]=useState(startMode), [edited,setBrief]=useState(null);
  const brief=edited??initial;
  const [notes,setNotes]=useState(""), [decisions,setDecisions]=useState(""), [candidates,setCandidates]=useState(""), [pick,setPick]=useState("");
  const [selected,setBoard]=useState(boards[0]),[service,setService]=useState("Slack");
  const [personalApp,setPersonalApp]=useState("Claude");
  const assistant=mode===modes[4]||mode===modes[1]?personalApp:"Claude";
  const [period,setPeriod]=useState("평일"),[time,setTime]=useState("09:00"),[date,setDate]=useState(()=>nextDate("평일","09:00"));
  const [status,report]=useState(""),[pending,setPending]=useState(false);
  const preview=useRef(null);
  useEffect(()=>{if(schedule){setMode(modes[3]);report("");}},[schedule]);
  const ideas=Array.from(new Set(candidates.split("\n").map(x=>x.trim()).filter(Boolean)));
  const chosen=ideas.includes(pick)?pick:"";
  const available=boards.filter((b,i)=>!project||(i!==1||project.talk)&&(i!==3||project.video));
  const board=available.includes(selected)?selected:available[0];
  const notice=noticeFor(brief);
  const options={mode,brief:notice||brief,notes,decisions,ideas,chosen,board,period,time,date,service,assistant};
  const issue=mode===modes[3]?scheduleIssue(options):"";
  const text=issue||requestText(options);
  const [destination,url]=assistant==="ChatGPT"?["ChatGPT 열기","https://chatgpt.com/"]:
    mode===modes[3]?["Claude 예약 목록 열기","https://claude.ai/scheduled-task"]:
    mode===modes[4]?["Claude 커넥터 열기","https://claude.ai/customize/connectors"]:["Claude 새 대화 열기","https://claude.ai/new"];
  function select(){preview.current?.focus();preview.current?.select();}
  async function perform(action){
    if(pending)return;
    setPending(true);
    try{
      if(action==="open"){
        await bridge.openLink(url);
        report("페이지 열기를 요청했어요. 자료는 직접 붙여넣으세요.");
      }else if(action==="record"){
        await bridge.saveFile(mode===modes[0]?"회의록.md":"아이디어-비교표.md","text/markdown",localRecord(options));
        report("개인 기록용 파일을 만들었어요. 다운로드 목록을 확인하세요.");
      }else if(action==="copy"){
        try{await navigator.clipboard.writeText(text);report("복사했어요. 본인 "+assistant+"에서 붙여넣으세요.");}
        catch{select();report("요청문을 선택했어요. Ctrl+C 또는 ⌘C로 복사하세요.");}
      }else if(action==="ask"){
        await bridge.ask(text);
        report("현재 대화에 요청문을 전달했어요. 실제 실행 여부는 응답에서 확인하세요.");
      }else{
        const calendar=action==="calendar";
        await bridge.saveFile(calendar?"팀플-점검.ics":"조선배-"+assistant+"-이어가기.md",calendar?"text/calendar":"text/markdown",calendar?personalCalendar(options):text+"\n");
        report(calendar?"캘린더에서 .ics를 열고 4회 일정과 알림을 확인하세요. Claude 예약은 별도예요.":"파일을 열어 내용을 확인한 뒤 "+assistant+"에 첨부하세요.");
      }
    }catch(e){report((e.message||"이 기능을 사용할 수 없어요.")+" 아래 요청문은 직접 복사할 수 있어요.");}
    finally{setPending(false);}
  }
  return <div className="personal stack" onChange={()=>report("")}>
    <div>{!project&&<><p className="overline">{standalone?"내 기기에서만 작업":"개인 작업"}</p><h2>팀플을 어디서 이어갈까요?</h2></>}
      <p className="muted">회의록과 아이디어는 여기서 바로 정리해요. 화면을 닫기 전에 파일로 받아 두세요.</p></div>
    <div className="actions switches" role="group" aria-label="작업 선택">{modes.map(m=>
      <button key={m} aria-pressed={mode===m} onClick={()=>{setMode(m);report("");}}>{m}</button>)}</div>
    <div className="columns"><section className="card stack">
      <label>과제 요약<textarea rows={4} maxLength={3000} value={brief} onChange={e=>setBrief(e.target.value)} placeholder="예) 조선배 시연 영상 · 4명 · 12월 11일까지 영상 링크 제출"/></label>
      {notice&&<div className="kick-summary" role="status">{notice.split("\n").slice(0,3).map(l=><p key={l}>{l}</p>)}<p>저장본을 개인 기록과 요청문에 반영했어요. 최신 공지를 확인하세요.</p></div>}
      {edited!==null&&initial&&edited!==initial&&<button className="textbutton" onClick={()=>setBrief(null)}>현재 과제 요약으로 되돌리기</button>}
      {mode===modes[0]&&<>
        <h3>첫 회의 · 20분</h3>
        <ol className="agenda">{[["2분","오늘 꼭 정할 한 가지는?"],["6분","어떤 후보가 목적에 맞나요?"],["5분","합의한 것과 보류한 것은?"],["5분","누가 언제까지 무엇을 맡나요?"],["2분","다음 확인은 언제 할까요?"]].map(([time,q])=><li key={q}><b>{time}</b>{q}</li>)}</ol>
        <label>회의 메모<textarea rows={3} value={notes} onChange={e=>setNotes(e.target.value)} placeholder="제안과 보류 의견을 적으세요."/></label>
        <label>확인한 결정<textarea rows={2} value={decisions} onChange={e=>setDecisions(e.target.value)} placeholder="예) 녹화 담당이 화요일까지 화면 촬영"/></label>
        {bridge.saveFile&&<button disabled={pending} onClick={()=>perform("record")}>회의록 받기</button>}
      </>}
      {mode===modes[1]&&<>
        <h3>팀에 제안할 한 가지를 골라 보세요</h3>
        <p>팀 질문을 과제 요약에 넣고 아래에서 개인 AI와 생각해 보세요. 이미 후보가 있으면 바로 적어도 돼요.</p>
        <label>아이디어를 한 줄에 하나씩<textarea rows={5} value={candidates} onChange={e=>setCandidates(e.target.value)} placeholder={"팀 대화로 시작하기\n빠진 제출물을 먼저 보여 주기"}/></label>
        <small>후보 {ideas.length}개 · 개인적으로 먼저 검토할 안을 고르세요. 팀 투표에는 반영되지 않아요.</small>
        {ideas.map(s=><button key={s} aria-pressed={chosen===s} onClick={()=>{setPick(s===chosen?"":s);report("");}}>{s}</button>)}
        {chosen&&<ShareIdea key={chosen} idea={chosen}/>}
        {bridge.saveFile&&<button disabled={pending||!ideas.length} onClick={()=>perform("record")}>아이디어 비교표 받기</button>}
      </>}
      {mode===modes[2]&&<>
        <label>만들 화면<select value={board} onChange={e=>setBoard(e.target.value)}>{available.map(b=><option key={b}>{b}</option>)}</select></label>
        <p>Claude에 요청하면 편집할 수 있는 아티팩트를 만들어요. 이 화면에서 적은 결정과 아이디어도 요청문에 포함돼요.</p>
        <small>아티팩트가 안 보이면 받은 HTML 코드를 파일로 저장해 브라우저에서 여세요.</small>
      </>}
      {mode===modes[3]&&<>
        <div className="pair"><label>반복<select value={period} onChange={e=>setPeriod(e.target.value)}>{periods.map(p=><option key={p}>{p}</option>)}</select></label>
          <label>한국 시간<input type="time" value={time} onChange={e=>setTime(e.target.value)}/></label></div>
        <label>첫 점검일<input type="date" value={date} onChange={e=>setDate(e.target.value)}/></label>
        {issue&&<p role="alert">{issue}</p>}
        <h3>Claude에서 반복 실행</h3>
        <p>유료 플랜의 Cowork 또는 통합 화면에서 Scheduled → New task → Create with Claude를 선택하고 요청문을 붙여넣으세요. Schedule로 확정한 뒤 목록에서 다음 실행을 확인하세요.</p>
        <small>클라우드 작업에는 최신 자료를 따로 제공하세요. 내 PC의 변경 내용은 자동 반영되지 않아요.</small>
        <h3>캘린더로만 알림 받기</h3>
        <p>15분 일정이 4번 반복돼요. 10분 전 알림은 가져온 앱에서 확인하세요. Claude가 실행되지는 않아요.</p>
        {bridge.saveFile&&<button disabled={!!issue||pending} onClick={()=>perform("calendar")}>개인 점검 일정 받기 (.ics)</button>}
      </>}
      {mode===modes[4]&&<>
        <div className="pair">
          <label>개인 AI<select aria-label="개인 AI" value={personalApp} onChange={e=>setPersonalApp(e.target.value)}><option>Claude</option><option>ChatGPT</option></select></label>
          <label>본인 {assistant}에서 쓸 앱<select value={service} onChange={e=>setService(e.target.value)}>{Object.keys(connectors).map(s=><option key={s}>{s}</option>)}</select></label>
        </div>
        <p>{assistant==="Claude"?"Claude → Customize → Connectors":"ChatGPT → 설정 → 앱 또는 플러그인"}에서 {service} 검색 후 본인 계정으로 연결하세요. 이미 연결했다면 아래 요청문을 써 보세요.</p>
        {service==="Slack"&&<small>조선배가 설치된 채널에서 @조선배 현황을 입력하면 팀 기록을 볼 수 있어요. 역할 수락과 투표는 Slack에서 직접 해요.</small>}
        <small>조직 정책에 따라 도구가 제한될 수 있어요. 연결을 건너뛰면 복사한 초안을 직접 사용하세요. 비밀번호·API 키는 입력하지 마세요.</small>
      </>}
    </section>
    <section className="card stack">
      {mode===modes[1]&&<label>함께 생각할 개인 AI<select aria-label="개인 AI" value={personalApp} onChange={e=>setPersonalApp(e.target.value)}><option>Claude</option><option>ChatGPT</option></select></label>}
      <details key={mode} className="prompt-box" open={!project||mode===modes[2]||mode===modes[4]||undefined}><summary>{mode===modes[3]?"Claude에서 반복 실행하기":"내 "+assistant+"에서 계속하기"}</summary><div className="stack">
      <small>이름·연락처·비공개 링크를 지우고 확인하세요. 직접 전달할 때까지 이 화면에서 입력한 내용은 외부로 보내지 않아요.</small>
      <textarea aria-label={assistant+" 요청문"} readOnly ref={preview} rows={12} value={text} onFocus={e=>e.target.select()}/>
      <div className="actions">
        {bridge.ask&&assistant==="Claude"&&<button className="primary" disabled={pending||!!issue} onClick={()=>perform("ask")}>현재 채팅에 요청하기</button>}
        <button className={bridge.ask&&assistant==="Claude"?"":"primary"} disabled={pending||!!issue} onClick={()=>perform("copy")}>요청문 복사</button>
        {bridge.saveFile&&<button disabled={pending||!!issue} onClick={()=>perform("save")}>요청문 받기</button>}
      </div>
      {(!bridge.ask||assistant==="ChatGPT"||mode===modes[3]||mode===modes[4])&&<div className="stack">
        {bridge.openLink?<button disabled={pending} onClick={()=>perform("open")}>{destination} ↗</button>:
          <a href={url} target="_blank" rel="noopener noreferrer">{destination} ↗</a>}
        <small>{mode===modes[4]?"연결 후 새 대화로 돌아와 요청문을 붙여넣으세요.":mode===modes[3]?"새 예약 작업에 요청문을 붙이고 다음 실행을 확인하세요.":"새 대화에 요청문을 붙여넣으세요."} 링크에는 과제 정보가 들어가지 않아요.</small>
      </div>}
      <small>이 파일에는 선택한 작업의 요청문과 미리 보기에 나온 자료만 들어가요. 작업별로 따로 받아 두세요.</small>
      </div></details>
      {status&&<p role="status" className="suggest">{status}</p>}
      {assistant==="Claude"&&<details><summary>Claude Desktop 채팅에서 열기</summary>
      <p>Settings → Desktop app → Extensions 옆 Manage → Advanced settings → Install Extension…에서 조선배 .mcpb를 설치하고 도구를 켜세요. 새 대화에서 “조선배 화면 열어 줘”라고 요청하세요. 화면이 지원되지 않으면 요청문을 그대로 쓰세요.</p></details>}
    </section></div>
  </div>;
}
