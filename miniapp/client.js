/** Portable ESM client. A connection lives in this object; nothing is saved to disk. */
export function teamOrigin(input) {
  const url = new URL(input);
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  const teamPage = /^\/miniapp\/?$/.test(url.pathname);
  if ((url.protocol !== "https:" && !(local && url.protocol === "http:")) || url.username || url.password ||
      url.search || (!teamPage && (url.hash || url.pathname !== "/")) ||
      (url.hash && !/^#team=JB-[A-F0-9-]{16,32}$/i.test(url.hash)))
    throw Error("팀 서버의 HTTPS 주소 또는 팀 미니앱 링크를 입력하세요. 로컬 데모는 localhost를 사용할 수 있어요.");
  return url.origin;
}

export class TeamClient {
  #token = "";
  constructor(origin, teamCode, transport = fetch) {
    this.origin = teamOrigin(origin);
    this.code = teamCode.trim().toUpperCase();
    if (!/^JB[-A-F0-9]{16,32}$/.test(this.code)) throw Error("JB로 시작하는 팀 코드를 확인하세요.");
    this.send = transport;
  }
  async #request(path, method = "GET", body) {
    const headers = {};
    if (body) headers["Content-Type"] = "application/json";
    if (this.#token) headers.Authorization = "Bearer " + this.#token;
    const send = this.send;
    const response = await send(this.origin + "/api/v1/teams/" + encodeURIComponent(this.code) + path,
      {method, headers, body: body && JSON.stringify(body), credentials: "omit", cache: "no-store",
       redirect: "error", referrerPolicy: "no-referrer"});
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      if (response.status === 401) { this.forgetDevice(); this.#token = ""; }
      const error = new Error(payload.error || "팀 서버에 연결하지 못했어요.");
      error.status = response.status;
      throw error;
    }
    return payload;
  }
  async connect(pairingCode, appName) {
    const grant = await this.#request("/connections", "POST", {pairing_code: pairingCode.trim(), app_name: appName});
    this.#token = grant.access_token;
    return {member: grant.member, scope: grant.scope, expires_at: grant.expires_at};
  }
  read() { return this.#request(""); }
  keepInThisTab() {
    if (location.origin === this.origin && this.#token)
      sessionStorage.setItem("joseonbae.miniapp." + this.code, this.#token);
  }
  rememberOnThisDevice(expiresAt) {
    if (location.origin !== this.origin || !this.#token) return false;
    localStorage.setItem("joseonbae.miniapp.device."+this.code,JSON.stringify({token:this.#token,until:expiresAt}));
    localStorage.setItem("joseonbae.miniapp.lastTeam",this.code);
    return true;
  }
  forgetDevice() {
    try {
      if (typeof location === "undefined" || location.origin !== this.origin) return;
      const tab="joseonbae.miniapp."+this.code, device="joseonbae.miniapp.device."+this.code;
      if (sessionStorage.getItem(tab)===this.#token) sessionStorage.removeItem(tab);
      if (JSON.parse(localStorage.getItem(device))?.token===this.#token) {
        localStorage.removeItem(device);
        if(localStorage.getItem("joseonbae.miniapp.lastTeam")===this.code) localStorage.removeItem("joseonbae.miniapp.lastTeam");
      }
    } catch {}
  }
  restoreThisTab() {
    if (location.origin !== this.origin) return false;
    this.#token = sessionStorage.getItem("joseonbae.miniapp." + this.code) || "";
    if (!this.#token) {
      const saved=JSON.parse(localStorage.getItem("joseonbae.miniapp.device."+this.code));
      if(saved?.until>Date.now()/1000) this.#token=saved.token;
    }
    return Boolean(this.#token);
  }
  setStatus(team, taskId, status) {
    return this.#request("/tasks/" + encodeURIComponent(taskId), "PATCH",
      {expected_revision: team.revision, plan_id: team.plan_id, status});
  }
  shareIdea(team, idea) { return this.#request("/ideas", "POST", {expected_revision: team.revision, idea}); }
  setAvailability(team, windows) { return this.#request("/availability", "PUT", {expected_revision:team.revision, windows}); }
  shareWork(team, task, summary, fields = {}) {
    const sources = Object.entries(task.uses || {}).map(([id, v]) => id + "=v" + v).join(", ");
    return this.#request("/updates", "POST", {...fields, sources: fields.sources ?? sources,
      expected_revision: team.revision, basis: team.basis, task_id: task.id, version: task.version, summary});
  }
  async disconnect() {
    await this.#request("/connections/current", "DELETE");
    this.forgetDevice();
    this.#token = "";
  }
}
