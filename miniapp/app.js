import {TeamClient} from "./client.js";

const screen = document.querySelector("#screen"), message = document.querySelector("#message");
const identity = document.querySelector("#identity");
const demo = new URLSearchParams(location.search).has("demo") && ["127.0.0.1","localhost","[::1]"].includes(location.hostname);
let client, team, tab = "개요", busy = false, demoPeople = [], draft = new Map();
const defaultCode = () => new URLSearchParams(location.hash.slice(1)).get("team") || "";

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function button(text, fn, cls) {
  const node = el("button", text, cls);
  node.type = "button"; node.onclick = () => run(fn);
  return node;
}
function label(text, input) {
  const wrapper = el("label", text);
  wrapper.append(input); return wrapper;
}
function input(type, value = "") {
  const node = el("input"); node.type = type; node.value = value; node.autocomplete = "off";
  node.required = true; return node;
}
function row(head, detail) {
  const node = el("article", undefined, "row"); node.append(el("h3",head));
  if (detail) node.append(el("p",detail,"dim")); return node;
}
function empty(where, text) { where.append(el("p",text,"empty")); }
async function reload() { team = await client.read(); draw(); }
async function run(fn) {
  if (busy) return;
  busy = true; screen.inert = true; message.textContent = "";
  try { await fn(); }
  catch (error) {
    const detail = error instanceof TypeError ? "팀 서버 주소와 네트워크 연결을 확인하세요." : error.message;
    if (error.status === 409 && team) {
      try { await reload(); } catch {}
      message.textContent = detail + " 적어 둔 내용을 확인한 뒤 다시 저장하세요.";
    } else {
      if (error.status === 401 && team) { team = null; draft.clear(); login(); }
      message.textContent = detail;
    }
  } finally { screen.inert = false; busy = false; }
}
async function enter(origin, code, ticket, name, remember=false) {
  const next = new TeamClient(origin, code);
  const grant=await next.connect(ticket, name);
  client = next;
  history.replaceState(null,"",location.pathname + location.search + "#team=" + encodeURIComponent(next.code));
  await reload();
  try {
    client.keepInThisTab();
    if (remember && !client.rememberOnThisDevice(grant.expires_at))
      message.textContent="다음에도 연결하려면 팀 서버에서 미니앱을 열어 주세요.";
  } catch { message.textContent="이 브라우저는 연결 보관을 제한해요. 현재 화면에서 계속 사용할 수 있어요."; }
}
function login() {
  screen.replaceChildren(); identity.textContent = ""; const box = el("section",undefined,"login");
  box.append(el("h1",demo ? "영상팀을 만나 보세요" : "내 팀에 연결하기"),
    el("p",demo ? "4명이 웹툰 여섯 컷을 만든 뒤 조선배 시연 영상으로 옮기는 일주일 프로젝트예요. 한 사람을 골라 시작하세요." :
      "팀 코드는 모두 같은 값을 써요. 개인 연결 코드는 Slack에서 ‘@조선배 개인 메모리 연결’을 입력하거나 팀 대표에게 받으세요.","summary"));
  if (demo && demoPeople.length) {
    for (const person of demoPeople) {
      const line = row(person.name,person.role);
      line.append(button(person.name + "로 체험", async()=>{
        const response = await fetch("/demo/pair", {method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({member:person.name}),credentials:"omit"});
        if(!response.ok) throw Error("데모 연결을 열지 못했어요.");
        const grant = await response.json();
        await enter(location.origin,grant.team_code,grant.pairing_code,"영상팀 체험");
      })); box.append(line);
    }
  } else {
    const form = el("form"), code = input("text", defaultCode()), ticket = input("password"), origin = input("url",location.origin);
    code.placeholder="JB-…";code.spellcheck=false;ticket.autocomplete="one-time-code";ticket.maxLength=80;
    const settings=el("details");settings.append(el("summary","연결할 팀 서버"),label("서버 주소",origin));
    const submit=el("button","팀 열기","primary");submit.type="submit";
    const remember=el("input");remember.type="checkbox";
    const rememberLabel=el("label",undefined,"remember");rememberLabel.append(remember,"내 기기에서 30일간 팀 연결 기억");
    form.append(label("팀 코드",code),label("개인 연결 코드 · 10분 이내 1회",ticket),settings,rememberLabel,submit);
    form.onsubmit=e=>{e.preventDefault();const value=ticket.value;ticket.value="";run(()=>enter(origin.value,code.value,value,"웹 미니앱",remember.checked));};
    box.append(form,el("small","이 탭을 새로고침해도 팀을 이어 볼 수 있어요. 개인 대화와 메모는 공유할 항목을 선택할 때까지 개인 화면에 머물러요."));
  }
  screen.append(box);
}
function shareBox(parent, task) {
  const key=task ? "task-"+task.id : "idea";
  const panel=el("details");panel.open=draft.has(key);
  panel.append(el("summary",task ? "작업 요약 공유" : "아이디어 제안"));
  const form=el("form"), area=el("textarea");area.maxLength=task?240:60;area.required=true;
  area.value=draft.get(key)||"";area.oninput=()=>draft.set(key,area.value);
  const submit=el("button","이 내용만 팀에 공유","primary");submit.type="submit";
  form.append(label(task?"팀이 볼 작업 요약":"팀이 볼 아이디어",area),submit);
  form.onsubmit=e=>{e.preventDefault();run(async()=>{
    if(task) await client.shareWork(team,task,area.value); else await client.shareIdea(team,area.value);
    draft.delete(key);await reload();message.textContent="팀에 공유했어요.";
  });};panel.append(form);parent.append(panel);
}
function taskRow(t, editable) {
  const line=row(t.title,[t.owner,t.due,t.due_time,t.output].filter(Boolean).join(" · "));
  line.append(el("span",t.status||team.plan_state,"badge"));
  if(t.done_when) line.append(el("p","완료 기준 · "+t.done_when,"dim"));
  if(t.summary) line.append(el("p","v"+t.version+" · "+t.summary));
  if(editable && t.mine && team.plan_id && team.scope==="contribute"){
    const controls=el("div",undefined,"actions"), select=el("select");
    select.setAttribute("aria-label",t.title+" 상태");
    for(const item of ["대기","진행 중","완료"])select.add(new Option(item,item,false,t.status===item));
    controls.append(select,button("상태 저장",async()=>{await client.setStatus(team,t.id,select.value);await reload();message.textContent="업무 상태를 저장했어요.";}));
    line.append(controls);shareBox(line,t);
  }
  return line;
}
function timeLabel(stamp) {
  return new Intl.DateTimeFormat("ko-KR",{timeZone:"Asia/Seoul",month:"short",day:"numeric",
    hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).format(new Date(stamp));
}
function availability(panel){
  const info=team.availability;
  if(!info)return;
  const section=el("section",undefined,"group");
  section.append(el("h2","회의 가능 시간"));
  if(info.pending)empty(section,"아직 "+info.pending+"명이 응답하지 않았어요.");
  else if(!info.candidates.length)empty(section,"모두 응답했어요. 함께 가능한 30분이 없어 다른 시간을 조율해야 해요.");
  for(const slot of info.candidates)section.append(row("공통 후보 · "+timeLabel(slot.start),timeLabel(slot.end)+"까지 · 한국 시간"));
  for(const [i,slot] of info.mine.entries()){
    const line=row("내가 공유한 시간",timeLabel(slot.start)+" ~ "+timeLabel(slot.end));
    if(team.scope==="contribute")line.append(button("이 시간 철회",async()=>{
      await client.setAvailability(team,info.mine.filter((_,index)=>index!==i));await reload();message.textContent="내 가능 시간을 갱신했어요.";
    }));section.append(line);
  }
  if(info.answered&&!info.mine.length)empty(section,"나는 가능한 시간 없음으로 응답했어요.");
  if(team.scope==="contribute"){
    const details=el("details");details.open=draft.has("start")||draft.has("end");details.append(el("summary","내 가능 시간 입력"));
    const form=el("form"), start=input("datetime-local",draft.get("start")||""),end=input("datetime-local",draft.get("end")||"");
    start.oninput=()=>draft.set("start",start.value);end.oninput=()=>draft.set("end",end.value);
    const submit=el("button","이 시간 공유","primary");submit.type="submit";
    form.append(label("시작 · 한국 시간",start),label("종료 · 한국 시간",end),submit);
    form.onsubmit=e=>{e.preventDefault();run(async()=>{
      if(end.value<=start.value)throw Error("종료 시각은 시작 시각보다 늦어야 해요.");
      await client.setAvailability(team,[...info.mine,{start:start.value+"+09:00",end:end.value+"+09:00"}]);
      draft.delete("start");draft.delete("end");await reload();message.textContent="팀에 내 회의 가능 시간을 공유했어요.";
    });};details.append(form);
    if(!info.mine.length&&!info.answered)details.append(button("가능한 시간 없음",async()=>{
      await client.setAvailability(team,[]);await reload();
    }));section.append(details);
  }
  panel.append(section);
}
function overview(panel) {
  const todo=team.tasks.find(t=>t.mine&&t.status!=="완료");
  const next=el("section",undefined,"lead");
  next.append(el("h2","내 다음 할 일"),el("p",todo?todo.title:team.plan_id?"남은 내 업무가 없어요.":"팀에서 목표와 분담을 확인할 차례예요."));
  if(todo){next.append(el("p",[todo.due,todo.due_time,todo.done_when].filter(Boolean).join(" · "),"dim"),
    button("내 업무 열기",()=>{tab="업무";draw();}));}panel.append(next);
  panel.append(el("h2","팀원과 역할"));
  for(const m of team.members)panel.append(row(m.name+(m.name===team.me?" · 나":""),m.role||"역할 논의 중"));
  if(team.issues.length){panel.append(el("h2","함께 조율할 일"));for(const issue of team.issues)panel.append(row(issue.reason,issue.suggestion));}
  const group=el("section",undefined,"group");group.append(el("h2","팀 아이디어"));
  for(const idea of team.ideas)group.append(row(idea));
  if(!team.ideas.length)empty(group,"아직 공유한 아이디어가 없어요.");
  if(team.scope==="contribute")shareBox(group);panel.append(group);
}
function draw() {
  if(!team){login();return;}
  identity.textContent=team.me+(team.member_handle?" (@"+team.member_handle+")":"")+" · "+(team.scope==="read"?"읽기 전용":"팀원");
  screen.replaceChildren();const top=el("div",undefined,"top");
  top.append(el("h1",team.title),button("새로고침",reload,"link"));screen.append(top);
  screen.append(el("p",team.goal.purpose||"팀 목표를 정하는 중이에요.","summary"),
    el("p",[team.goal.due_date && "마감 "+team.goal.due_date+(team.goal.due_time?" "+team.goal.due_time+" KST":""),
      ...team.goal.deliverables,team.plan_state].filter(Boolean).join("  ·  "),"meta"));
  const nav=el("nav",undefined,"tabs");nav.setAttribute("aria-label","프로젝트 보기");
  for(const name of ["개요","업무","일정","회의록"]){
    const n=button(name,()=>{tab=name;draw();});if(name===tab)n.setAttribute("aria-current","page");nav.append(n);
  }screen.append(nav);const panel=el("section");screen.append(panel);
  if(tab==="개요")overview(panel);
  if(tab==="업무"){panel.append(el("h2","팀 업무"));for(const t of [...team.tasks].sort((a,b)=>Number(b.mine)-Number(a.mine)))panel.append(taskRow(t,true));
    if(!team.tasks.length)empty(panel,"아직 분담이 없어요. 팀에서 계획을 만들면 담당과 기한이 여기에 보여요.");}
  if(tab==="일정"){
    panel.append(el("h2","팀 일정"));
    for(const s of [...team.agenda.sessions].sort((a,b)=>a.start.localeCompare(b.start)))
      panel.append(row(s.title,[s.start.slice(0,16).replace("T"," "),s.duration+"분",s.status].join(" · ")));
    if(!team.agenda.sessions.length)empty(panel,"등록된 팀 활동이 없어요.");
    availability(panel);
    panel.append(el("h2","업무 기한"));for(const t of [...team.tasks].sort((a,b)=>a.due.localeCompare(b.due)))
      panel.append(row(t.due+(t.due_time?" "+t.due_time:""),t.title+" · "+t.owner));
  }
  if(tab==="회의록"){
    panel.append(el("h2","최근 회의 결정"));
    for(const m of [...team.meetings].reverse()){
      const line=row(m.held_at?.slice(0,16).replace("T"," ")||"팀 회의",m.same_goal?"현재 팀 목표 기준":"이전 팀 목표 기준");
      for(const text of m.decisions)line.append(el("p","결정 · "+text));
      for(const text of m.open_questions)line.append(el("p","미결 · "+text));
      for(const t of m.actions)line.append(el("p",[t.title,t.owner,t.due].filter(Boolean).join(" · ")));
      if(m.next_check_at)line.append(el("p","다음 확인 · "+m.next_check_at.slice(0,16).replace("T"," "),"dim"));panel.append(line);
    }if(!team.meetings.length)empty(panel,"팀에서 회의 결정을 기록하면 여기에 보여요.");
  }
  const hint=el("section",undefined,"lead");
  const steps={"개요":team.plan_id?"내 담당과 기한을 전체 일정에서 확인하세요.":"팀원과 목표를 먼저 정하고, 함께 의견을 받을 때는 Slack에서 조선배를 초대하세요.",
    "업무":"내 결과를 공유한 뒤 다음 마감과 다른 팀원의 작업을 확인하세요.",
    "일정":"내 가능 시간을 공유하고 확정된 일정은 개인 캘린더에 알림을 등록하세요.",
    "회의록":"이번 회의 결정마다 담당자와 확인일이 있는지 업무 목록에서 확인하세요."};
  hint.append(el("h2","다음 단계"),el("p",steps[tab]));
  const destination=tab==="회의록"?"업무":tab==="일정"?"개요":"일정";
  hint.append(button(destination+" 보기",()=>{tab=destination;draw();}));
  const create=el("details");create.append(el("summary","이 단계에 맞는 미니앱 만들기"),
    el("p","연결한 Codex나 Claude에 ‘조선배 미니앱 스타터를 받아 이 화면을 만들어 줘’라고 요청하세요."));
  hint.append(create);panel.append(hint);
  const settings=el("details",undefined,"group");settings.append(el("summary","팀 연결"),
    el("p","팀 코드 · "+team.team_code,"meta"),button("이 앱 연결 해제",async()=>{
      await client.disconnect();team=null;client=null;draft.clear();tab="개요";login();message.textContent="이 앱의 개인 연결을 해제했어요.";
    }));screen.append(settings);
}
async function start(){
  if(demo){try{const r=await fetch("/demo/members");if(r.ok)demoPeople=await r.json();}catch{}}
  try {
    const code=defaultCode()||(!demo&&localStorage.getItem("joseonbae.miniapp.lastTeam"));
    if(code){client=new TeamClient(location.origin,code);if(client.restoreThisTab()){await reload();return;}}
  } catch {}
  if(!location.pathname.startsWith("/miniapp/"))document.querySelector("#starter").hidden=true;
  login();
}
start();
