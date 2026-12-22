(() => {
"use strict";
const D = JSON.parse(document.getElementById("data").textContent);
const NS = "http://www.w3.org/2000/svg";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

// ---------- formatting ----------
const nf0 = new Intl.NumberFormat("en", { maximumFractionDigits: 0 });
const nf1 = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });
const nf2 = new Intl.NumberFormat("en", { maximumFractionDigits: 2 });
const UNITS = {
  flooded_land_ha: "ha", riverine_flooded_ha: "ha", coastal_flooded_ha: "ha", developed_flooded_ha: "ha",
  runoff_volume_m3: "m3", detention_needed_m3: "m3", detention_m3: "m3", gwl_c: "c", rain_uplift_pct: "pct",
  people_flooded: "people", people_riverine: "people", people_coastal: "people", people_dense_flooded: "people",
  pluvial_flooded_ha: "ha", developed_pluvial_ha: "ha", people_pluvial: "people", pluvial_spilled_m3: "m3",
};
const NAMES = {
  flooded_land_ha: "All flooding", riverine_flooded_ha: "Flooding from rivers", coastal_flooded_ha: "Flooding from the sea",
  developed_flooded_ha: "Built-up land flooded", runoff_volume_m3: "Runoff volume", detention_needed_m3: "Storage needed",
  detention_m3: "Storage needed", gwl_c: "Global warming", rain_uplift_pct: "Heavier rain",
  people_flooded: "Residents in the flood extent", people_riverine: "Residents in river flooding",
  people_coastal: "Residents in flooding from the sea", people_dense_flooded: "Residents in very dense areas",
  pluvial_flooded_ha: "Land ponded in a cloudburst", developed_pluvial_ha: "Built-up land ponded",
  people_pluvial: "Residents where water ponds", pluvial_spilled_m3: "Water that runs off the area",
};
function fmt(v, unit, short = false) {
  if (v == null || Number.isNaN(v)) return "–";
  switch (unit) {
    case "ha": return short && v >= 10000 ? `${nf1.format(v / 1000)}k ha` : `${nf0.format(v)} ha`;
    case "m3": return v >= 1e6 ? `${nf1.format(v / 1e6)} million m³` : `${nf0.format(v)} m³`;
    case "c": return `+${nf2.format(v)} °C`;
    case "pct": return `${v >= 0 ? "+" : ""}${nf1.format(v)}%`;
    case "m": return `${nf1.format(v)} m`;
    case "mm": return `${nf0.format(v)} mm`;
    case "people": return short && v >= 1e6 ? `${nf2.format(v / 1e6)}M` : short && v >= 1e4 ? `${nf0.format(v / 1000)}k`
      : `${nf0.format(v)}${short ? "" : " people"}`;
    default: return nf2.format(v);
  }
}
const pctChange = (a, b) => (b ? (100 * (a / b - 1)) : null);
const CASE_SHORT = { present: "Present day", "2050-central": "2050 central", "2100-upper": "2100 upper", "high-end": "High-end" };
const SCEN = { ssp126: "SSP1-2.6 · low", ssp245: "SSP2-4.5 · intermediate", ssp370: "SSP3-7.0 · high", ssp585: "SSP5-8.5 · very high" };

// ---------- svg helpers ----------
function el(tag, attrs = {}, parent) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}
function text(parent, x, y, s, attrs = {}) { const t = el("text", { x, y, ...attrs }, parent); t.textContent = s; return t; }
// A label in at most two lines that fit `width` px (about 6.6 px per character at 12 px).
function label(parent, x, y, s, width, attrs = {}) {
  const max = Math.max(8, Math.floor(width / 6.6));
  if (s.length <= max) return text(parent, x, y, s, attrs);
  const words = s.split(" "), lines = [""];
  for (const w of words) {
    const cur = lines[lines.length - 1];
    if ((cur + " " + w).trim().length <= max || !cur) lines[lines.length - 1] = (cur + " " + w).trim();
    else lines.push(w);
  }
  if (lines.length > 2) lines.splice(1, lines.length, lines.slice(1).join(" ").slice(0, max - 1) + "…");
  const t = el("text", { x, y: y - 7, ...attrs }, parent);
  lines.forEach((ln, i) => { const sp = el("tspan", { x, dy: i ? 14 : 0 }, t); sp.textContent = ln; });
  return t;
}
function scale(d0, d1, r0, r1) { const k = (r1 - r0) / ((d1 - d0) || 1); const f = v => r0 + (v - d0) * k; f.inv = p => d0 + (p - r0) / k; return f; }
function ticks(max, n = 4) {
  if (max <= 0) return [0];
  const raw = max / n, mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw);
  const out = []; for (let v = 0; v <= max * 1.0001; v += step) out.push(+v.toFixed(10));
  return out;
}
function niceMax(max) { const t = ticks(max * 1.02); return t[t.length - 1] < max ? t[t.length - 1] + (t[1] - t[0]) : t[t.length - 1]; }
function svgFor(plot, h) {
  plot.innerHTML = "";
  const w = Math.max(280, Math.round(plot.clientWidth || 640));
  const s = el("svg", { viewBox: `0 0 ${w} ${h}`, width: w, height: h, role: "img" }, plot);
  return [s, w];
}
function table(container, head, rows) {
  const d = document.createElement("details"); d.className = "nums";
  d.innerHTML = `<summary>Show the numbers</summary><div class="tw"><table><thead><tr>${head.map(h => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  container.appendChild(d);
}
const narrow = w => w < 520;

// ---------- tooltip ----------
const tip = $("#tip");
function showTip(evt, html) {
  tip.innerHTML = html; tip.hidden = false;
  const r = tip.getBoundingClientRect();
  let x = evt.clientX + 14, y = evt.clientY + 14;
  if (x + r.width > innerWidth - 8) x = evt.clientX - r.width - 14;
  if (y + r.height > innerHeight - 8) y = evt.clientY - r.height - 14;
  tip.style.left = `${Math.max(8, x)}px`; tip.style.top = `${Math.max(8, y)}px`;
}
const hideTip = () => { tip.hidden = true; };
function hover(node, html) {
  node.addEventListener("pointermove", e => showTip(e, typeof html === "function" ? html(e) : html));
  node.addEventListener("pointerleave", hideTip);
  node.addEventListener("pointerdown", e => showTip(e, typeof html === "function" ? html(e) : html));
}
document.addEventListener("scroll", hideTip, { passive: true });

// ---------- generic horizontal bar chart ----------
function hbars(plot, rows, { unit, max, colour = "var(--s1)", labelW, tipFor, valueFor, h }) {
  const top = 6, bottom = 24;
  h ??= narrow(plot.clientWidth || 640) ? 36 : 30;
  const H = top + rows.length * h + bottom;
  const [s, w] = svgFor(plot, H);
  const lw = labelW ?? (narrow(w) ? 104 : 160), right = narrow(w) ? 62 : 90;
  const M = niceMax(max ?? Math.max(...rows.map(r => r.v), 0));
  const x = scale(0, M, lw, w - right);
  const g = el("g", { class: "ax" }, s);
  for (const t of ticks(M)) {
    el("line", { x1: x(t), x2: x(t), y1: top, y2: H - bottom }, g);
    text(g, x(t), H - 6, fmt(t, unit, true), { "text-anchor": "middle" });
  }
  rows.forEach((r, i) => {
    const y = top + i * h, bh = Math.min(18, h - 10);
    label(s, lw - 10, y + h / 2 + 4, r.label, lw - 14, { "text-anchor": "end", class: "lbl strong" });
    const bw = Math.max(r.v > 0 ? 2 : 0, x(r.v) - x(0));
    el("rect", { x: x(0), y: y + (h - bh) / 2, width: bw, height: bh, rx: 4, fill: r.colour || colour, class: "bar" }, s);
    text(s, x(0) + bw + 6, y + h / 2 + 4, valueFor ? valueFor(r) : fmt(r.v, unit, narrow(w)), { class: "val" });
    const hit = el("rect", { x: 0, y, width: w, height: h, class: "hit" }, s);
    if (tipFor) hover(hit, tipFor(r));
  });
  el("line", { x1: x(0), x2: x(0), y1: top, y2: H - bottom, class: "base" }, s);
  return s;
}

// ---------- site charts ----------
function chartCases() {
  const box = $("#c-cases"); if (!box) return;
  const cases = D.run.cases, present = cases[0];
  let metric = box.dataset.metric || "flooded_land_ha";
  const plot = $("[data-plot]", box), out = $("[data-readout]", box);
  function draw() {
    const u = UNITS[metric];
    hbars(plot, cases.map(c => ({ label: CASE_SHORT[c.case] || c.case, v: c[metric], c })), {
      unit: u,
      tipFor: r => `<b>${r.c.label}</b><br>${NAMES[metric]}: ${fmt(r.v, u)}<br>Rainfall ${fmt(r.c.precip_mm, "mm")}` +
        `${r.c.precip_change_pct ? ` (${fmt(r.c.precip_change_pct, "pct")})` : ""}<br>Sea-level rise ${fmt(r.c.sea_level_rise_m, "m")}` +
        (r.c.gwl_c != null ? `<br>Global warming +${nf1.format(r.c.gwl_c)} °C` : ""),
    });
    const up = cases.find(c => c.case === "2100-upper");
    const ch = up ? pctChange(up[metric], present[metric]) : null;
    out.innerHTML = ch == null ? "" : `${NAMES[metric]} in the 2100 upper case: <b>${fmt(up[metric], u)}</b>, ` +
      `<b>${fmt(ch, "pct")}</b> on present day.`;
  }
  segment(box, m => { metric = m; draw(); });
  draw();
  if (!box.querySelector("details")) table(box, ["Case", "Rain", "Sea-level rise", "All flooding", "Rivers", "Sea", "Built-up land", "Runoff"],
    cases.map(c => [c.label, fmt(c.precip_mm, "mm"), fmt(c.sea_level_rise_m, "m"), fmt(c.flooded_land_ha, "ha"), fmt(c.riverine_flooded_ha, "ha"),
      fmt(c.coastal_flooded_ha, "ha"), fmt(c.developed_flooded_ha, "ha"), fmt(c.runoff_volume_m3, "m3")]));
  return draw;
}

// Residents per case: a bar across the population products, a dot for the median.
function chartPeople() {
  const box = $("#c-people"); if (!box || !D.run.population) return;
  const cases = D.run.cases, pop = D.run.population;
  let metric = "people_flooded";
  const plot = $("[data-plot]", box), out = $("[data-readout]", box);
  function draw() {
    if (metric !== "people_flooded") {
      hbars(plot, cases.map(c => ({ label: CASE_SHORT[c.case] || c.case, v: c[metric], c })), {
        unit: "people", tipFor: r => `<b>${r.c.label}</b><br>${NAMES[metric]}: ${fmt(r.v, "people")}`,
      });
    } else {
      const top = 6, bottom = 24, h = narrow(plot.clientWidth || 640) ? 36 : 30;
      const H = top + cases.length * h + bottom;
      const [s, w] = svgFor(plot, H);
      const lw = narrow(w) ? 104 : 160, right = narrow(w) ? 70 : 100;
      const M = niceMax(Math.max(...cases.map(c => c.people_flooded_high ?? c.people_flooded)));
      const x = scale(0, M, lw, w - right);
      const g = el("g", { class: "ax" }, s);
      for (const t of ticks(M)) { el("line", { x1: x(t), x2: x(t), y1: top, y2: H - bottom }, g); text(g, x(t), H - 6, fmt(t, "people", true), { "text-anchor": "middle" }); }
      cases.forEach((c, i) => {
        const y = top + i * h + h / 2;
        label(s, lw - 10, y + 4, CASE_SHORT[c.case] || c.case, lw - 14, { "text-anchor": "end", class: "lbl strong" });
        el("line", { x1: x(c.people_flooded_low), x2: x(c.people_flooded_high), y1: y, y2: y, stroke: "var(--s1)", "stroke-opacity": .35, "stroke-width": 10, "stroke-linecap": "round" }, s);
        el("circle", { cx: x(c.people_flooded), cy: y, r: 6, fill: "var(--s1)", stroke: "var(--surface)", "stroke-width": 2 }, s);
        text(s, x(c.people_flooded_high) + 10, y + 4, fmt(c.people_flooded, "people", true), { class: "val" });
        const hit = el("rect", { x: 0, y: y - h / 2, width: w, height: h, class: "hit" }, s);
        hover(hit, `<b>${c.label}</b><br>Main estimate: ${fmt(c.people_flooded, "people")}<br>Range across ${pop.products.length} population maps: ` +
          `${fmt(c.people_flooded_low, "people")} – ${fmt(c.people_flooded_high, "people")}<br>In very dense areas: ${fmt(c.people_dense_flooded, "people")}`);
      });
      el("line", { x1: x(0), x2: x(0), y1: top, y2: H - bottom, class: "base" }, s);
    }
    const p = cases[0], up = cases.find(c => c.case === "2100-upper");
    out.innerHTML = `Today about <b>${nf0.format(p.people_flooded)}</b> of the study area's ${nf0.format(p.people_total)} residents live in the 100-year flood extent` +
      (pop.products.length > 1 ? ` (${nf0.format(p.people_flooded_low)} to ${nf0.format(p.people_flooded_high)} across ${pop.products.length} population maps)` : "") +
      (up ? `, and <b>${fmt(up.people_flooded, "people")}</b> in the 2100 upper case` : "") +
      `. ${nf1.format(pop.dense_share_of_flooded_pct)}% of those in the 2100 extent live in very dense areas (over ${nf0.format(pop.dense_people_km2)} people per km²), where the maps are least reliable. ` +
      `If those areas hold ${pop.dense_uplift[0]}–${pop.dense_uplift[1]} times what the maps show, as field counts in informal settlements suggest, ` +
      `today's exposure would be <b>${fmt(pop.sensitivity.baseline[0], "people")}–${fmt(pop.sensitivity.baseline[1], "people")}</b>.` +
      (pop.informal ? (() => { const b = pop.informal.by_role.baseline; return ` In the mapped informal settlements, ${fmt(b.flooded_ha, "ha")} of ${fmt(pop.informal.area_ha, "ha")} floods today` +
        (b.people_flooded_community != null ? `, where the communities' own counts put <b>${fmt(b.people_flooded_community, "people")}</b> (the maps: ${fmt(b.people_flooded_grid, "people")}).` : "."); })() : "");
  }
  segment(box, m => { metric = m; draw(); });
  draw();
  if (!box.querySelector("details")) table(box, ["Case", "Main estimate", "Low", "High", "Rivers", "Sea", "Very dense areas"],
    cases.map(c => [c.label, fmt(c.people_flooded, "people"), fmt(c.people_flooded_low, "people"), fmt(c.people_flooded_high, "people"),
      fmt(c.people_riverine, "people"), fmt(c.people_coastal, "people"), fmt(c.people_dense_flooded, "people")]));
  return draw;
}

// Cloudburst ponding per climate case
function chartCloud() {
  const box = $("#c-cloud"); if (!box || !D.run.cloudburst) return;
  const cases = D.run.cases, cb = D.run.cloudburst;
  let metric = "pluvial_flooded_ha";
  const plot = $("[data-plot]", box), out = $("[data-readout]", box);
  function draw() {
    const u = UNITS[metric];
    hbars(plot, cases.map(c => ({ label: CASE_SHORT[c.case] || c.case, v: c[metric] ?? 0, c })), {
      unit: u, tipFor: r => `<b>${r.c.label}</b><br>Storm ${fmt(r.c.pluvial_mm, "mm")} in ${nf1.format(cb.duration_h)} h<br>${NAMES[metric]}: ${fmt(r.v, u)}`,
    });
    const p = cases[0], up = cases.find(c => c.case === "2100-upper");
    out.innerHTML = `A ${fmt(cb.storm_mm, "mm")}, ${nf1.format(cb.duration_h)}-hour storm, minus ${fmt(cb.drainage_mm, "mm")} the drains carry on built-up land, ` +
      `fills ${nf0.format(cb.bluespots)} hollows in the terrain. Today it ponds <b>${fmt(p.pluvial_flooded_ha, "ha")}</b>` +
      (up ? `; in the 2100 upper case the storm is ${fmt(up.pluvial_mm, "mm")} (${fmt(cb.rain_uplift_pct["2100-upper"], "pct")}) and ponds <b>${fmt(up.pluvial_flooded_ha, "ha")}</b>` : "") +
      `. Short storms intensify faster with warming than daily totals, about 15% per °C at one hour.`;
  }
  segment(box, m => { metric = m; draw(); });
  draw();
  if (!box.querySelector("details")) table(box, ["Case", "Storm", "Land ponded", "Built-up land ponded", "Residents", "Held in hollows", "Runs off the area"],
    cases.map(c => [c.label, fmt(c.pluvial_mm, "mm"), fmt(c.pluvial_flooded_ha, "ha"), fmt(c.developed_pluvial_ha, "ha"),
      c.people_pluvial != null ? fmt(c.people_pluvial, "people") : "–", fmt(c.pluvial_stored_m3, "m3"), fmt(c.pluvial_spilled_m3, "m3")]));
  return draw;
}

function chartStress() {
  const box = $("#c-stress"); if (!box) return;
  const rows = D.run.stress, plot = $("[data-plot]", box), out = $("[data-readout]", box);
  const slider = $("#stress-slider"), sout = $("#stress-out");
  const xs = rows.map(r => r.rain_uplift_pct);
  slider.min = Math.min(...xs); slider.max = Math.max(...xs); slider.step = xs[1] - xs[0];
  let metric = "developed_flooded_ha";
  function draw() {
    const u = UNITS[metric], v = +slider.value;
    sout.textContent = `+${v}%`;
    const H = 260, top = 14, bottom = 30;
    const [s, w] = svgFor(plot, H);
    const left = narrow(w) ? 58 : 84, right = 16;
    const x = scale(xs[0], xs[xs.length - 1], left, w - right);
    const ymax = niceMax(Math.max(...rows.map(r => r[metric])));
    const y = scale(0, ymax, H - bottom, top);
    const g = el("g", { class: "ax" }, s);
    for (const t of ticks(ymax)) { el("line", { x1: left, x2: w - right, y1: y(t), y2: y(t) }, g); text(g, left - 8, y(t) + 4, fmt(t, u, true), { "text-anchor": "end" }); }
    for (const t of xs) text(g, x(t), H - 8, `+${t}%`, { "text-anchor": "middle" });
    el("line", { x1: left, x2: w - right, y1: y(0), y2: y(0), class: "base" }, s);
    el("polyline", { points: rows.map(r => `${x(r.rain_uplift_pct)},${y(r[metric])}`).join(" "), fill: "none", stroke: "var(--s1)", "stroke-width": 2, "stroke-linejoin": "round" }, s);
    for (const r of rows) {
      el("circle", { cx: x(r.rain_uplift_pct), cy: y(r[metric]), r: 4, fill: "var(--s1)", stroke: "var(--surface)", "stroke-width": 2 }, s);
      if (r.cases_near) text(s, x(r.rain_uplift_pct), y(r[metric]) - 10, `≈ ${r.cases_near.split(";").map(c => CASE_SHORT[c.trim()] || c).join(", ")}`, { "text-anchor": "middle", class: "lbl" });
    }
    const cur = rows.reduce((a, b) => Math.abs(b.rain_uplift_pct - v) < Math.abs(a.rain_uplift_pct - v) ? b : a);
    el("line", { x1: x(cur.rain_uplift_pct), x2: x(cur.rain_uplift_pct), y1: top, y2: H - bottom, class: "cross" }, s);
    el("circle", { cx: x(cur.rain_uplift_pct), cy: y(cur[metric]), r: 6, fill: "var(--s1)", stroke: "var(--surface)", "stroke-width": 2 }, s);
    const hit = el("rect", { x: left, y: top, width: w - left - right, height: H - top - bottom, class: "hit" }, s);
    const near = e => { const p = e.offsetX * (w / s.clientWidth); return rows.reduce((a, b) => Math.abs(x(b.rain_uplift_pct) - p) < Math.abs(x(a.rain_uplift_pct) - p) ? b : a); };
    hover(hit, e => { const r = near(e); return `<b>Rain +${r.rain_uplift_pct}%</b><br>${NAMES[metric]}: ${fmt(r[metric], u)}`; });
    hit.addEventListener("click", e => { slider.value = near(e).rain_uplift_pct; draw(); });
    const base = rows[0];
    out.innerHTML = `With <b>+${cur.rain_uplift_pct}%</b> rain: built-up land flooded <b>${fmt(cur.developed_flooded_ha, "ha")}</b> ` +
      `(${fmt(pctChange(cur.developed_flooded_ha, base.developed_flooded_ha), "pct")}); runoff <b>${fmt(cur.runoff_volume_m3, "m3")}</b> ` +
      `(${fmt(pctChange(cur.runoff_volume_m3, base.runoff_volume_m3), "pct")}); storage to hold today's volume <b>${fmt(cur.detention_needed_m3, "m3")}</b>` +
      (cur.people_flooded != null ? `; residents in the flood extent <b>${fmt(cur.people_flooded, "people")}</b>` +
        ` (${fmt(pctChange(cur.people_flooded, base.people_flooded), "pct")}).` : ".");
  }
  slider.addEventListener("input", draw);
  segment(box, m => { metric = m; draw(); });
  draw();
  if (!box.querySelector("details")) table(box, ["Rain increase", "All flooding", "Built-up land flooded", "Runoff", "Storage needed"],
    rows.map(r => [`+${r.rain_uplift_pct}%`, fmt(r.flooded_land_ha, "ha"), fmt(r.developed_flooded_ha, "ha"), fmt(r.runoff_volume_m3, "m3"), fmt(r.detention_needed_m3, "m3")]));
  return draw;
}

function chartEnsemble() {
  const box = $("#c-ens"); if (!box) return;
  const rows = D.run.ensemble; if (!rows.length) { box.hidden = true; return; }
  const plot = $("[data-plot]", box), out = $("[data-readout]", box);
  const scen = Object.keys(SCEN).filter(k => rows.some(r => r.scenario === k));
  const COL = ["var(--s1)", "var(--s2)", "var(--s3)", "var(--s4)"];
  let metric = "gwl_c";
  function draw() {
    const u = UNITS[metric];
    const vals = rows.map(r => r[metric]);
    const lo = Math.min(...vals), hi = Math.max(...vals), pad = (hi - lo) * 0.06 || 1;
    const rh = 46, top = 8, bottom = 28, H = top + scen.length * rh + bottom;
    const [s, w] = svgFor(plot, H);
    const left = narrow(w) ? 96 : 176, right = 18;
    const x = scale(lo - pad, hi + pad, left, w - right);
    const g = el("g", { class: "ax" }, s);
    const t0 = lo - pad, t1 = hi + pad, step = (ticks(t1 - t0)[1] || 1);
    for (let t = Math.ceil(t0 / step) * step; t <= t1; t += step) {
      el("line", { x1: x(t), x2: x(t), y1: top, y2: H - bottom }, g);
      text(g, x(t), H - 8, fmt(t, u, true).replace("+", metric === "gwl_c" ? "+" : ""), { "text-anchor": "middle" });
    }
    scen.forEach((k, i) => {
      const y0 = top + i * rh, mid = y0 + rh / 2;
      const label = narrow(w) ? SCEN[k].split(" · ")[0] : SCEN[k];
      text(s, left - 12, mid + 4, label, { "text-anchor": "end", class: "lbl strong" });
      const rs = rows.filter(r => r.scenario === k).sort((a, b) => a[metric] - b[metric]);
      const med = rs[Math.floor(rs.length / 2)][metric];
      el("line", { x1: x(med), x2: x(med), y1: y0 + 6, y2: y0 + rh - 6, stroke: "var(--ink)", "stroke-width": 2 }, s);
      rs.forEach((r, j) => {
        const jy = mid + ((j % 5) - 2) * 4;
        const c = el("circle", { cx: x(r[metric]), cy: jy, r: 5, fill: COL[i], "fill-opacity": .85, stroke: "var(--surface)", "stroke-width": 1.5, class: "dot" }, s);
        hover(c, `<b>${r.model}</b> · ${SCEN[k]}<br>${NAMES[metric]}: ${fmt(r[metric], u)}<br>Warming +${nf2.format(r.gwl_c)} °C in 2050`);
      });
      text(s, x(med) + 6, y0 + 12, `median ${fmt(med, u, true)}`, { class: "lbl" });
    });
    const byS = scen.map(k => rows.filter(r => r.scenario === k).length);
    out.innerHTML = `${NAMES[metric]} across all ${rows.length} model–scenario combinations: <b>${fmt(lo, u)}</b> to <b>${fmt(hi, u)}</b>` +
      (metric.endsWith("_ha") ? ` (a spread of ${fmt(100 * (hi - lo) / lo, "pct").replace("+", "")}).` : ".") +
      ` Models per scenario: ${scen.map((k, i) => `${SCEN[k].split(" · ")[0]} ${byS[i]}`).join(", ")}.`;
  }
  segment(box, m => { metric = m; draw(); });
  draw();
  if (!box.querySelector("details")) table(box, ["Model", "Scenario", "Warming 2050", "Rain uplift", "Built-up land flooded", "Storage needed"],
    rows.map(r => [r.model, SCEN[r.scenario].split(" · ")[0], fmt(r.gwl_c, "c"), fmt(r.rain_uplift_pct, "pct"), fmt(r.developed_flooded_ha, "ha"), fmt(r.detention_m3, "m3")]));
  return draw;
}

function chartCalibration() {
  const box = $("#c-cal"); if (!box) return;
  const holder = $("[data-cals]", box);
  if (!D.run.calibration.length) { box.hidden = true; return; }
  const COL = ["var(--s1)", "var(--s2)", "var(--s3)"];
  function draw() {
    holder.innerHTML = "";
    for (const c of D.run.calibration) {
      const wrap = document.createElement("div"); wrap.className = "cal";
      const pname = c.parameter === "coastal_level_m" ? "Coastal level (m above mean sea level)" : "River flood stage at 10 km² (m)";
      wrap.innerHTML = `<h3>${c.title}</h3><p>${c.caption}</p>` + (c.series.length > 1 ? `<div class="legend">${c.series.map((sr, i) => `<span><i style="background:${COL[i]}"></i>${sr.label}</span>`).join("")}</div>` : "");
      const plot = document.createElement("div"); plot.className = "plot"; wrap.appendChild(plot); holder.appendChild(wrap);
      const H = 230, top = 14, bottom = 40;
      const [s, w] = svgFor(plot, H);
      const left = 44, right = narrow(w) ? 20 : 110;
      const allx = c.series.flatMap(sr => sr.points.map(p => p.x));
      const x = scale(Math.min(...allx), Math.max(...allx), left, w - right);
      const ymax = Math.min(1, niceMax(Math.max(...c.series.flatMap(sr => sr.points.map(p => p.y))) * 1.1));
      const y = scale(0, ymax, H - bottom, top);
      const g = el("g", { class: "ax" }, s);
      for (const t of ticks(ymax)) { el("line", { x1: left, x2: w - right, y1: y(t), y2: y(t) }, g); text(g, left - 8, y(t) + 4, nf2.format(t), { "text-anchor": "end" }); }
      for (const t of [...new Set(allx)]) text(g, x(t), H - bottom + 16, nf1.format(t), { "text-anchor": "middle" });
      text(g, (left + w - right) / 2, H - 4, pname, { "text-anchor": "middle" });
      el("line", { x1: x(c.chosen), x2: x(c.chosen), y1: top, y2: H - bottom, class: "mark-chosen" }, s);
      text(s, x(c.chosen) + 5, top + 10, `used: ${nf1.format(c.chosen)} m`, { class: "lbl strong" });
      c.series.forEach((sr, i) => {
        el("polyline", { points: sr.points.map(p => `${x(p.x)},${y(p.y)}`).join(" "), fill: "none", stroke: COL[i], "stroke-width": 2, "stroke-linejoin": "round" }, s);
        sr.points.forEach(p => el("circle", { cx: x(p.x), cy: y(p.y), r: 4, fill: COL[i], stroke: "var(--surface)", "stroke-width": 2 }, s));
        const last = sr.points[sr.points.length - 1];
        if (!narrow(w) && c.series.length > 1) {
          let ly = y(last.y) + 4;
          if (i === 1) { const o = c.series[0].points[c.series[0].points.length - 1]; const oy = y(o.y) + 4; if (Math.abs(ly - oy) < 14) ly = oy + (ly >= oy ? 14 : -14); }
          text(s, x(last.x) + 8, ly, sr.label, { class: "lbl" });
        }
      });
      const hit = el("rect", { x: left, y: top, width: w - left - right, height: H - top - bottom, class: "hit" }, s);
      hover(hit, e => {
        const p = e.offsetX * (w / s.clientWidth), xv = allx.reduce((a, b) => Math.abs(x(b) - p) < Math.abs(x(a) - p) ? b : a);
        return `<b>${nf1.format(xv)} m</b>` + c.series.map(sr => { const q = sr.points.find(pp => pp.x === xv); return q ? `<br>${sr.label}: CSI ${nf2.format(q.y)} (hit ${nf2.format(q.hit)}, false alarms ${q.far == null ? "–" : nf2.format(q.far)})` : ""; }).join("");
      });
    }
  }
  draw();
  return draw;
}

function chartValidation() {
  const box = $("#c-val"); if (!box) return;
  const areas = D.run.validation.filter(v => v.kind === "area"), pts = D.run.validation.filter(v => v.kind === "points");
  const plot = $("[data-plot]", box), pplot = $("[data-points]", box);
  function draw() {
    if (areas.length) hbars(plot, areas.map(a => ({ label: a.label, v: a.csi, a })), {
      unit: "", max: 1, labelW: narrow(plot.clientWidth) ? 140 : 250, valueFor: r => `CSI ${nf2.format(r.v)}`,
      tipFor: r => `<b>${r.a.label}</b><br>CSI ${nf2.format(r.a.csi)} · hit rate ${nf2.format(r.a.hit)} · false alarms ${r.a.far == null ? "–" : nf2.format(r.a.far)}<br>Model ${fmt(r.a.run_ha, "ha")} vs reference ${fmt(r.a.ref_ha, "ha")}` +
        (r.a.case && r.a.case !== "present" ? `<br>Scored on the ${CASE_SHORT[r.a.case] || r.a.case} case` : ""),
    });
    else plot.hidden = true;
    pplot.innerHTML = ""; if (!pts.length) return;
    const rows = pts.flatMap(p => p.buffers.map(b => ({ ...b, label: `${p.label}, within ${b.within.replace("m", " m")}`, n: p.n })));
    const h = narrow(pplot.clientWidth || 640) ? 36 : 28, top = 30, bottom = 24, H = top + rows.length * h + bottom;
    const [s, w] = svgFor(pplot, H);
    const lw = narrow(w) ? 150 : 300, right = 40;
    const x = scale(0, 1, lw, w - right);
    text(s, lw, 14, "Records of real floods: model (filled) against chance (open)", { class: "lbl strong" });
    const g = el("g", { class: "ax" }, s);
    for (const t of [0, .25, .5, .75, 1]) { el("line", { x1: x(t), x2: x(t), y1: top, y2: H - bottom }, g); text(g, x(t), H - 6, `${t * 100}%`, { "text-anchor": "middle" }); }
    rows.forEach((r, i) => {
      const y = top + i * h + h / 2;
      label(s, lw - 10, y + 4, r.label, lw - 14, { "text-anchor": "end", class: "lbl" });
      el("line", { x1: x(r.chance), x2: x(r.hit), y1: y, y2: y, stroke: "var(--muted)", "stroke-width": 2 }, s);
      el("circle", { cx: x(r.chance), cy: y, r: 5, fill: "var(--surface)", stroke: "var(--ink2)", "stroke-width": 2 }, s);
      el("circle", { cx: x(r.hit), cy: y, r: 6, fill: "var(--s1)", stroke: "var(--surface)", "stroke-width": 2 }, s);
      const hit = el("rect", { x: 0, y: y - h / 2, width: w, height: h, class: "hit" }, s);
      hover(hit, `<b>${r.label}</b><br>Model has flooding nearby at ${nf0.format(r.hit * 100)}% of ${r.n} records<br>Chance: ${nf0.format(r.chance * 100)}%`);
    });
  }
  draw();
  if (!box.querySelector("details")) table(box, ["Reference", "CSI", "Hit rate", "False alarms", "Model ha", "Reference ha"],
    areas.map(a => [a.label, nf2.format(a.csi), nf2.format(a.hit), a.far == null ? "–" : nf2.format(a.far), fmt(a.run_ha, "ha"), fmt(a.ref_ha, "ha")])
      .concat(pts.flatMap(p => p.buffers.map(b => [`${p.label} (${p.n} records), within ${b.within}`, "–", `${nf0.format(b.hit * 100)}% (chance ${nf0.format(b.chance * 100)}%)`, "–", "–", "–"]))));
  return draw;
}

function chartZones() {
  const box = $("#c-zones"); if (!box) return;
  const z = D.run.zones, plot = $("[data-plot]", box);
  function draw() {
    const [s, w] = svgFor(plot, 92);
    const x = scale(0, 100, 0, w);
    let acc = 0;
    z.forEach(r => {
      const x0 = x(acc), x1 = x(acc + r.pct); acc += r.pct;
      const rect = el("rect", { x: x0 + 1, y: 6, width: Math.max(0, x1 - x0 - 2), height: 34, rx: 4, fill: r.colour, stroke: "var(--line)", "stroke-width": r.zone === "Preferred development" ? 1 : 0 }, s);
      hover(rect, `<b>${r.zone}</b><br>${nf1.format(r.pct)}% of the site · ${fmt(r.ha, "ha")}`);
      if (x1 - x0 > 44) text(s, (x0 + x1) / 2, 28, `${nf0.format(r.pct)}%`, { "text-anchor": "middle", class: "val", fill: r.zone.startsWith("Blue") || r.zone.startsWith("Limit") ? "#ffffff" : "#0b0b0b", style: "fill:" + (r.zone.startsWith("Blue") || r.zone.startsWith("Limit") ? "#ffffff" : "#0b0b0b") });
    });
    const lg = document.createElement("div"); lg.className = "legend";
    lg.innerHTML = z.map(r => `<span><i style="background:${r.colour};box-shadow:inset 0 0 0 1px var(--line)"></i>${r.zone} · ${nf1.format(r.pct)}%</span>`).join("");
    plot.appendChild(lg);
  }
  draw();
  return draw;
}

function facts() {
  const f = $("#facts"); if (!f || D.kind !== "site") return;
  const r = D.run, p = r.cases[0], up = r.cases.find(c => c.case === "2100-upper");
  const items = [
    [fmt(r.storm_mm, "mm"), "100-year, 24-hour design storm"],
    [r.flood_stage_m != null ? fmt(r.flood_stage_m, "m") : "–", "calibrated river flood height at 10 km²"],
    [r.coastal_level_m != null ? fmt(r.coastal_level_m, "m") : "not set", r.coastal_placeholder ? "coastal level: a placeholder, not validated" : "100-year coastal level above mean sea level"],
    [`${nf0.format(r.site_ha / 100)} km²`, `study area, ${nf0.format(r.cell_m)} m grid`],
    [`${nf0.format(100 * p.flooded_land_ha / r.site_ha)}%`, "of the area floods in today's 100-year event"],
    [fmt(p.developed_flooded_ha, "ha", true), "of built-up land floods today"],
    ...(p.people_flooded != null ? [[fmt(p.people_flooded, "people", true), "residents live in today's 100-year flood extent (a floor: informal settlements are undercounted)"]] : []),
    [fmt(pctChange(up.coastal_flooded_ha, p.coastal_flooded_ha), "pct"), "flooding from the sea by 2100 (upper case)"],
    [fmt(pctChange(up.runoff_volume_m3, p.runoff_volume_m3), "pct"), "runoff volume by 2100 (upper case)"],
  ];
  f.innerHTML = items.map(([b, s]) => `<div class="fact"><b>${b}</b><span>${s}</span></div>`).join("");
}

// ---------- hub ----------
function hub() {
  if (D.kind !== "hub") return [];
  const cards = $("#sitecards");
  cards.innerHTML = D.sites.map(s => `<div class="sitecard"><h3>${s.name}</h3><p>${s.setting}</p>` +
    (s.best ? `<p class="csi">Best match: CSI ${nf2.format(s.best.csi)}</p>` : "") +
    (s.url ? `<a href="${s.url}" target="_blank" rel="noopener">Open the study</a>` : `<span class="soon">Study page not yet published</span>`) + "</div>").join("");
  const draws = [];
  const best = $("#h-best");
  draws.push(() => hbars($("[data-plot]", best), D.sites.filter(s => s.best).map(s => ({ label: s.name, v: s.best.csi, s })), {
    unit: "", max: 1, valueFor: r => `CSI ${nf2.format(r.v)}`, labelW: narrow(best.clientWidth) ? 110 : 170,
    tipFor: r => `<b>${r.s.name}</b><br>${r.s.best.label}: CSI ${nf2.format(r.v)}`,
  }));
  const hp = $("#h-people"), withPeople = D.sites.filter(s => s.people);
  if (hp && !withPeople.length) hp.remove();
  else if (hp) draws.push(() => {
    const plot = $("[data-plot]", hp), rows = withPeople;
    const top = 6, bottom = 24, h = narrow(plot.clientWidth || 640) ? 36 : 30, H = top + rows.length * h + bottom;
    const [s, w] = svgFor(plot, H);
    const lw = narrow(w) ? 110 : 170, right = narrow(w) ? 56 : 80;
    const M = niceMax(Math.max(...rows.map(r => Math.max(r.people.people_flooded_high, r.people.zoning ?? 0))));
    const x = scale(0, M, lw, w - right);
    const g = el("g", { class: "ax" }, s);
    for (const t of ticks(M)) { el("line", { x1: x(t), x2: x(t), y1: top, y2: H - bottom }, g); text(g, x(t), H - 6, fmt(t, "people", true), { "text-anchor": "middle" }); }
    rows.forEach((r, i) => {
      const y = top + i * h + h / 2, p = r.people;
      label(s, lw - 10, y + 4, r.name, lw - 14, { "text-anchor": "end", class: "lbl strong" });
      el("line", { x1: x(p.people_flooded_low), x2: x(p.people_flooded_high), y1: y, y2: y, stroke: "var(--s1)", "stroke-opacity": .35, "stroke-width": 10, "stroke-linecap": "round" }, s);
      if (p.zoning != null) el("circle", { cx: x(p.zoning), cy: y, r: 5, fill: "var(--surface)", stroke: "var(--s1)", "stroke-width": 2 }, s);
      el("circle", { cx: x(p.people_flooded), cy: y, r: 6, fill: "var(--s1)", stroke: "var(--surface)", "stroke-width": 2 }, s);
      text(s, x(Math.max(p.people_flooded_high, p.zoning ?? 0)) + 10, y + 4, fmt(p.people_flooded, "people", true), { class: "val" });
      hover(el("rect", { x: 0, y: y - h / 2, width: w, height: h, class: "hit" }, s), `<b>${r.name}</b><br>Today: ${fmt(p.people_flooded, "people")} ` +
        `(${fmt(p.people_flooded_low, "people")} – ${fmt(p.people_flooded_high, "people")})<br>2100 upper case: ${fmt(p.zoning, "people")}`);
    });
    el("line", { x1: x(0), x2: x(0), y1: top, y2: H - bottom, class: "base" }, s);
    const sum = k => rows.reduce((a, r) => a + (r.people[k] ?? 0), 0);
    $("[data-readout]", hp).innerHTML = `Across these ${rows.length} studies, about <b>${nf0.format(sum("people_flooded"))}</b> people live in today's 100-year flood extent ` +
      `(${nf0.format(sum("people_flooded_low"))} to ${nf0.format(sum("people_flooded_high"))}), and <b>${nf0.format(sum("zoning"))}</b> in the 2100 upper case. ` +
      `Each study covers a box, not a city boundary, and none of these counts includes defences or pumps.`;
  });
  const ch = $("#h-change"); let metric = "coastal_flooded_ha";
  const drawCh = () => {
    hbars($("[data-plot]", ch), D.sites.map(s => ({ label: s.name, v: s.change[metric] ?? 0, s })), {
      unit: "pct", labelW: narrow(ch.clientWidth) ? 110 : 170,
      tipFor: r => `<b>${r.s.name}</b><br>${NAMES[metric]}: ${fmt(r.v, "pct")} by 2100 (upper case)`,
    });
    const top = [...D.sites].sort((a, b) => (b.change[metric] ?? 0) - (a.change[metric] ?? 0))[0];
    $("[data-readout]", ch).innerHTML = `Largest change: <b>${top.name}</b>, ${fmt(top.change[metric], "pct")}.`;
  };
  segment(ch, m => { metric = m; drawCh(); });
  draws.push(drawCh);
  const st = $("#h-stage");
  draws.push(() => {
    const plot = $("[data-plot]", st); plot.innerHTML = "";
    const grid = document.createElement("div"); grid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:20px";
    plot.appendChild(grid);
    for (const [k, unit, title] of [["stage", "m", "River flood height (m)"], ["storm", "mm", "Design storm (mm in 24 h)"]]) {
      const cell = document.createElement("div"); cell.innerHTML = `<p class="lbl" style="margin:0 0 4px;font-weight:600;color:var(--ink)">${title}</p>`;
      const p = document.createElement("div"); p.className = "plot"; cell.appendChild(p); grid.appendChild(cell);
      hbars(p, D.sites.map(s => ({ label: s.name, v: s[k], s })), { unit, labelW: 112, tipFor: r => `<b>${r.s.name}</b><br>${title}: ${fmt(r.v, unit)}` });
    }
  });
  draws.forEach(d => d());
  table(best, ["Site", "Best reference", "CSI", "Flood height", "Design storm", "Sea flooding by 2100", "River flooding by 2100", "Runoff by 2100"],
    D.sites.map(s => [s.name, s.best ? s.best.label : "–", s.best ? nf2.format(s.best.csi) : "–", fmt(s.stage, "m"), fmt(s.storm, "mm"),
      fmt(s.change.coastal_flooded_ha, "pct"), fmt(s.change.riverine_flooded_ha, "pct"), fmt(s.change.runoff_volume_m3, "pct")]));
  return draws;
}

function segment(box, onPick) {
  $$(".seg button", box).forEach(b => b.addEventListener("click", () => {
    $$(".seg button", box).forEach(x => x.setAttribute("aria-pressed", String(x === b)));
    onPick(b.dataset.metric);
  }));
}

// ---------- glossary links in running text ----------
function linkTerms() {
  const terms = D.glossary;
  const byKey = new Map();
  const alts = [];
  for (const t of terms) {
    const base = t.term.replace(/\s*\(.*?\)\s*/g, "").trim();
    for (const form of new Set([base, base.endsWith("y") ? base.slice(0, -1) + "ies" : base + "s"])) {
      byKey.set(form.toLowerCase(), t); alts.push(form);
    }
  }
  alts.sort((a, b) => b.length - a.length);
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const re = new RegExp(`(?<![\\w-])(${alts.map(esc).join("|")})(?![\\w-])`, "gi");
  // Acronyms and planning-zone names link only when written exactly (not "hand", or the verb "adapt").
  const exact = new Set(["HAND", "CSI", "DEM", "SSP", "CRS", "MHWS", "Adapt", "Conserve", "Limit disturbance", "Blue network",
    "Preferred development", "Green infrastructure opportunity", "Skill", "Validation", "Calibration"]);
  for (const panel of $$('[data-panel="overview"] .prose, [data-panel="context"] .prose, [data-panel="global"] .prose, [data-panel="climate"] .prose')) {
    const seen = new Set();
    const walker = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT, {
      acceptNode: n => n.parentElement.closest("a,code,h1,h2,h3,h4,th,.term,.doclink") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const s = node.nodeValue; let last = 0, m, frag = null; re.lastIndex = 0;
      while ((m = re.exec(s))) {
        const t = byKey.get(m[1].toLowerCase());
        if (!t || seen.has(t.term)) continue;
        if (exact.has(t.term) && !m[1].startsWith(t.term.replace(/\s*\(.*?\)\s*/g, "").trim())) continue;
        seen.add(t.term);
        frag ??= document.createDocumentFragment();
        frag.append(s.slice(last, m.index));
        const b = document.createElement("button"); b.type = "button"; b.className = "term"; b.dataset.term = t.term; b.textContent = m[1];
        frag.append(b); last = m.index + m[1].length;
      }
      if (frag) { frag.append(s.slice(last)); node.replaceWith(frag); }
    }
  }
  const pop = $("#pop");
  const close = () => { pop.hidden = true; };
  document.addEventListener("click", e => {
    const b = e.target.closest(".term");
    if (!b) { if (!e.target.closest("#pop")) close(); return; }
    const t = terms.find(x => x.term === b.dataset.term);
    $(".pop-t", pop).textContent = t.term;
    $(".pop-d", pop).innerHTML = `${t.def} <a href="#term-${slug(t.term)}">Glossary</a>`;
    pop.hidden = false;
    const r = b.getBoundingClientRect(), pr = pop.getBoundingClientRect();
    let x = Math.min(innerWidth - pr.width - 16, Math.max(16, r.left)), y = r.bottom + 8;
    if (y + pr.height > innerHeight - 12) y = r.top - pr.height - 8;
    pop.style.left = `${x}px`; pop.style.top = `${Math.max(12, y)}px`;
  });
  $(".pop-x", pop).addEventListener("click", close);
  document.addEventListener("keydown", e => { if (e.key === "Escape") close(); });
  document.addEventListener("scroll", close, { passive: true });
}
const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

function glossarySearch() {
  const q = $("#gl-q"); if (!q) return;
  const items = $$(".gl-item"), count = $(".gl-count");
  const run = () => {
    const v = q.value.trim().toLowerCase(); let n = 0;
    for (const it of items) { const on = !v || it.textContent.toLowerCase().includes(v); it.hidden = !on; n += on; }
    for (const g of $$(".gl-group")) g.hidden = !$$(".gl-item", g).some(i => !i.hidden);
    count.textContent = v ? `${n} of ${items.length} terms` : `${items.length} terms`;
  };
  q.addEventListener("input", run); run();
}

// ---------- tabs ----------
const draws = [];
let drawn = false;
function drawCharts() {
  if (drawn) { draws.forEach(d => d && d()); return; }
  drawn = true;
  if (D.kind === "site") draws.push(chartCases(), chartPeople(), chartCloud(), chartStress(), chartEnsemble(), chartCalibration(), chartValidation(), chartZones());
  else draws.push(...hub());
}
function route() {
  const h = location.hash.slice(1);
  let tab = h.startsWith("term-") ? "glossary" : h.startsWith("contribute-") ? "contribute" : h;
  if (!$(`[data-panel="${tab}"]`)) tab = "overview";
  for (const p of $$(".panel")) p.classList.toggle("on", p.dataset.panel === tab);
  for (const a of $$(".tabs a")) a.setAttribute("aria-selected", String(a.dataset.tab === tab));
  hideTip();
  if ((D.kind === "site" && tab === "charts") || (D.kind === "hub" && tab === "overview")) drawCharts();
  if (h.startsWith("term-")) { const t = document.getElementById(h); if (t) { $("#gl-q").value = ""; $("#gl-q").dispatchEvent(new Event("input")); t.scrollIntoView({ block: "center" }); } }
  else if (h) window.scrollTo({ top: 0 });
}
let rt;
addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (drawn) draws.forEach(d => d && d()); }, 150); });
addEventListener("hashchange", route);
// Studies without population data: drop the residents controls and chart
if (D.kind === "site" && !D.run.population) $$("[data-people]").forEach(n => n.remove());
if (D.kind === "site" && !D.run.cloudburst) $$("[data-cloud]").forEach(n => n.remove());
facts(); linkTerms(); glossarySearch(); route();
})();
