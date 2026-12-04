// Exercise the published MCP host bridge against the real HTTP transport and UI resource.
import { AppBridge, PostMessageTransport } from "@modelcontextprotocol/ext-apps/app-bridge";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

async function openRoom() {
  const client = new Client({ name: "조선배 위젯 통합 테스트", version: "1.0.0" });
  await client.connect(new StreamableHTTPClientTransport(new URL("/mcp", location.origin)));
  const tool = (await client.listTools()).tools.find(t=>t.name==="create_project");
  const reply = await client.callTool({name:tool.name,arguments:{}});
  const html = (await client.readResource({uri:tool._meta.ui.resourceUri})).contents[0].text;
  const iframe = document.querySelector("iframe");
  const bridge = new AppBridge(client,{name:"SDK 테스트 호스트",version:"1.0.0"},
    {serverTools:{},updateModelContext:{text:{}},message:{text:{}},downloadFile:{}});
  bridge.oninitialized = async () => { await bridge.sendToolInput({arguments:{}}); await bridge.sendToolResult(reply); };
  bridge.onupdatemodelcontext = async () => ({});
  bridge.onmessage = async ({content}) => { document.querySelector("#chat").textContent=content[0].text; return {}; };
  bridge.ondownloadfile = async ({contents}) => {
    const file=contents[0].resource;
    document.querySelector("#chat").textContent=file.mimeType+" "+file.blob.slice(0,3);
    return {};
  };
  await bridge.connect(new PostMessageTransport(iframe.contentWindow,iframe.contentWindow));
  iframe.srcdoc = html;
}
openRoom().catch(error=>{document.querySelector("#chat").textContent=error.message;console.error(error);});
