/* Enterprise Decision Intelligence Studio — single-page frontend, UI v2.
 * No build step, no external assets, bilingual EN/ZH, dual theme. */

let META = null;
let viewState = { view: "dashboard", caseId: null, tab: "documents", scenario: null };

/* ---------------- theme ---------------- */
const Theme = {
  apply() {
    const dark = localStorage.getItem("edis-theme") === "dark";
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    const label = document.getElementById("themeLabel");
    const icon = document.getElementById("themeIcon");
    if (label) label.textContent = dark ? t("theme.light") : t("theme.dark");
    if (icon) icon.textContent = dark ? "☀" : "☾";
  },
  toggle() {
    localStorage.setItem("edis-theme", localStorage.getItem("edis-theme") === "dark" ? "light" : "dark");
    Theme.apply();
  },
};

/* ---------------- toast ---------------- */
function toast(msg, kind) {
  const node = document.getElementById("toast");
  node.textContent = msg;
  node.className = "toast show" + (kind === "error" ? " error" : "");
  clearTimeout(node._timer);
  node._timer = setTimeout(() => node.classList.remove("show"), 3800);
}
function handleErr(e) { toast(L(e) || t("common.error"), "error"); }

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/* ---------------- boot ---------------- */
async function boot() {
  Theme.apply();
  try {
    META = await API.meta();
    document.getElementById("versionTag").textContent = "v" + META.version;
    const badge = document.getElementById("modeBadge");
    badge.textContent = META.mode === "live" ? "LIVE CONFIG" : "OFFLINE DEMO";
    if (META.mode === "live") {
      badge.style.background = "rgba(22,128,60,.25)"; badge.style.color = "#4ade80";
      badge.style.borderColor = "rgba(74,222,128,.4)";
    }
  } catch (e) { toast(L(e) || t("common.error"), "error"); }
  applyLang();
  Palette.init();
  document.getElementById("themeToggle").onclick = () => { Theme.toggle(); };
  render();
  refreshPalette();
}

function applyLang() {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-i18n]").forEach(elm => { elm.textContent = t(elm.getAttribute("data-i18n")); });
  document.getElementById("langEn").classList.toggle("active", LANG === "en");
  document.getElementById("langZh").classList.toggle("active", LANG === "zh");
  document.getElementById("simPill").textContent = META?.mode === "live" ? (LANG === "zh" ? "可选模型摘要" : "Optional narration") : t("app.simulated");
  const pi = document.getElementById("palette-input");
  if (pi) pi.placeholder = t("pal.placeholder");
  Theme.apply();
}

async function refreshPalette() {
  try {
    const cases = await API.cases();
    Palette.setItemsStatic([
      { icon: "◧", label: t("nav.dashboard"), desc: "", group: t("pal.group.nav"), run: () => App.navigate("dashboard") },
      { icon: "▤", label: t("nav.cases"), desc: "", group: t("pal.group.nav"), run: () => App.navigate("cases") },
      { icon: "⚙", label: t("nav.rules"), desc: "", group: t("pal.group.nav"), run: () => App.navigate("rules") },
      { icon: "⛨", label: t("nav.audit"), desc: "", group: t("pal.group.nav"), run: () => App.navigate("audit") },
      { icon: "◐", label: t("pal.toggle.theme"), desc: "", group: t("pal.group.actions"), run: () => Theme.toggle() },
      { icon: "文", label: t("pal.toggle.lang"), desc: "", group: t("pal.group.actions"), run: () => App.toggleLang() },
      ...cases.map(c => ({
        icon: "▤", label: c.id, desc: L(c.summary).slice(0, 60), group: t("pal.group.cases"),
        run: () => App.navigate("case", c.id),
      })),
    ]);
  } catch (e) { /* offline-safe */ }
}

/* ---------------- public app API (palette + shortcuts) ---------------- */
const App = {
  navigate(view, caseId, tab) {
    viewState = { ...viewState, view, caseId: caseId || null, tab: tab || "documents" };
    document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.view === view));
    render();
  },
  toggleLang() {
    LANG = LANG === "en" ? "zh" : "en";
    localStorage.setItem("edis-lang", LANG);
    applyLang(); render(); refreshPalette();
  },
  toggleTheme: () => Theme.toggle(),
};

/* ---------------- router ---------------- */
document.querySelectorAll(".nav-item").forEach(btn => {
  btn.onclick = () => App.navigate(btn.dataset.view);
});
document.getElementById("langEn").onclick = () => { if (LANG !== "en") App.toggleLang(); };
document.getElementById("langZh").onclick = () => { if (LANG !== "zh") App.toggleLang(); };
document.getElementById("menuBtn").onclick = () => document.getElementById("sidebar").classList.toggle("open");

/* keyboard: g+key navigation, p for palette */
let gPressed = false;
document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
  if (e.key === "g") { gPressed = true; setTimeout(() => { gPressed = false; }, 800); return; }
  if (gPressed) {
    const map = { d: "dashboard", c: "cases", r: "rules", a: "audit" };
    if (map[e.key]) { App.navigate(map[e.key]); }
    gPressed = false;
  }
});

async function render() {
  const content = document.getElementById("content");
  const views = { dashboard: viewDashboard, cases: viewCases, rules: viewRules, audit: viewAudit, about: viewAbout };
  const fn = viewState.view === "case" ? viewCaseDetail : (views[viewState.view] || viewDashboard);
  const crumb = document.getElementById("crumb");
  crumb.innerHTML = viewState.view === "case"
    ? `${esc(viewState.caseId || "")}`
    : t("nav." + viewState.view);
  content.innerHTML = skeletonFor(viewState.view);
  try { await fn(content); } catch (e) { content.innerHTML = ""; handleErr(e); }
}

function skeletonFor(view) {
  if (view === "dashboard") {
    return `<div class="view">
      <div class="grid kpis">${'<div class="kpi"><div class="skel skel-card"></div></div>'.repeat(4)}</div>
      <div class="grid two" style="margin-top:16px">
        <div class="card"><div class="skel skel-card" style="height:260px"></div></div>
        <div class="card"><div class="skel skel-card" style="height:260px"></div></div>
      </div></div>`;
  }
  return `<div class="view"><div class="card"><div class="skel skel-line" style="width:35%"></div>
    <div class="skel skel-line"></div><div class="skel skel-line" style="width:80%"></div>
    <div class="skel skel-line" style="width:60%"></div></div></div>`;
}

function wrapView(html) { return `<div class="view">${html}</div>`; }

/* ---------------- analysis pipeline animation ---------------- */
const PL_STAGES = ["ingest", "security", "extract", "timeline", "agents", "decision"];

function runPipelineAnimation(caseId) {
  return new Promise((resolve) => {
    const overlay = document.getElementById("pipeline-overlay");
    const stagesEl = document.getElementById("plStages");
    const bar = document.getElementById("plBar");
    document.getElementById("plCase").textContent = caseId;
    document.getElementById("plTitle").textContent = t("pl.title");
    stagesEl.innerHTML = PL_STAGES.map(s => `
      <div class="pl-stage" data-stage="${s}">
        <div class="pl-dot"></div>
        <div><div class="pl-name">${t("pl.stage." + s)}</div><div class="pl-sub">${t("pl.sub." + s)}</div></div>
      </div>`).join("");
    overlay.classList.add("open");
    const stageNodes = [...stagesEl.querySelectorAll(".pl-stage")];
    let i = 0;
    let finished = false;
    const stepMs = 340;
    function finish() {
      if (finished) return;
      finished = true;
      overlay.classList.remove("open");
      resolve();
    }
    function step() {
      if (finished) return;
      if (i > 0) {
        stageNodes[i - 1].classList.remove("active");
        stageNodes[i - 1].classList.add("done");
      }
      if (i >= stageNodes.length) {
        bar.style.width = "100%";
        setTimeout(finish, 300);
        return;
      }
      stageNodes[i].classList.add("active");
      bar.style.width = `${((i + 1) / stageNodes.length) * 100}%`;
      i++;
      setTimeout(step, stepMs);
    }
    overlay.onclick = finish;
    setTimeout(step, 120);
  });
}

/* ---------------- dashboard v2 ---------------- */
async function viewDashboard(content) {
  const ops = await API.ops({});
  const entries = Object.entries(ops.scenarios);
  const [first, second] = entries;
  const sc = first ? first[1] : null;
  const totalCases = entries.reduce((s, [, v]) => s + v.cases_30d, 0);
  const roi = ops.roi;
  content.innerHTML = wrapView(`
    <div class="card">
      <h3>${t("dash.title")}</h3>
      <div class="sub">${t("dash.sub")}</div>
      <span class="badge sim">${esc(ops.assumptions_label[LANG === "zh" ? "zh" : "en"])}</span>
    </div>
    <div id="dashBody"></div>
  `);
  const body = document.getElementById("dashBody");
  const kpis = [
    { label: t("dash.cases30d"), value: totalCases, fmt: "int", delta: "" },
    { label: t("dash.avgtime"), value: sc ? sc.current_avg_minutes : 0,
      extra: sc ? `${sc.current_avg_minutes} → <b>${sc.future_avg_minutes}</b> ${t("kpi.min")}` : "—", delta: t("dash.future") },
    { label: t("dash.saving"), value: roi.monthly_gross_saving, fmt: "cny", delta: t("dash.simnote") },
    { label: t("dash.payback"), value: roi.payback_months ?? 0, fmt: "mo", delta: "" },
  ];
  body.innerHTML = `
    <div class="grid kpis">
      ${kpis.map((k, i) => `<div class="kpi">
        <div class="k-label">${esc(k.label)}</div>
        <div class="k-value" id="kpiVal${i}">${k.fmt === "cny" ? "¥0" : "0"}</div>
        <div class="k-delta">${k.extra || esc(k.delta)}</div>
      </div>`).join("")}
    </div>
    <div class="grid two" style="margin-top:16px">
      <div class="card">
        <h3>${t("dash.stagechart")}</h3>
        <div class="sub">${sc ? esc(L(sc.label)) : ""}</div>
        <div id="stageChart"></div>
        <div class="legend">
          <span><span class="dot" style="background:var(--ink-300)"></span>${t("dash.current")}</span>
          <span><span class="dot" style="background:var(--accent)"></span>${t("dash.future")}</span>
        </div>
        <div class="sub">${t("dash.bottleneck")}: <b>${sc ? esc(sc.bottleneck.stage) : "—"} (${sc ? sc.bottleneck.minutes : 0} min)</b></div>
      </div>
      <div class="card">
        <h3>${t("dash.roi")}</h3>
        <div id="roiPanel"></div>
      </div>
    </div>
    <div class="grid two" style="margin-top:0">
      <div class="card">
        <h3>${t("dash.donut")}</h3>
        <div id="donutPanel" style="display:flex;gap:20px;align-items:center;flex-wrap:wrap"></div>
      </div>
      <div class="card">
        <h3>${t("dash.breakdown")}</h3>
        <div id="breakdownPanel"></div>
      </div>
    </div>
    <div class="card">
      <h3>${t("dash.reduction")}</h3>
      <div class="sub">${t("dash.reduction.hint")}</div>
      <div id="reductionPanel"></div>
    </div>
  `;
  // KPI count-ups
  kpis.forEach((k, i) => {
    const elm = document.getElementById("kpiVal" + i);
    if (k.fmt === "cny") countUp(elm, k.value, { prefix: "¥", suffix: "" });
    else if (k.fmt === "mo") { elm.textContent = k.value ? k.value : "—"; }
    else countUp(elm, k.value);
    if (k.fmt === "mo" && k.value) elm.innerHTML = `${k.value} <span style="font-size:13px;font-weight:600">${LANG === "zh" ? "个月" : "mo"}</span>`;
  });
  // stage chart
  if (sc) {
    const items = Object.entries(sc.stage_minutes_current).map(([stage, cur]) => ({
      label: stage, cur, fut: sc.stage_minutes_future[stage] || cur,
    }));
    document.getElementById("stageChart").appendChild(barChart(items));
  }
  renderRoiPanel(roi);
  renderDonut(entries);
  renderBreakdown(entries, ops);
  renderReductionPanel(ops);
}

function renderDonut(entries) {
  const panel = document.getElementById("donutPanel");
  if (!panel || !entries.length) return;
  const colors = ["var(--accent)", "var(--sky-400)"];
  const total = entries.reduce((s, [, v]) => s + v.cases_30d, 0);
  panel.innerHTML = "";
  panel.appendChild(donut(entries.map(([k, v], i) => ({ label: k, value: v.cases_30d, color: colors[i % colors.length] }))));
  const legend = document.createElement("div");
  legend.style.cssText = "font-size:12.5px;display:flex;flex-direction:column;gap:8px";
  legend.innerHTML = entries.map(([k, v], i) => `
    <span><span class="dot" style="background:${colors[i % colors.length]}"></span>
      ${esc(L(v.label))} — <b>${v.cases_30d}</b> (${Math.round(v.cases_30d / total * 100)}%)</span>`).join("");
  panel.appendChild(legend);
}

function renderBreakdown(entries, ops) {
  const panel = document.getElementById("breakdownPanel");
  if (!panel) return;
  const rows = [];
  entries.forEach(([k, v]) => {
    const labor = v.monthly_labor_saving - v.rework_saving_monthly;
    rows.push({ label: L(v.label) + " · " + t("dash.labor"), value: Math.max(0, labor) });
    rows.push({ label: L(v.label) + " · " + t("dash.rework"), value: v.rework_saving_monthly });
  });
  const max = Math.max(...rows.map(r => r.value), 1);
  panel.innerHTML = rows.map(r => `
    <div style="margin-bottom:10px">
      <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px">
        <span>${esc(r.label)}</span><b>${fmtCNY(r.value)}</b>
      </div>
      <div class="weight-bar" style="max-width:none"><div style="width:${(r.value / max) * 100}%"></div></div>
    </div>`).join("");
}

function renderRoiPanel(roi) {
  const panel = document.getElementById("roiPanel");
  if (!panel) return;
  panel.innerHTML = `
    <div class="rule-row"><label>${t("dash.implcost")}</label><input type="range" id="implSlider" min="50000" max="500000" step="10000" value="${roi.implementation_cost}" style="width:160px"><input type="number" id="implCost" value="${roi.implementation_cost}" step="10000"></div>
    <div class="rule-row"><label>${t("dash.runcost")}</label><input type="number" id="runCost" value="${roi.monthly_run_cost}" step="500"></div>
    <table class="tbl" style="margin-top:10px">
      <tr><td>${t("dash.roi.monthlygross")}</td><td align="right"><b>${fmtCNY(roi.monthly_gross_saving)}</b></td></tr>
      <tr><td>${t("dash.roi.net")}</td><td align="right"><b>${fmtCNY(roi.monthly_net_saving)}</b></td></tr>
      <tr><td>${t("dash.roi.year1")}</td><td align="right"><b>${fmtCNY(roi.first_year_net_benefit)}</b></td></tr>
      <tr><td>${t("dash.roi.pct")}</td><td align="right"><b>${fmtPct(roi.roi_first_year_pct)}</b></td></tr>
      <tr><td>${t("dash.roi.payback")}</td><td align="right"><b id="roiPayback">${roi.payback_months ?? "—"} ${LANG === "zh" ? "个月" : "mo"}</b></td></tr>
    </table>
    <div style="margin-top:12px"><button class="btn" id="recalcBtn">${t("dash.apply")}</button></div>
  `;
  const slider = document.getElementById("implSlider");
  const num = document.getElementById("implCost");
  slider.oninput = () => { num.value = slider.value; };
  num.oninput = () => { if (num.value) slider.value = Math.max(50000, Math.min(500000, num.value)); };
  document.getElementById("recalcBtn").onclick = async () => {
    const impl = parseFloat(num.value);
    const run = parseFloat(document.getElementById("runCost").value);
    try {
      const ops = await API.ops({ implementation_cost: impl, monthly_run_cost: run });
      renderRoiPanel(ops.roi);
      toast(t("dash.simnote"));
    } catch (e) { handleErr(e); }
  };
}

function renderReductionPanel(ops) {
  const panel = document.getElementById("reductionPanel");
  if (!panel) return;
  const defaults = {
    intake: 0.35, extraction: 0.7, reconstruction: 0.65, investigation: 0.4,
    root_cause: 0.45, compliance: 0.3, decision: 0.25, resolution: 0.15, settlement: 0.1, followup: 0.1,
  };
  const used = new Set();
  Object.values(ops.scenarios).forEach(s => Object.keys(s.stage_minutes_current || {}).forEach(k => used.add(k)));
  panel.innerHTML = `
    ${[...used].map(st => `
      <div class="rule-row">
        <label>${esc(st)}</label>
        <input type="range" min="0" max="1" step="0.05" data-stage="${esc(st)}" value="${defaults[st] ?? 0.2}" style="width:150px" oninput="this.nextElementSibling.value=this.value">
        <input type="number" min="0" max="1" step="0.05" data-stage-num="${esc(st)}" value="${defaults[st] ?? 0.2}" style="width:70px" oninput="this.previousElementSibling.value=this.value">
      </div>`).join("")}
    <div style="margin-top:12px">
      <button class="btn" id="redApply">${t("dash.apply")}</button>
      <button class="btn secondary" id="redReset">${t("dash.reset")}</button>
    </div>`;
  const gather = () => {
    const out = {};
    panel.querySelectorAll("input[data-stage]").forEach(i => out[i.dataset.stage] = parseFloat(i.value));
    return out;
  };
  document.getElementById("redApply").onclick = async () => {
    try {
      const ops2 = await API.ops({ stage_time_reduction: gather() });
      await viewDashboard(document.getElementById("content"));
      toast(t("dash.simnote"));
    } catch (e) { handleErr(e); }
  };
  document.getElementById("redReset").onclick = () => { renderReductionPanel(ops); };
}

/* ---------------- cases ---------------- */
const STATUS_BADGE = { new: "muted", analyzed: "info", approved: "ok", closed: "ok" };

async function viewCases(content) {
  const cases = await API.cases();
  content.innerHTML = wrapView(`
    <div class="card">
      <h3>${t("cases.title")}</h3>
      <div class="sub">${t("cases.sub")}</div>
      <table class="tbl">
        <thead><tr>
          <th>ID</th><th>${LANG === "zh" ? "场景" : "Scenario"}</th><th>${LANG === "zh" ? "状态" : "Status"}</th>
          <th>${LANG === "zh" ? "材料" : "Documents"}</th><th>${LANG === "zh" ? "摘要" : "Summary"}</th><th></th>
        </tr></thead>
        <tbody>
          ${cases.map(c => `
            <tr class="clickable" data-case="${esc(c.id)}">
              <td><b>${esc(c.id)}</b></td>
              <td><span class="badge muted">${esc(c.scenario)}</span></td>
              <td><span class="badge ${STATUS_BADGE[c.status] || "muted"}">${c.status === "analyzed" ? t("cases.analyzed") : c.status === "approved" ? t("cases.approved") : t("cases.new")}</span></td>
              <td>${c.documents}</td>
              <td style="max-width:420px">${esc(L(c.summary))}</td>
              <td><button class="btn small analyze-btn" data-case="${esc(c.id)}">${c.analyzed ? t("cases.reanalyze") : t("cases.analyze")}</button></td>
            </tr>`).join("")}
        </tbody>
      </table>
    </div>`);
  content.querySelectorAll("tr.clickable").forEach(tr => {
    tr.onclick = (e) => {
      if (e.target.closest(".analyze-btn")) return;
      App.navigate("case", tr.dataset.case);
    };
  });
  content.querySelectorAll(".analyze-btn").forEach(btn => {
    btn.onclick = async (e) => {
      e.stopPropagation();
      await analyzeWithPipeline(btn.dataset.case, btn);
    };
  });
}

async function analyzeWithPipeline(caseId, btn) {
  if (btn) { btn.disabled = true; btn.textContent = t("common.loading"); }
  try {
    await API.analyze(caseId);
    await runPipelineAnimation(caseId);
    toast(`${caseId} — ${LANG === "zh" ? "分析完成" : "analysis complete"}`);
    await render();
    refreshPalette();
  } catch (err) {
    handleErr(err);
    if (btn) { btn.disabled = false; btn.textContent = t("cases.analyze"); }
  }
}

/* ---------------- case detail ---------------- */
const AGENT_EMOJI = { document: "📄", investigator: "🔎", process: "⚙️", compliance: "🛡️" };

async function viewCaseDetail(content) {
  const [caseData, docs] = await Promise.all([API.case(viewState.caseId), API.documents(viewState.caseId)]);
  let analysis = null;
  try { analysis = await API.analysis(viewState.caseId); } catch (e) { analysis = null; }

  const tabs = [
    ["documents", t("case.documents"), docs.length],
    ["timeline", t("case.timeline"), analysis ? analysis.timeline.length : null],
    ["evidence", t("case.evidence"), analysis ? analysis.facts.length : null],
    ["agents", t("case.agents"), analysis ? analysis.findings.length : null],
    ["decision", t("case.decision"), null],
  ];
  content.innerHTML = wrapView(`
    <div class="card">
      <div class="case-head">
        <div>
          <h3 style="margin:0;font-size:17px">${esc(caseData.id)} <span class="badge muted">${esc(caseData.scenario)}</span>
            <span class="badge ${STATUS_BADGE[caseData.status] || "muted"}">${caseData.status}</span></h3>
          <div style="margin-top:6px;color:var(--ink-600);max-width:760px">${esc(L(caseData.summary))}</div>
        </div>
        <div>
          <button class="btn" id="runAnalysis">${analysis ? t("cases.reanalyze") : t("cases.analyze")}</button>
        </div>
      </div>
      <div class="tabbar">
        ${tabs.map(([id, label, count]) => `<button class="tab ${viewState.tab === id ? "active" : ""}" data-tab="${id}">${label}${count !== null && count !== undefined ? `<span class="tab-count">${count}</span>` : ""}</button>`).join("")}
      </div>
      <div id="caseTabBody"></div>
    </div>`);
  document.getElementById("runAnalysis").onclick = async (e) => {
    await analyzeWithPipeline(viewState.caseId, e.target);
  };
  content.querySelectorAll(".tab").forEach(tab => {
    tab.onclick = () => { viewState.tab = tab.dataset.tab; viewCaseDetail(content); };
  });
  const body = document.getElementById("caseTabBody");
  if (!analysis) {
    body.innerHTML = `<div class="empty"><span class="empty-icon">🗂</span>${t("case.runfirst")}</div>`;
    return;
  }
  const views = {
    documents: () => renderDocsTab(body, docs, analysis, caseData),
    timeline: () => renderTimelineTab(body, analysis),
    evidence: () => renderEvidenceTab(body, analysis, docs, caseData),
    agents: () => renderAgentsTab(body, analysis),
    decision: () => renderDecisionTab(body, analysis, caseData),
  };
  (views[viewState.tab] || views.documents)();
}

function renderDocsTab(body, docs, analysis, caseData) {
  const quarantined = new Set(analysis.quarantine.map(q => q.doc_id));
  body.innerHTML = `
    ${analysis.quarantine.length ? `
      <div class="finding high" style="margin-bottom:14px">
        <b>⚠ ${t("case.quarantine")}</b> — ${t("case.quarantine.sub")}
        ${analysis.quarantine.map(q => `
          <div style="margin-top:8px">
            <span class="badge danger">${esc(q.doc_id)}</span> ${esc(L(q.reason))}
            <pre class="code" style="margin-top:6px">${esc(q.excerpt)}</pre>
          </div>`).join("")}
      </div>` : ""}
    ${docs.length ? docs.map(d => `
      <div class="doc-item" data-doc="${esc(d.id)}">
        <div class="doc-head">
          <span class="doc-kind">${esc(d.kind)}</span>
          <span class="doc-name">${esc(d.filename)}</span>
          <span class="badge ${d.trust === "high" ? "ok" : d.trust === "untrusted" ? "danger" : "warn"}">${esc(d.trust)}</span>
          ${quarantined.has(d.id) ? `<span class="badge danger">⚠ injection</span>` : ""}
          <span style="margin-left:auto;font-size:11.5px;color:var(--ink-400)">${esc(d.received_at)}</span>
        </div>
        <div class="doc-body" style="display:none">${esc(d.content)}${d.notes && (d.notes.en || d.notes.zh) ? `\n\n— ${esc(L(d.notes))}` : ""}</div>
      </div>`).join("") : `<div class="empty"><span class="empty-icon">🗂</span>${t("empty.docs")}</div>`}
  `;
  body.querySelectorAll(".doc-head").forEach(h => {
    h.onclick = () => {
      const b = h.parentElement.querySelector(".doc-body");
      b.style.display = b.style.display === "none" ? "block" : "none";
    };
  });
}

/* ---------------- timeline v2: day grouping + density rail + conflict filter ---------------- */
let tlFilterConflicts = false;

function renderTimelineTab(body, analysis) {
  const evs = analysis.timeline || [];
  const filtered = tlFilterConflicts ? evs.filter(e => e.conflict) : evs;
  // group by day
  const groups = new Map();
  filtered.forEach(e => {
    const day = (e.ts || "").slice(0, 10);
    if (!groups.has(day)) groups.set(day, []);
    groups.get(day).push(e);
  });
  const total = evs.length;
  body.innerHTML = evs.length ? `
    <div class="tl-filter">
      <button class="${tlFilterConflicts ? "" : "active"}" id="tlAll">${t("tl.filter.all")} (${total})</button>
      <button class="${tlFilterConflicts ? "active" : ""}" id="tlConf">${t("tl.filter.conflicts")} (${evs.filter(e => e.conflict).length})</button>
    </div>
    <div class="tl-wrap">
      <div class="tl-rail" id="tlRail" style="height:${Math.max(120, filtered.length * 54)}px"></div>
      <div class="timeline">
        ${[...groups.entries()].map(([day, list]) => `
          <div class="tl-day">${esc(day)}</div>
          ${list.map(e => `
            <div class="tl-item ${e.conflict ? "conflict" : ""}">
              <div class="tl-date">${esc(e.ts.slice(11, 16) || "--:--")} ${e.conflict ? `<span class="badge danger">${t("case.conflict")}</span>` : ""} <span class="badge muted" style="margin-left:4px">${esc(e.kind)}</span></div>
              <div class="tl-text">${esc(L(e.description))}</div>
              <div class="tl-doc">${esc(e.doc_id)}</div>
            </div>`).join("")}
        `).join("")}
      </div>
    </div>` : `<div class="empty"><span class="empty-icon">⏱</span>${t("empty.analyze")}</div>`;
  const allBtn = document.getElementById("tlAll");
  const confBtn = document.getElementById("tlConf");
  if (allBtn) allBtn.onclick = () => { tlFilterConflicts = false; renderTimelineTab(body, analysis); };
  if (confBtn) confBtn.onclick = () => { tlFilterConflicts = true; renderTimelineTab(body, analysis); };
  // density rail dots
  const rail = document.getElementById("tlRail");
  if (rail) {
    const n = filtered.length || 1;
    filtered.forEach((e, i) => {
      const dot = document.createElement("div");
      dot.className = "tl-rail-dot" + (e.conflict ? " conflict" : "");
      dot.style.top = `${(i / n) * 100}%`;
      rail.appendChild(dot);
    });
  }
}

/* ---------------- evidence map v2: filters + detail panel ---------------- */
let evFilter = "all";

function renderEvidenceTab(body, analysis, docs, caseData) {
  const factCount = { verified: 0, inferred: 0 };
  analysis.facts.forEach(f => { factCount[f.status] = (factCount[f.status] || 0) + 1; });
  const docIndex = {};
  (docs || []).forEach(d => docIndex[d.id] = d);
  body.innerHTML = `
    <div class="legend">
      <span><span class="dot" style="background:#22a04d"></span>${t("ev.verified")} (${factCount.verified})</span>
      <span><span class="dot" style="background:#d97706"></span>${t("ev.inferred")} (${factCount.inferred})</span>
      <span><span class="dot" style="background:var(--ink-400)"></span>${t("ev.unknown")}</span>
      <span style="margin-left:auto">${t("ev.click")}</span>
    </div>
    <div class="ev-toolbar">
      ${["all", "verified", "findings"].map(f => `<button class="ev-filter ${evFilter === f ? "active" : ""}" data-filter="${f}">${t("ev.filter." + f)}</button>`).join("")}
      <button class="ev-filter" id="evFit" style="margin-left:auto">${t("ev.zoom.reset")}</button>
    </div>
    <div class="ev-layout">
      <div id="evmap"></div>
      <div class="ev-detail" id="evDetail"><div class="empty" style="padding:20px 0"><span class="empty-icon">🔍</span>${t("ev.detail.select")}</div></div>
    </div>`;
  const detail = document.getElementById("evDetail");
  let graphApi = null;
  graphApi = evidenceGraph(document.getElementById("evmap"), analysis.evidence_graph, {
    initialFilter: evFilter,
    onSelect: (n) => renderEvidenceDetail(detail, n, analysis, docIndex),
  });
  if (evFilter !== "all") graphApi.setFilter(evFilter);
  body.querySelectorAll(".ev-filter[data-filter]").forEach(btn => {
    btn.onclick = () => {
      evFilter = btn.dataset.filter;
      graphApi.setFilter(evFilter);
      body.querySelectorAll(".ev-filter[data-filter]").forEach(b => b.classList.toggle("active", b === btn));
    };
  });
  const fitBtn = document.getElementById("evFit");
  if (fitBtn) fitBtn.onclick = () => { graphApi.fitView(); graphApi.clearSelection(); evFilter = "all"; graphApi.setFilter("all"); body.querySelectorAll(".ev-filter[data-filter]").forEach(b => b.classList.toggle("active", b.dataset.filter === "all")); };
}

function renderEvidenceDetail(detail, n, analysis, docIndex) {
  if (n.type === "fact") {
    const fact = analysis.facts.find(f => f.id === n.id) || {};
    const doc = docIndex[fact.doc_id] || {};
    const statusBadge = fact.status === "verified" ? "ok" : fact.status === "inferred" ? "warn" : "muted";
    detail.innerHTML = `
      <div class="evd-title"><span class="badge info">${t("ev.detail.fact")}</span><span class="badge ${statusBadge}">${esc(fact.status)}</span></div>
      <div style="font-size:14px;font-weight:700">${esc(L(fact.label_text) || n.label)}: ${esc(fact.value || n.value)}</div>
      <div style="font-size:11.5px;color:var(--ink-400);margin-top:4px">${t("ev.detail.confidence")}: ${Math.round((fact.confidence || 0) * 100)}%</div>
      <div style="font-size:11.5px;color:var(--ink-400)">${t("ev.detail.source")}: <b>${esc(fact.doc_id || "")}</b> ${doc.filename ? "· " + esc(doc.filename) : ""}</div>
      ${fact.sentence ? `<div class="evd-quote">“${esc(fact.sentence)}”</div>` : ""}
    `;
  } else if (n.type === "document") {
    const doc = docIndex[n.id] || {};
    const trustBadge = doc.trust === "high" ? "ok" : doc.trust === "untrusted" ? "danger" : "warn";
    detail.innerHTML = `
      <div class="evd-title"><span class="badge muted">${t("ev.detail.doc")}</span><span class="badge ${trustBadge}">${esc(doc.trust || "")}</span></div>
      <div style="font-size:13px;font-weight:700;font-family:var(--mono)">${esc(doc.filename || n.label)}</div>
      <div style="font-size:12px;color:var(--ink-600);margin-top:6px">${esc(L(doc.title) || "")}</div>
      <div style="font-size:11.5px;color:var(--ink-400);margin-top:8px">${esc(doc.received_at || "")}</div>
      ${doc.notes && (doc.notes.en || doc.notes.zh) ? `<div class="evd-quote">${esc(L(doc.notes))}</div>` : ""}
    `;
  } else {
    const finding = analysis.findings.find(f => f.id === n.id) || {};
    detail.innerHTML = `
      <div class="evd-title"><span class="badge ${finding.severity === "high" ? "danger" : finding.severity === "medium" ? "warn" : "info"}">${t("ev.detail.finding")}</span><span class="sev ${esc(finding.severity)}">${esc(finding.severity)}</span></div>
      <div style="font-size:13.5px;font-weight:700">${esc(L(finding.title) || n.label)}</div>
      <div style="font-size:12px;color:var(--ink-600);margin-top:6px">${esc(L(finding.detail))}</div>
      <div style="margin-top:10px">${(finding.evidence_ids || []).slice(0, 10).map(id => `<span class="ev-chip">${esc(id)}</span>`).join("")}</div>
      <div style="font-size:11.5px;color:var(--ink-400);margin-top:8px">${t("ev.detail.confidence")}: ${Math.round((finding.confidence || 0) * 100)}% · ${esc(finding.agent || "")}</div>
    `;
  }
}

/* ---------------- agents ---------------- */
function renderAgentsTab(body, analysis) {
  body.innerHTML = `
    ${analysis.agent_runs.map(run => `
      <div class="agent-card">
        <div class="agent-head">
          <span class="agent-emoji">${AGENT_EMOJI[run.agent] || "🤖"}</span>
          <div>
            <div class="agent-name">${esc(L(run.name))} <span class="badge muted" style="margin-left:6px">${esc(run.agent)}</span></div>
            <div class="agent-role">${esc(L(run.role))}</div>
          </div>
          <span style="margin-left:auto" class="badge ${run.status === "ok" ? "ok" : "warn"}">${esc(run.status)}</span>
        </div>
        <div class="agent-body">
          <div style="font-size:12.5px;color:var(--ink-600);margin-bottom:10px">
            <span class="badge sim">${run.agent === "document" ? esc(analysis.provider_mode) : (LANG === "zh" ? "规则处理" : "deterministic")}</span> ${esc(L(run.narrative))}
          </div>
          ${run.findings.length ? run.findings.map(f => findingHtml(f)).join("") : `<div class="empty" style="padding:10px 0">${t("empty.findings")}</div>`}
        </div>
      </div>`).join("")}
    <div class="card" style="margin:0">
      <h3>❓ ${t("case.openq")}</h3>
      <ul class="qa-list">${analysis.open_questions.map(q => `<li>${esc(L(q))}</li>`).join("") || `<li class="empty">—</li>`}</ul>
    </div>`;
}

function findingHtml(f) {
  return `
    <div class="finding ${esc(f.severity)}">
      <div><span class="sev ${esc(f.severity)}">${esc(f.severity)}</span>
        <b>${esc(L(f.title))}</b>
        <span class="ev-chip" title="confidence">${Math.round(f.confidence * 100)}%</span></div>
      <div style="margin-top:4px;font-size:12.5px;color:var(--ink-600)">${esc(L(f.detail))}</div>
      <div style="margin-top:6px">${(f.evidence_ids || []).slice(0, 8).map(id => `<span class="ev-chip">${esc(id)}</span>`).join("")}</div>
    </div>`;
}

/* ---------------- decision + print summary ---------------- */
function renderDecisionTab(body, analysis, caseData) {
  const d = analysis.decision;
  if (!d) { body.innerHTML = `<div class="empty"><span class="empty-icon">⚖</span>${t("empty.analyze")}</div>`; return; }
  body.innerHTML = `
    <div class="decision-banner ${esc(d.action)}">
      <div class="d-gate">${d.requires_human_approval
        ? `<span class="badge danger" style="background:rgba(255,255,255,.18);border-color:rgba(255,255,255,.4);color:#fff">⏸ ${t("dec.human")}</span>`
        : `<span class="badge ok" style="background:rgba(255,255,255,.18);border-color:rgba(255,255,255,.4);color:#fff">✓ ${t("dec.auto")}</span>`}</div>
      <div class="d-action">${esc(L(d.action_text))}</div>
      <div class="d-sub">${esc(d.action)} · ${d.payout !== null ? t("dec.payout") + " " + fmtCNY(d.payout) : ""}</div>
    </div>
    <div style="display:flex;justify-content:flex-end;margin:-8px 0 12px">
      <button class="btn secondary small" id="printBtn">🖨 ${t("print.btn")}</button>
    </div>
    <div class="grid two">
      <div class="card" style="margin:0">
        <h3>${t("dec.riskscore")}</h3>
        <div class="score-gauge">
          <div id="gauge"></div>
          <div>
            <div style="font-size:12px;color:var(--ink-600);max-width:220px">${t("dec.sim.calc")}</div>
          </div>
        </div>
      </div>
      <div class="card" style="margin:0">
        <h3>${t("dec.reasons")}</h3>
        <ul class="reasons">${d.reasons.map(r => `<li>${esc(L(r))}</li>`).join("")}</ul>
      </div>
    </div>
    <div class="grid two" style="margin-top:16px">
      <div class="card" style="margin:0">
        <h3>${t("dec.calc")}</h3>
        <table class="tbl calc-tbl">
          ${d.calculations.map(c => `
            <tr><td>${esc(L(c.label))}<br><span style="color:var(--ink-400)">${esc(c.formula)}</span></td>
            <td align="right"><b>${esc(c.result)}</b></td></tr>`).join("")}
        </table>
        <h3 style="margin-top:14px">${t("dec.fired")}</h3>
        ${d.rules_fired.map(r => `<div class="finding info">${esc(L(r.description))} <span class="ev-chip">${esc(r.rule_id)}</span></div>`).join("") || '<div class="empty">—</div>'}
      </div>
      <div class="card" style="margin:0">
        <h3>${t("dec.steps")}</h3>
        <ol class="steps">${d.next_steps.map(s => `<li>${esc(L(s))}</li>`).join("")}</ol>
        <div id="approvalPanel"><p>${LANG === "zh" ? "审批演示，请使用虚构代号。身份未经验证。" : "Simulation only. Use an alias. Identity is unverified."}</p>
          <h3 style="margin-top:10px">${t("dec.human")}</h3>
          <div class="rule-row"><label>${t("dec.approver")}</label><input type="text" id="approverInput" style="width:180px;padding:6px 9px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink-900)"></div>
          <div class="rule-row"><label>${t("dec.comment")}</label><input type="text" id="commentInput" style="width:240px;padding:6px 9px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink-900)"></div>
          <button class="btn" id="approveBtn">${t("dec.approve")}</button>
        </div>
      </div>
    </div>`;
  document.getElementById("gauge").appendChild(riskGauge(d.fraud_score));
  document.getElementById("printBtn").onclick = () => { buildPrintSummary(analysis, caseData); window.print(); };
  document.getElementById("approveBtn").onclick = async () => {
    const approver = document.getElementById("approverInput").value.trim();
    const comment = document.getElementById("commentInput").value.trim();
    try {
      const res = await API.approve(viewState.caseId, approver, comment);
      toast(res.auto_eligible
        ? (LANG === "zh" ? "该决策符合自动处理条件，已记录确认。" : "Auto-eligible path confirmed and recorded.")
        : (LANG === "zh" ? `已记录 ${approver} 的审批。` : `Approval by ${approver} recorded.`));
    } catch (e) { handleErr(e); }
  };
}

function buildPrintSummary(analysis, caseData) {
  const d = analysis.decision;
  const ps = document.getElementById("printSummary");
  ps.innerHTML = `
    <div class="ps-title">${t("print.title")} — ${esc(caseData.id)}</div>
    <div style="font-size:11px;color:#666">${t("print.generated")} · ${new Date().toLocaleString()}</div>
    <h2>${esc(L(d.action_text))}${d.payout !== null ? " · " + esc(String(d.payout)) + " CNY" : ""}</h2>
    <h2>${t("dec.riskscore")}: ${d.fraud_score}/100 · ${d.requires_human_approval ? t("dec.human") : t("dec.auto")}</h2>
    <h2>${t("dec.reasons")}</h2>
    <ul>${d.reasons.map(r => `<li>${esc(L(r))}</li>`).join("")}</ul>
    <h2>${t("dec.calc")}</h2>
    <table><tr><th>${t("dec.calc")}</th><th>${esc("")}</th></tr>
      ${d.calculations.map(c => `<tr><td>${esc(L(c.label))} (${esc(c.formula)})</td><td>${esc(c.result)}</td></tr>`).join("")}
    </table>
    <h2>${t("case.agents")} (${analysis.findings.length})</h2>
    <ul>${analysis.findings.filter(f => f.severity !== "info").map(f => `<li>[${f.severity}] ${esc(L(f.title))} — ${esc(L(f.detail)).slice(0, 160)}</li>`).join("")}</ul>
    <h2>${t("case.openq")}</h2>
    <ul>${analysis.open_questions.map(q => `<li>${esc(L(q))}</li>`).join("")}</ul>
  `;
}

/* ---------------- business rules ---------------- */
async function viewRules(content) {
  const scenarios = await API.scenarios();
  const scenario = viewState.scenario || scenarios[0].scenario;
  viewState.scenario = scenario;
  const rules = await API.rules(scenario);
  const isMotor = scenario === "motor_insurance";
  const th = rules.thresholds || {};
  const cov = rules.coverage || {};
  const indicators = rules.fraud_indicators || rules.risk_indicators || [];
  content.innerHTML = wrapView(`
    <div class="card">
      <h3>${t("rules.title")}</h3>
      <div class="sub">${t("rules.sub")}</div>
      <div style="display:flex;gap:8px;margin-bottom:14px;flex-wrap:wrap">
        ${scenarios.map(s => `<button class="btn ${s.scenario === scenario ? "" : "secondary"}" data-sc="${esc(s.scenario)}">${esc(s.scenario)}</button>`).join("")}
      </div>
      <div class="grid two">
        <div>
          <h3>${t("rules.thresholds")}</h3>
          <div class="rule-row"><label>${isMotor ? t("rules.auto") : (LANG === "zh" ? "自动补偿上限（元）" : "Auto-compensate max (CNY)")}<div class="hint">${isMotor ? "auto_approve_max" : "auto_compensate_max"}</div></label>
            <input type="number" id="thAuto" value="${isMotor ? th.auto_approve_max ?? 5000 : th.auto_compensate_max ?? 300}"></div>
          ${isMotor ? `
          <div class="rule-row"><label>${t("rules.invest")}<div class="hint">investigate_score</div></label><input type="number" id="thInvest" value="${th.investigate_score ?? 45}"></div>
          <div class="rule-row"><label>${t("rules.deduct")}<div class="hint">coverage.deductible</div></label><input type="number" id="covDeduct" value="${cov.deductible ?? 1000}"></div>
          <div class="rule-row"><label>${t("rules.limit")}<div class="hint">coverage.limit</div></label><input type="number" id="covLimit" value="${cov.limit ?? 150000}"></div>` : `
          <div class="rule-row"><label>${LANG === "zh" ? "响应时限（小时）" : "First response (hours)"}<div class="hint">first_response_hours</div></label><input type="number" id="thResp" value="${th.first_response_hours ?? 24}"></div>
          <div class="rule-row"><label>${LANG === "zh" ? "解决时限（小时）" : "Resolution (hours)"}<div class="hint">resolution_hours</div></label><input type="number" id="thRes" value="${th.resolution_hours ?? 72}"></div>`}
          <div style="margin-top:12px;display:flex;gap:8px">
            <button class="btn" id="saveRules">${t("rules.save")}</button>
            <button class="btn secondary" id="resetRules">${t("rules.reset")}</button>
          </div>
        </div>
        <div>
          <h3>${t("rules.indicators")}</h3>
          ${indicators.map(ind => `
            <div class="rule-row">
              <label>${esc(L(ind.text))}<div class="hint">${esc(ind.id)}</div></label>
              <div style="display:flex;align-items:center;gap:8px">
                <div class="weight-bar"><div style="width:${ind.weight}%"></div></div>
                <input type="number" min="0" max="100" data-ind="${esc(ind.id)}" value="${ind.weight}" style="width:70px">
              </div>
            </div>`).join("")}
          <h3 style="margin-top:14px">${t("rules.workflow")}</h3>
          <ol class="steps">${(rules.workflow_steps || []).map(s => `<li>${esc(L(s.label))}</li>`).join("")}</ol>
        </div>
      </div>
    </div>
    <div class="card">
      <h3>${t("rules.json")}</h3>
      <div class="sub">rules_${esc(scenario)}.json</div>
      <textarea class="json" id="rulesJson" spellcheck="false">${esc(JSON.stringify(rules, null, 2))}</textarea>
      <div style="margin-top:10px"><button class="btn" id="saveJson">${t("rules.save")}</button></div>
    </div>`);
  content.querySelectorAll("[data-sc]").forEach(btn => {
    btn.onclick = () => { viewState.scenario = btn.dataset.sc; viewRules(content); };
  });
  const collect = () => {
    const payload = JSON.parse(document.getElementById("rulesJson").value);
    const g = (id) => document.getElementById(id);
    if (isMotor) {
      payload.thresholds = payload.thresholds || {};
      payload.thresholds.auto_approve_max = parseFloat(g("thAuto").value);
      if (g("thInvest")) payload.thresholds.investigate_score = parseFloat(g("thInvest").value);
      payload.coverage = payload.coverage || {};
      if (g("covDeduct")) payload.coverage.deductible = parseFloat(g("covDeduct").value);
      if (g("covLimit")) payload.coverage.limit = parseFloat(g("covLimit").value);
    } else {
      payload.thresholds = payload.thresholds || {};
      payload.thresholds.auto_compensate_max = parseFloat(g("thAuto").value);
      if (g("thResp")) payload.thresholds.first_response_hours = parseFloat(g("thResp").value);
      if (g("thRes")) payload.thresholds.resolution_hours = parseFloat(g("thRes").value);
    }
    const indKey = payload.fraud_indicators ? "fraud_indicators" : (payload.risk_indicators ? "risk_indicators" : null);
    if (indKey) {
      content.querySelectorAll("input[data-ind]").forEach(inp => {
        const item = payload[indKey].find(i => i.id === inp.dataset.ind);
        if (item) item.weight = parseFloat(inp.value);
      });
    }
    return payload;
  };
  const save = async (payload) => {
    try {
      await API.saveRules(scenario, payload);
      toast(t("rules.saved"));
      viewRules(content);
    } catch (e) { handleErr(e); }
  };
  document.getElementById("saveRules").onclick = () => {
    try { save(collect()); } catch (e) { toast(t("rules.invalid") + ": JSON", "error"); }
  };
  document.getElementById("saveJson").onclick = () => {
    try { save(JSON.parse(document.getElementById("rulesJson").value)); } catch (e) { toast(t("rules.invalid") + ": JSON", "error"); }
  };
  document.getElementById("resetRules").onclick = async () => {
    try { await API.resetRules(scenario); toast(t("rules.reset.done")); viewRules(content); } catch (e) { handleErr(e); }
  };
}

/* ---------------- audit ---------------- */
async function viewAudit(content) {
  const [data, verify] = await Promise.all([API.audit(150), API.auditVerify()]);
  content.innerHTML = wrapView(`
    <div class="card">
      <h3>${t("audit.title")}</h3>
      <div class="sub">${t("audit.sub")}</div>
      <span class="badge ${verify.chain_valid ? "ok" : "danger"}">${verify.chain_valid ? "⛓ " + t("audit.valid") : t("audit.invalid")}</span>
      <table class="tbl" style="margin-top:12px">
        <thead><tr><th>${t("audit.time")}</th><th>${t("audit.actor")}</th><th>${t("audit.action")}</th><th>${t("audit.target")}</th><th>hash</th><th>prev</th></tr></thead>
        <tbody class="audit-entry">
          ${data.entries.map(e => `
            <tr>
              <td>${esc(e.ts)}</td><td>${esc(e.actor)}</td>
              <td><span class="badge ${e.action.includes("error") ? "danger" : e.action.includes("approv") ? "ok" : "info"}">${esc(e.action)}</span></td>
              <td>${esc(e.target)}</td><td style="font-family:var(--mono)">${esc(e.hash)}</td><td style="font-family:var(--mono)">${esc(e.prev)}</td>
            </tr>`).join("") || `<tr><td colspan="6" class="empty">—</td></tr>`}
        </tbody>
      </table>
    </div>`);
}

/* ---------------- about ---------------- */
function viewAbout(content) {
  const mode = META ? META.mode : "offline";
  content.innerHTML = wrapView(`
    <div class="card">
      <h3>${t("about.title")}</h3>
      <p>${LANG === "zh"
        ? "企业智能决策工作台（EDIS）是一个开源的、以证据为导向的调查与决策平台演示。它把多智能体分析、确定性业务规则、可追溯证据图谱与人工审批门禁组合在一起，面向保险理赔、客户投诉等复杂案件场景。"
        : "EDIS is an open-source, evidence-led investigation and decision platform demo. It combines multi-agent analysis, deterministic business rules, a traceable evidence map and human approval gates for complex case work such as insurance claims and customer complaints."}</p>
      <ul>
        <li>${LANG === "zh" ? "当前模式：<b>" + esc(mode) + "</b>（离线演示无需任何 API 密钥）" : "Current mode: <b>" + esc(mode) + "</b> (offline demo requires no API keys)"}</li>
        <li>${LANG === "zh" ? "所有案件、人物、金额均为虚构。" : "All cases, people and amounts are fictional."}</li>
        <li>${LANG === "zh" ? "金额计算由确定性代码完成；AI 叙述明确标注为模拟输出。" : "Monetary calculations are deterministic code; AI narration is clearly labelled as simulated."}</li>
        <li>${LANG === "zh" ? "快捷键：<b>⌘K</b> 命令面板，<b>g</b> 后接 d/c/r/a 导航。" : "Shortcuts: <b>⌘K</b> command palette, <b>g</b> then d/c/r/a to navigate."}</li>
        <li><a href="docs/architecture.md" target="_blank">${LANG === "zh" ? "架构文档" : "Architecture documentation"}</a> · <a href="docs/demo-script.md" target="_blank">${LANG === "zh" ? "演示脚本" : "Demo script"}</a></li>
      </ul>
    </div>`);
}

boot();



