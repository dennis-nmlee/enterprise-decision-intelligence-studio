/* Hand-rolled SVG chart & graph library. No external dependencies, fully offline.
 * v2: animated bars, animated gauge, donut, pan/zoom evidence graph with
 * selection + detail callbacks and subgraph highlighting. */

function el(tag, attrs, children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs || {})) node.setAttribute(k, v);
  (children || []).forEach(c => node.appendChild(c));
  return node;
}

function txt(x, y, content, opts = {}) {
  const node = el("text", { x, y, fill: opts.fill || "var(--ink-600)", "font-size": opts.size || 11,
    "text-anchor": opts.anchor || "start", "font-family": opts.mono ? "var(--mono)" : "inherit",
    "font-weight": opts.weight || 400 });
  node.textContent = content;
  return node;
}

/* ---------- animated grouped bars: [{label, cur, fut}] ---------- */
function barChart(items, { width = 720, rowH = 36, labelW = 170 } = {}) {
  const pad = { top: 8, right: 92, bottom: 6, left: 0 };
  const h = items.length * rowH + pad.top + pad.bottom;
  const maxVal = Math.max(...items.map(i => Math.max(i.cur, i.fut)), 1);
  const svg = el("svg", { viewBox: `0 0 ${width} ${h}`, width: "100%", height: h, role: "img" });
  const scale = (v) => (width - labelW - pad.right) * (v / maxVal);
  const rects = [];
  items.forEach((it, idx) => {
    const y = pad.top + idx * rowH;
    svg.appendChild(txt(0, y + 16, it.label, { size: 11.5, weight: 600 }));
    const r1 = el("rect", { x: labelW, y: y + 3, width: 0, height: 9, rx: 3, fill: "var(--ink-300)" });
    const r2 = el("rect", { x: labelW, y: y + 15, width: 0, height: 9, rx: 3, fill: "var(--accent)" });
    rects.push([r1, scale(it.cur)], [r2, scale(it.fut)]);
    svg.appendChild(r1); svg.appendChild(r2);
    svg.appendChild(txt(labelW + 8, y + 12, String(it.cur), { size: 10.5, fill: "var(--ink-400)", mono: true }));
    svg.appendChild(txt(labelW + 8, y + 24, String(it.fut), { size: 10.5, fill: "var(--accent)", mono: true, weight: 700 }));
  });
  // animate widths in
  requestAnimationFrame(() => requestAnimationFrame(() => {
    rects.forEach(([r, w]) => {
      r.style.transition = "width .7s cubic-bezier(.2,.8,.2,1)";
      r.setAttribute("width", Math.max(w, 2));
    });
  }));
  return svg;
}

/* ---------- animated risk gauge 0-100 ---------- */
function riskGauge(score) {
  const color = score >= 60 ? "var(--danger-500)" : score >= 30 ? "var(--warn-500)" : "var(--ok-600)";
  const svg = el("svg", { viewBox: "0 0 120 120", width: 112, height: 112 });
  svg.appendChild(el("circle", { cx: 60, cy: 60, r: 52, fill: "none", stroke: "var(--line)", "stroke-width": 12 }));
  const frac = Math.min(100, Math.max(0, score)) / 100;
  const a = -Math.PI / 2 + frac * 2 * Math.PI;
  const x = 60 + 52 * Math.cos(a), y = 60 + 52 * Math.sin(a);
  const path = el("path", {
    d: `M 60 8 A 52 52 0 ${frac > 0.5 ? 1 : 0} 1 ${x} ${y}`,
    fill: "none", stroke: color, "stroke-width": 12, "stroke-linecap": "round",
    "stroke-dasharray": 340, "stroke-dashoffset": 340,
  });
  path.style.transition = "stroke-dashoffset .9s cubic-bezier(.2,.8,.2,1)";
  svg.appendChild(path);
  requestAnimationFrame(() => requestAnimationFrame(() => { path.style.strokeDashoffset = 340 * (1 - frac); }));
  const label = txt(60, 66, String(Math.round(score)), { size: 26, weight: 800, anchor: "middle", fill: color });
  svg.appendChild(label);
  svg.appendChild(txt(60, 84, "/ 100", { size: 10, anchor: "middle", fill: "var(--ink-400)" }));
  return svg;
}

/* ---------- donut: [{label, value, color}] ---------- */
function donut(items, { size = 130, thick = 18 } = {}) {
  const total = items.reduce((s, i) => s + i.value, 0) || 1;
  const svg = el("svg", { viewBox: `0 0 ${size} ${size}`, width: size, height: size });
  svg.appendChild(el("circle", { cx: size / 2, cy: size / 2, r: size / 2 - thick / 2 - 2, fill: "none", stroke: "var(--bg-soft)", "stroke-width": thick }));
  let acc = 0;
  const R = size / 2 - thick / 2 - 2, C = 2 * Math.PI * R;
  items.forEach(it => {
    const frac = it.value / total;
    const arc = el("circle", {
      cx: size / 2, cy: size / 2, r: R, fill: "none", stroke: it.color, "stroke-width": thick,
      "stroke-dasharray": `${C * frac} ${C}`, "stroke-dashoffset": -C * acc,
      transform: `rotate(-90 ${size / 2} ${size / 2})`,
      "stroke-linecap": "butt",
    });
    arc.style.transition = "stroke-dasharray .8s ease";
    svg.appendChild(arc);
    acc += frac;
  });
  const center = txt(size / 2, size / 2 + 5, total.toLocaleString(), { size: 20, weight: 800, anchor: "middle", fill: "var(--ink-900)" });
  svg.appendChild(center);
  return svg;
}

/* ---------- count-up animation for KPI values ---------- */
function countUp(elm, target, { prefix = "", suffix = "", decimals = 0, ms = 700 } = {}) {
  const start = performance.now();
  const fmt = (v) => prefix + v.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + suffix;
  function frame(now) {
    const p = Math.min(1, (now - start) / ms);
    const eased = 1 - Math.pow(1 - p, 3);
    elm.textContent = fmt(target * eased);
    if (p < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

/* ---------- evidence graph v2 ---------- */
const STATUS_FILL = { verified: "#22a04d", inferred: "#d97706", unknown: "#7c8aa0" };

function evidenceGraph(container, graph, { onSelect = () => {}, initialFilter = "all" } = {}) {
  const nodes = graph.nodes, links = graph.links;
  const COLS = { document: 130, fact: 470, finding: 850 };
  const NODE_H = 30, GAP = 10;
  const byCol = { document: [], fact: [], finding: [] };
  nodes.forEach(n => byCol[n.type].push(n));
  const degree = {};
  links.forEach(l => { degree[l.source] = (degree[l.source] || 0) + 1; degree[l.target] = (degree[l.target] || 0) + 1; });
  const pos = {};
  for (const [type, list] of Object.entries(byCol)) {
    let y = 34;
    list.forEach(n => {
      pos[n.id] = { x: COLS[type], y, w: type === "fact" ? 300 : (type === "document" ? 280 : 240), type };
      y += NODE_H + GAP;
    });
  }
  const W = 1140;
  const H = Math.max(byCol.document.length, byCol.fact.length, byCol.finding.length) * (NODE_H + GAP) + 60;

  const state = { filter: initialFilter, selected: null, tx: 0, ty: 0, scale: 1 };

  const wrap = document.createElement("div");
  wrap.id = "evmap-wrap";
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: Math.min(H, 660) });
  const root = el("g", { id: "ev-root" });
  svg.appendChild(root);
  wrap.appendChild(svg);

  const hint = document.createElement("div");
  hint.className = "ev-zoom-hint";
  hint.textContent = t("ev.zoom.hint");
  wrap.appendChild(hint);

  // ---- build nodes & links ----
  const nodeEls = new Map();
  const linkEls = [];
  links.forEach(l => {
    const a = pos[l.source], b = pos[l.target];
    if (!a || !b) return;
    const x1 = a.x + a.w, y1 = a.y + NODE_H / 2, x2 = b.x, y2 = b.y + NODE_H / 2;
    const path = el("path", {
      d: `M ${x1} ${y1} C ${x1 + 46} ${y1}, ${x2 - 46} ${y2}, ${x2} ${y2}`,
      fill: "none",
      stroke: l.type === "states" ? "var(--ink-300)" : "var(--ink-400)",
      "stroke-width": l.type === "states" ? 1 : 1.8,
      "stroke-dasharray": l.type === "states" ? "none" : "5 4",
    });
    root.appendChild(path);
    linkEls.push({ path, l });
  });

  nodes.forEach(n => {
    const p = pos[n.id];
    const g = el("g", { class: "ev-node", transform: `translate(${p.x}, ${p.y})` });
    const fill = n.type === "document" ? "var(--navy-800)" :
      n.type === "fact" ? (STATUS_FILL[n.status] || "var(--ink-400)") : "var(--card)";
    const stroke = n.type === "finding" ? (n.severity === "high" ? "var(--danger-500)" : n.severity === "medium" ? "var(--warn-500)" : "var(--info-600)") : fill;
    const r = Math.min(1.12, 1 + (degree[n.id] || 0) * 0.028); // subtle emphasis by connectivity
    g.appendChild(el("rect", { x: 0, y: 0, width: p.w, height: NODE_H, rx: 6,
      fill, stroke, "stroke-width": n.type === "finding" ? 1.8 : 0, transform: `scale(1 ${r})`, "transform-origin": `0 ${NODE_H / 2}` }));
    const text = n.type === "document" ? n.label :
      n.type === "fact" ? `${L(n.label_text) || n.label}: ${n.value}` : (n.label || (n.title && L(n.title)));
    const color = n.type === "finding" ? (n.severity === "high" ? "var(--danger-600)" : "var(--ink-900)") : "#fff";
    g.appendChild(txt(8, 20, (text || "").slice(0, 48), { size: 10.5, fill: color, weight: n.type === "fact" ? 700 : 500 }));
    g.addEventListener("click", (e) => { e.stopPropagation(); select(n); });
    root.appendChild(g);
    nodeEls.set(n.id, { g, n });
  });

  function passesFilter(n) {
    if (state.filter === "all") return true;
    if (state.filter === "verified") return n.type === "fact" && n.status === "verified";
    if (state.filter === "findings") return n.type === "finding";
    return true;
  }

  function select(n) {
    state.selected = n;
    nodeEls.forEach(({ g, n: node }) => {
      g.classList.toggle("selected", node.id === n.id);
    });
    // highlight connected subgraph
    const linked = new Set([n.id]);
    links.forEach(l => { if (l.source === n.id) linked.add(l.target); if (l.target === n.id) linked.add(l.source); });
    nodeEls.forEach(({ g, n: node }) => { g.style.opacity = linked.has(node.id) ? 1 : 0.18; });
    linkEls.forEach(({ path, l }) => {
      path.style.opacity = (l.source === n.id || l.target === n.id) ? 1 : 0.15;
    });
    onSelect(n);
  }

  function clearSelection() {
    state.selected = null;
    nodeEls.forEach(({ g }) => { g.classList.remove("selected"); g.style.opacity = 1; });
    linkEls.forEach(({ path }) => { path.style.opacity = 1; });
    applyFilter();
  }

  function applyFilter() {
    if (state.filter === "all") {
      nodeEls.forEach(({ g }) => { if (g.style.opacity !== "0.18") g.style.opacity = 1; });
      linkEls.forEach(({ path }) => { path.style.opacity = 1; });
      return;
    }
    const keep = new Set();
    nodeEls.forEach(({ g, n }) => {
      const keepIt = passesFilter(n);
      g.style.opacity = keepIt ? 1 : 0.15;
      if (keepIt) keep.add(n.id);
    });
    linkEls.forEach(({ path, l }) => {
      path.style.opacity = (keep.has(l.source) && keep.has(l.target)) ? 1 : 0.08;
    });
  }

  // ---- pan & zoom ----
  function setView() { root.setAttribute("transform", `translate(${state.tx},${state.ty}) scale(${state.scale})`); }
  wrap.addEventListener("wheel", (e) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.12 : 0.9;
    const ns = Math.min(2.5, Math.max(0.4, state.scale * factor));
    const rect = wrap.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    state.tx = mx - (mx - state.tx) * (ns / state.scale);
    state.ty = my - (my - state.ty) * (ns / state.scale);
    state.scale = ns;
    setView();
  }, { passive: false });
  let drag = null;
  wrap.addEventListener("mousedown", (e) => { drag = { x: e.clientX, y: e.clientY, tx: state.tx, ty: state.ty }; });
  window.addEventListener("mousemove", (e) => {
    if (!drag) return;
    state.tx = drag.tx + (e.clientX - drag.x);
    state.ty = drag.ty + (e.clientY - drag.y);
    setView();
  });
  window.addEventListener("mouseup", () => { drag = null; });
  wrap.addEventListener("click", (e) => { if (e.target === svg || e.target === wrap) clearSelection(); });

  function fitView() { state.tx = 0; state.ty = 0; state.scale = 1; setView(); }

  container.innerHTML = "";
  container.appendChild(wrap);

  return {
    svg, wrap, select, clearSelection,
    setFilter: (f) => { state.filter = f; applyFilter(); },
    fitView,
  };
}
