import { useState } from "react";
import { BookOpenText } from "lucide-react";

const labels = { members: "팀원과 희망 역할", title: "프로젝트 이름", purpose: "프로젝트 목적", period: "프로젝트 기간",
  start_date: "시작일", due_date: "제출 마감일", presentation_date: "구두 발표일", deliverables: "산출물 종류", submission_format: "제출 양식",
  target_user: "사용 대상", success_criteria: "성공 기준", video_seconds: "영상 길이(초)",
  requirements: "필수 요건·평가 기준", audience: "발표 청중", presentation_minutes: "발표 시간", presentation_required: "발표 여부" };
const split = (s) => s.split(/[,\n]/).map(x => x.trim()).filter(Boolean);
function display(value, field) {
  if (field === "presentation_minutes" && value != null) return value + "분";
  if (Array.isArray(value)) return value.map(x => typeof x === "string" ? x : x.name + (x.role ? " · " + x.role : "")).join(", ");
  if (typeof value === "boolean") return value ? "있음" : "없음";
  return value == null ? "미정" : String(value);
}

function Fields({ field, brief, save, cancel }) {
  let initial = brief[field] ?? "";
  if (field === "members") initial = brief.members.map(m => m.name + (m.role ? " / " + m.role : "")).join("\n");
  if (field === "deliverables") initial = brief.deliverables.join(", ");
  const [value, set] = useState(String(initial)), [start, setStart] = useState(null);
  const [presentationChoice, setPresentation] = useState(null);
  const presentation = presentationChoice ?? String(brief.presentation_required ?? "");
  const placeholders = {members:"김하늘 / 자료 조사\n박서준 / 발표\n이봄", title:"예: 캠퍼스 다회용컵 프로젝트",
    purpose:"누구를 위해 어떤 변화를 만들고 싶은가요?", deliverables:"예: PPT, 발표 대본, 영상, 웹앱", submission_format:"예: LMS에 PDF 5쪽과 발표 슬라이드 제출",
    target_user:"예: 조선배를 처음 보는 심사위원", success_criteria:"예: 다른 기기에서 영상이 끝까지 재생됨",
    presentation_minutes:"예: 10", audience:"예: 수업 담당 교수와 수강생", requirements:"예: 설문 20건 이상, 출처 표기"};
  async function submit(e) {
    e.preventDefault();
    let patch = { [field]: value.trim() };
    const form = new FormData(e.currentTarget);
    if (field === "purpose") {
      patch.target_user = form.get("target_user").trim() || null;
      patch.success_criteria = form.get("success_criteria").trim() || null;
    }
    if (field === "video_seconds") patch = {video_seconds: value ? Number(value) : null};
    if (field === "period") patch = { start_date: form.get("start_date"), due_date: form.get("due_date"), due_time: form.get("due_time") || null };
    if (field === "members") patch = { members: value.split(/[\n,]/).map(x=>x.trim()).filter(Boolean).map(line=>{
      const [name, ...role] = line.split(/\s*[/／:：]\s*/); return { name: name.trim(), role: role.join(" / ").trim() };
    }) };
    if (field === "deliverables") {
      patch = { deliverables: split(value), presentation_required: presentation === "" ? null : presentation === "true" };
    }
    if (field === "presentation_minutes") patch = { presentation_minutes: value ? Number(value) : null };
    if (field === "presentation_date") patch = { presentation_date: form.get("presentation_date") || null };
    if (await save(patch)) cancel?.();
  }
  if(field==="presentation_required") return <div className="actions"><button onClick={()=>save({presentation_required:true})}>구두 발표 있음</button><button onClick={()=>save({presentation_required:false})}>슬라이드만 제출</button></div>;
  return <form className="stack" onSubmit={submit}>
    {field === "period" ? <div className="pair"><label>시작일<input required type="date" name="start_date" defaultValue={brief.start_date || ""} onInput={e=>setStart(e.currentTarget.value)} /></label>
      <label>제출 마감일<input required type="date" name="due_date" min={start ?? brief.start_date} defaultValue={brief.due_date || ""} /></label>
      <label>제출 시각 · 한국 시간, 선택<input type="time" name="due_time" defaultValue={brief.due_time || ""}/></label></div>
      : <label>{labels[field]}{field === "presentation_minutes"
        ? <input type="number" min="1" max="240" placeholder={placeholders[field]} value={value} onChange={e=>set(e.target.value)} />
        : field === "presentation_date" ? <input type="date" name="presentation_date" min={brief.start_date} defaultValue={initial}/>
        : field === "video_seconds" ? <input type="number" min="5" max="7200" value={value} onChange={e=>set(e.target.value)} placeholder="미정이면 비워 두세요"/>
        : <textarea required={!["requirements","target_user","success_criteria"].includes(field)} rows={field === "members" ? 3 : 2} placeholder={placeholders[field]} value={value} onChange={e=>set(e.target.value)} />}</label>}
    {field === "purpose" && <details><summary>대상과 성공 기준도 정하기 (선택)</summary>
      {["target_user","success_criteria"].map(k=><label key={k}>{labels[k]}<input name={k} maxLength={400} defaultValue={brief[k]||""} placeholder={placeholders[k]}/></label>)}</details>}
    {field === "deliverables" && <div className="actions">{["PPT","발표 대본","영상","웹앱","보고서"].map(item=>
      <button type="button" key={item} aria-pressed={split(value).includes(item)} onClick={()=>{
        const arr=split(value); set((arr.includes(item)?arr.filter(x=>x!==item):[...arr,item]).join(", "));
      }}>{item}</button>)}</div>}
    {field === "members" && <small>팀원마다 한 줄씩 입력하세요. 이름 뒤에 /를 쓰면 희망 역할도 기록됩니다.</small>}
    {field === "deliverables" && <label>구두 발표<select value={presentation} onChange={e=>setPresentation(e.target.value)}><option value="">산출물에서 판단</option><option value="true">발표 있음</option><option value="false">발표 없음</option></select></label>}
    <div className="actions"><button className="primary">저장하고 계속</button>{field === "presentation_minutes" && <button type="button" onClick={async()=>{if(await save({presentation_minutes:null}))cancel?.();}}>시간 미정</button>}
      {cancel && <button type="button" className="quiet" onClick={cancel}>취소</button>}</div>
  </form>;
}

function Uploader({ call, noMaterial, onDone, drive }) {
  const [mode, setMode] = useState("파일"), [title,setTitle]=useState(""), [body,setBody]=useState(""), [url,setUrl]=useState(""), [file,setFile]=useState(null), [error,setError]=useState("");
  async function submit(e) {
    e.preventDefault(); setError("");
    try {
      let input;
      if (mode === "파일") {
        if (!file || file.size > 3*1024*1024) throw Error("3 MiB 이하의 파일을 선택해 주세요.");
        const encoded = await new Promise((resolve,reject)=>{const r=new FileReader(); r.onload=()=>resolve(String(r.result).split(",")[1]); r.onerror=()=>reject(Error("파일을 읽지 못했습니다.")); r.readAsDataURL(file);});
        input = {name:file.name, file_base64:encoded};
      } else if (mode === "본문") input={name:title || "과제 안내", text:body};
      else input={name:title || "참고 링크", url};
      if(await call(mode === "링크" ? "add_reference_link" : "add_reference",input)){setBody("");setUrl("");setFile(null);onDone?.();}
    } catch(err){setError(err.message);}
  }
  return <form className="stack upload" onSubmit={submit}>
    <div className="seg">{["파일","본문","링크"].map(x=><button key={x} type="button" aria-pressed={mode===x} onClick={()=>setMode(x)}>{x}</button>)}</div>
    {mode === "파일" ? <label className="filebox">과제 파일 선택<input type="file" required accept=".pdf,.docx,.pptx,.hwpx,.txt,.md" onChange={e=>setFile(e.target.files[0])}/><small>PDF · DOCX · PPTX · HWPX · TXT · MD / 최대 3 MiB</small></label>
      : <><label>자료 이름<input value={title} onChange={e=>setTitle(e.target.value)} placeholder="예: 과제 공지" /></label>
      {mode === "본문" ? <label>자료 본문<textarea rows="4" required value={body} onChange={e=>setBody(e.target.value)} /></label> :
        <label>자료 URL<input type="url" required value={url} onChange={e=>setUrl(e.target.value)} /><small>{drive?"접근할 수 있는 Google 파일은 본문을 가져옵니다. 비 마이 에이전트 요강도 읽을 수 있어요.":"비 마이 에이전트 공식 요강을 읽고, 그 외 링크는 북마크로 보관해요."}</small></label>}</>}
    {error && <p role="alert" className="error">{error}</p>}
    <div className="actions"><button className="primary">자료 등록</button>{noMaterial && <button type="button" onClick={noMaterial}>자료 없이 계속</button>}</div>
  </form>;
}

function ReferenceHints({source, brief, conflicts, save}) {
  const pending = Object.entries(source.hints).filter(([field]) => {
    const current = brief[field];
    return !conflicts[field] && (current == null || current === "" || (Array.isArray(current) && !current.length));
  });
  if (!pending.length) return null;
  return <div className="suggest">
    <strong>{source.name}에서 찾은 조건 {pending.length}개</strong>
    {pending.map(([key, value])=><p key={key}>{labels[key]} · {display(value, key)}</p>)}
    {save && <button onClick={()=>save(Object.fromEntries(pending))}>확인한 조건 반영</button>}
  </div>;
}

export function Intake({ v, call, ask, onPlan, onTeam }) {
  const [editing,setEditing]=useState(""), [upload,setUpload]=useState(false);
  const [driveId,setDriveId]=useState("");
  const b=v.brief, q=v.intake.next, own=v.access==="owner";
  const waitingForPlan = !own && !v.draft && !v.plan;
  const canReview = !own && v.draft && v.assignment_members?.includes(v.actor);
  const ownerHeading = q?.prompt || "프로젝트 조건을 모두 모았어요.";
  const memberHeading = waitingForPlan ? "팀에 보탤 아이디어가 있나요?" : v.draft ? "분담 초안을 확인해 주세요." : "팀 계획이 확정됐어요.";
  const save=fields=>call("update_brief",{fields,expected_revision:v.revision,expected_brief_version:v.brief_version});
  const conflicts=v.date_conflicts || {};
  const hasPlan=!!(v.draft||v.plan);
  const summaryFields=["members","title","purpose","target_user","success_criteria","period","deliverables",
    ...(v.production?.items.some(x=>x.kind==="video")?["video_seconds"]:[]),"submission_format","requirements",...(v.presentation?["presentation_date","presentation_minutes","audience"]:[])];
  return <div className="columns intake"><section className="stack">
    <div className="card coach"><div className="sectionline"><BookOpenText size={17}/><strong>조선배</strong><small>{v.intake.done}/{v.intake.total}개 확인</small></div>
      <div className="meter"><i style={{width:(100*v.intake.done/v.intake.total)+"%"}} /></div>
      {own && v.references.map(ref=><ReferenceHints key={ref.id} source={ref} brief={b} conflicts={conflicts} save={save}/>)}
      <h2>{own ? ownerHeading : memberHeading}</h2>
      {q && own && (q.key==="references" ? <Uploader call={call} drive={v.drive_enabled} noMaterial={()=>save({reference_status:"none"})}/> :
        <Fields key={q.key} field={q.key} brief={b} save={save} />)}
      {waitingForPlan ? <><p>대표가 계획을 준비하고 있어요. 아이디어나 맡고 싶은 역할을 먼저 남겨 주세요.</p>
        <button className="primary" onClick={onTeam}>아이디어·희망 역할 남기기</button></>
        : (!own || !q) && <><p>팀원의 희망 역할과 제출일을 반영한 업무 계획을 확인하세요.</p>
          <button className="primary" onClick={onPlan}>{canReview ? "내 분담 확인하기" : v.presentation ? "계획과 발표 열기" : "역할과 일정 열기"}</button></>}
      {ask && <button className="textbutton" onClick={()=>ask(own ? "현재 팀 프로젝트를 조회하고 아직 빠진 내용 한 가지를 물어봐 줘." : "내 팀원 화면을 기준으로 지금 참여할 수 있는 일을 한 가지 알려 줘.")}>대화창에서 이어가기 ↗</button>}
    </div>
    {(!own||q?.key!=="references"||v.references.length>0)&&<div className="card"><div className="sectionline"><h2>참고 자료</h2><button className="quiet" onClick={()=>setUpload(!upload)}>{upload?"닫기":"자료 추가"}</button></div>
      {upload && <Uploader call={call} drive={own && v.drive_enabled} onDone={()=>setUpload(false)}/>}
      {own&&v.drive_enabled&&<form className="inlineform" onSubmit={async e=>{e.preventDefault();if(await call("import_drive_reference",{file_id:driveId.trim()}))setDriveId("");}}>
        <label>Google Drive 파일 ID<input required value={driveId} onChange={e=>setDriveId(e.target.value)} /></label><button>Drive에서 읽기</button></form>}
      {!v.references.length && !upload && <p className="muted">등록된 자료가 없습니다.</p>}
      {Object.entries(conflicts).map(([field,conflict])=><details className="reference" key={field} open={!conflict.current}>
        <summary>{labels[field]} 출처 대조 · {conflict.current || "선택 대기"}</summary>
        {Object.entries(conflict.sources).map(([date,sources])=><div key={date} className="sectionline">
          <span>{date} · {sources.join(", ")}</span>{date===conflict.current ? <small>현재 적용</small>
            : own && <button onClick={()=>save({[field]:date})}>{date}로 반영</button>}
        </div>)}</details>)}
      {v.references.map(ref=><details key={ref.id} className="reference"><summary>{ref.name} <small>{ref.url?"링크":"추출한 본문"}</small></summary>
          {ref.url ? <a href={ref.url} target="_blank" rel="noreferrer">자료 링크 열기 ↗</a> : <p className="excerpt">{ref.excerpt}{ref.truncated?" … (일부 보관)":""}</p>}
          {ref.source_url&&<a href={ref.source_url} target="_blank" rel="noreferrer">원본 파일 열기 ↗</a>}
          {!own && <ReferenceHints source={ref} brief={b} conflicts={conflicts}/>}</details>)}</div>}
  </section><aside className="card summary"><details open={hasPlan||!q||undefined}><summary>{own?"과제 조건 확인·수정":"과제 조건 확인"}</summary><dl>{summaryFields.map(k=>{
    const val=k==="period"?[b.start_date,[b.due_date,b.due_time].filter(Boolean).join(" ")].filter(Boolean).join(" ~ "):b[k];
    return <div key={k}><dt>{labels[k]}{own&&<button className="textbutton" aria-label={labels[k]+" 수정"} onClick={()=>setEditing(editing===k?"":k)}>수정</button>}</dt><dd>{val!=null && val!=="" && (!Array.isArray(val)||val.length)?display(val,k):"미정"}</dd>
      {editing===k && <Fields field={k} brief={b} save={save} cancel={()=>setEditing("")}/>}</div>;
  })}{Object.entries(b.details||{}).map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
    {b.leader&&<div><dt>수락한 조장</dt><dd>{b.leader}</dd></div>}</dl>
    </details></aside></div>;
}
