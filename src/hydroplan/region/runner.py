"""Plan and run an analysis for a selected region.

``plan_region`` is cheap: it probes coarse terrain to measure land area and
coastline, chooses the level of detail, samples local design rainfall and
assembles every setting with its source. ``run_region`` fetches the inputs at
the planned resolution, projects them to a local equal-area grid, runs the
pipeline and writes the report plus drill-down hotspots.
"""

from __future__ import annotations

import fnmatch
import json
import math
import os
import time
from dataclasses import dataclass, replace

import numpy as np

from .. import flood, records
from ..climate import ClimateCase, default_cases
from ..pipeline import (
    DEVELOPED_CLASSES,
    FLOOD_MIN_DEPTH_M,
    AnalysisConfig,
    Inputs,
    run_analysis,
    stress_to_cover,
    with_method,
)
from ..raster import Raster
from ..report import write_outputs
from ..sealevel import CURVES
from . import defaults as D
from . import sources as S
from .aoi import AOI, MAX_LAT_DEG, MAX_LON_DEG, resolve
from .detail import COPERNICUS_CAVEAT, M2_PER_KM2, PRESETS, plan_detail

KM_PER_DEG = S.M_PER_DEG / S.M_PER_KM  # definition: the same degree in kilometres
M2_PER_HA = 1e4  # definition: square metres in a hectare
HA_PER_KM2 = 100  # definition: hectares in a square kilometre

# Planning probe: coarse terrain read to measure land and coastline cheaply
PROBE_CELLS = 400_000  # limit: cells in the planning probe
MIN_PROBE_RES_DEG = 0.004  # limit: finest probe grid spacing (degrees, about 450 m)
POLYGON_PAD_DEG = 0.05  # assumption: margin (degrees) kept around an area's polygon when masking
COASTAL_AREA_FACTOR = 1.15  # assumption: plan a coastal area for 15% more cells than its land (its sea buffer is analysed too)
# assumption: design rainfall is sampled on a 1x1, 2x2 or 3x3 grid of points by tier (README.md: 1, 4 or 9 points)
RAIN_POINTS_PER_SIDE = {"site": 1, "district": 2, "regional": 3}

# Fetching and masking for a run
FETCH_PAD_CELLS = 3  # assumption: the fetch box extends this many target cells beyond the area's box
COAST_BUFFER_CELLS = 3  # assumption: sea within this many cells of land is kept; open ocean beyond is dropped
MISSING_LANDCOVER_CLASS = 7  # assumption: land with no land-cover data is treated as meadow (runoff class 7)
INFLOW_MIN_STREAM_THRESHOLDS = 4  # assumption: inflows draining less than this many stream thresholds are ignored

# Outputs
HOTSPOT_COUNT = 8  # limit: hotspots ranked for drill-down
HOTSPOT_DENSIFY_PTS = 5  # limit: points added along each edge when projecting a hotspot's box
HOTSPOT_BBOX_DECIMALS = 5  # limit: decimal places of a hotspot box's lon/lat
OVERLAY_MAX_PX = 1400  # limit: longest side (pixels) of the web map's flood overlay
OVERLAY_VMAX_PERCENTILE = 98  # assumption: the overlay's colour scale tops out at this percentile of depth
OVERLAY_BBOX_DECIMALS = 6  # limit: decimal places of the overlay's lon/lat bounds

COPERNICUS_LICENCE = "free incl. commercial, attribution"
INPUT_SOURCES = [
    {"layer": "Terrain", "source": "Copernicus DEM GLO-30/GLO-90 (ESA, AWS Open Data)", "licence": COPERNICUS_LICENCE},
    {"layer": "Land cover", "source": "ESA WorldCover 10 m 2021 v200 (AWS Open Data)", "licence": "CC-BY 4.0"},
    {"layer": "Soils", "source": "ISRIC SoilGrids 2.0 clay/sand 0-5 cm -> NRCS texture rule", "licence": "CC-BY 4.0"},
    {"layer": "Boundaries", "source": "Natural Earth; GeoNames", "licence": "public domain; CC-BY 4.0"},
]
# Local terrain (--dem) recognised by file name: (pattern, product, licence). The pattern is matched, ignoring case,
# against the file's base name.
# source: FABDEM's licence, CC BY-NC-SA 4.0 (University of Bristol)
LOCAL_DEM_PRODUCTS = [("*FABDEM*", "FABDEM V1-2 (University of Bristol)", "CC BY-NC-SA 4.0 (non-commercial)")]
LOCAL_DEM_UNKNOWN = ("Local DEM", "not recorded: check the file's licence")  # definition: any other local file


def input_sources(dem_paths: list[str] | None = None, upstream_inflow: bool = True) -> list[dict]:
    """The run's input sources (``context["inputs"]``): layer, source and licence.

    With local terrain (``dem_paths``) the Terrain entry names the files, with the product and licence where the file
    name shows them (``LOCAL_DEM_PRODUCTS``), one entry per licence. Copernicus GLO-90 stays listed for what it is
    still read for: the planning probe (``plan_region``) and, with ``upstream_inflow``, routing the catchment that
    drains in from outside the area (``region.inflow``).
    """
    sources = [dict(i) for i in INPUT_SOURCES]
    if not dem_paths:
        return sources
    groups: dict[tuple[str, str], list[str]] = {}
    for p in dem_paths:
        name = os.path.basename(p)
        product, licence = next(((prod, lic) for pat, prod, lic in LOCAL_DEM_PRODUCTS
                                 if fnmatch.fnmatchcase(name.upper(), pat.upper())), LOCAL_DEM_UNKNOWN)
        groups.setdefault((product, licence), []).append(name)
    terrain = [{"layer": "Terrain", "source": f"{product}: {', '.join(names)}", "licence": licence}
               for (product, licence), names in groups.items()]
    uses = ["the planning probe (land area and coastline, which set the cell size and whether the coast is modelled)"]
    if upstream_inflow:
        uses.append("routing the catchment that drains in from outside the area")
    copernicus = {"layer": "Terrain, planning" + (" and upstream inflow" if upstream_inflow else ""),
                  "source": f"Copernicus DEM GLO-90 (ESA, AWS Open Data), coarse: {' and '.join(uses)}",
                  "licence": COPERNICUS_LICENCE}
    return [*terrain, copernicus, *sources[1:]]


def _say(progress, msg: str) -> None:
    if progress:
        progress(msg)


def plan_region(area: AOI | str, detail: str = "standard", budget_cells: int | None = None,
                fetch_rainfall: bool = True, progress=None) -> dict:
    aoi = resolve(area) if isinstance(area, str) else area
    budget = int(budget_cells or PRESETS[detail])
    w, s, e, n = aoi.bbox

    # Probe terrain at ~400k cells to measure land and coastline cheaply
    probe_res = max(MIN_PROBE_RES_DEG, math.sqrt(aoi.bbox_area_km2 * M2_PER_KM2 / PROBE_CELLS) / S.M_PER_DEG)
    _say(progress, f"Probing terrain for {aoi.label}")
    dem, grid = S.fetch_dem(aoi.bbox, probe_res, "glo90", progress)
    lon, lat = grid.lonlat()
    mask = np.ones(grid.shape, bool)
    if aoi.polygon:
        mask = S.dilate(S.rasterize_polygon(aoi.polygon, grid), max(1, round(POLYGON_PAD_DEG / probe_res)))
    land = (dem > 0) & mask
    cell_km2 = (probe_res * KM_PER_DEG) ** 2 * np.cos(np.radians(lat))
    land_km2 = float(cell_km2[land].sum())
    coastal = bool(((dem <= 0) & S.dilate(land, 2) & mask).any())
    if land_km2 <= 0:
        raise ValueError(f"no land found in {aoi.label}")
    dp = plan_detail(land_km2 * (COASTAL_AREA_FACTOR if coastal else 1.0), budget, grid_km2=aoi.bbox_area_km2)

    n_side = RAIN_POINTS_PER_SIDE[dp.tier]
    points = D.sample_points(land, lon, lat, n_side)
    if fetch_rainfall:
        _say(progress, f"Looking up design rainfall at {len(points)} point(s)")
        samples, storm, rec, gwl = D.design_rainfall(points, aoi.iso3, D.DESIGN_DURATION_H, D.DESIGN_RETURN_PERIOD_YR,
                                                     progress)
    else:
        samples, storm, rec, gwl = D.design_rainfall([], aoi.iso3, D.DESIGN_DURATION_H, D.DESIGN_RETURN_PERIOD_YR)
    settings = [storm, rec, gwl, *D.static_settings(coastal)]

    return {
        "version": 1,
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "aoi": aoi.to_dict(),
        "label": aoi.label,
        "detail_preset": detail,
        "detail": dp.to_dict(),
        "probe": {"land_km2": round(land_km2, 1), "coastal": coastal, "res_deg": probe_res},
        "rain_samples": samples,
        "settings": [x.to_dict() for x in settings],
        "hints": D.profile_hints(aoi.iso3),
        "inputs": INPUT_SOURCES,
        "notes": aoi.notes,
    }


def resolve_settings(plan: dict, overrides: dict | None, accept_placeholders: bool) -> dict[str, dict]:
    """The plan's settings with the user's overrides applied.

    Naming a rainfall record (``rain_record``) also sets ``baseline_gwl_c`` to that record's warming, unless the user
    sets ``baseline_gwl_c`` too. Plans made before 0.7 have no ``rain_record`` setting; it can still be named.
    """
    settings = {x["key"]: dict(x) for x in plan["settings"]}
    overrides = dict(overrides or {})
    record_key = overrides.pop("rain_record", None)
    if record_key:
        rec_setting, gwl_setting = (x.to_dict() for x in D.record_settings(record_key, "Named by user"))
        rec_setting["status"] = "user"
        settings["rain_record"] = rec_setting
        if overrides.get("baseline_gwl_c") in (None, ""):
            settings["baseline_gwl_c"] = gwl_setting
    for k, v in overrides.items():
        if k not in settings:
            raise KeyError(f"unknown setting {k!r}; known: {sorted(settings)}")
        if v is None or v == "":
            continue
        cur = settings[k]
        cur["value"] = v if isinstance(cur["value"], str) or k.startswith(("slr_", "rain_")) else float(v)
        cur["status"], cur["source"] = "user", "Entered by user"
    if settings["storm_mm"]["value"] is None:
        raise ValueError("design rainfall (storm_mm) has no local value; enter one from the local IDF source")
    coast = settings.get("coastal_level_m")
    if coast and coast["value"] is None:
        if not accept_placeholders:
            raise ValueError("coastal_level_m is a placeholder; enter the local extreme still-water level "
                             "or accept placeholders explicitly")
        coast["value"] = D.COASTAL_PLACEHOLDER_M
        coast["note"] = "PLACEHOLDER value used; replace with the local 1%-AEP still-water level."
    for key in ("slr_central", "slr_upper", "slr_highend"):
        if settings[key]["value"] not in CURVES:
            raise ValueError(f"{key}: unknown sea-level curve {settings[key]['value']!r}")
    return settings


@dataclass
class PreparedRegion:
    """Everything needed to run (and re-run) the analysis for a plan, without fetching again."""

    inputs: Inputs
    cfg: AnalysisConfig
    catalog: dict
    mg: S.MetricGrid
    crs_wkt: str
    context: dict
    plan: dict
    settings: dict


def prepare_region(plan: dict, overrides: dict | None = None, accept_placeholders: bool = False, progress=None,
                   analysis_options: dict | None = None, upstream_inflow: bool = True,
                   dem_paths: list[str] | None = None, burn_lines: str | None = None,
                   burn_where: str | None = None, stage_max_m: float | None = None,
                   population: dict[str, str] | None = None, informal: str | None = None,
                   methods: dict[str, str] | None = None) -> PreparedRegion:
    """Fetch and project the inputs for ``plan`` and build the analysis configuration.

    ``analysis_options`` are extra :class:`AnalysisConfig` fields, e.g. the climate-model ensemble.
    ``upstream_inflow`` adds catchment area that drains into the area from outside it (see ``region.inflow``).
    ``dem_paths`` replaces the Copernicus DEM with local files (e.g. FABDEM bare-earth tiles).
    ``burn_lines`` are mapped drains and gullies (any vector file) burned into the routing surface;
    ``burn_where`` filters them (e.g. leave out irrigation canals, which cross catchment divides).
    ``stage_max_m`` overrides the detail level's cap on river stage.
    ``population`` maps product names to gridded population rasters (residents per pixel);
    results are the median across them, with the low-high range (see docs/population.md).
    ``informal`` is a polygon map of informal settlements, ``PATH`` or ``PATH:FIELD`` where FIELD holds a
    community population count per settlement.
    """
    st = resolve_settings(plan, overrides, accept_placeholders)
    val = lambda k: st[k]["value"]  # noqa: E731
    aoi = AOI.from_dict(plan["aoi"])
    dp = plan["detail"]
    cell = float(dp["cell_m"])
    coastal = plan["probe"]["coastal"]

    # ---- Fetch on a lon/lat grid slightly finer than the target cells --------
    pad = FETCH_PAD_CELLS * cell / S.M_PER_DEG
    w, s, e, n = aoi.bbox
    bbox = (max(-MAX_LON_DEG, w - pad), max(-MAX_LAT_DEG, s - pad), min(MAX_LON_DEG, e + pad), min(MAX_LAT_DEG, n + pad))
    res_deg = S.FETCH_RES_FACTOR * cell / S.M_PER_DEG
    if dem_paths:
        dem, grid = S.read_local_dem(dem_paths, bbox, res_deg, progress)
    else:
        dem, grid = S.fetch_dem(bbox, res_deg, dp["dem_product"], progress)
    wc = S.fetch_landcover(grid, progress)
    _say(progress, "Fetching SoilGrids texture for hydrologic soil groups")
    hsg = S.fetch_soils_hsg(grid, progress)
    soils_source = "SoilGrids texture" if hsg is not None else f"default group {int(val('default_hsg'))} (no soil data)"

    mask = np.ones(grid.shape, bool)
    if aoi.polygon:
        mask = S.dilate(S.rasterize_polygon(aoi.polygon, grid), max(1, round(POLYGON_PAD_DEG / grid.res)))
    sea = (dem <= 0) & ((wc == S.WORLDCOVER_WATER) | (wc == 0))
    land = ~sea
    keep = mask & (land | S.dilate(land, COAST_BUFFER_CELLS))  # drop open ocean beyond a short coastal buffer
    lc = S.worldcover_to_classes(wc)
    lc[np.isnan(lc) & land] = MISSING_LANDCOVER_CLASS  # no land-cover data: treat as meadow
    lc[sea] = 1

    # ---- Project to a local equal-area grid ------------------------------------
    _say(progress, f"Projecting to {cell:g} m equal-area grid")
    mg = S.metric_grid(bbox, cell)
    dem_m = S.to_metric(dem, grid, mg, categorical=False)
    keep_m = S.to_metric(keep.astype(np.float32), grid, mg, categorical=True) > S.MASK_THRESHOLD
    lc_m = S.to_metric(lc, grid, mg, categorical=True)
    sea_m = S.to_metric(sea.astype(np.float32), grid, mg, categorical=True) > S.MASK_THRESHOLD
    dem_m[~keep_m] = np.nan
    lc_m[np.isnan(dem_m)] = np.nan
    hsg_m = S.to_metric(hsg, grid, mg, categorical=True) if hsg is not None else np.full(mg.shape, np.nan)
    # cells with no soil group stay NaN: the analysis fills them with cfg.default_hsg, so --method can vary it
    hsg_m[np.isnan(dem_m)] = np.nan

    # Sea connected to open ocean (NaN beyond the buffer, or the grid edge)
    valid = ~np.isnan(dem_m)
    sea_m &= valid
    edge = np.zeros_like(valid)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    seeds = sea_m & (S.dilate(~valid, 1) | edge)
    sea_m = flood.connected_flood(sea_m, seeds)

    from rasterio.crs import CRS
    from rasterio.warp import transform as warp_transform

    crs_wkt = CRS.from_string(mg.crs).to_wkt()
    like = lambda a: Raster(a, cell, mg.xll, mg.yll, crs_wkt)  # noqa: E731
    dem_r = like(dem_m)

    # ---- Design rainfall surface ---------------------------------------------
    samples = plan.get("rain_samples") or []
    if samples and st["storm_mm"]["status"] != "user" and len(samples) > 1:
        sx, sy = warp_transform("EPSG:4326", mg.crs, [p["lon"] for p in samples], [p["lat"] for p in samples])
        rows, cols = np.indices(mg.shape)
        x = mg.west + (cols + S.CELL_CENTRE) * cell
        y = mg.north - (rows + S.CELL_CENTRE) * cell
        storm_grid = like(np.where(valid, D.idw(samples, x, y, np.array(sx), np.array(sy)), np.nan))
    else:
        storm_grid = None

    inflow_points, inflow_diag = [], None
    if upstream_inflow:
        from .inflow import upstream_inflow as find_inflow

        inflow_points, inflow_diag = find_inflow(aoi.bbox, valid & ~sea_m, mg,
                                                 min_area_km2=max(1.0, INFLOW_MIN_STREAM_THRESHOLDS * dp["params"]["stream_threshold_km2"]),
                                                 progress=progress, footprint=valid)
    burn = None
    if burn_lines:
        _say(progress, f"Rasterising mapped channels from {os.path.basename(burn_lines)}")
        burn = like(S.rasterize_lines(burn_lines, mg, where=burn_where).astype(float))
    pop_rasters, pop_checks = {}, {}
    for name, path in (population or {}).items():
        _say(progress, f"Reading population {name} from {os.path.basename(path)}")
        people, check = S.read_population(path, mg)
        pop_rasters[name] = like(np.where(valid, people, np.nan))
        pop_checks[name] = {**check, "path": path, "site_total": round(float(np.nansum(pop_rasters[name].data)))}
    inf_mask = inf_people = None
    if informal:
        path, _, field = informal.rpartition(":") if not os.path.exists(informal) else (informal, "", "")
        _say(progress, f"Rasterising informal settlements from {os.path.basename(path)}")
        m_inf, p_inf = S.rasterize_settlements(path, mg, field or None)
        inf_mask = like(np.where(valid, m_inf, np.nan).astype(float))
        inf_people = like(np.where(valid, p_inf, np.nan)) if p_inf is not None else None
    inputs = Inputs(dem=dem_r, landcover=like(lc_m), soils=like(hsg_m), sea_mask=like(sea_m.astype(float)),
                    storm_grid=storm_grid, inflow=inflow_points, burn=burn, population=pop_rasters,
                    informal=inf_mask, informal_people=inf_people)
    p = dp["params"]
    cfg = AnalysisConfig(
        **(analysis_options or {}),
        baseline_gwl_c=float(val("baseline_gwl_c")),
        storm_mm=float(val("storm_mm")),
        storm_duration_h=float(val("storm_duration_h")),
        stream_threshold_km2=p["stream_threshold_km2"],
        min_basin_km2=p["min_basin_km2"],
        stage_max_m=stage_max_m if stage_max_m is not None else p["stage_max_m"],
        flood_stage_m=float(val("flood_stage_m")),
        stage_ref_area_km2=float(val("stage_ref_area_km2")),
        coastal_level_m=float(val("coastal_level_m")) if coastal and "coastal_level_m" in st else None,
        default_hsg=int(val("default_hsg")),
    )
    for name, level in (methods or {}).items():  # a method sensitivity run: one parameter at its low or high
        cfg = with_method(cfg, name, level)
    catalog = default_cases(slr_central=val("slr_central"), slr_upper=val("slr_upper"), slr_highend=val("slr_highend"))
    # The stress test reaches the largest uplift any case can take, at the rainfall record's low baseline.
    key = st.get("rain_record", {}).get("value")
    low = min(cfg.baseline_gwl_c, records.record(key).low_c) if key else cfg.baseline_gwl_c
    need = max((catalog[n].rain_uplift_pct(cfg.storm_duration_h, low) for n in cfg.cases
                if n in catalog and catalog[n].gwl_c is not None), default=0.0)
    cfg = replace(cfg, stress_uplifts_pct=stress_to_cover(cfg.stress_uplifts_pct, need))
    inputs_ctx = input_sources(dem_paths, upstream_inflow)
    soils = next(i for i in inputs_ctx if i["layer"] == "Soils")
    soils["source"] += f" (used: {soils_source})"
    detail_caveats = [c for c in dp["caveats"] if not (dem_paths and c == COPERNICUS_CAVEAT)]
    if storm_grid is not None:
        inputs_ctx.append({"layer": "Design rainfall", "source": f"{st['storm_mm']['source']}; "
                           f"{len(samples)} points, inverse-distance weighted", "licence": ""})
    context = {
        "title": aoi.label,
        "detail": dp,
        "inputs": inputs_ctx,
        "settings": list(st.values()),
        "caveats": detail_caveats + aoi.notes + _inflow_notes(inflow_diag) + _input_notes(dem_paths, burn_lines)
        + _population_notes(pop_checks),
        "upstream_inflow": inflow_diag,
        "population": pop_checks or None,
        "hints": plan.get("hints", {}),
    }
    return PreparedRegion(inputs, cfg, catalog, mg, crs_wkt, context, plan, st)


def run_region(plan: dict, out_dir: str, overrides: dict | None = None,
               accept_placeholders: bool = False, progress=None, analysis_options: dict | None = None,
               upstream_inflow: bool = True, dem_paths: list[str] | None = None, burn_lines: str | None = None,
               burn_where: str | None = None, stage_max_m: float | None = None,
               prepared: PreparedRegion | None = None, population: dict[str, str] | None = None,
               informal: str | None = None, methods: dict[str, str] | None = None) -> dict:
    """Fetch inputs for ``plan`` (see :func:`prepare_region`), run the analysis and write outputs to ``out_dir``.

    Pass ``prepared`` to reuse inputs that were already fetched (e.g. when calibrating).
    """
    t0 = time.time()
    prep = prepared or prepare_region(plan, overrides, accept_placeholders, progress, analysis_options,
                                      upstream_inflow, dem_paths, burn_lines, burn_where, stage_max_m, population,
                                      informal, methods)
    os.makedirs(out_dir, exist_ok=True)
    mg, crs_wkt, context, st = prep.mg, prep.crs_wkt, prep.context, prep.settings
    res = run_analysis(prep.inputs, prep.cfg, prep.catalog, progress)
    res.summary["rain_record"] = _record_spread(res, st)

    # ---- Hotspots for drill-down ------------------------------------------------
    _say(progress, "Ranking hotspots")
    hotspots = _hotspots(res, mg, crs_wkt)

    paths = write_outputs(res, out_dir, context)
    overlay = _overlay(res, mg, out_dir)
    with open(os.path.join(out_dir, "hotspots.json"), "w", encoding="utf-8") as fh:
        json.dump(hotspots, fh, indent=2)
    with open(os.path.join(out_dir, "plan.json"), "w", encoding="utf-8") as fh:
        json.dump({**plan, "resolved_settings": st}, fh, indent=2, default=str)
    _say(progress, f"Done in {time.time() - t0:.0f} s")
    return {"paths": paths, "hotspots": hotspots, "insights": res.insights, "overlay": overlay,
            "summary": {k: res.summary[k] for k in ("site_area_ha", "climate_emergent_flood_ha",
                                                       "detention_central_m3", "detention_upper_m3")}}


def _record_spread(res, settings: dict) -> dict | None:
    """The run's rainfall record, its baseline range, and what that range does to each case (``records.spread``)."""
    key = settings.get("rain_record", {}).get("value")
    if not key:
        return None
    rec = records.record(key)
    a = res.summary["assumptions"]
    fields = ("name", "label", "gwl_c", "rain_tier", "slr_m", "year", "provenance")
    cases = [ClimateCase(**{f: c[f] for f in fields}) for c in a["cases"]]
    return {"key": rec.key, "name": rec.name, "years": rec.years, "source": rec.source,
            "baseline_gwl_c": {"low": rec.low_c, "central": rec.central_c, "high": rec.high_c},
            "baseline_used_c": a["baseline_gwl_c"],
            "cases": records.spread(rec, cases, a["storm_duration_h"], res.stress_test)}


def _population_notes(checks: dict) -> list[str]:
    if not checks:
        return []
    names = ", ".join(f"{k} ({v['site_total']:,} residents in the site)" for k, v in checks.items())
    return [f"People are counted from gridded population ({names}); results are their median. Gridded "
            "population undercounts informal and very dense settlements, and a resident in the flood extent is "
            "exposed, not necessarily displaced. See docs/population.md."]


def _input_notes(dem_paths: list[str] | None, burn_lines: str | None) -> list[str]:
    notes = []
    if dem_paths:
        notes.append("Terrain is a local DEM (" + ", ".join(os.path.basename(p) for p in dem_paths) + ") instead of "
                     "Copernicus; check its licence (FABDEM is non-commercial only).")
    if burn_lines:
        notes.append(f"Mapped channels from {os.path.basename(burn_lines)} are burned into the routing surface so flow "
                     "follows them; depths are still measured on the true terrain. Channels missing from the map are not.")
    return notes


def _inflow_notes(diag: dict | None) -> list[str]:
    if diag is None:
        return ["Upstream inflow was not included: rivers entering from outside the area are treated as starting at "
                "its edge, which understates their floods."]
    if not diag["entries"]:
        return []
    note = (f"{diag['total_inflow_km2']:,.0f} km² of catchment outside the area drains into it at {diag['entries']} "
            f"points (largest {', '.join(f'{a:,.0f}' for a in diag['largest_km2'][:3])} km²), from coarse "
            f"{diag['coarse_cell_m']:,.0f} m routing; its runoff is assumed equal to the entry cell's.")
    if not diag["catchments_closed"]:
        note += f" Some inflowing catchments extend beyond the {diag['buffer_deg']:g}° search box, so their area is understated."
    return [note]


def _hotspots(res, mg, crs_wkt, top: int = HOTSPOT_COUNT) -> list[dict]:
    from rasterio.warp import transform_bounds

    from ..pipeline import basin_sums

    b = res.basins
    nb = int(b.max()) + 1
    flooded = res.role("zoning").flooded
    developed = np.isin(res.inputs.landcover.data, DEVELOPED_CLASSES)
    ha = res.inputs.dem.cell_area / M2_PER_HA
    count = np.bincount(b.ravel(), minlength=nb)
    fl = basin_sums(b, flooded) * ha
    em = basin_sums(b, res.climate_emergent) * ha
    dev = basin_sums(b, flooded & developed) * ha
    rows, cols = np.indices(b.shape)
    rmin = np.full(nb, b.shape[0]); rmax = np.full(nb, -1)  # noqa: E702
    cmin = np.full(nb, b.shape[1]); cmax = np.full(nb, -1)  # noqa: E702
    np.minimum.at(rmin, b.ravel(), rows.ravel()); np.maximum.at(rmax, b.ravel(), rows.ravel())  # noqa: E702
    np.minimum.at(cmin, b.ravel(), cols.ravel()); np.maximum.at(cmax, b.ravel(), cols.ravel())  # noqa: E702
    det = {r["basin"]: r["detention_central_m3"] for r in res.basin_table}

    cand = [i for i in range(1, nb) if fl[i] > 0]
    cand.sort(key=lambda i: (dev[i], em[i], fl[i]), reverse=True)
    out = []
    for i in cand[:top]:
        x0, x1 = mg.west + cmin[i] * mg.cell, mg.west + (cmax[i] + 1) * mg.cell
        y0, y1 = mg.north - (rmax[i] + 1) * mg.cell, mg.north - rmin[i] * mg.cell
        bbox = transform_bounds(crs_wkt, "EPSG:4326", x0, y0, x1, y1, densify_pts=HOTSPOT_DENSIFY_PTS)
        out.append({
            "basin": int(i),
            "bbox": [round(float(v), HOTSPOT_BBOX_DECIMALS) for v in bbox],
            "area_km2": round(float(count[i] * ha / HA_PER_KM2), 2),
            "flooded_zoning_ha": round(float(fl[i]), 1),
            "climate_emergent_ha": round(float(em[i]), 1),
            "developed_flooded_ha": round(float(dev[i]), 1),
            "detention_central_m3": int(det.get(int(i), 0)),
        })
    return out


def _overlay(res, mg, out_dir: str) -> dict | None:
    """Zoning-case flood depth as a Web-Mercator PNG for the map, with its lon/lat bounds."""
    try:
        import matplotlib.pyplot as plt
        from matplotlib.colors import LinearSegmentedColormap
        from rasterio.enums import Resampling
        from rasterio.warp import calculate_default_transform, reproject, transform_bounds
    except ImportError:
        return None
    depth = res.role("zoning").flood_depth.astype(np.float32)
    depth[depth <= FLOOD_MIN_DEPTH_M] = np.nan
    src_crs = res.inputs.dem.crs
    h, w = depth.shape
    scale = min(1.0, OVERLAY_MAX_PX / max(h, w))
    dst_t, dw, dh = calculate_default_transform(src_crs, "EPSG:3857", w, h, *_bounds(mg),
                                                dst_width=max(1, int(w * scale)), dst_height=max(1, int(h * scale)))
    dst = np.full((dh, dw), np.nan, dtype=np.float32)
    reproject(depth, dst, src_transform=mg.transform, src_crs=src_crs, src_nodata=np.nan,
              dst_transform=dst_t, dst_crs="EPSG:3857", dst_nodata=np.nan, resampling=Resampling.max)
    x0, y1 = dst_t.c, dst_t.f
    x1, y0 = x0 + dw * dst_t.a, y1 + dh * dst_t.e
    lonlat = transform_bounds("EPSG:3857", "EPSG:4326", x0, y0, x1, y1)
    cmap = LinearSegmentedColormap.from_list("d", ["#9ec5f4", "#3987e5", "#184f95", "#0d366b"])
    path = os.path.join(out_dir, "overlay_flood.png")
    vmax = max(1.0, float(np.nanpercentile(dst, OVERLAY_VMAX_PERCENTILE))) if np.isfinite(dst).any() else 1.0
    plt.imsave(path, np.ma.masked_invalid(dst), cmap=cmap, vmin=0, vmax=vmax)
    return {"png": "overlay_flood.png", "bbox": [round(v, OVERLAY_BBOX_DECIMALS) for v in lonlat], "vmax_m": round(vmax, 2)}


def _bounds(mg) -> tuple[float, float, float, float]:
    return mg.west, mg.north - mg.shape[0] * mg.cell, mg.west + mg.shape[1] * mg.cell, mg.north
