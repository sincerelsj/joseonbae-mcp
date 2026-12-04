import { createRoot } from "react-dom/client";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { ProjectRoom, unpack } from "./room.jsx";

let connected;
function connect() {
  if (!connected) {
    const client = new Client({ name: "조선배 로컬 미리보기", version: "0.1.0" });
    const transport = new StreamableHTTPClientTransport(new URL("/mcp", location.origin));
    connected = client.connect(transport).then(() => client).catch(error => { connected = undefined; throw error; });
  }
  return connected;
}
const bridge = {
  host: false,
  async call(name, args) { return unpack(await (await connect()).callTool({ name, arguments: args })); },
  subscribe() { return () => {}; },
  pickDirectory: typeof window.showDirectoryPicker === "function"
    ? () => window.showDirectoryPicker({mode:"readwrite", id:"joseonbae-projects"}) : undefined,
  saveArchive(resource, name) {
    const bytes = Uint8Array.from(atob(resource.blob), char => char.charCodeAt(0));
    this.saveFile(name, "application/zip", bytes);
  },
  saveFile(name,type,content) {
    const url=URL.createObjectURL(new Blob([content],{type}));
    const a=document.createElement("a");a.href=url;a.download=name;a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1500);
  },
};
createRoot(document.getElementById("root")).render(<ProjectRoom bridge={bridge} />);
