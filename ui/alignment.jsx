import { useState } from "react";

function Share({row, data, call}) {
  const refs=Object.entries(row.uses).map(([id,v])=>id+"=v"+v).join(", ");
  const [target,setTarget]=useState(row.target);
  async function submit(event) {
    event.preventDefault();
    const fields=Object.fromEntries(new FormData(event.currentTarget));
    await call("share_work_update",{basis:data.basis,task_id:row.id,version:row.version,...fields,
      seconds:Number(fields.seconds||0)});
  }
  return <details><summary>{row.id}번 작업 공유 · {row.title}</summary>
    <form className="stack" onSubmit={submit}>
      <label>팀원이 개인 AI에도 가져갈 수 있는 요약
        <textarea name="summary" maxLength={240} required rows={3} defaultValue={row.summary}
          placeholder="예를 들어 웹툰 4컷에서 편집을 나눠 맡는 장면을 넣었어요."/></label>
      <small>개인 대화 원문과 연락처는 빼 주세요. 공유해도 업무 상태는 바뀌지 않아요.</small>
      <label>어떤 결과물에 쓰나요?
        <input list="team-targets" name="target" maxLength={60} value={target} onChange={e=>setTarget(e.target.value)}/></label>
      {/영상|동영상|비디오|video/i.test(target)||row.seconds>0?<label>제출 영상 길이(초) · 선택
        <input type="number" name="seconds" min="1" max="86400" defaultValue={row.seconds||""}/></label>:null}
      {data.rows.some(r=>r.version&&r.id!==row.id)&&<label>실제로 참고한 버전 · 선택
        <input name="sources" defaultValue={refs} placeholder="예를 들어 2=v1, 3=v2"/>
        <small>{data.rows.filter(r=>r.version&&r.id!==row.id).map(r=>r.id+"=v"+r.version+" "+r.title).join(" · ")}
          {refs&&" · 이전 자료를 쓰지 않게 됐다면 ‘없음’으로 적어 주세요."}</small></label>}
      <label>어떤 도움이 필요한가요? · 선택<input name="blocker" maxLength={100} defaultValue={row.blocker}/></label>
      <button type="submit" className="primary">팀에 공유</button>
    </form>
  </details>;
}

function Mediate({issue,call}) {
  const [other,setOther]=useState("");
  const send=alternative=>call("respond_alignment",{issue_id:issue.id,proposal_round:issue.round,alternative});
  return <div className="stack">
    <strong>{issue.reason}</strong>
    <p>{issue.proposal}</p>
    <small>{issue.agreed?"합의 후 반영 대기 · 수정본을 다시 공유해 주세요.":
      "담당자 수락 "+issue.accepted.length+"/"+issue.required.length+"명"}</small>
    {issue.can_respond&&<>
      {!issue.agreed&&<button onClick={()=>send("")}>조율안 수락</button>}
      <details><summary>다른 안 제안</summary>
        <label>담당자 모두에게 다시 확인받을 내용
          <input value={other} maxLength={180} onChange={e=>setOther(e.target.value)}/></label>
        <button disabled={!other.trim()} onClick={()=>send(other.trim())}>새 조율안 공유</button>
      </details></>}
  </div>;
}

export function Alignment({data,call}) {
  return <details className="suggest">
    <summary>작업 통합 점검 · {data.issues.length?("함께 확인할 점 "+data.issues.length+"건"):
      ("담당자 "+data.shared+"/"+data.assigned+"명 공유")}</summary>
    <div className="stack">
      {data.stale&&<p>팀 기준이 바뀌었어요. 이전 공유본은 새 계획에 넣지 않았어요.</p>}
      {data.issues.map(x=><Mediate issue={x} call={call} key={x.id+"-"+x.round}/>)}
      {data.unassigned.length>0&&<small>아직 역할이 없는 팀원 {data.unassigned.length}명에게 희망 업무를 물어보세요.</small>}
      {data.waiting.length>0&&<small>첫 공유 전인 담당자가 {data.waiting.length}명 있어요. 필요한 도움부터 물어보세요.</small>}
      <details><summary>내 AI에 가져갈 팀 맥락</summary>
        <label>내용을 확인하고 필요한 부분만 복사하세요. 자동으로 전송되지 않아요.
          <textarea readOnly value={data.prompt} rows={8} onFocus={e=>e.target.select()}/></label>
      </details>
      <datalist id="team-targets">{data.deliverables.map(d=><option key={d} value={d}/>)}</datalist>
      {data.rows.filter(r=>r.mine).map(r=><Share row={r} data={data} call={call} key={r.id+"-"+r.version}/>)}
      {data.shared>0&&<details><summary>최신 공유본 보기</summary>
        {data.rows.filter(r=>r.version).map(r=><p key={r.id}><strong>{r.id}번 {r.title} v{r.version}</strong>
          <br/>{r.summary}{r.blocker&&<><br/>도움 요청 · {r.blocker}</>}</p>)}</details>}
    </div>
  </details>;
}
