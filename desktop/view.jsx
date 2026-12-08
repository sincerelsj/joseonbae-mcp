import { createRoot } from "react-dom/client";
import { App } from "@modelcontextprotocol/ext-apps";
import { DesktopRoom } from "./Kickoff.jsx";
import { version } from "./manifest.json";

const root=createRoot(document.getElementById("root"));
function show(bridge,params={},notice=""){
  root.render(<DesktopRoom params={params} bridge={bridge} notice={notice} offline={OFFLINE}/>);
}
if(OFFLINE){
  show({saveFile(name,type,text){
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([text],{type:type+";charset=utf-8"}));a.download=name;a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  }});
}else{
  const app=new App({name:"조선배 · 내 팀플",version});
  const bridge={
    async openLink(url){
      const r=await app.openLink({url});
      if(r.isError) throw Error("링크를 직접 열어 주세요. "+url);
    },
    async ask(text){
      const r=await app.sendMessage({role:"user",content:[{type:"text",text}]});
      if(r.isError) throw Error("현재 대화에서 메시지를 보낼 수 없어요.");
    },
    async saveFile(name,mimeType,text){
      const r=await app.downloadFile({contents:[{type:"resource",resource:{uri:"file:///"+encodeURIComponent(name),mimeType,text}}]});
      if(r.isError) throw Error("호스트에서 파일을 받을 수 없어요.");
    },
  };
  app.ontoolresult=result=>show(bridge,result.structuredContent);
  app.connect().catch(()=>show({},{},"채팅 연결이 제한되어 있어요. 요청문을 복사해 사용하세요."));
}
