import { createEvents } from "ics";

function serialize(events) {
  const {error,value}=createEvents(events);
  if(error) throw Error("캘린더 파일을 만들지 못했습니다. 날짜와 시간을 확인해 주세요.");
  return value;
}

function day(value) { return value.slice(0,10).split("-").map(Number); }


export function pollCalendar(v,poll) {
  const start=Date.parse(poll.closes_at);
  if(!Number.isFinite(start)||start<=Date.now()+600000)throw Error("마감까지 10분 이하로 남아 이 알림을 추가할 수 없어요.");
  return serialize([{uid:v.project_id+"-poll-"+poll.id+"@joseonbae",title:"투표 마감 · "+poll.title,
    start,end:start+60000,startOutputType:"utc",endOutputType:"utc",productId:"조선배",
    alarms:[{action:"display",description:"팀 투표 마감 10분 전",trigger:{minutes:10,before:true}}]}]);
}

export function meetingCalendar(v,slot) {
  return serialize([{uid:v.project_id+"-"+Date.parse(slot.start)+"@joseonbae",
    title:(v.brief.title||"팀플")+" 회의", start:Date.parse(slot.start),end:Date.parse(slot.end),
    startOutputType:"utc",endOutputType:"utc",productId:"조선배"}]);
}

export function deadlineCalendar(v,plan,remind) {
  const dates = [];
  if(v.brief.due_date) dates.push({id:"submission",due:v.brief.due_date,clock:v.brief.due_time,title:"프로젝트 제출",description:v.brief.submission_format||""});
  for(const m of v.minutes||[]) {
    if(m.next_check_at && m.goal_version && m.goal_version===v.alignment?.goal?.version)
      dates.push({id:"follow-"+m.id,due:m.next_check_at.slice(0,10),clock:m.next_check_at.slice(11,16),
        title:"회의 후속 확인",description:(m.open_questions||[]).join(" / ")});
  }
  if(v.presentation && v.brief.presentation_date) dates.push({id:"presentation",due:v.brief.presentation_date,title:"구두 발표",description:v.brief.audience||""});
  if(!v.plan_outdated) {
    for(const task of plan.tasks.filter(t=>t.status!=="완료")) {
      dates.push({id:plan.id+"-"+task.id,due:task.due,clock:task.due_time,title:task.title+" · "+task.owner,description:task.output});
    }
  }
  return serialize(dates.map(item=>{
    const next=new Date(item.due+"T00:00:00Z"); next.setUTCDate(next.getUTCDate()+1);
    const start=item.clock?Date.parse(item.due+"T"+item.clock+":00+09:00"):null;
    return {uid:v.project_id+"-"+item.id+"@joseonbae", title:item.title,
      description:item.description, productId:"조선배",
      ...(start!==null?{start,end:start+900000,startOutputType:"utc",endOutputType:"utc"}:{start:day(item.due),end:day(next.toISOString())}),
      ...(remind?{alarms:[{action:"display",description:item.title+" 하루 전",trigger:{days:1,before:true}}]}:{})};
  }));
}
