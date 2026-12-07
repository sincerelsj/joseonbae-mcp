import { createRoot } from "react-dom/client";
import { App } from "@modelcontextprotocol/ext-apps";
import { ProjectRoom, unpack } from "./room.jsx";

const app = new App({ name: "조선배 프로젝트", version: "0.1.0" });
let latest;
let listener;
app.ontoolresult = (result) => {
  if (!result.isError && result.structuredContent?.project_key) {
    latest = result.structuredContent;
    listener?.(latest);
  }
};
const connected = app.connect();
const bridge = {
  host: true,
  async openLink(url) {
    const r=await app.openLink({url});
    if(r.isError)throw Error("링크를 직접 열어 주세요. "+url);
  },
  subscribe(fn) { listener = fn; if (latest) fn(latest); return () => { listener = undefined; }; },
  async call(name, args) {
    await connected;
    const value = unpack(await app.callServerTool({ name, arguments: args }));
    if (value.project_key) {
      latest = value;
      // Keep the host's next conversational turn in sync with changes made in the form.
      await app.updateModelContext({ content: [{ type: "text", text: JSON.stringify({
        project_key: value.project_key, revision: value.revision, access: value.access, actor: value.actor,
        next: value.access === "owner" ? value.intake.next : null,
        draft_id: value.draft?.id, plan_id: value.plan?.id,
      }) }] }).catch(() => {});
    }
    return value;
  },
  async ask(text) {
    await connected;
    const r = await app.sendMessage({ role: "user", content: [{ type: "text", text }] });
    if (r.isError) throw Error("호스트가 메시지 전송을 지원하지 않습니다. 같은 내용을 대화창에 입력해 주세요.");
  },
  async saveFile(name,type,text) {
    const result=await app.downloadFile({contents:[{type:"resource",resource:{uri:"file:///"+encodeURIComponent(name),mimeType:type,text}}]});
    if(result.isError) throw Error("호스트에서 파일 다운로드를 완료하지 못했습니다.");
  },
  async saveArchive(resource) {
    const result = await app.downloadFile({contents: [{type: "resource", resource}]});
    if (result.isError) throw Error("이 대화 앱이 ZIP 다운로드를 지원하지 않습니다. 대화에서 필요한 파일의 본문을 요청하세요.");
  },
};
const root = createRoot(document.getElementById("root"));
root.render(<ProjectRoom bridge={bridge} />);
connected.catch(() => root.render(<main className="empty"><h2>채팅 화면을 연결하지 못했습니다</h2><p>대화창에서 프로젝트를 다시 열거나 텍스트로 이어가 주세요.</p></main>));
