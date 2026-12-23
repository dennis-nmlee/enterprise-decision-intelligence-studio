/* Thin API client with user-readable bilingual error surfacing. */
const API = {
  async _fetch(path, options) {
    let resp;
    try {
      resp = await fetch(path, options);
    } catch (e) {
      throw { en: "Server unreachable. Is the backend running?", zh: "无法连接服务器。后端是否已启动？" };
    }
    if (!resp.ok) {
      let detail = {};
      try { detail = (await resp.json()).error || {}; } catch (e) { /* ignore */ }
      throw {
        en: detail.en || ("HTTP " + resp.status),
        zh: detail.zh || ("HTTP " + resp.status),
      };
    }
    return resp.json();
  },
  meta: () => API._fetch("/api/meta"),
  cases: () => API._fetch("/api/cases"),
  case: (id) => API._fetch("/api/cases/" + id),
  documents: (id) => API._fetch("/api/cases/" + id + "/documents"),
  analyze: (id, actor) => API._fetch("/api/cases/" + id + "/analyze", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ actor: actor || "demo-user" }),
  }),
  analysis: (id) => API._fetch("/api/cases/" + id + "/analysis"),
  approve: (id, approver, comment) => API._fetch("/api/cases/" + id + "/approve", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ approver, comment }),
  }),
  scenarios: () => API._fetch("/api/scenarios"),
  rules: (sc) => API._fetch("/api/rules/" + sc),
  saveRules: (sc, payload) => API._fetch("/api/rules/" + sc, {
    method: "PUT", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ payload }),
  }),
  resetRules: (sc) => API._fetch("/api/rules/" + sc + "/reset", { method: "POST" }),
  ops: (assumptions) => API._fetch("/api/ops", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(assumptions || {}),
  }),
  audit: (limit) => API._fetch("/api/audit?limit=" + (limit || 100)),
  auditVerify: () => API._fetch("/api/audit/verify"),
};
