"""Build the interactive study pages: one per site plus a hub page across all sites.

    uv run python tools/site_pages/build.py                 # every page in docs/pages/sites.json
    uv run python tools/site_pages/build.py --only mumbai   # one site (and the hub)

Each site page has tabs: a plain-language overview, interactive charts built from the run's
outputs (cases, stress test, climate-model ensemble, calibration sweeps, validation scores,
planning zones), the run's own maps and tables, local climate initiatives, and three tabs
shared by every page: the global picture, a climate-science primer and the glossary.

Text comes from Markdown in docs/ (overview.md, climate-models.md, glossary.md,
context/global.md, and per site docs/pages/<key>.md and docs/context/<key>.md). The output
is a page body (title, style, content and script; no html/head/body tags) ready to publish.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PRESENT = "present/existing"

# Planning-zone colours as drawn on the run's maps (hydroplan.pipeline.ZONES), so the chart matches the map legend.
ZONE_COLOURS = {"Blue network": "#2b6cb0", "Conserve / floodable open space": "#63b3ed", "Adapt": "#f6ad55",
                "Limit disturbance": "#a0785a", "Green infrastructure opportunity": "#48bb78",
                "Preferred development": "#e2e8f0"}


# --- Markdown (the subset the docs use) -------------------------------------------------------------

def _inline(text: str, link_base: str | None = None) -> str:
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", out)

    def link(m: re.Match) -> str:
        label, href = m.group(1), m.group(2)
        if href.startswith(("http://", "https://")):
            return f'<a href="{href}" target="_blank" rel="noopener">{label}</a>'
        return f'<span class="doclink" title="{href} in the project repository">{label}</span>'

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, out)


def markdown(md: str, *, drop_title: bool = True, shift: int = 0) -> str:
    """Render headings, paragraphs, lists (one level), tables and inline marks."""
    lines, out, i = md.splitlines(), [], 0
    if drop_title and lines and lines[0].startswith("# "):
        lines = lines[1:]
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if m := re.match(r"^(#{1,6})\s+(.*)", line):
            level = min(6, len(m.group(1)) + shift)
            out.append(f"<h{level}>{_inline(m.group(2))}</h{level}>")
            i += 1
        elif line.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            t = "<thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            t += "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(f'<div class="tw"><table>{t}</tbody></table></div>')
        elif re.match(r"^\s*([-*]|\d+\.)\s+", line):
            ordered = bool(re.match(r"^\s*\d+\.", line))
            items: list[str] = []
            while i < len(lines) and (re.match(r"^\s*([-*]|\d+\.)\s+", lines[i])
                                      or (lines[i].startswith("  ") and lines[i].strip() and items)):
                if re.match(r"^([-*]|\d+\.)\s+", lines[i]):
                    items.append(re.sub(r"^([-*]|\d+\.)\s+", "", lines[i]))
                else:  # a continuation or nested item: fold into the current item
                    items[-1] += " " + re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i]).strip()
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + f"</{tag}>")
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\s*\||\s*([-*]|\d+\.)\s)", lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append(f"<p>{_inline(' '.join(para))}</p>")
    return "\n".join(out)


def sections(md: str) -> dict[str, str]:
    """Split a Markdown file on its ## headings."""
    parts, key = {}, "_intro"
    for line in md.splitlines():
        if line.startswith("## "):
            key = line[3:].strip()
            parts[key] = ""
        elif not line.startswith("# "):
            parts[key] = parts.get(key, "") + line + "\n"
    return parts


def glossary(md: str) -> list[dict]:
    terms, group, term, buf = [], "", None, []

    def flush():
        if term:
            terms.append({"group": group, "term": term, "def": _inline(" ".join(buf).strip())})

    for line in md.splitlines():
        if line.startswith("## "):
            flush()
            term, buf = None, []
            group = line[3:].strip()
        elif line.startswith("### "):
            flush()
            buf = []
            term = line[4:].strip()
        elif term and line.strip():
            buf.append(line.strip())
    flush()
    return terms


# --- Run data -------------------------------------------------------------------------------------

def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _csv(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return int(f) if f.is_integer() and abs(f) > 1000 else round(f, 4)


def run_data(site: dict) -> dict:
    run = os.path.join(ROOT, site["run"])
    s = json.loads(_read(f"{run}/summary.json"))["summary"]
    keep = ("case", "label", "gwl_c", "year", "precip_mm", "precip_change_pct", "sea_level_rise_m", "runoff_volume_m3",
            "flooded_land_ha", "riverine_flooded_ha", "coastal_flooded_ha", "developed_flooded_ha", "developed_ha",
            "people_total", "people_flooded", "people_flooded_low", "people_flooded_high", "people_riverine",
            "people_coastal", "people_dense_flooded", "pluvial_mm", "pluvial_flooded_ha", "pluvial_stored_m3",
            "pluvial_spilled_m3", "developed_pluvial_ha", "people_pluvial")
    cases = [{k: (r[k] if k in ("case", "label") else _num(r.get(k) or None)) for k in keep} for r in _csv(f"{run}/cases.csv")]
    stress = [{k: _num(v) if k != "cases_near" else v for k, v in r.items()} for r in _csv(f"{run}/stress_test.csv")]
    ens = [{"model": r["model"], "scenario": r["scenario"], "gwl_c": _num(r["gwl_c"]),
            "rain_uplift_pct": _num(r["rain_uplift_pct"]), "developed_flooded_ha": _num(r["developed_flooded_ha"]),
            "flooded_land_ha": _num(r["flooded_land_ha"]), "detention_m3": _num(r["detention_m3"]),
            "people_flooded": _num(r.get("people_flooded") or None)}
           for r in _csv(f"{run}/ensemble.csv")] if os.path.exists(f"{run}/ensemble.csv") else []
    zones = [{"zone": z, "pct": p, "ha": s["zones_ha"][z], "colour": ZONE_COLOURS.get(z, "#888888")}
             for z, p in s["zones_pct"].items()]

    validation = []
    for v in site.get("validation", []):
        m = json.loads(_read(f"{run}/compare/{v['name']}/metrics.json"))
        if "buffers" in m:
            b = m["buffers"]
            validation.append({"kind": "points", "label": v["label"], "n": m["observations"],
                               "buffers": [{"within": k, "hit": x["hit_rate"], "chance": x["chance"]} for k, x in b.items()]})
        else:
            case = PRESENT if PRESENT in m["cases"] else next(iter(m["cases"]))  # e.g. a sea-level-rise reference scored on 2100
            c = m["cases"][case]
            validation.append({"kind": "area", "label": v["label"], "csi": c["critical_success_index"],
                               "hit": c["hit_rate"], "far": c["false_alarm_ratio"], "bias": c["bias"],
                               "run_ha": c["run_ha"], "ref_ha": c["reference_ha"], "component": m.get("component"),
                               "case": case.split("/")[0]})

    calibration = []
    for c in site.get("calibration", []):
        cal = json.loads(_read(os.path.join(ROOT, c["path"], "calibration.json")))
        refs = c["references"]
        series = []
        for key, label in refs.items():
            pts = [{"x": row.get("value", row.get(cal["parameter"])), "y": row[key]["critical_success_index"],
                    "hit": row[key]["hit_rate"], "far": row[key]["false_alarm_ratio"]}
                   for row in cal["sweep"] if row.get(key)]
            series.append({"label": label, "points": sorted(pts, key=lambda p: p["x"])})
        calibration.append({"title": c["title"], "caption": c["caption"], "parameter": cal["parameter"],
                            "unit": "m", "chosen": c["chosen"], "series": series})

    pop = s.get("population")
    population = pop and {k: pop.get(k) for k in ("products", "total", "dense_people_km2", "dense_share_of_flooded_pct",
                                                  "zones", "dense_uplift", "sensitivity", "informal")}
    return {"cases": cases, "stress": stress, "ensemble": ens, "zones": zones, "validation": validation,
            "population": population, "cloudburst": s.get("cloudburst"),
            "calibration": calibration,
            "flood_stage_m": s.get("flood_stage_m", site.get("settings", {}).get("flood_stage_m")),
            "coastal_level_m": s.get("coastal_level_m", site.get("settings", {}).get("coastal_level_m")),
            "coastal_placeholder": site["settings"]["coastal_placeholder"],
            "storm_mm": s["assumptions"]["storm_mm"], "site_ha": s["site_area_ha"], "cell_m": s["cellsize_m"]}


# --- The run's report, scoped under .report so its styles don't leak ------------------------------

def report_parts(run: str) -> tuple[str, str]:
    rep = _read(os.path.join(ROOT, run, "report.html"))
    style = re.search(r"<style>(.*?)</style>", rep, re.S).group(1)
    main = re.search(r"<main>(.*?)</main>", rep, re.S).group(1)
    scoped = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", style)):
        sel = sel.strip()
        if sel.startswith((":root", "*", "body", "main")):
            continue
        scoped.append(",".join(f".report {s.strip()}" for s in sel.split(",")) + "{" + body + "}")
    css = "\n".join(scoped).replace("background:#fcfcfb", "background:var(--fig)")
    main = re.sub(r"<h1>.*?</h1>\s*", "", main, count=1, flags=re.S)
    return css, main


# --- Page assembly --------------------------------------------------------------------------------

SHARED_TABS = [("global", "Global picture"), ("climate", "Climate science"), ("glossary", "Glossary")]


def page(*, title: str, heading: str, kicker: str, lede: str, tabs: list[tuple[str, str, str]], data: dict,
         extra_css: str = "", extra_js: str = "") -> str:
    css, js = _read(os.path.join(HERE, "page.css")), _read(os.path.join(HERE, "page.js")) + extra_js
    nav = "".join(f'<a href="#{k}" role="tab" data-tab="{k}">{html.escape(label)}</a>' for k, label, _ in tabs)
    panels = "".join(f'<section class="panel" id="panel-{k}" data-panel="{k}" role="tabpanel" aria-label="{html.escape(label)}">'
                     f"{body}</section>" for k, label, body in tabs)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (f'<title>{html.escape(title)}</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
            '<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,500;8..60,650'
            '&family=Public+Sans:ital,wght@0,400;0,600;1,400&family=IBM+Plex+Mono:wght@400;500&display=swap">\n'
            f"<style>{css}\n{extra_css}</style>\n"
            f'<header class="masthead"><div class="wrap"><p class="kicker">{kicker}</p><h1>{heading}</h1>'
            f'<p class="lede">{lede}</p></div><svg class="waterline" viewBox="0 0 1200 24" preserveAspectRatio="none" aria-hidden="true">'
            '<path d="M0 14 Q 75 4 150 14 T 300 14 T 450 14 T 600 14 T 750 14 T 900 14 T 1050 14 T 1200 14 V24 H0 Z"/></svg></header>\n'
            f'<nav class="tabs" role="tablist" aria-label="Sections"><div class="wrap">{nav}</div></nav>\n'
            f'<main class="wrap">{panels}</main>\n'
            '<div id="tip" class="tip" role="tooltip" hidden></div>'
            '<div id="pop" class="pop" role="dialog" aria-modal="false" hidden><button class="pop-x" aria-label="Close">×</button>'
            '<p class="pop-t"></p><p class="pop-d"></p></div>\n'
            f'<script id="data" type="application/json">{payload}</script>\n<script>{js}</script>\n')


def shared_tabs(glossary_terms: list[dict]) -> list[tuple[str, str, str]]:
    glob = markdown(_read(os.path.join(ROOT, "docs/context/global.md")))
    clim = markdown(_read(os.path.join(ROOT, "docs/climate-models.md")))
    groups: dict[str, list[dict]] = {}
    for t in glossary_terms:
        groups.setdefault(t["group"], []).append(t)
    gl = ('<div class="gl-tools"><label for="gl-q">Find a term</label>'
          '<input id="gl-q" type="search" placeholder="e.g. HAND, return period, SSP" autocomplete="off"></div>'
          '<p class="gl-count" aria-live="polite"></p><div class="gl">')
    for g, ts in groups.items():
        gl += f'<section class="gl-group"><h3>{html.escape(g)}</h3><dl>'
        gl += "".join(f'<div class="gl-item" id="term-{_slug(t["term"])}"><dt>{html.escape(t["term"])}</dt><dd>{t["def"]}</dd></div>'
                      for t in ts)
        gl += "</dl></section>"
    gl += "</div>"
    return [("global", "Global picture", f'<div class="prose">{glob}</div>'),
            ("climate", "Climate science", f'<div class="prose">{clim}</div>'),
            ("glossary", "Glossary", gl)]


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def site_page(site: dict, cfg: dict, terms: list[dict]) -> str:
    key = site["key"]
    plain = sections(_read(os.path.join(ROOT, f"docs/pages/{key}.md")))
    context = _read(os.path.join(ROOT, f"docs/context/{key}.md"))
    d = run_data(site)
    rep_css, rep_main = report_parts(site["run"])

    checked = "".join(f"<li>{_inline(x)}</li>" for x in site["checked"])
    overview = ('<div class="grid-2"><div class="prose">'
                + "".join(f"<h2>{h}</h2>{markdown(plain.get(h, ''), drop_title=False)}"
                          for h in ("Introduction", "Methods", "Results", "Discussion"))
                + f'</div><aside class="side"><div class="facts" id="facts"></div>'
                f'<div class="checked"><h3>What has been checked</h3><ul>{checked}</ul></div>'
                f'<p class="side-note">Technical write-up: <span class="doclink">{site["doc"]}</span> in the project.'
                f' Other studies: <a href="{cfg["hub_url"]}" target="_blank" rel="noopener">all seven sites</a>.</p>'
                f'<div class="checked"><h3>Know something the maps miss?</h3><p>A settlement left out, how high a past flood '
                f'rose, a drain or wall that changes who floods: <a href="{cfg["hub_url"]}#contribute-{key}" target="_blank" '
                f'rel="noopener">add it to the study</a>. Only you and the instructor see what you add.</p></div></aside></div>')
    charts = _read(os.path.join(HERE, "charts.html"))
    tabs = [("overview", "Overview", overview), ("charts", "Charts", charts),
            ("maps", "Maps & tables", f'<div class="report">{rep_main}</div>'),
            ("context", "Local initiatives", f'<div class="prose">{markdown(context)}</div>')]
    disp = os.path.join(ROOT, f"docs/displacement/{key}.md")
    if os.path.exists(disp):  # IDMC displacement records for the site, then the worldwide picture
        world = os.path.join(ROOT, "docs/displacement/global.md")
        tabs.append(("displacement", "Displacement", f'<div class="prose">{markdown(_read(disp).replace("](global.md)", "](#displacement)"))}'
                     + (f'<hr><h2>Displacement worldwide</h2>{markdown(_read(world), shift=1)}' if os.path.exists(world) else "") + "</div>"))
    tabs += shared_tabs(terms)
    return page(title=site["title"], heading=site["heading"], kicker=site["kicker"], lede=site["lede"], tabs=tabs,
                data={"kind": "site", "site": key, "name": site["heading"], "run": d, "glossary": terms}, extra_css=rep_css)


def hub_page(cfg: dict, terms: list[dict]) -> str:
    ov = sections(_read(os.path.join(ROOT, "docs/overview.md")))
    sites = []
    for s in cfg["sites"]:
        d = run_data(s)
        p, u = d["cases"][0], next(c for c in d["cases"] if c["case"] == "2100-upper")
        best = max((v for v in d["validation"] if v["kind"] == "area"), key=lambda v: v["csi"], default=None)
        plan = json.loads(_read(os.path.join(ROOT, s["run"], "plan.json")))
        sites.append({"key": s["key"], "name": s["heading"], "url": s.get("url"), "setting": s["setting"],
                      "bbox": [round(v, 4) for v in plan["aoi"]["bbox"]],
                      "stage": d["flood_stage_m"], "storm": d["storm_mm"],
                      "best": {"label": best["label"], "csi": best["csi"]} if best else None,
                      "present_ha": p["flooded_land_ha"], "site_ha": d["site_ha"],
                      "people": {k: p.get(k) for k in ("people_flooded", "people_flooded_low", "people_flooded_high")}
                      | {"zoning": u.get("people_flooded")} if p.get("people_flooded") is not None else None,
                      "change": {k: (round(100 * (u[k] / p[k] - 1), 1) if p[k] else None)
                                 for k in ("riverine_flooded_ha", "coastal_flooded_ha", "runoff_volume_m3",
                                           "developed_flooded_ha")}})
    intro = "".join(f"<h2>{h}</h2>{markdown(ov[h], drop_title=False)}" for h in ("Introduction", "Methods") if h in ov)
    rest = "".join(f"<h2>{h}</h2>{markdown(ov[h], drop_title=False)}" for h in ("Results", "Discussion") if h in ov)
    overview = (f'<div class="sitecards" id="sitecards"></div><div class="prose">{intro}</div>'
                + _read(os.path.join(HERE, "hub_charts.html")) + f'<div class="prose">{rest}</div>')
    tabs = ([("overview", "Overview", overview), ("contribute", "Add local knowledge", _read(os.path.join(HERE, "contribute.html")))]
            + shared_tabs(terms))
    return page(title=cfg["hub"]["title"], heading=cfg["hub"]["heading"], kicker=cfg["hub"]["kicker"],
                lede=cfg["hub"]["lede"], tabs=tabs, data={"kind": "hub", "sites": sites, "glossary": terms},
                extra_css=_read(os.path.join(HERE, "contribute.css")), extra_js=_read(os.path.join(HERE, "contribute.js")))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", default=os.path.join(ROOT, "docs/pages/sites.json"))
    ap.add_argument("--only", help="build one site page (and the hub)")
    ap.add_argument("--out", default=os.path.join(ROOT, "out/pages"))
    a = ap.parse_args()
    cfg = json.loads(_read(a.config))
    terms = glossary(_read(os.path.join(ROOT, "docs/glossary.md")))
    os.makedirs(a.out, exist_ok=True)
    for s in cfg["sites"]:
        if a.only and s["key"] != a.only:
            continue
        path = os.path.join(a.out, f"{s['key']}_study.html")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(site_page(s, cfg, terms))
        print(f"{os.path.getsize(path):,} bytes -> {path}")
    path = os.path.join(a.out, "studies_hub.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(hub_page(cfg, terms))
    print(f"{os.path.getsize(path):,} bytes -> {path}")


if __name__ == "__main__":
    main()
