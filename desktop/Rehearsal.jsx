import {useState} from "react";
import {ArrowLeft, ArrowRight} from "lucide-react";

const steps=["브레인스토밍","큰 계획","역할 합의","세부 일정","진행 관리"];
const choices=["조장에게 편집까지 몰리는 밤","최종 파일이 세 개인 아침"];
const roles=[["하늘","웹툰 시나리오와 대사"],["윤","콘티와 원화"],["여름","실제 사용 녹화와 편집"],["해솔","파일 취합과 자막 검수"]];
const week=[["1일","문제 장면과 완료 기준 합의"],["2일","하늘 · 대사 6컷"],["3일","윤 · 콘티 검토"],["4일","윤 · 원화 완성"],
            ["5일","여름 · 실제 조선배 화면 녹화"],["6일","여름 · 가편집"],["7일","해솔 · 자막과 영상 링크 검수"]];

export function Rehearsal({exit}){
  const [step,setStep]=useState(0),[choice,vote]=useState(null),[state,update]=useState("");
  const rows=step===1?[["웹툰","6컷만 봐도 업무가 몰린 원인이 보여요."],["녹화","실제 조선배에서 역할을 조정하는 장면을 담아요."],
    ["편집","3분 분량으로 묶고 다른 기기에서도 재생해 봐요."]]:step===2?roles:week;
  const next=["큰 계획 보기","역할 제안 보기","일주일 일정 보기","진행 확인하기"];
  return <section className="kickoff stack">
    <div className="sectionline"><span className="overline">가상 4인 영상팀 · {step+1} / 5</span>
      <button className="quiet" onClick={exit}>체험 끝내기</button></div>
    <h2 aria-live="polite">{steps[step]}</h2>
    {step===0&&<>
      <p>팀플의 어떤 순간을 웹툰 첫 장면에 넣을까요? 세 명이 먼저 골랐어요. 마지막 한 표를 던져 보세요.</p>
      <div className="kick-options">{choices.map((label,i)=><button key={label} aria-pressed={choice===i} onClick={()=>vote(i)}>{label}</button>)}</div>
      <p role="status">{choice===0?"3표 대 1표로 업무 쏠림을 골랐어요.":choice===1?"2표 대 2표예요. 어떤 장면이 더 공감될지 다시 의논해요. 첫 번째 후보로 표를 바꿔 다음 단계를 볼 수 있어요.":""}</p>
    </>}
    {step>0&&step<4&&<>
      <p>{["","웹툰으로 문제를 먼저 보여 주고, 실제 사용 화면으로 해결 과정을 이어 가요.","하늘은 편집도 잘하지만 이번에는 대사를 원해요. 실제 팀에서는 각자 수락하거나 조정을 요청해요.","연습용 7일이에요. 실제 프로젝트에서는 요강의 마감과 남은 기간부터 확인해요."][step]}</p>
      <ol className="agenda">{rows.map(([name,task])=><li key={name}><b>{name}</b>{task}</li>)}</ol>
    </>}
    {step===4&&<>
      <p>4일차에 윤이 맡은 웹툰 원화는 어떻게 됐나요?</p>
      <div className="actions">{["하루 지연","원화 완료"].map(v=><button key={v} aria-pressed={state===v} onClick={()=>update(v)}>{v}</button>)}</div>
      <p role="status">{state==="하루 지연"?"여름은 녹화 순서를 먼저 점검하고 윤과 내일 오전에 다시 확인해요. 편집과 검수 시간을 함께 조정할까요?":state?"여름이 실제 사용 화면을 녹화할 차례예요. 해솔은 원화 최종본과 자막 버전을 확인해요.":""}</p>
      <p>실제 팀은 조선배가 설치된 지정 Slack 채널에서 @joseonbae 현황을 보내세요. 개인 AI 계정 연결은 필요 없어요.</p>
    </>}
    <div className="actions">{step>0&&<button className="quiet" onClick={()=>setStep(step-1)}><ArrowLeft size={14}/> 이전</button>}
      {step<4?<button className="primary" disabled={step===0&&choice!==0} onClick={()=>setStep(step+1)}>{next[step]}<ArrowRight size={14}/></button>:
      <button className="primary" onClick={exit}>내 자료 정리하기</button>}</div>
    <p className="muted">오프라인 모의 체험이에요. 실제 팀에 투표·수락·예약이 기록되지 않아요.</p>
  </section>;
}
