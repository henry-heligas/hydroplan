// Local stand-in for the claude.ai page runtime (window.claude.use), for previewing the study pages.
// Not part of the published pages. The mock database lives in localStorage and applies the hub's access
// rules: a student reads and writes only reports/<their id> and reads reviews/<their id>; an editor reads
// and writes everything. A corner toolbar switches who you are.
(() => {
"use strict";
const KEY = "hydroplan-preview-db", ROLE = "hydroplan-preview-role";
const PEOPLE = {
  "u_studentA": { name: "Student A (preview)", editor: false },
  "u_studentB": { name: "Student B (preview)", editor: false },
  "u_editor": { name: "Instructor (preview)", editor: true },
};
let role = "u_studentA";
try { role = localStorage.getItem(ROLE) || role; } catch { /* storage blocked: stay Student A */ }
const signedIn = role in PEOPLE, me = PEOPLE[role] || null;

const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; } };
const save = s => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* ignore */ } };
const listeners = new Set();
const notify = () => listeners.forEach(f => { try { f(); } catch (e) { console.error(e); } });
addEventListener("storage", e => { if (e.key === KEY) notify(); });  // other tabs

const own = path => { const [c, id] = path.split("/"); return (c === "reports" || c === "reviews") && id === role; };
const canRead = path => me && (me.editor || own(path));
const canWrite = path => me && (me.editor || (own(path) && path.startsWith("reports/")));
const refuse = () => Promise.reject({ code: "invalid_argument", message: "refused by the access rules (preview)" });
const later = f => setTimeout(f, 20);  // the real store answers asynchronously too

function snap(path) {
  const v = canRead(path) ? load()[path] : undefined;
  return { id: path.split("/").pop(), exists: v !== undefined, data: () => v, metadata: { fromCache: false, hasPendingWrites: false } };
}
function docRef(path) {
  return {
    id: path.split("/").pop(), path,
    get: async () => snap(path),
    set: async data => { if (!canWrite(path)) return refuse(); const s = load(); s[path] = JSON.parse(JSON.stringify(data)); save(s); later(notify); },
    update: async data => { if (!canWrite(path)) return refuse(); const s = load(); if (!(path in s)) return refuse(); s[path] = { ...s[path], ...data }; save(s); later(notify); },
    delete: async () => { if (!canWrite(path)) return refuse(); const s = load(); delete s[path]; save(s); later(notify); },
    onSnapshot(next) { const f = () => next(snap(path)); listeners.add(f); later(f); return () => listeners.delete(f); },
    collection: sub => collRef(`${path}/${sub}`),
  };
}
function collRef(path) {
  const depth = path.split("/").length + 1;
  const docs = () => Object.keys(load()).filter(k => k.startsWith(path + "/") && k.split("/").length === depth && canRead(k)).sort().map(snap);
  const result = () => { const d = docs(); return { docs: d, size: d.length, empty: !d.length, docChanges: () => [], metadata: { fromCache: false, hasPendingWrites: false } }; };
  return {
    path, doc: id => docRef(`${path}/${id || Math.random().toString(36).slice(2, 12)}`),
    add: async data => { const r = docRef(`${path}/${Math.random().toString(36).slice(2, 12)}`); await r.set(data); return r; },
    where() { return this; }, orderBy() { return this; }, limit() { return this; },
    get: async () => result(),
    onSnapshot(next) { const f = () => next(result()); listeners.add(f); later(f); return () => listeners.delete(f); },
  };
}
const db = { doc: docRef, collection: collRef };
const user = {
  id: async () => role, isOwner: async () => !!me && me.editor, canEdit: async () => !!me && me.editor,
  can: async () => !!me, me: async () => ({ id: role, name: me ? me.name : "", isOwner: !!me && me.editor, canEdit: !!me && me.editor }),
  profiles: async ids => Object.fromEntries(ids.map(i => [i, { id: i, name: (PEOPLE[i] || {}).name || "", isMe: i === role, guest: false }])),
  name: async () => (me ? me.name : ""),
};
const downloads = {
  save: async ({ filename, data }) => {
    const url = URL.createObjectURL(data instanceof Blob ? data : new Blob([data]));
    const a = Object.assign(document.createElement("a"), { href: url, download: filename });
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 5000);
    return { status: "saved" };
  },
};
window.claude = Object.freeze({
  use: async name => (!signedIn ? null : name === "db" ? db : name === "user" ? user : name === "downloads" ? downloads : null),
});

// Toolbar: who you are, and a reset
addEventListener("DOMContentLoaded", () => {
  const bar = document.createElement("div");
  bar.setAttribute("style", "position:fixed;right:max(12px,env(safe-area-inset-right,0px));bottom:max(12px,env(safe-area-inset-bottom,0px));" +
    "z-index:50;display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:8px 10px;border-radius:10px;" +
    "background:#103a4c;color:#eef5f6;font:13px system-ui,sans-serif;box-shadow:0 2px 10px rgba(0,0,0,.25)");
  const opts = Object.entries(PEOPLE).map(([k, v]) => `<option value="${k}">${v.name}</option>`).join("") + '<option value="out">Signed out</option>';
  bar.innerHTML = `<b>Preview</b><label>as <select style="font:inherit">${opts}</select></label>` +
    '<button type="button" style="font:inherit;cursor:pointer">Reset data</button>';
  const sel = bar.querySelector("select");
  sel.value = signedIn ? role : "out";
  sel.addEventListener("change", () => { try { localStorage.setItem(ROLE, sel.value); } catch { /* ignore */ } location.reload(); });
  bar.querySelector("button").addEventListener("click", () => { try { localStorage.removeItem(KEY); } catch { /* ignore */ } location.reload(); });
  document.body.appendChild(bar);
});
})();
