import {useState} from "react";

export function TeamConnections({v,call}){
  const own=v.access==="owner", members=v.brief.members.map(m=>m.name);
  const [info,setInfo]=useState(v.team_connection),[member,setMember]=useState(""),[scope,setScope]=useState("contribute");
  const [issued,setIssued]=useState(null),[confirm,setConfirm]=useState("");
  if(!info)return null;
  async function refresh(){const data=await call("list_personal_connections");if(data)setInfo(data);}
  async function change(action,connection_id=""){
    const data=await call("manage_personal_connections",{action,connection_id,confirmed:action==="rotate"||action==="pause"});
    if(data){setInfo(data);setIssued(null);setConfirm("");}
  }
  return <details className="card stack" onToggle={e=>{if(e.currentTarget.open)refresh();}}><summary>개인 메모리와 웹 미니앱 연결</summary>
    <label>팀 전체가 쓰는 코드<input readOnly value={info.team_code} onFocus={e=>e.target.select()}/></label>
    {info.miniapp_url&&<a href={info.miniapp_url+"#team="+info.team_code} target="_blank" rel="noreferrer">팀 미니앱 열기 ↗</a>}
    {!info.enabled&&<p>대표가 개인 연결을 일시 중지했어요.</p>}
    {info.enabled&&members.length>0&&<><p>한 사람에게만 따로 전달하세요. 개인 연결 코드는 10분 동안 한 번 쓸 수 있어요.</p>
      {own&&<label>연결할 팀원<select value={member||members[0]} onChange={e=>{setMember(e.target.value);setIssued(null);}}>
        {members.map(n=><option key={n}>{n}</option>)}</select></label>}
      <label>허용 권한<select value={scope} onChange={e=>{setScope(e.target.value);setIssued(null);}}>
        <option value="contribute">조회와 내 업무·아이디어 공유</option><option value="read">조회만</option></select></label>
      <button onClick={async()=>{const item=await call("issue_personal_connection",{...(own?{member:member||members[0]}:{}),scope});
        if(item?.pairing_code)setIssued(item);}}>개인 연결 코드 발급</button>
      {issued&&<label>{issued.member} 전용 · 1회<input readOnly value={issued.pairing_code} onFocus={e=>e.target.select()}/></label>}</>}
    {info.connections?.map(d=><div key={d.id} className="sectionline"><span>{d.member} · {d.app_name} · {d.scope==="read"?"조회":"참여"}</span>
      <button onClick={()=>change("revoke",d.id)}>연결 해제</button></div>)}
    {own&&<details><summary>팀 코드 관리</summary>{confirm?<><p>모든 앱의 연결과 미사용 개인 코드가 해제돼요. 계속할까요?</p>
      <button onClick={()=>change(confirm)}>확인</button><button onClick={()=>setConfirm("")}>취소</button></>:
      <div className="actions"><button onClick={()=>setConfirm("rotate")}>팀 코드 교체</button>
        <button onClick={()=>info.enabled?setConfirm("pause"):change("resume")}>{info.enabled?"연결 일시 중지":"연결 재개"}</button></div>}</details>}</details>;
}
