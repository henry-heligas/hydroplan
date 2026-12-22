// Smoke-test built pages in jsdom: visit every tab, click every button, move every slider, and report
// script errors and how much each chart drew. jsdom isn't a project dependency; install it anywhere and
// point NODE_PATH at it:
//   npm install --prefix /tmp/jsdom jsdom@24.1.3
//   NODE_PATH=/tmp/jsdom/node_modules node tools/site_pages/check_pages.js out/pages/*.html
const { JSDOM, VirtualConsole } = require("jsdom");
const fs = require("fs");
async function check(file) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on("jsdomError", e => { if (!/scrollTo|Not implemented/.test(e.message)) errors.push(e.message); });
  const html = "<!doctype html><html><head><meta charset=utf-8></head><body>" + fs.readFileSync(file, "utf8") + "</body></html>";
  const dom = new JSDOM(html, { runScripts: "dangerously", pretendToBeVisual: true, virtualConsole: vc, url: "https://example.org/" });
  const w = dom.window;
  w.SVGElement.prototype.getBBox = () => ({ x: 0, y: 0, width: 40, height: 12 });
  await new Promise(r => setTimeout(r, 300));
  const d = w.document;
  const tabs = [...d.querySelectorAll(".tabs a")].map(a => a.dataset.tab);
  for (const t of tabs) { w.location.hash = t; w.dispatchEvent(new w.HashChangeEvent("hashchange")); }
  w.location.hash = d.querySelector("[data-panel=charts]") ? "charts" : "overview"; w.dispatchEvent(new w.HashChangeEvent("hashchange"));
  d.querySelectorAll("button").forEach(b => { try { b.click(); } catch (e) { errors.push("click: " + e.message); } });
  d.querySelectorAll("input[type=range]").forEach(r => { r.value = r.max; r.dispatchEvent(new w.Event("input")); });
  const figs = [...d.querySelectorAll("article.fig")].map(f => `${f.id}:${f.querySelectorAll("svg *").length}`);
  const empty = [...d.querySelectorAll("article.fig")].filter(f => f.querySelector("[data-plot]") && f.querySelectorAll("svg *").length < 5).map(f => f.id);
  return { file: file.split("/").pop(), tabs: tabs.length, figs, empty, errors: errors.slice(0, 5) };
}
(async () => {
  let bad = 0;
  for (const f of process.argv.slice(2)) { const r = await check(f); if (r.errors.length || r.empty.length) bad++; console.log(JSON.stringify(r)); }
  process.exit(bad ? 1 : 0);
})();
