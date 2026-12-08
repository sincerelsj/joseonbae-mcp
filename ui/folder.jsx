import { useState } from "react";

export async function readFile(call, path) {
  const parts = [];
  let offset = 0;
  do {
    const page = await call({mode: "read", path, offset});
    parts.push(page.text);
    offset = page.next_offset;
  } while (offset != null);
  return parts.join("");
}

async function createFreshFolder(parent, name) {
  try {
    await parent.getDirectoryHandle(name);
  } catch (error) {
    if (error.name === "NotFoundError") return parent.getDirectoryHandle(name, {create: true});
    if (error.name !== "TypeMismatchError") throw error;
  }
  return parent.getDirectoryHandle(name + "-" + crypto.randomUUID(), {create: true});
}

async function writeFolder(root, entries) {
  for (const [path, text] of entries) {
    const parts = path.split("/");
    if (parts.some(p => !p || p === "." || p === ".." || p.includes("\\"))) throw Error("파일 경로를 확인해 주세요.");
    const name = parts.pop();
    let dir = root;
    for (const part of parts) dir = await dir.getDirectoryHandle(part, {create: true});
    const handle = await dir.getFileHandle(name, {create: true});
    const stream = await handle.createWritable();
    try { await stream.write(text); await stream.close(); }
    catch (error) { await stream.abort().catch(() => {}); throw error; }
  }
}

function VideoFiles({v,call}) {
  const [category,change]=useState("웹툰 원화"),[location,set]=useState("");
  const versions=v.video_example.files||{};
  const entries=versions[category]||[];
  return <section className="stack card">
    <h2>제작 파일 관리</h2>
    <form className="stack" onSubmit={async e=>{
      e.preventDefault();
      if(await call("record_video_file",{category,location:location.trim(),expected_revision:v.revision}))set("");
    }}>
      <div className="pair">
        <label>종류<select value={category} onChange={e=>{change(e.target.value);set("");}}>
          {Object.keys(versions).map(k=><option key={k}>{k}</option>)}</select></label>
        <label>팀 폴더 안의 파일명 또는 공유 링크<input required maxLength={400} value={location} onChange={e=>set(e.target.value)} placeholder="웹툰/원화-v2.png"/></label>
      </div>
      <div className="actions"><button className="primary" disabled={!location.trim()||entries.at(-1)===location.trim()}>파일 위치 기록</button>
        <small>원본은 그대로 두고 위치와 버전만 기록해요.</small></div>
    </form>
    {entries.length>0&&<div className="stack"><h3>{category} · {entries.length}개 버전</h3>
      {[...entries].reverse().map((path,i)=><p key={i}><b>v{entries.length-i}{i===0?" · 최신":""}</b>　{/^https?:\/\//i.test(path)?<a href={path} rel="noopener noreferrer" target="_blank">{path}</a>:path}</p>)}
    </div>}
  </section>;
}

export function ProjectFolder({v, callProject, bridge}) {
  const [alarms, setAlarms] = useState(false);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [request, setRequest] = useState("");
  async function run(action) {
    if (busy) return;
    setBusy(true); setStatus("");
    let started;
    const call = args => bridge.call("export_project_folder", {
      project_key: v.project_key, expected_revision: v.revision, alarms, ...args
    });
    try {
      if (action === "directory") {
        const parent = await bridge.pickDirectory();
        const list = await call({mode: "list"});
        const entries = [];
        for (const path of list.files) entries.push([path, await readFile(call, path)]);
        const dir = navigator.locks
          ? await navigator.locks.request("joseonbae-export-" + list.directory, () => createFreshFolder(parent, list.directory))
          : await parent.getDirectoryHandle(list.directory + "-" + crypto.randomUUID(), {create: true});
        started = dir.name;
        await writeFolder(dir, entries);
        setStatus(dir.name + " 폴더에 파일 " + entries.length + "개를 저장했습니다.");
      } else if (action === "zip") {
        const value = await call({mode: "zip"});
        if (!value.archive?.blob) throw Error("ZIP 파일을 받지 못했습니다.");
        await bridge.saveArchive(value.archive, value.filename);
        setStatus(value.filename + " 다운로드를 요청했습니다.");
      } else {
        const text = await readFile(call, "04-일정/일정과알림.md");
        setRequest(text);
        if (action === "ask") await bridge.ask(text);
      }
    } catch (error) {
      if (error.name !== "AbortError" || started) {
        setStatus(started ? started + " 폴더에 일부만 저장됐습니다. 저장 공간을 확인하고 ZIP으로 다시 받으세요."
          : error.message || "다시 시도해 주세요.");
      }
    } finally { setBusy(false); }
  }
  return <>
    {v.video_example&&<VideoFiles v={v} call={callProject}/>}
    <section className="card stack">
    <h2>팀 자료 받기</h2>
    <p>현재 과제 조건, 참고 자료 본문, 분담안, 회의록, 일정과 제출 점검표를 한 폴더에 담습니다.</p>
    <label><input type="checkbox" checked={alarms} onChange={e => setAlarms(e.target.checked)}/> 캘린더 파일에 마감 전날 오전 9시(한국시간) 알림 포함</label>
    <div className="actions"><button className="primary" disabled={busy} onClick={() => run("zip")}>프로젝트 ZIP 받기</button>
      {bridge.pickDirectory && <button disabled={busy} onClick={() => run("directory")}>PC 폴더에 저장</button>}
      <button disabled={busy} onClick={() => run("request")}>알림 요청문 보기</button>
      {bridge.ask && <button disabled={busy} onClick={() => run("ask")}>대화에서 알림 설정 요청</button>}
    </div>
    {request && <label>예약 기능이 있는 대화에 붙여 넣을 내용<textarea rows="8" readOnly value={request}/></label>}
    {status && <p role="status">{status}</p>}
    {v.access === "owner" && (v.notion_enabled || v.calendar_enabled || Object.values(v.connection_options || {}).some(Boolean)) &&
      <fieldset className="stack"><legend>팀이 확정하면 자동 기록</legend>
        {(v.notion_enabled || v.connection_options?.notion_on_approval) && <label><input type="checkbox" checked={!!v.connection_options?.notion_on_approval}
          onChange={e => callProject("configure_connections", {notion_on_approval: e.target.checked})}/> 승인한 계획을 Notion에 기록</label>}
        {(v.calendar_enabled || v.connection_options?.calendar_on_confirmation) && <label><input type="checkbox" checked={!!v.connection_options?.calendar_on_confirmation}
          onChange={e => callProject("configure_connections", {calendar_on_confirmation: e.target.checked})}/> 확정한 회의를 Google Calendar에 등록</label>}
      </fieldset>}
  </section></>;
}
