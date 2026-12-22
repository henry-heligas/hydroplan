// Local knowledge: students and residents add what the maps miss. Each contributor keeps their entries in one
// document, reports/<their id>, which only they and the editors can read. Editors' decisions go in reviews/<their id>
// ({entries: {<entry id>: {status, note}}}), which the contributor can read but only editors can write.
(() => {
"use strict";
const D = JSON.parse(document.getElementById("data").textContent);
const form = document.getElementById("cf");
if (!form || D.kind !== "hub") return;
const $ = id => document.getElementById(id);
const KINDS = [
  ["settlement", "A settlement the maps miss or undercount"],
  ["flood", "A past flood, or how high the water rose"],
  ["defence", "A drain, pump, wall or floodgate"],
  ["correction", "Somewhere the flood map is wrong"],
  ["other", "Something else"],
];
const KIND_NAME = Object.fromEntries(KINDS.map(([k, v]) => [k, v]));
const STATUS = { accepted: "Accepted", "needs-check": "Needs checking", declined: "Not used" };
const MAX_ENTRIES = 200;
const site = $("cf-site"), status = $("cf-status"), submit = $("cf-submit"), text = $("cf-text");
const siteName = k => (D.sites.find(s => s.key === k) || {}).name || k;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

site.innerHTML = D.sites.map(s => `<option value="${s.key}">${esc(s.name)}</option>`).join("");
$("cf-kinds").innerHTML = KINDS.map(([k, v], i) =>
  `<label><input type="radio" name="cf-kind" value="${k}"${i ? "" : " checked"}> ${esc(v)}</label>`).join("");
text.addEventListener("input", () => { $("cf-count").textContent = text.value.length.toLocaleString("en"); });
const kind = () => (form.querySelector("input[name=cf-kind]:checked") || {}).value || "other";
const syncKind = () => { form.querySelector("[data-for=flood]").hidden = !["flood", "settlement", "correction"].includes(kind()); };
form.addEventListener("change", e => { if (e.target.name === "cf-kind") syncKind(); });
syncKind();

// #contribute-<site> opens this tab with that study chosen
function preselect() {
  const h = location.hash.slice(1);
  if (h.startsWith("contribute-") && D.sites.some(s => s.key === h.slice(11))) site.value = h.slice(11);
}
addEventListener("hashchange", preselect); preselect();

function parseCoords(v, s) {
  if (!v.trim()) return { ok: true };
  const m = v.match(/(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)/);
  if (!m) return { ok: false, msg: "Coordinates should look like 14.6512, 121.0987 (latitude, longitude)." };
  const lat = +m[1], lon = +m[2];
  const b = (D.sites.find(x => x.key === s) || {}).bbox;
  if (b && !(lon >= b[0] - 0.1 && lon <= b[2] + 0.1 && lat >= b[1] - 0.1 && lat <= b[3] + 0.1))
    return { ok: false, msg: `Those coordinates are outside the ${siteName(s)} study area. Check the order: latitude first, then longitude.` };
  return { ok: true, lat: +lat.toFixed(6), lon: +lon.toFixed(6) };
}
const num = (v, max) => { const n = parseFloat(String(v).replace(",", ".")); return Number.isFinite(n) && n >= 0 && n <= max ? n : null; };

let db = null, uid = null, mine = [], reviews = {}, canWrite = true;
let byOwner = {};  // editors: reviews/<owner> bodies, to write back whole

function renderMine() {
  const box = $("cf-mine");
  if (!mine.length) { box.innerHTML = '<p class="hint">Nothing yet.</p>'; return; }
  box.innerHTML = '<ul class="mine">' + [...mine].reverse().map(e => {
    const r = reviews[e.id];
    return `<li><b>${esc(siteName(e.site))}</b> · ${esc(KIND_NAME[e.kind] || e.kind)}<br><span class="hint">${esc(e.place || (e.lat != null ? `${e.lat}, ${e.lon}` : ""))}</span>` +
      `<br><span class="pill ${r ? r.status : "new"}">${r ? esc(STATUS[r.status] || r.status) : "Waiting for review"}</span>` +
      (r && r.note ? `<br><span class="hint">${esc(r.note)}</span>` : "") +
      ` <button type="button" class="link" data-del="${esc(e.id)}">Remove</button></li>`;
  }).join("") + "</ul>";
}

form.addEventListener("submit", async ev => {
  ev.preventDefault();
  if (!db || !uid || !canWrite) return;
  const s = site.value, c = parseCoords($("cf-coords").value, s);
  const place = $("cf-place").value.trim(), body = text.value.trim();
  if (!c.ok) { status.textContent = c.msg; $("cf-coords").focus(); return; }
  if (!place && c.lat == null) { status.textContent = "Add a place name or coordinates so the entry can be found on the map."; $("cf-place").focus(); return; }
  if (body.length < 10) { status.textContent = "Please describe what you know in a sentence or two."; text.focus(); return; }
  if (!$("cf-consent").checked) { status.textContent = "Please tick the consent box to add this."; $("cf-consent").focus(); return; }
  if (mine.length >= MAX_ENTRIES) { status.textContent = `You've reached ${MAX_ENTRIES} contributions; ask the instructor to archive some.`; return; }
  const entry = {
    id: `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`, site: s, kind: kind(), place, text: body,
    lat: c.lat ?? null, lon: c.lon ?? null, when: $("cf-date").value.trim() || null,
    depth_m: num($("cf-depth").value, 30), households: num($("cf-hh").value, 1e6),
    source: $("cf-source").value, credit: $("cf-credit").checked, created: new Date().toISOString(),
  };
  submit.disabled = true; status.textContent = "Saving…";
  try {
    const next = [...mine, entry];
    await db.doc(`reports/${uid}`).set({ entries: next, updated: entry.created });
    mine = next; renderMine();
    form.reset(); syncKind(); preselect(); site.value = s; $("cf-count").textContent = "0";
    status.textContent = "Thank you: added. It appears under Your contributions until it's reviewed.";
  } catch (e) {
    status.textContent = e && e.code === "invalid_argument"
      ? "This page doesn't let you add contributions at your access level. Ask the instructor for Contributor access."
      : e && e.code === "quota_exceeded" ? "The contribution store is full; please tell the instructor." : "Couldn't save just now. Please try again.";
    if (e && e.code === "invalid_argument") canWrite = false;
  } finally { submit.disabled = !canWrite; }
});

$("cf-mine").addEventListener("click", async e => {
  const id = e.target.dataset && e.target.dataset.del;
  if (!id || !db) return;
  const b = e.target;
  if (b.dataset.confirm !== "1") { b.dataset.confirm = "1"; b.textContent = "Remove? Click again"; return; }
  const next = mine.filter(x => x.id !== id);
  try { await db.doc(`reports/${uid}`).set({ entries: next, updated: new Date().toISOString() }); mine = next; renderMine(); }
  catch { status.textContent = "Couldn't remove it just now."; }
});

// ---------- editors: review every contribution ----------
let all = [];
async function startReview(user) {
  $("cf-review").hidden = false;
  const rows = $("cf-rows"), filter = $("cf-filter");
  let names = {};
  const draw = async () => {
    const ids = [...new Set(all.map(x => x.owner))];
    try { names = await user.profiles(ids); } catch { names = {}; }
    const f = filter.value;
    const list = all.filter(x => f === "all" || (f === "new" ? !reviews[x.e.id] : (reviews[x.e.id] || {}).status === f));
    $("cf-rcount").textContent = `${list.length} of ${all.length}`;
    rows.innerHTML = list.map(({ e, owner }) => {
      const r = reviews[e.id] || {};
      const who = e.credit ? ((names[owner] || {}).name || "Someone") + " (credit)" : ((names[owner] || {}).name || "Someone") + " (anonymous)";
      const det = [e.lat != null ? `${e.lat}, ${e.lon}` : "", e.when, e.depth_m != null ? `${e.depth_m} m deep` : "",
        e.households != null ? `${e.households} households` : "", `source: ${e.source}`].filter(Boolean).join("<br>");
      return `<tr><td>${esc(siteName(e.site))}</td><td>${esc(KIND_NAME[e.kind] || e.kind)}</td><td>${esc(e.place)}</td>` +
        `<td class="txt">${esc(e.text)}</td><td class="hint">${det}</td><td>${esc(who)}</td><td><select data-rev="${esc(e.id)}">` +
        `<option value="">Not reviewed</option>${Object.entries(STATUS).map(([k, v]) => `<option value="${k}"${r.status === k ? " selected" : ""}>${v}</option>`).join("")}` +
        `</select><input data-note="${esc(e.id)}" placeholder="Note to contributor" value="${esc(r.note || "")}" maxlength="300"></td></tr>`;
    }).join("") || '<tr><td colspan="7" class="hint">No contributions to show.</td></tr>';
  };
  filter.addEventListener("change", draw);
  rows.addEventListener("change", async e => {
    const id = e.target.dataset.rev || e.target.dataset.note;
    if (!id) return;
    const item = all.find(x => x.e.id === id); if (!item) return;
    const sel = rows.querySelector(`select[data-rev="${CSS.escape(id)}"]`), note = rows.querySelector(`input[data-note="${CSS.escape(id)}"]`);
    const entries = { ...((byOwner[item.owner] || {}).entries || {}) };
    if (sel.value) entries[id] = { status: sel.value, note: note.value.trim(), updated: new Date().toISOString() };
    else delete entries[id];
    try { await db.doc(`reviews/${item.owner}`).set({ entries }); }
    catch { $("cf-rcount").textContent = "Couldn't save that review; try again."; }
  });
  db.collection("reviews").onSnapshot(snap => {
    byOwner = Object.fromEntries(snap.docs.map(x => [x.id, x.data() || {}]));
    reviews = Object.assign({}, ...Object.values(byOwner).map(b => b.entries || {}));
    draw(); renderMine();
  }, () => {});
  db.collection("reports").onSnapshot(snap => {
    all = snap.docs.flatMap(d => ((d.data() || {}).entries || []).map(e => ({ e, owner: d.id })));
    all.sort((a, b) => String(b.e.created).localeCompare(String(a.e.created)));
    draw();
  }, () => { $("cf-rcount").textContent = "Contributions can't be loaded in this view."; });
  const downloads = window.claude ? await window.claude.use("downloads") : null;
  if (downloads) {
    const btn = $("cf-export"); btn.hidden = false;
    btn.addEventListener("click", async () => {
      const feats = all.filter(x => (reviews[x.e.id] || {}).status === "accepted").map(({ e }) => ({
        type: "Feature", geometry: e.lat != null ? { type: "Point", coordinates: [e.lon, e.lat] } : null,
        properties: { id: e.id, site: e.site, kind: e.kind, place: e.place, text: e.text, when: e.when, depth_m: e.depth_m,
          households: e.households, source: e.source, created: e.created, note: (reviews[e.id] || {}).note || null },
      }));
      try { await downloads.save({ filename: "local_knowledge_accepted.geojson", data: JSON.stringify({ type: "FeatureCollection", features: feats }, null, 1) }); }
      catch { /* declined or unavailable: nothing to do */ }
    });
  }
}

(async () => {
  if (!window.claude) { status.textContent = "Contributions work on the published page on claude.ai, not in a saved copy."; return; }
  const [d, user] = await Promise.all([window.claude.use("db"), window.claude.use("user")]);
  if (!d || !user) { status.textContent = "To add contributions, open this page signed in to claude.ai with access to it."; return; }
  db = d; uid = await user.id();
  if (!uid) { status.textContent = "To add contributions, open this page signed in to claude.ai."; return; }
  const w = await user.can("data.write");
  canWrite = w !== false;
  submit.disabled = !canWrite;
  status.textContent = canWrite ? "" : "You can read this page but not add to it. Ask the instructor for Contributor access.";
  db.doc(`reports/${uid}`).onSnapshot(s => { mine = (s.exists && (s.data() || {}).entries) || []; renderMine(); }, () => {});
  if (await user.canEdit()) { startReview(user); return; }  // editors subscribe to every review document
  db.doc(`reviews/${uid}`).onSnapshot(s => { reviews = (s.exists && (s.data() || {}).entries) || {}; renderMine(); }, () => {});
})();
})();
