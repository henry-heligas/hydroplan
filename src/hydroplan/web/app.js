"use strict";
// hydroplan regions UI: select an area, plan with local defaults, run, drill down.

const $ = (s) => document.querySelector(s);
const el = (tag, attrs = {}, ...kids) => {
  const n = tag.startsWith("svg:") ? document.createElementNS("http://www.w3.org/2000/svg", tag.slice(4)) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.setAttribute("class", v);
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (v !== undefined && v !== null) n.setAttribute(k, v);
  }
  for (const k of kids) n.append(k instanceof Node ? k : document.createTextNode(String(k)));
  return n;
};
const api = async (path, body) => {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const js = await r.json();
  if (!r.ok || js.error) throw new Error(js.error || r.statusText);
  return js;
};
const fmt = (x) => (typeof x === "number" ? (Math.abs(x) >= 100 ? Math.round(x).toLocaleString() : +x.toPrecision(3)) : x);

// ---------------------------------------------------------------------------
// Map: Web Mercator in "world units" (0..256 at zoom 0), SVG rendered
// ---------------------------------------------------------------------------
const MAP = {
  svg: $("#map"), cx: 128, cy: 110, k: 2.4, drawing: false, basemap: false,
  layers: {},
  init() {
    const s = this.svg;
    for (const name of ["tiles", "countries", "overlay", "aoi", "hot", "pts"]) {
      this.layers[name] = s.appendChild(el("svg:g", { class: "layer-" + name }));
    }
    this.drawRect = s.appendChild(el("svg:rect", { class: "drawbox", visibility: "hidden" }));
    let drag = null;
    s.addEventListener("pointerdown", (e) => {
      drag = { x: e.offsetX, y: e.offsetY, cx: this.cx, cy: this.cy, moved: false, id: e.pointerId };
    });
    s.addEventListener("pointermove", (e) => {
      if (!drag) return;
      const dx = e.offsetX - drag.x, dy = e.offsetY - drag.y;
      if (!drag.moved && Math.abs(dx) + Math.abs(dy) > 3) {
        drag.moved = true;
        s.setPointerCapture(drag.id);  // capture only once dragging, so plain clicks reach countries
      }
      if (!drag.moved) return;
      if (this.drawing) {
        const x = Math.min(e.offsetX, drag.x), y = Math.min(e.offsetY, drag.y);
        Object.entries({ x, y, width: Math.abs(dx), height: Math.abs(dy), visibility: "visible" }).forEach(([k, v]) => this.drawRect.setAttribute(k, v));
      } else {
        this.cx = drag.cx - dx / this.k;
        this.cy = drag.cy - dy / this.k;
        this.render();
      }
    });
    s.addEventListener("pointerup", (e) => {
      if (drag && this.drawing && drag.moved) {
        const a = this.toLonLat(drag.x, drag.y), b = this.toLonLat(e.offsetX, e.offsetY);
        const bbox = [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])].map((v) => +v.toFixed(4));
        this.drawRect.setAttribute("visibility", "hidden");
        setDrawing(false);
        selectAOI({ name: `Box ${bbox.join(", ")}`, kind: "bbox", bbox, notes: [] });
      }
      this.justDragged = !!(drag && drag.moved);
      drag = null;
    });
    s.addEventListener("wheel", (e) => {
      e.preventDefault();
      this.zoomAt(e.offsetX, e.offsetY, e.deltaY < 0 ? 1.25 : 0.8);
    }, { passive: false });
    window.addEventListener("resize", () => this.render());
    this.render();
  },
  size() { const r = this.svg.getBoundingClientRect(); return [r.width || 800, r.height || 600]; },
  proj(lon, lat) {
    const s = Math.sin(Math.max(-85.05, Math.min(85.05, lat)) * Math.PI / 180);
    return [(lon + 180) / 360 * 256, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * 256];
  },
  unproj(x, y) {
    const n = Math.PI - 2 * Math.PI * y / 256;
    return [x / 256 * 360 - 180, 180 / Math.PI * Math.atan(Math.sinh(n))];
  },
  toLonLat(px, py) {
    const [w, h] = this.size();
    return this.unproj(this.cx + (px - w / 2) / this.k, this.cy + (py - h / 2) / this.k);
  },
  zoomAt(px, py, f) {
    const [w, h] = this.size();
    const wx = this.cx + (px - w / 2) / this.k, wy = this.cy + (py - h / 2) / this.k;
    this.k = Math.max(1, Math.min(2 ** 19, this.k * f));
    this.cx = wx - (px - w / 2) / this.k;
    this.cy = wy - (py - h / 2) / this.k;
    this.render();
  },
  fit(bbox, pad = 0.15) {
    const [w, h] = this.size();
    const [x0, y1] = this.proj(bbox[0], bbox[1]), [x1, y0] = this.proj(bbox[2], bbox[3]);
    this.cx = (x0 + x1) / 2; this.cy = (y0 + y1) / 2;
    this.k = Math.min(w / Math.max(1e-6, x1 - x0), h / Math.max(1e-6, y1 - y0)) * (1 - 2 * pad);
    this.k = Math.max(1, Math.min(2 ** 19, this.k));
    this.render();
  },
  render() {
    const [w, h] = this.size();
    const t = `translate(${w / 2 - this.cx * this.k},${h / 2 - this.cy * this.k}) scale(${this.k})`;
    for (const g of Object.values(this.layers)) g.setAttribute("transform", t);
    this.svg.classList.toggle("basemap", this.basemap);
    this.renderTiles(w, h);
  },
  renderTiles(w, h) {
    const g = this.layers.tiles;
    g.replaceChildren();
    if (!this.basemap) return;
    const z = Math.max(0, Math.min(18, Math.round(Math.log2(this.k))));
    const n = 2 ** z, ts = 256 / n;
    const x0 = Math.floor((this.cx - w / 2 / this.k) / ts), x1 = Math.floor((this.cx + w / 2 / this.k) / ts);
    const y0 = Math.max(0, Math.floor((this.cy - h / 2 / this.k) / ts)), y1 = Math.min(n - 1, Math.floor((this.cy + h / 2 / this.k) / ts));
    if ((x1 - x0 + 1) * (y1 - y0 + 1) > 80) return;
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) {
      const xx = ((x % n) + n) % n;
      g.append(el("svg:image", { href: `https://tile.openstreetmap.org/${z}/${xx}/${y}.png`, x: x * ts, y: y * ts, width: ts + 0.02 / this.k, height: ts + 0.02 / this.k }));
    }
  },
  pathOf(geom) {
    const polys = geom.type === "MultiPolygon" ? geom.coordinates : [geom.coordinates];
    let d = "";
    for (const poly of polys) for (const ring of poly) {
      ring.forEach(([lon, lat], i) => { const [x, y] = this.proj(lon, lat); d += (i ? "L" : "M") + x.toFixed(3) + " " + y.toFixed(3); });
      d += "Z";
    }
    return d;
  },
  setAOI(aoi) {
    const g = this.layers.aoi;
    g.replaceChildren();
    if (!aoi) return;
    if (aoi.polygon) g.append(el("svg:path", { class: "aoi", d: this.pathOf(aoi.polygon) }));
    else {
      const [x0, y1] = this.proj(aoi.bbox[0], aoi.bbox[1]), [x1, y0] = this.proj(aoi.bbox[2], aoi.bbox[3]);
      g.append(el("svg:rect", { class: "aoi", x: x0, y: y0, width: x1 - x0, height: y1 - y0 }));
    }
  },
  setPoints(points) {
    const g = this.layers.pts;
    g.replaceChildren();
    for (const p of points || []) {
      const [x, y] = this.proj(p.lon, p.lat);
      g.append(el("svg:circle", { class: "pt", cx: x, cy: y, r: 4 / this.k }, el("svg:title", {}, `${p.mm} mm`)));
    }
  },
  setOverlay(href, bbox) {
    const g = this.layers.overlay;
    g.replaceChildren();
    if (!href) return;
    const [x0, y1] = this.proj(bbox[0], bbox[1]), [x1, y0] = this.proj(bbox[2], bbox[3]);
    g.append(el("svg:image", { href, x: x0, y: y0, width: x1 - x0, height: y1 - y0, preserveAspectRatio: "none", opacity: 0.85 }));
  },
  setHotspots(hs) {
    const g = this.layers.hot;
    g.replaceChildren();
    (hs || []).forEach((h, i) => {
      const [x0, y1] = this.proj(h.bbox[0], h.bbox[1]), [x1, y0] = this.proj(h.bbox[2], h.bbox[3]);
      g.append(el("svg:rect", { class: "hot", x: x0, y: y0, width: x1 - x0, height: y1 - y0, onclick: () => drill(h, i + 1) },
        el("svg:title", {}, `Hotspot ${i + 1}: ${fmt(h.developed_flooded_ha)} ha developed land flooded`)));
    });
  },
};

async function loadCountries() {
  try {
    const fc = await api("/data/countries.geojson");
    const g = MAP.layers.countries;
    for (const f of fc.features) {
      g.append(el("svg:path", { class: "country", d: MAP.pathOf(f.geometry),
        onclick: () => { if (!MAP.drawing && !MAP.justDragged) pickByName(f.properties.name); } },
        el("svg:title", {}, f.properties.name)));
    }
  } catch (e) { console.warn("countries", e); }
}

// ---------------------------------------------------------------------------
// State and panel
// ---------------------------------------------------------------------------
const S = { aoi: null, plan: null, job: null, poll: null };

function setDrawing(on) {
  MAP.drawing = on;
  MAP.svg.classList.toggle("drawing", on);
  $("#draw").classList.toggle("on", on);
  $("#draw").textContent = on ? "Drag on the map… (Esc to cancel)" : "Draw a box on the map";
}

function selectAOI(aoi) {
  S.aoi = aoi; S.plan = null;
  $("#results").replaceChildren();
  $("#selected").replaceChildren(el("b", {}, aoi.label || aoi.name), " ", el("span", { class: "muted" }, `(${aoi.kind})`));
  for (const n of aoi.notes || []) $("#selected").append(el("div", { class: "small muted" }, n));
  $("#plan").disabled = false;
  $("#s-settings").hidden = true;
  MAP.setAOI(aoi); MAP.setPoints([]); MAP.setOverlay(null); MAP.setHotspots([]);
  $("#legend").hidden = true;
  MAP.fit(aoi.bbox);
}

async function pickByName(name) {
  const hits = await api("/api/search?q=" + encodeURIComponent(name));
  const hit = hits.find((h) => h.kind === "country") || hits[0];
  if (hit) selectAOI({ ...hit.aoi, label: hit.label });
}

let searchTimer = null;
$("#q").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    const q = $("#q").value.trim();
    const ul = $("#results");
    if (!q) return ul.replaceChildren();
    const hits = await api("/api/search?q=" + encodeURIComponent(q));
    ul.replaceChildren(...hits.map((h) => el("li", { role: "option", onclick: () => { $("#q").value = h.label; selectAOI({ ...h.aoi, label: h.label }); } },
      el("span", {}, h.label), el("span", { class: "kind" }, h.kind))));
  }, 180);
});
$("#q").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { const first = $("#results li"); if (first) first.click(); }
});
$("#draw").addEventListener("click", () => setDrawing(!MAP.drawing));
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && MAP.drawing) setDrawing(false); });
$("#geojson").addEventListener("change", async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  try {
    const gj = JSON.parse(await f.text());
    const geom = gj.type === "FeatureCollection" ? gj.features[0].geometry : gj.type === "Feature" ? gj.geometry : gj;
    const polys = geom.type === "MultiPolygon" ? geom.coordinates : [geom.coordinates];
    const xs = [], ys = [];
    polys.forEach((p) => p[0].forEach(([x, y]) => { xs.push(x); ys.push(y); }));
    selectAOI({ name: f.name.replace(/\.(geo)?json$/i, ""), kind: "polygon", polygon: geom,
      bbox: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)], notes: [] });
  } catch (err) { $("#selected").textContent = "Could not read GeoJSON: " + err.message; }
});
$("#zin").addEventListener("click", () => { const [w, h] = MAP.size(); MAP.zoomAt(w / 2, h / 2, 1.6); });
$("#zout").addEventListener("click", () => { const [w, h] = MAP.size(); MAP.zoomAt(w / 2, h / 2, 1 / 1.6); });
$("#basemap").addEventListener("change", (e) => {
  MAP.basemap = e.target.checked;
  $("#attrib").textContent = MAP.basemap ? "© OpenStreetMap contributors · Boundaries: Natural Earth · Places: GeoNames" : "Boundaries: Natural Earth · Places: GeoNames";
  MAP.render();
});

const detail = () => document.querySelector("input[name=detail]:checked").value;

$("#plan").addEventListener("click", async () => {
  if (!S.aoi) return;
  const msg = $("#plan-msg");
  msg.className = "muted small"; msg.textContent = "Probing terrain and looking up local rainfall…";
  $("#plan").disabled = true;
  try {
    const aoi = { ...S.aoi }; delete aoi.label;
    S.plan = await api("/api/plan", { aoi, detail: detail() });
    msg.textContent = "";
    showPlan(S.plan);
  } catch (e) {
    msg.className = "small err"; msg.textContent = e.message;
  } finally { $("#plan").disabled = false; }
});

const STATUS_ICON = { fetched: "✓", estimated: "≈", assumption: "•", default: "•", placeholder: "!", user: "✎" };

function showPlan(plan) {
  const d = plan.detail;
  const tiles = [
    ["Land area", `${fmt(plan.probe.land_km2)} km²`],
    ["Detail", d.tier_label],
    ["Cell size", `${d.cell_m} m (${d.dem_product.toUpperCase()})`],
    ["Cells", fmt(d.est_cells)],
    ["Est. run time", d.est_runtime_s < 90 ? `~${d.est_runtime_s} s` : `~${Math.round(d.est_runtime_s / 60)} min`],
    ["Est. memory", d.est_memory_mb < 1000 ? `~${d.est_memory_mb} MB` : `~${(d.est_memory_mb / 1000).toFixed(1)} GB`, d.est_memory_mb > 4000],
  ];
  $("#plan-summary").replaceChildren(...tiles.map(([k, v, warn]) => el("div", { class: "tile" + (warn ? " warn" : "") }, el("span", {}, k), el("b", {}, v))));
  $("#detail-reason").textContent = d.reason + (plan.probe.coastal ? " Coastline detected: coastal flooding is included." : "");
  const tb = $("#settings tbody");
  tb.replaceChildren();
  for (const s of plan.settings) {
    const input = el("input", { class: "val", "data-key": s.key, value: s.value ?? "", placeholder: s.status === "placeholder" ? "enter value" : "",
      inputmode: typeof s.value === "string" ? "text" : "decimal", "aria-label": s.label });
    tb.append(el("tr", { class: s.status === "placeholder" ? "need" : "" },
      el("td", {}, s.label, el("div", { class: "src" }, s.source + (s.note ? ". " + s.note : ""))),
      el("td", {}, input, el("div", { class: "src" }, s.unit || "")),
      el("td", {}, el("span", { class: "badge " + s.status }, STATUS_ICON[s.status] || "", s.status))));
  }
  $("#hints ul").replaceChildren(...Object.entries(plan.hints || {}).map(([k, v]) => el("li", {}, el("b", {}, k + ": "), v)));
  $("#caveats ul").replaceChildren(...[...(d.caveats || []), ...(plan.notes || [])].map((c) => el("li", {}, c)));
  MAP.setPoints(plan.rain_samples);
  $("#s-settings").hidden = false;
  $("#run-msg").textContent = "";
  $("#s-settings").scrollIntoView({ behavior: "smooth", block: "start" });
}

function overrides() {
  const out = {};
  for (const inp of document.querySelectorAll("#settings input.val")) {
    const s = S.plan.settings.find((x) => x.key === inp.dataset.key);
    const v = inp.value.trim();
    if (v !== "" && String(s.value ?? "") !== v) out[s.key] = v;
  }
  return out;
}

$("#run").addEventListener("click", async () => {
  const msg = $("#run-msg");
  msg.className = "small"; msg.textContent = "Starting…";
  try {
    const { job } = await api("/api/run", { plan: S.plan, overrides: overrides(), accept_placeholders: $("#accept").checked });
    S.job = job;
    $("#s-results").hidden = false;
    $("#log").replaceChildren(); $("#insights").replaceChildren(); $("#hotspots").replaceChildren();
    $("#report-link").removeAttribute("href");
    $("#run").disabled = true;
    msg.textContent = "Running…";
    clearInterval(S.poll);
    S.poll = setInterval(pollJob, 1000);
  } catch (e) {
    msg.className = "small err"; msg.textContent = e.message;
  }
});

async function pollJob() {
  let j;
  try { j = await api("/api/jobs/" + S.job); } catch (e) { return; }
  $("#log").replaceChildren(...j.log.map((m) => el("li", {}, m)));
  $("#log").scrollTop = 1e6;
  if (j.status === "running") return;
  clearInterval(S.poll);
  $("#run").disabled = false;
  if (j.status === "failed") { $("#run-msg").className = "small err"; $("#run-msg").textContent = j.error; return; }
  $("#run-msg").textContent = "Done.";
  showResults(j.id, j.result);
}

function showResults(id, r) {
  const base = `/runs/${id}/`;
  $("#insights").replaceChildren(...r.insights.map((i) => el("div", { class: "ins " + i.level },
    el("span", { class: "lvl" }, (i.level === "critical" ? "▲ " : i.level === "warning" ? "● " : "■ ") + i.level), el("b", {}, i.title), el("p", {}, i.detail))));
  $("#hotspots").replaceChildren(...r.hotspots.map((h, i) => el("li", {},
    el("b", {}, `${fmt(h.developed_flooded_ha)} ha`), " developed land flooded",
    el("div", { class: "muted small" }, `${fmt(h.climate_emergent_ha)} ha newly flooded by climate change · basin ${fmt(h.area_km2)} km²`),
    el("button", { type: "button", onclick: () => drill(h, i + 1) }, "Drill down"))));
  $("#report-link").href = base + r.paths.report_html;
  if (r.overlay) {
    MAP.setOverlay(base + r.overlay.png, r.overlay.bbox);
    $("#vmax").textContent = r.overlay.vmax_m; $("#legend").hidden = false;
  }
  MAP.setHotspots(r.hotspots);
  $("#s-results").scrollIntoView({ behavior: "smooth", block: "start" });
}

function drill(h, n) {
  const parent = S.aoi ? (S.aoi.label || S.aoi.name) : "area";
  selectAOI({ name: `Hotspot ${n} in ${parent}`, kind: "bbox", bbox: h.bbox, notes: ["Drill-down from a regional run; settings are re-derived for this area."] });
  document.querySelector("input[name=detail][value=standard]").checked = true;
  $("#plan").click();
}

MAP.init();
loadCountries();
