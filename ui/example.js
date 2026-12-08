// Local uploads go to the same MCP tool as the Builder's guided example.
export const noticeURL="https://arena.aifactory.space/bemyagent";

export async function noticeFile(file) {
  if(!file||!/\.pdf$/i.test(file.name))throw Error("비 마이 에이전트 요강 PDF를 선택해 주세요.");
  if(!file.size||file.size>3*1024*1024)throw Error("내용이 있는 3 MiB 이하 PDF를 선택해 주세요.");
  const data=await new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve(String(reader.result).split(",")[1]);
    reader.onerror=()=>reject(Error("파일을 읽지 못했어요. 다른 PDF를 선택해 주세요."));
    reader.readAsDataURL(file);
  });
  return {pdf_base64:data,filename:file.name};
}

export const durationText=s=>[Math.floor(s/60)?Math.floor(s/60)+"분":"",s%60?s%60+"초":""].filter(Boolean).join(" ");
export const clockText=s=>Math.floor(s/60)+":"+String(s%60).padStart(2,"0");
