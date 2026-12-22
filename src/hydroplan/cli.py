"""Command-line interface: ``hydroplan demo``, ``analyze``, ``region``, ``serve`` and ``db``."""

from __future__ import annotations

import argparse
import os
import re
import sys

from . import climate, parts, sealevel
from .pipeline import FLOOD_MIN_DEPTH_M, AnalysisConfig, Inputs, run_analysis
from .raster import read_raster
from .report import write_outputs
from .runoff import reclassify_nlcd

# Defaults of the analysis settings, the same as AnalysisConfig's in pipeline.py
# assumption: a generic 100 mm baseline design storm; no document gives a reason for it, so give the site's own design
# depth (AnalysisConfig's comment names NOAA Atlas 14's 1%-AEP storm as an example)
STORM_MM_DEFAULT = 100.0
STORM_HOURS_DEFAULT = 24.0  # assumption: a 24-hour design storm, as in README's analyze example
STREAM_THRESHOLD_KM2_DEFAULT = 0.5  # assumption: a cell is a channel where 0.5 km² or more drains to it
# assumption: a 2 m flood stage at the reference drainage area; README says to calibrate it against a known flood
FLOOD_STAGE_M_DEFAULT = 2.0
STAGE_REF_AREA_KM2_DEFAULT = 10.0  # assumption: the flood stage is set for 10 km² of drainage area
# assumption: the demo's settings, sized for the synthetic 1.6 km valley (synthetic.py): a 150 mm storm, a 1.5 m coastal
# still-water level, channels from 0.1 km² of drainage and a 1.5 m flood stage at 1 km²
DEMO_DEFAULTS = {"storm_mm": 150.0, "coastal_level_m": 1.5, "stream_threshold_km2": 0.1, "flood_stage_m": 1.5,
                 "stage_ref_area_km2": 1.0}
# assumption: a model channel or flood within 60 m of a mapped waterway counts as following it (compare_network's
# default too; the studies report channels "within 60 m")
NETWORK_BUFFER_M = 60.0
UI_PORT = 8765  # definition: the web UI's default port, as README gives it (http://127.0.0.1:8765); server.serve's too
SEARCH_LIMIT = 15  # limit: the most gazetteer matches `region search` prints
BBOX_DECIMALS = 3  # definition: printed bounding boxes give degrees to 3 decimals (about 100 m)


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--out", required=True, help="output directory")
    p.add_argument("--baseline-gwl", type=float, required=True,
                   help="global warming level (degC vs 1850-1900) represented by the baseline rainfall record")
    p.add_argument("--storm-mm", type=float, default=STORM_MM_DEFAULT, help="baseline design storm depth (mm)")
    p.add_argument("--storm-hours", type=float, default=STORM_HOURS_DEFAULT, help="design storm duration (h)")
    p.add_argument("--cases", default="present,2050-central,2100-upper,high-end",
                   help="comma-separated case names or custom specs name:gwl_c:tier:slr_m")
    p.add_argument("--stormwater-case", default="2050-central")
    p.add_argument("--zoning-case", default="2100-upper")
    p.add_argument("--highend-case", default="high-end", help="'none' to disable")
    p.add_argument("--pathways-csv", help="swap in warming pathways (pathway,year,gwl_c), e.g. CMIP7")
    p.add_argument("--slr-csv", help="regional sea-level curves (scenario,year,slr_m), named user:<scenario>")
    p.add_argument("--slr-central", default="ar6:ssp245:p50", help="sea-level curve for the central case")
    p.add_argument("--slr-upper", default="ar6:ssp585:p83", help="sea-level curve for the upper case")
    p.add_argument("--slr-highend", default="ar6:llhi", help="sea-level curve for the high-end case")
    p.add_argument("--stream-threshold-km2", type=float, default=STREAM_THRESHOLD_KM2_DEFAULT)
    p.add_argument("--flood-stage-m", type=float, default=FLOOD_STAGE_M_DEFAULT, help="flood stage at the reference area (calibrate)")
    p.add_argument("--stage-ref-area-km2", type=float, default=STAGE_REF_AREA_KM2_DEFAULT)
    p.add_argument("--coastal-level-m", type=float, help="present-day extreme still-water level; enables coastal")
    p.add_argument("--stress-uplifts", default="0,10,20,30,40,50,60", help="rain uplifts (%%) for the stress test")
    _add_ensemble_flags(p)
    _add_db_flag(p)


_BBOX_ARG = re.compile(r"^-\d+(\.\d+)?,-?\d+(\.\d+)?,-?\d+(\.\d+)?,-?\d+(\.\d+)?$")


def _add_ensemble_flags(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("climate-model ensemble")
    g.add_argument("--ensemble", metavar="CSV",
                   help="per-model warming pathways (model,scenario,year,gwl_c), e.g. from tools/cmip6_warming_levels.py")
    g.add_argument("--ensemble-years", default="2050,2100", help="target years (default 2050,2100)")
    g.add_argument("--ensemble-scenarios", help="comma-separated scenarios to keep (default: all in the file)")
    g.add_argument("--ensemble-tier", choices=sorted(climate.RAIN_TIERS), default="central",
                   help="rain-scaling tier for every member (default central)")
    g.add_argument("--ensemble-screen", type=float, metavar="TOL_C",
                   help=f"drop models whose {climate.CURRENT_GWL[0]} warming is more than TOL_C from the long-term "
                        f"{climate.CURRENT_GWL[1]} degC (a simple hot/cold-model screen)")


def _cloudburst(a: argparse.Namespace) -> dict:
    """AnalysisConfig keyword arguments for the cloudburst (bluespot) screening."""
    if getattr(a, "cloudburst_mm", None) is None:
        return {}
    return {"cloudburst_mm": a.cloudburst_mm, "cloudburst_duration_h": a.cloudburst_hours,
            "drainage_mm": a.drainage_mm}


def _ensemble(a: argparse.Namespace) -> dict:
    """AnalysisConfig keyword arguments for the climate-model ensemble options."""
    if not getattr(a, "ensemble", None):
        return {}
    pathways = climate.load_model_pathways(a.ensemble)
    notes = []
    if a.ensemble_screen is not None:  # screen the full file, so the result doesn't depend on --ensemble-scenarios
        pathways, dropped = climate.screen_models(pathways, a.ensemble_screen)
        notes.append(f"Screened to models within ±{a.ensemble_screen:g} °C of the long-term warming {climate.CURRENT_GWL[1]:g} °C "
                     f"in {climate.CURRENT_GWL[0]} (mean over each model's scenarios); dropped {len(dropped)}: "
                     f"{', '.join(dropped) or 'none'}")
    scns = [s.strip() for s in a.ensemble_scenarios.split(",")] if a.ensemble_scenarios else None
    if scns:
        pathways = {k: v for k, v in pathways.items() if k[1] in scns}
    years = [int(y) for y in a.ensemble_years.split(",")] if a.ensemble_years else []
    members, skipped = climate.ensemble_members(pathways, years) if years else ([], [])
    if not pathways:
        raise SystemExit(f"no model pathways left from {a.ensemble}")
    print(f"Ensemble: {len({m for m, _ in pathways})} models; {len(members)} model/scenario/year members"
          + (f"; {len(skipped)} combinations skipped (no warming level for that year in the data)" if skipped else ""),
          file=sys.stderr)
    return {"ensemble": members, "ensemble_pathways": pathways, "ensemble_notes": notes, "ensemble_tier": a.ensemble_tier}


def _add_db_flag(p: argparse.ArgumentParser) -> None:
    p.add_argument("--db", action="store_true",
                   help="also load the run into the PostGIS results store (HYDROPLAN_DB_URL; see `hydroplan db`)")


def _load_db(out_dir: str, label: str | None = None) -> None:
    from . import db

    with db.connect() as conn:
        run_id = db.load_run(out_dir, conn, label)
    print(f"Loaded into the results database as run {run_id}")


def _methods(a: argparse.Namespace) -> dict[str, str]:
    """--method NAME=LEVEL pairs (pipeline.METHOD_SCENARIOS); the levels are checked when the config is built."""
    out = {}
    for kv in getattr(a, "method", None) or []:
        name, _, level = kv.partition("=")
        out[name.strip()] = level.strip()
    return out


def _config(a: argparse.Namespace) -> AnalysisConfig:
    return AnalysisConfig(
        baseline_gwl_c=a.baseline_gwl,
        storm_mm=a.storm_mm,
        storm_duration_h=a.storm_hours,
        cases=[c.strip() for c in a.cases.split(",") if c.strip()],
        stormwater_case=a.stormwater_case.split(":")[0],
        zoning_case=a.zoning_case.split(":")[0],
        highend_case=None if a.highend_case.lower() == "none" else a.highend_case.split(":")[0],
        stress_uplifts_pct=[float(u) for u in a.stress_uplifts.split(",")],
        stream_threshold_km2=a.stream_threshold_km2,
        flood_stage_m=a.flood_stage_m,
        stage_ref_area_km2=a.stage_ref_area_km2,
        coastal_level_m=a.coastal_level_m,
        **_ensemble(a),
    )


def _catalog(a: argparse.Namespace) -> dict[str, climate.ClimateCase]:
    pathways = dict(climate.PATHWAYS)
    curves = dict(sealevel.CURVES)
    if a.pathways_csv:
        pathways.update(climate.load_pathways(a.pathways_csv))
    if a.slr_csv:
        curves.update(sealevel.load_curves(a.slr_csv))
    missing = [c for c in (a.slr_central, a.slr_upper, a.slr_highend) if c not in curves]
    if missing:
        raise SystemExit(f"unknown sea-level curve(s) {missing}; available: {sorted(curves)}")
    return climate.default_cases(pathways, curves, a.slr_central, a.slr_upper, a.slr_highend)


def _run(inputs: Inputs, a: argparse.Namespace) -> int:
    res = run_analysis(inputs, _config(a), _catalog(a))
    paths = write_outputs(res, a.out)
    for i in res.insights:
        print(f"[{i['level'].upper():8}] {i['title']}: {i['detail']}")
    print(f"\nReport: {paths['report_html']}")
    if a.db:
        _load_db(a.out)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="hydroplan", description="Climate-forward hydrology screening for master planning")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("demo", help="run on a synthetic coastal valley")
    _add_common(d)
    d.set_defaults(**DEMO_DEFAULTS)

    an = sub.add_parser("analyze", help="run on your own rasters (all on the DEM grid)")
    an.add_argument("--dem", required=True, help="DEM (.tif or .asc), metres, projected CRS")
    an.add_argument("--landcover", help="existing land cover raster")
    an.add_argument("--proposed-landcover", help="master-plan land cover raster")
    an.add_argument("--landcover-scheme", choices=["hydroplan", "nlcd"], default="hydroplan")
    an.add_argument("--soils", help="hydrologic soil group raster (1-4 = A-D)")
    an.add_argument("--sea-mask", help="raster with 1 for sea cells")
    _add_common(an)

    rg = sub.add_parser("region", help="pick an area anywhere, fill local defaults, fetch data and run")
    rsub = rg.add_subparsers(dest="rcmd", required=True)
    rs = rsub.add_parser("search", help="look up places in the offline gazetteer")
    rs.add_argument("query")
    for name, hlp in (("plan", "show the level of detail and local defaults"), ("run", "fetch inputs and run"),
                      ("calibrate", "fit the flood stage to reference floodplains (inputs fetched once)")):
        r = rsub.add_parser(name, help=hlp)
        r.add_argument("area", nargs="?", help="place name, 'west,south,east,north' box, or GeoJSON file")
        r.add_argument("--plan-file", help="reuse a saved plan (JSON) instead of planning again")
        r.add_argument("--detail", choices=["quick", "standard", "detailed"], default="standard")
        r.add_argument("--budget-cells", type=int, help="override the cell budget of the detail preset")
        r.add_argument("--no-rainfall-lookup", action="store_true", help="skip online design-rainfall lookups")
        if name == "calibrate":
            r.add_argument("--reference", action="append", required=True, metavar="NAME=PATH[:FOCUS_KM]",
                           help="reference floodplain (polygons or depth raster); score within FOCUS_KM of it (default 0.5)")
            r.add_argument("--stages", default="0.5,0.75,1,1.25,1.5,2,2.5,3,4", help="values to try (m)")
            r.add_argument("--parameter", choices=["flood_stage_m", "stage_max_m", "coastal_level_m"],
                           default="flood_stage_m",
                           help="what to calibrate: river flood stage, the cap on river stage, or coastal level")
            r.add_argument("--cell-m", type=float, help="comparison cell size, e.g. a coarse reference's resolution")
            r.add_argument("--component", choices=["riverine", "coastal", "total"],
                           help="flooding to score (default: riverine for the stage, coastal for the coastal level)")
            r.add_argument("--extent", help="polygons where the references have coverage; score only inside them")
        if name == "plan":
            r.add_argument("--save", help="write the plan JSON here")
        else:
            r.add_argument("--out", required=True)
            r.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                           help="override a setting, e.g. --set storm_mm=310 --set coastal_level_m=2.1")
            r.add_argument("--accept-placeholders", action="store_true",
                           help="run even where no local value was found (placeholders are flagged in the report)")
            r.add_argument("--no-inflow", action="store_true",
                           help="don't add catchment that drains in from outside the area (for comparison only)")
            r.add_argument("--dem", action="append", metavar="PATH",
                           help="use local DEM file(s) instead of Copernicus, e.g. FABDEM bare-earth tiles (repeatable)")
            r.add_argument("--burn", metavar="LINES",
                           help="burn mapped drains/gullies (vector lines) into the routing surface")
            r.add_argument("--burn-where", metavar="SQL",
                           help="filter the burn lines, e.g. \"waterway <> 'canal'\" (irrigation canals cross divides)")
            r.add_argument("--population", action="append", metavar="NAME=PATH",
                           help="gridded population (residents per pixel, any CRS) to count people in the flood extent; "
                                "repeat for more products; results are the median across them, with the range (see docs/population.md)")
            r.add_argument("--informal", metavar="PATH[:FIELD]",
                           help="polygons of mapped informal settlements; FIELD is an optional community population count")
            r.add_argument("--cloudburst-mm", type=float, metavar="MM",
                           help="add cloudburst (bluespot) screening for a short design storm of this depth, e.g. the "
                                "100-year 1-hour rainfall (see hydroplan.cloudburst)")
            r.add_argument("--cloudburst-hours", type=float, default=1.0, help="the cloudburst storm's duration (default 1)")
            r.add_argument("--drainage-mm", type=float, default=0.0,
                           help="rain the drains carry over the cloudburst on developed land, e.g. a 5-year storm's depth")
            r.add_argument("--flood-stage-m", type=float, help="shortcut for --set flood_stage_m=...")
            r.add_argument("--method", action="append", default=[], metavar="NAME=LEVEL",
                           help="a method sensitivity run: set one method parameter to its published low or high "
                                "(or alternative), e.g. --method stage_area_exponent=low; see docs/method-sensitivity.md")
            r.add_argument("--stage-max-m", type=float, help="cap on river stage (default: from the detail level)")
            _add_ensemble_flags(r)
            _add_db_flag(r)

    sv = sub.add_parser("serve", help="open the web UI for selecting areas and running analyses")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=UI_PORT)
    sv.add_argument("--runs-dir", default="hydroplan-runs")

    dbp = sub.add_parser("db", help="PostGIS results store: load runs and list them (start it with `docker compose up -d`)")
    dsub = dbp.add_subparsers(dest="dcmd", required=True)
    dsub.add_parser("init", help="create the schema and QGIS default styles")
    dl = dsub.add_parser("load", help="load run output directories (re-loading a directory replaces it)")
    dl.add_argument("run_dirs", nargs="+")
    dl.add_argument("--label", help="run label (default: the area name or directory name)")
    dsub.add_parser("runs", help="list loaded runs with their zoning-case headline numbers")

    cp = sub.add_parser("compare", help="score a run's flood extents against a reference flood map")
    cp.add_argument("run_dir")
    cp.add_argument("reference", help="depth or 0/1 raster (any CRS), or flood polygons (.gpkg/.shp/.geojson)")
    cp.add_argument("--name", required=True, help="name for this comparison; outputs go to <run>/compare/<name>/")
    cp.add_argument("--component", choices=["total", "riverine", "coastal", "pluvial", "any"], default="total",
                    help="which run flood to compare (riverine for river-only references, coastal for surge maps)")
    cp.add_argument("--threshold", type=float, default=FLOOD_MIN_DEPTH_M,
                    help="reference raster values above this count as flooded (default 0.05 m; use 0.5 for 0/1 maps)")
    cp.add_argument("--cases", help="comma-separated roles (baseline, stormwater, zoning, highend) or case/landuse keys; "
                                    "default: every role")
    cp.add_argument("--band", type=int, default=1)
    cp.add_argument("--layer", help="vector layer name")
    cp.add_argument("--cell-m", type=float, help="comparison cell size (default: the reference resolution)")
    cp.add_argument("--focus-km", type=float,
                    help="score only within this distance of reference flooding (for references that model only some rivers)")
    cp.add_argument("--extent", help="polygons of the area the reference covers; score only inside them")
    cp.add_argument("--extent-layer")
    cp.add_argument("--description", default="")

    cn = sub.add_parser("compare-network", help="check the run's channels and flooding against mapped waterways")
    cn.add_argument("run_dir")
    cn.add_argument("lines", help="waterway lines (.geojson/.gpkg/.shp), e.g. from tools/fetch_osm_waterways.py")
    cn.add_argument("--name", required=True)
    cn.add_argument("--buffer-m", type=float, default=NETWORK_BUFFER_M, help="how close a model channel or flood must be (default 60)")
    cn.add_argument("--case", default="baseline", help="role or case/landuse key for the flooding check")
    cn.add_argument("--layer")

    pk = sub.add_parser("package", help="build a GIS handoff folder (GeoPackage, GeoTIFFs, README) for a study")
    pk.add_argument("config", help="package config (JSON), e.g. handoff/configs/mumbai.json")
    pk.add_argument("--out", required=True)

    cpt = sub.add_parser("compare-points", help="check observed flood locations against the run's flooding")
    cpt.add_argument("run_dir")
    cpt.add_argument("points", help="observation points (.geojson/.gpkg/.shp)")
    cpt.add_argument("--name", required=True)
    cpt.add_argument("--buffers-m", default="30,100,250", help="distances to test (default 30,100,250)")
    cpt.add_argument("--case", default="baseline", help="role or case/landuse key")
    cpt.add_argument("--label-field", default="Location")
    cpt.add_argument("--component", choices=["total", "riverine", "coastal", "pluvial", "any"], default="total",
                     help="flooding to test: river and sea (total), one of them, cloudburst ponding (pluvial), or any")
    cpt.add_argument("--layer")

    # A western-hemisphere box ("-117.3,32.4,-116.8,32.9") starts with "-", which argparse would take for an
    # option; a leading space makes it a positional argument (AOI parsing strips it).
    argv = [f" {t}" if _BBOX_ARG.match(t) else t for t in (sys.argv[1:] if argv is None else argv)]
    a = ap.parse_args(argv)
    if a.cmd == "package":
        import json

        from .package import build_package

        with open(a.config, encoding="utf-8") as fh:
            config = json.load(fh)
        out = build_package(config, a.out, progress=lambda m: print(f"  · {m}", file=sys.stderr))
        print(f"{out['layers']} layers, {out['validation_rows']} validation rows -> {out['gpkg']}")
        return 0
    if a.cmd == "compare-points":
        from .compare import compare_points

        m = compare_points(a.run_dir, a.points, a.name, buffers_m=tuple(float(b) for b in a.buffers_m.split(",")),
                           case=a.case, layer=a.layer, label_field=a.label_field, component=a.component)
        print(f"{m['name']}: {m['observations']} observations inside the site ({m['outside_site']} outside) vs {m['case']}")
        print(f"  {'within':>8} {'hit rate':>9} {'chance':>7} {'skill':>6}")
        for b, v in m["buffers"].items():
            print(f"  {b:>8} {v['hit_rate']:9.2f} {v['chance']:7.2f} {v['skill']:6.2f}")
        return 0
    if a.cmd == "compare-network":
        from .compare import compare_network

        m = compare_network(a.run_dir, a.lines, a.name, buffer_m=a.buffer_m, case=a.case, layer=a.layer)
        o = m["overall"]
        print(f"{m['name']}: {o['length_km']:,.1f} km of mapped waterways vs {m['case']} (within {m['buffer_m']:g} m)")
        print(f"  model channel nearby: {o['captured_pct']:g}% of length; flooded alongside: {o['flooded_pct']:g}%")
        print(f"  model channels near a mapped waterway: {m['model_streams_near_mapped_pct']:g}% of model stream cells")
        print(f"  {'by kind':24} {'km':>7} {'channel %':>10} {'flooded %':>10}")
        for k, v in m["by_kind"].items():
            print(f"  {k:24} {v['length_km']:7.1f} {v['captured_pct']:10.1f} {v['flooded_pct']:10.1f}")
        print(f"  {'named, longest first':24}")
        for k, v in list(m["by_name"].items())[:15]:
            print(f"  {k[:24]:24} {v['length_km']:7.1f} {v['captured_pct']:10.1f} {v['flooded_pct']:10.1f}")
        return 0
    if a.cmd == "compare":
        return _compare(a)
    if a.cmd == "db":
        return _db(a)
    if a.cmd == "serve":
        try:
            from .server import serve
        except ImportError:
            ap.error(parts.message("web"))

        serve(a.host, a.port, a.runs_dir)
        return 0
    if a.cmd == "region":
        return _region(a)
    if a.cmd == "demo":
        from .synthetic import coastal_valley

        return _run(coastal_valley(), a)

    dem = read_raster(a.dem)

    def load(path, landcover=False):
        if not path:
            return None
        r = read_raster(path)
        if landcover and a.landcover_scheme == "nlcd":
            r = r.like(reclassify_nlcd(r.data))
        return r

    inputs = Inputs(
        dem=dem,
        landcover=load(a.landcover, True),
        soils=load(a.soils),
        proposed_landcover=load(a.proposed_landcover, True),
        sea_mask=load(a.sea_mask),
    )
    return _run(inputs, a)


def _region(a: argparse.Namespace) -> int:
    import json

    from .region import plan_region, run_region, search

    if a.rcmd == "search":
        for h in search(a.query, limit=SEARCH_LIMIT):
            print(f"{h['label']:45} {h['kind']:8} bbox={tuple(round(v, BBOX_DECIMALS) for v in h['bbox'])}")
        return 0
    say = lambda m: print(f"  · {m}", file=sys.stderr)  # noqa: E731
    if a.plan_file:
        with open(a.plan_file, encoding="utf-8") as fh:
            plan = json.load(fh)
    elif a.area:
        plan = plan_region(a.area, a.detail, a.budget_cells, not a.no_rainfall_lookup, say)
    else:
        raise SystemExit("give an area or --plan-file")
    d = plan["detail"]
    print(f"{plan['label']}: {plan['probe']['land_km2']:,.0f} km² land"
          f"{', coastal' if plan['probe']['coastal'] else ''}")
    print(f"Detail: {d['tier_label']} at {d['cell_m']:g} m ({d['dem_product']}), ~{d['est_cells']:,} cells, "
          f"~{d['est_runtime_s']} s, ~{d['est_memory_mb']:,} MB")
    print(f"  {d['reason']}")
    for st in plan["settings"]:
        val = "—" if st["value"] is None else st["value"]
        print(f"  [{st['status']:11}] {st['key']:20} = {val} {st['unit']}  ({st['source']})")
    if a.rcmd == "plan":
        if a.save:
            with open(a.save, "w", encoding="utf-8") as fh:
                json.dump(plan, fh, indent=2)
            print(f"Plan saved to {a.save}")
        return 0
    overrides = {}
    for kv in a.set:
        k, _, v = kv.partition("=")
        overrides[k.strip()] = v.strip()
    try:
        if a.flood_stage_m is not None:
            overrides["flood_stage_m"] = a.flood_stage_m
        if a.rcmd == "calibrate":
            return _calibrate(a, plan, overrides, say)
        out = run_region(plan, a.out, overrides, a.accept_placeholders, say, analysis_options={**_ensemble(a), **_cloudburst(a)},
                         upstream_inflow=not a.no_inflow, dem_paths=a.dem, burn_lines=a.burn, burn_where=a.burn_where,
                         stage_max_m=a.stage_max_m, population=_population(a), informal=a.informal,
                         methods=_methods(a))
    except ValueError as exc:
        raise SystemExit(f"error: {exc}") from None
    for i in out["insights"]:
        print(f"[{i['level'].upper():8}] {i['title']}: {i['detail']}")
    print("\nHotspots (drill down with: hydroplan region run 'w,s,e,n' ...):")
    for h in out["hotspots"]:
        print(f"  {','.join(f'{v:.4f}' for v in h['bbox'])}  developed flooded {h['developed_flooded_ha']} ha, "
              f"climate-emergent {h['climate_emergent_ha']} ha")
    print(f"\nReport: {out['paths']['report_html']}")
    if a.db:
        _load_db(a.out)
    return 0


def _population(a: argparse.Namespace) -> dict[str, str]:
    """--population NAME=PATH flags -> {name: path}, in the order given."""
    out: dict[str, str] = {}
    for item in a.population or []:
        name, sep, path = item.partition("=")
        if not sep or not name.strip() or not path.strip():
            raise SystemExit(f"error: --population expects NAME=PATH, got {item!r}")
        out[name.strip()] = path.strip()
    return out


def _calibrate(a: argparse.Namespace, plan: dict, overrides: dict, say) -> int:
    from .calibrate import calibrate_stage, parse_reference, write
    from .region.runner import prepare_region

    prep = prepare_region(plan, overrides, a.accept_placeholders, say, upstream_inflow=not a.no_inflow,
                          dem_paths=a.dem, burn_lines=a.burn, burn_where=a.burn_where, stage_max_m=a.stage_max_m,
                          population=_population(a), informal=a.informal)
    refs = [parse_reference(r) for r in a.reference]
    result = calibrate_stage(prep, refs, [float(s) for s in a.stages.split(",")], say, parameter=a.parameter,
                             cell_m=a.cell_m, component=a.component, extent=a.extent)
    path = write(result, a.out)
    names = [r.name for r in refs]
    print(f"{a.parameter[:8]:>8} " + " ".join(f"{n[:14]:>14}" for n in names) + "   (CSI; hit/FAR)")
    for row in result["sweep"]:
        cells = [f"{row[n]['critical_success_index'] or 0:.2f} {row[n]['hit_rate'] or 0:.2f}/{row[n]['false_alarm_ratio'] or 0:.2f}"
                 for n in names]
        print(f"{row['value']:8g} " + " ".join(f"{c:>14}" for c in cells))
    print(f"Best joint {a.parameter}: {result['best_joint']:g} m; best per reference: {result['best_each']}")
    for n, v in result["leave_one_out"].items():
        print(f"  {n}: CSI {v['csi']} at the stage fitted to the others ({v['stage_from_others']:g} m), "
              f"vs {v['csi_at_own_best']} at its own best")
    print(f"Written to {path}")
    return 0


def _db(a: argparse.Namespace) -> int:
    from . import db

    try:
        conn = db.connect()
    except ImportError as exc:
        raise SystemExit(str(exc)) from None
    except Exception as exc:
        raise SystemExit(f"cannot reach the results database at {db.shown_url()}: {exc}\n"
                         "Start it with `docker compose up -d` or set HYDROPLAN_DB_URL.") from None
    with conn:
        if a.dcmd == "init":
            db.init(conn)
            conn.commit()
            print(f"Schema ready at {db.shown_url()}")
        elif a.dcmd == "load":
            for d in a.run_dirs:
                print(f"{d}: run {db.load_run(d, conn, a.label)}")
        else:
            for r in db.list_runs(conn):
                print(f"{r['run_id']:>4}  {r['label'][:40]:40}  {r['site_area_ha']:>11,.0f} ha  "
                      f"zoning flooded {r['zoning_flooded_ha'] or 0:,.0f} ha  "
                      f"(developed {r['zoning_developed_flooded_ha'] or 0:,.0f} ha)  {r['loaded_at']:%Y-%m-%d %H:%M}")
    return 0


def _compare(a: argparse.Namespace) -> int:
    from .compare import compare_run

    try:
        m = compare_run(a.run_dir, a.reference, a.name, component=a.component, threshold=a.threshold,
                        cases=[c.strip() for c in a.cases.split(",")] if a.cases else None, band=a.band, layer=a.layer,
                        cell_m=a.cell_m, focus_km=a.focus_km, extent=a.extent, extent_layer=a.extent_layer,
                        description=a.description)
    except (ValueError, FileNotFoundError) as exc:
        raise SystemExit(f"error: {exc}") from None
    focus = f", within {m['focus_km']:g} km of reference flooding" if m["focus_km"] else ""
    print(f"{m['name']}: {m['component']} flooding vs {os.path.basename(str(m['reference']))} "
          f"(reference ~{m['reference_resolution_m']:g} m, compared on {m['comparison_cell_m']:g} m cells{focus})")
    print(f"  {'result':28} {'hit':>6} {'FAR':>6} {'CSI':>6} {'bias':>6} {'run ha':>9} {'ref ha':>9}")
    fmt = lambda v: "   —  " if v is None else f"{v:6.2f}"  # noqa: E731
    for key, sc in m["cases"].items():
        print(f"  {key:28} {fmt(sc['hit_rate'])} {fmt(sc['false_alarm_ratio'])} {fmt(sc['critical_success_index'])} "
              f"{fmt(sc['bias'])} {sc['run_ha']:9,.0f} {sc['reference_ha']:9,.0f}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
