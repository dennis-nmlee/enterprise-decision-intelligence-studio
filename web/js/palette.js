/* Command palette (Ctrl/Cmd+K): fuzzy search across cases and actions.
 * Items are supplied by the app (app.js refreshPalette). */

const Palette = (() => {
  let items = [];
  let filtered = [];
  let selIdx = 0;
  const overlay = () => document.getElementById("palette-overlay");
  const input = () => document.getElementById("palette-input");
  const list = () => document.getElementById("palette-list");

  function score(query, label) {
    const q = query.toLowerCase(), l = label.toLowerCase();
    if (!q) return 1;
    if (l.includes(q)) return 2;
    let i = 0;
    for (const ch of l) { if (ch === q[i]) i++; }
    return i === q.length ? 1 : 0;
  }

  function refresh(query) {
    filtered = items
      .map(it => ({ it, s: score(query, it.label + " " + (it.desc || "")) }))
      .filter(x => x.s > 0)
      .sort((a, b) => b.s - a.s)
      .map(x => x.it)
      .slice(0, 40);
    selIdx = 0;
    renderList();
  }

  function escLocal(s) {
    return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function renderList() {
    const ul = list();
    if (!filtered.length) {
      ul.innerHTML = `<div class="empty" style="padding:18px 0">${t("pal.none")}</div>`;
      return;
    }
    let html = "", lastGroup = null;
    filtered.forEach((it, idx) => {
      if (it.group && it.group !== lastGroup) {
        html += `<div style="font-size:10.5px;font-weight:800;letter-spacing:.5px;color:var(--ink-300);text-transform:uppercase;padding:8px 12px 3px">${escLocal(it.group)}</div>`;
        lastGroup = it.group;
      }
      html += `<div class="pal-item ${idx === selIdx ? "sel" : ""}" data-idx="${idx}">
        <span class="pal-icon">${it.icon}</span><span>${escLocal(it.label)}</span>
        ${it.desc ? `<span class="pal-desc">${escLocal(it.desc)}</span>` : ""}
      </div>`;
    });
    ul.innerHTML = html;
    ul.querySelectorAll(".pal-item").forEach(node => {
      const idx = parseInt(node.dataset.idx, 10);
      node.onclick = () => { close(); filtered[idx].run(); };
      node.onmousemove = () => { if (selIdx !== idx) { selIdx = idx; renderList(); } };
    });
    const sel = ul.querySelector(".pal-item.sel");
    if (sel) sel.scrollIntoView({ block: "nearest" });
  }

  function open() {
    overlay().classList.add("open");
    input().value = "";
    input().placeholder = t("pal.placeholder");
    refresh("");
    setTimeout(() => input().focus(), 60);
  }
  function close() { overlay().classList.remove("open"); }

  function init() {
    document.getElementById("paletteOpen").onclick = open;
    overlay().addEventListener("click", (e) => { if (e.target === overlay()) close(); });
    input().addEventListener("input", (e) => refresh(e.target.value));
    document.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); overlay().classList.contains("open") ? close() : open(); return; }
      if (!overlay().classList.contains("open")) return;
      if (e.key === "Escape") { close(); }
      if (e.key === "ArrowDown") { e.preventDefault(); selIdx = Math.min(filtered.length - 1, selIdx + 1); renderList(); }
      if (e.key === "ArrowUp") { e.preventDefault(); selIdx = Math.max(0, selIdx - 1); renderList(); }
      if (e.key === "Enter" && filtered[selIdx]) { close(); filtered[selIdx].run(); }
    });
  }

  return { init, open, close, setItemsStatic: (arr) => { items = arr; refresh(""); } };
})();
