import { useState } from "react";
import { Bell, CalendarDays, ChevronRight, FolderOpen, Lightbulb } from "lucide-react";
import { readFile } from "./folder.jsx";
import { durationText } from "./example.js";

function dateLabel(d) {
  const day=new Date(d+"T00:00:00Z");
  return (day.getUTCMonth()+1)+"/"+day.getUTCDate()+" ("+"일월화수목금토"[day.getUTCDay()]+")";
}

export function Week({v,view,go,saveFile,bridge}) {
  const {days, time, source, limit}=view.videoDemo;
  const [remind,setRemind]=useState(true);
  const [open,setOpen]=useState(null);
  const [error,setError]=useState(""),[pending,setPending]=useState(false);
  async function download(){
    setPending(true);setError("");
    try {
      const content=await readFile(args=>bridge.call("export_project_folder",{
        ...args,project_key:v.project_key,expected_revision:v.revision,alarms:remind
      }),"04-일정/팀일정.ics");
      await saveFile("조선배-영상팀-7일.ics","text/calendar",()=>content);
    } catch(e){setError(e.message);}
    finally{setPending(false);}
  }
  const firstSlot=v.meetings?.slots?.[0];
  return <section className="week stack">
    <p className="muted">{source} · 영상 {durationText(limit)} 이내 · {dateLabel(days[6])} {time} 마감</p>
    <div className="sectionline">
      <h2>가상 팀의 일주일{view.proposed?" · 초안":""}</h2>
      <button className="quiet" onClick={()=>go("files")}><FolderOpen/>파일 관리</button>
    </div>
    <div className="records">{days.map((d,i)=>{
      const tasks=view.plan.tasks.filter(t=>t.due===d);
      return <div className="record" key={d}>
        <button className="record-button week-row" aria-expanded={open===i} onClick={()=>setOpen(open===i?null:i)}>
          <time dateTime={d}>{dateLabel(d)}</time>
          <span>{tasks.length?tasks.map(t=><span key={t.id||t.title} className="day-task">{t.title}<small>{t.owner}</small></span>):"여유 시간"}</span>
          <ChevronRight className="chev" size={15}/>
        </button>
        {open===i&&<div className="row-more">
          {tasks.map(t=><p key={t.id||t.title}><b>{t.owner}</b>{t.output}</p>)}
          <button className="textbutton" onClick={()=>go("plan")}>분담과 기한 조정</button>
        </div>}
      </div>;
    })}</div>
    <div className="actions">
      <button className="primary" onClick={download} disabled={pending}>
        {remind?<Bell/>:<CalendarDays/>}일정 받기 (.ics)
      </button>
      <label><input type="checkbox" checked={remind} onChange={e=>setRemind(e.target.checked)}/>전날 오전 9시 알림 포함</label>
    </div>
    {error&&<p role="alert">{error}</p>}
    <small>마감은 한국 시간 기준이에요. 1~6일차는 오후 6시, 마지막 날은 제출 시각으로 잡았어요. 캘린더로 가져온 뒤 알림을 확인하세요. 팀원에게 자동 발송되지 않아요.</small>
    <div className="actions">
      <button onClick={()=>go("personal","schedule")}><Bell/>내 Claude에서 예약 준비</button>
      <button onClick={()=>go("team","date")}><CalendarDays/>{firstSlot?"공통 회의 후보 "+firstSlot.start.slice(11,16)+" 보기":"회의 시간 조율"}</button>
      <button onClick={()=>go("team","ideas")}><Lightbulb/>브레인스토밍</button>
    </div>
    {v.team_check?.checkpoints&&<p className="muted">검토 제안 · {v.team_check.checkpoints.draft} 콘티 초안 · {v.team_check.checkpoints.review} 원화와 대사 중간 검토
      {" "}<button className="textbutton" onClick={()=>go("team","compare")}>초안 대조</button></p>}
  </section>;
}
