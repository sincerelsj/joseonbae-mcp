import { useState } from "react";

const labels = { members: "팀원과 희망 역할", title: "프로젝트 이름", purpose: "프로젝트 목적", period: "프로젝트 기간",
  start_date: "시작일", due_date: "제출 마감일", presentation_date: "구두 발표일", deliverables: "산출물 종류", submission_format: "제출 양식",
  requirements: "필수 요건·평가 기준", audience: "발표 청중", presentation_minutes: "발표 시간", presentation_required: "발표 여부" };
const split = (s) => s.split(/[,\n]/).map(x => x.trim()).filter(Boolean);
function display(value) {
  if (Array.isArray(value)) return value.map(x => typeof x === "string" ? x : x.name + (x.role ? " · " + x.role : "")).join(", ");
  if (typeof value === "boolean") return value ? "있음" : "없음";
  return value == null ? "미정" : String(value);
}

function Fields({ field, brief, save, cancel }) {
  let initial = brief[field] ?? "";
  if (field === "members") initial = brief.members.map(m => m.name + (m.role ? " / " + m.role : "")).join("\n");
  if (field === "deliverables") initial = brief.deliverables.join(", ");
  const [value, set] = useState(String(initial)), [start, setStart] = useState(brief.start_date || ""), [end, setEnd] = useState(brief.due_date || "");
  const [presentation, setPresentation] = useState(brief.presentation_required == null ? "" : String(brief.presentation_required));
  const placeholders = {members:"김하늘 / 자료 조사\n박서준 / 발표\n이봄", title:"예: 캠퍼스 다회용컵 프로젝트",
    purpose:"누구를 위해 어떤 변화를 만들고 싶은가요?", deliverables:"예: 조사 보고서, 발표", submission_format:"예: LMS에 PDF 5쪽과 발표 슬라이드 제출",
    presentation_minutes:"예: 10", audience:"예: 수업 담당 교수와 수강생", requirements:"예: 설문 20건 이상, 출처 표기"};
  async function submit(e) {
    e.preventDefault();
    let patch = { [field]: value.trim() };
    if (field === "period") patch = { start_date: start, due_date: end };
    if (field === "members") patch = { members: value.split(/[\n,]/).map(x=>x.trim()).filter(Boolean).map(line=>{
      const [name, ...role] = line.split(/\s*[/／:：]\s*/); return { name: name.trim(), role: role.join(" / ").trim() };
    }) };
    if (field === "deliverables") {
      patch = { deliverables: split(value), presentation_required: presentation === "" ? null : presentation === "true" };
    }
    if (field === "presentation_minutes") patch = { presentation_minutes: value ? Number(value) : null };
    if (field === "presentation_date") patch = { presentation_date: value || null };
    if (await save(patch)) cancel?.();
  }
  if(field==="presentation_required") return <div className="actions"><button onClick={()=>save({presentation_required:true})}>구두 발표 있음</button><button onClick={()=>save({presentation_required:false})}>슬라이드만 제출</button></div>;
  return <form className="stack" onSubmit={submit}>
    {field === "period" ? <div className="pair"><label>시작일<input required type="date" value={start} onChange={e=>setStart(e.target.value)} /></label>
      <label>제출 마감일<input required type="date" min={start} value={end} onChange={e=>setEnd(e.target.value)} /></label></div>
      : <label>{labels[field]}{field === "presentation_minutes"
        ? <input type="number" min="1" max="240" placeholder={placeholders[field]} value={value} onChange={e=>set(e.target.value)} />
        : field === "presentation_date" ? <input type="date" min={brief.start_date} value={value} onChange={e=>set(e.target.value)}/>
        : <textarea required={field !== "requirements"} rows={field === "members" ? 3 : 2} placeholder={placeholders[field]} value={value} onChange={e=>set(e.target.value)} />}</label>}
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
        <label>자료 URL<input type="url" required value={url} onChange={e=>setUrl(e.target.value)} /><small>{drive?"접근할 수 있는 Google 파일은 본문을 가져옵니다. 다른 링크는 북마크로 보관합니다.":"링크를 보관합니다. 본문은 파일이나 텍스트로 추가할 수 있습니다."}</small></label>}</>}
    {error && <p role="alert" className="error">{error}</p>}
    <div className="actions"><button className="primary">자료 등록</button>{noMaterial && <button type="button" onClick={noMaterial}>자료 없이 계속</button>}</div>
  </form>;
}

export function Intake({ v, call, ask, onPlan }) {
  const [editing,setEditing]=useState(""), [upload,setUpload]=useState(false);
  const [driveId,setDriveId]=useState("");
  const b=v.brief, q=v.intake.next, own=v.access==="owner";
  const save=fields=>call("update_brief",{fields,expected_revision:v.revision});
  const conflicts=v.date_conflicts || {};
  const summaryFields=["members","title","purpose","period","deliverables","submission_format","requirements",...(v.presentation?["presentation_date","presentation_minutes","audience"]:[])];
  return <div className="columns"><section className="stack">
    <div className="card coach"><div className="sectionline"><span className="book smallmark" aria-hidden="true">조</span><strong>조선배</strong><small>{v.intake.done}/{v.intake.total}개 확인</small></div>
      <div className="meter"><i style={{width:(100*v.intake.done/v.intake.total)+"%"}} /></div>
      <h2>{q?.prompt || "프로젝트 조건을 모두 모았어요."}</h2>
      {!q && <p>팀원의 희망 역할과 제출일을 반영한 업무 계획을 확인하세요.</p>}
      {q && own && (q.key==="references" ? <Uploader call={call} drive={v.drive_enabled} noMaterial={()=>save({reference_status:"none"})}/> :
        <Fields key={q.key+"-"+v.revision} field={q.key} brief={b} save={save} />)}
      {q && !own && <p>대표가 기본 정보를 정리하고 있습니다. 참고 자료나 아이디어를 보태 주세요.</p>}
      {!q && <button className="primary" onClick={onPlan}>{!own && v.draft && v.assignment_members?.includes(v.actor) ? "내 분담 확인하기" : "계획과 발표 열기"}</button>}
      {ask && <button className="textbutton" onClick={()=>ask("현재 팀 프로젝트를 조회하고 아직 빠진 내용 한 가지를 물어봐 줘.")}>대화창에서 이어가기 ↗</button>}
    </div>
    <div className="card"><div className="sectionline"><h2>참고 자료</h2><button className="quiet" onClick={()=>setUpload(!upload)}>{upload?"닫기":"자료 추가"}</button></div>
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
      {v.references.map(ref=>{
        const hints=Object.fromEntries(Object.entries(ref.hints).filter(([k])=>!conflicts[k] && (b[k]==null || b[k]==="" || (Array.isArray(b[k])&&!b[k].length))));
        return <details key={ref.id} open={Boolean(own && Object.keys(hints).length)} className="reference"><summary>{ref.name} <small>{ref.url?"링크":"추출한 본문"}</small></summary>
          {ref.url ? <a href={ref.url} target="_blank" rel="noreferrer">자료 링크 열기 ↗</a> : <p className="excerpt">{ref.excerpt}{ref.truncated?" … (일부 보관)":""}</p>}
          {ref.source_url&&<a href={ref.source_url} target="_blank" rel="noreferrer">원본 파일 열기 ↗</a>}
          {Object.keys(hints).length>0 && <div className="suggest"><strong>자료에서 찾은 조건</strong>{Object.entries(hints).map(([k,x])=><p key={k}>{labels[k]} · {display(x)}</p>)}
            {own && <button onClick={()=>save(hints)}>확인한 조건 반영</button>}</div>}</details>;
      })}</div>
  </section><aside className="card summary"><h2>프로젝트 정보</h2><dl>{summaryFields.map(k=>{
    const val=k==="period"?[b.start_date,b.due_date].filter(Boolean).join(" ~ "):b[k];
    return <div key={k}><dt>{labels[k]}{own&&<button className="textbutton" aria-label={labels[k]+" 수정"} onClick={()=>setEditing(editing===k?"":k)}>수정</button>}</dt><dd>{val!=null && val!=="" && (!Array.isArray(val)||val.length)?display(val):"미정"}</dd>
      {editing===k && <Fields field={k} brief={b} save={save} cancel={()=>setEditing("")}/>}</div>;
  })}{b.leader&&<div><dt>수락한 조장</dt><dd>{b.leader}</dd></div>}</dl>
    {own&&<details className="reference"><summary>외부 서비스 연결용 프로젝트 ID</summary><code>{v.project_id}</code></details>}</aside></div>;
}
