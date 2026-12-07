import { AppBridge, PostMessageTransport } from "@modelcontextprotocol/ext-apps/app-bridge";
const frame=document.querySelector("iframe");
const host=new AppBridge(null,{name:"조선배 개인 화면 테스트",version:"1.0.0"},{message:{text:{}},downloadFile:{},openLinks:{}});
host.onopenlink=async ({url})=>{document.querySelector("#file").textContent=url;return {};};
host.oninitialized=async()=>{await host.sendToolInput({arguments:window.reply.structuredContent});await host.sendToolResult(window.reply);};
host.onmessage=async ({content})=>{document.querySelector("#chat").textContent=content[0].text;return {};};
host.ondownloadfile=async ({contents})=>{document.querySelector("#file").textContent=contents[0].resource.text;return {};};
await host.connect(new PostMessageTransport(frame.contentWindow,frame.contentWindow));
frame.srcdoc=window.resource;
