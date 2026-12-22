"""Write analysis outputs: rasters, GeoJSON, tables, and an HTML/Markdown report."""

from __future__ import annotations

import base64
import csv
import html
import io
import json
import os

import numpy as np

from . import gis, spec, terrain
from .pipeline import ZONES, AnalysisResult
from .raster import write_raster

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.colors import LinearSegmentedColormap

    HAS_MPL = True
except ImportError:  # pragma: no cover - depends on environment
    HAS_MPL = False

# Chart tokens (reference data-viz palette, light surface)
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
SERIES_1 = "#2a78d6"
SEQ_BLUE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
# Map figures sit on a dark hillshade, so their blues run the other way: deeper water and bigger
# channels are lighter, which keeps them readable against the dark ground.
BASEMAP_GRAY = (0.12, 0.40)  # assumption: display choice, grey of fully shaded and fully lit slopes
MAP_DEPTH = ["#256abf", "#3987e5", "#6da7ec", "#9ec5f4", "#cde2fb", "#eef5fe"]
MAP_STREAMS = ["#2f6db8", "#3987e5", "#4f97ea", "#6da7ec", "#86b6f0", "#9ec5f4", "#bcd8f8", "#dcebfc"]
MAP_ZONE = "#6da7ec"
MAP_SEA = "#18222e"  # sea and anything else outside the site

ROLE_LABELS = {
    "baseline": "Present day",
    "stormwater": "Stormwater sizing (central)",
    "zoning": "Flood zoning (upper)",
    "highend": "High-end storyline",
}


def write_outputs(res: AnalysisResult, out_dir: str, context: dict | None = None) -> dict[str, str]:
    """Write all outputs. ``context`` (optional) describes where inputs came from:
    ``{"title", "detail": {...}, "inputs": [{layer, source, licence}], "settings": [...],
    "caveats": [...], "hints": {...}}``; it is rendered in the reports and saved."""
    os.makedirs(out_dir, exist_ok=True)
    rdir = os.path.join(out_dir, "rasters")
    os.makedirs(rdir, exist_ok=True)
    paths: dict[str, str] = {}

    layers = {
        "dem_filled": res.filled.data,
        "slope_pct": res.slope_pct,
        "twi": res.twi,
        "hand_m": res.hand,
        "flow_accumulation_cells": res.acc_cells,
        "streams": res.streams.astype(float),
        "stream_order": res.stream_order.astype(float),
        "basins": res.basins.astype(float),
        "planning_zones": res.zones.astype(float),
        "climate_emergent_flood": res.climate_emergent.astype(float),
        "highend_flood": res.highend_flood.astype(float),
    }
    for r in res.results:
        layers[f"flood_depth_{r.case.name}_{r.landuse}"] = r.flood_depth
        layers[f"riverine_depth_{r.case.name}_{r.landuse}"] = r.riverine_depth
        layers[f"coastal_depth_{r.case.name}_{r.landuse}"] = r.coastal_depth
        layers[f"runoff_mm_{r.case.name}_{r.landuse}"] = r.runoff_mm
        if r.pluvial_depth is not None:
            layers[f"pluvial_depth_{r.case.name}_{r.landuse}"] = r.pluvial_depth
        # categorical, written like the other rasters: float32 codes, nodata outside the site
        layers[f"flood_source_{r.case.name}_{r.landuse}"] = np.where(res.inputs.dem.valid, r.flood_source, np.nan)
    for product, pop in res.inputs.population.items():
        layers[spec.POPULATION_RASTER_PATTERN.format(product=product)] = np.where(res.inputs.dem.valid, pop.data, np.nan)
    for name, data in layers.items():
        paths[name] = write_raster(res.raster(data), os.path.join(rdir, name))
    gis.write_raster_styles({name: paths[name] for name in layers})

    paths["streams_geojson"] = os.path.join(out_dir, "streams.geojson")
    _write_streams(res, paths["streams_geojson"])
    if gis.available():
        paths["gpkg"] = gis.write_geopackage(res, os.path.join(out_dir, gis.GPKG_NAME), (context or {}).get("title"))

    paths["summary"] = os.path.join(out_dir, "summary.json")
    with open(paths["summary"], "w", encoding="utf-8") as fh:
        json.dump({"format_version": spec.FORMAT_VERSION,
                   "summary": res.summary, "insights": res.insights, "basins": res.basin_table,
                   "context": context},
                  fh, indent=2, default=_json_default)

    paths["basins_csv"] = os.path.join(out_dir, "basins.csv")
    _write_csv(paths["basins_csv"], res.basin_table)
    paths["cases_csv"] = os.path.join(out_dir, "cases.csv")
    _write_csv(paths["cases_csv"], res.summary["cases"])
    if res.ensemble:
        paths["ensemble_csv"] = os.path.join(out_dir, "ensemble.csv")
        _write_csv(paths["ensemble_csv"], res.ensemble)
    paths["stress_csv"] = os.path.join(out_dir, "stress_test.csv")
    _write_csv(paths["stress_csv"], [{**s, "cases_near": " ".join(s["cases_near"])} for s in res.stress_test])

    paths["report_md"] = os.path.join(out_dir, "report.md")
    with open(paths["report_md"], "w", encoding="utf-8") as fh:
        fh.write(markdown_report(res, context))

    paths["report_html"] = os.path.join(out_dir, "report.html")
    with open(paths["report_html"], "w", encoding="utf-8") as fh:
        fh.write(html_report(res, context))
    return paths


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    raise TypeError(type(o))


RECORD_HEAD = ["Case", "Rain uplift %: high / central / low baseline",
               "Developed flooded ha: high / central / low baseline"]
RECORD_ENDS = ("high_baseline", "central", "low_baseline")  # definition: the order the spread is shown in


def _record_note(rr: dict) -> str:
    b = rr["baseline_gwl_c"]
    used = "" if rr["baseline_used_c"] == b["central"] else f" This run used {rr['baseline_used_c']:g} °C, set by hand."
    return (f"The design storm comes from {rr['name']} ({rr['years']}), whose years held {b['central']:g} °C of global "
            f"warming (range {b['low']:g}–{b['high']:g} °C across four temperature datasets and the record's possible "
            f"years).{used} A lower baseline leaves more warming to add, so more rain. Each case's uplift at the ends of "
            "the range is read off the stress test (rain only, present-day sea level), with no extra flood runs; "
            "'–' marks an uplift beyond the stress test's range.")


def _record_rows(rr: dict) -> list[list]:
    def three(d: dict) -> str:
        return " / ".join("–" if d[k] is None else f"{d[k]:g}" for k in RECORD_ENDS)
    return [[c["case"], three(c["rain_uplift_pct"]), three(c["developed_flooded_ha"])] for c in rr["cases"]]


def _write_csv(path: str, rows: list[dict]) -> None:
    if not rows:
        open(path, "w").close()
        return
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _write_streams(res: AnalysisResult, path: str) -> None:
    feats = [
        {
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": [[x0, y0], [x1, y1]]},
            "properties": {"upstream_km2": round(a, 4), "strahler": o},
        }
        for x0, y0, x1, y1, a, o in terrain.stream_segments(res.inputs.dem, res.graph, res.streams, res.acc_cells,
                                                            res.stream_order)
    ]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh)


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------

def _hillshade(z: np.ndarray, cellsize: float, azimuth: float = 315, altitude: float = 45) -> np.ndarray:
    z = np.where(np.isnan(z), np.nanmean(z), z)
    dy, dx = np.gradient(z, cellsize)
    slope = np.pi / 2 - np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    az, alt = np.radians(azimuth), np.radians(altitude)
    hs = np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - aspect)
    return np.clip(hs, 0, 1)


MAX_FIG_PX = 900  # limit: figures are block-reduced so their longest side is at most 900 px


def _basemap(ax, hs: np.ndarray, ext) -> None:
    """Dark hillshade over a dark sea; cells outside the site are masked and show the sea colour."""
    lo, hi = BASEMAP_GRAY
    ax.set_facecolor(MAP_SEA)
    ax.imshow(hs, cmap="gray", extent=ext, vmin=-lo / (hi - lo), vmax=(1 - lo) / (hi - lo), interpolation="bilinear")


def _thin(a: np.ndarray, how: str = "max") -> np.ndarray:
    """Block-reduce a grid so its longest side is at most MAX_FIG_PX before plotting."""
    k = int(np.ceil(max(a.shape) / MAX_FIG_PX))
    if k <= 1:
        return a
    nr, nc = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    blocks = a[:nr, :nc].reshape(nr // k, k, nc // k, k).astype(float)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            if how == "max":
                return np.nanmax(blocks, axis=(1, 3))
            return np.nanmean(blocks, axis=(1, 3))


def _style(ax) -> None:
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color(GRID)


def _png(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _figures(res: AnalysisResult) -> dict[str, str]:
    if not HAS_MPL:
        return {}
    dem = res.inputs.dem
    ext = dem.extent
    hs = _thin(_hillshade(res.filled.data, dem.cellsize), "mean")
    hs = np.ma.masked_where(np.isnan(_thin(res.filled.data, "mean")), hs)
    figs: dict[str, str] = {}
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "text.color": INK,
                         "axes.labelcolor": INK_2, "xtick.color": MUTED, "ytick.color": MUTED})

    # Overview: terrain + streams, line width and colour by Strahler order (as in the QGIS style)
    fig, ax = plt.subplots(figsize=(5.2, 5.2), facecolor=SURFACE)
    _basemap(ax, hs, ext)
    if res.sea_mask.any():
        sea = _thin(res.sea_mask, "mean") > 0.5
        ax.imshow(np.ma.masked_where(~sea, sea), extent=ext, interpolation="nearest",
                  cmap=LinearSegmentedColormap.from_list("sea", [MAP_SEA, MAP_SEA]))
    segs = sorted(terrain.stream_segments(dem, res.graph, res.streams, res.acc_cells, res.stream_order),
                  key=lambda sg: sg[5])  # trunk channels drawn last, on top
    if segs:
        idx = [min(sg[5], len(gis.STRAHLER_STYLE)) - 1 for sg in segs]
        ax.add_collection(LineCollection([((x0, y0), (x1, y1)) for x0, y0, x1, y1, *_ in segs],
                                         linewidths=[0.3 + 0.6 * gis.STRAHLER_STYLE[i][0] for i in idx],
                                         colors=[MAP_STREAMS[i] for i in idx],
                                         capstyle="round"))
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    top = int(res.stream_order.max()) if res.stream_order is not None else 0
    ax.set_title(f"Terrain and drainage network (Strahler order 1–{top})", loc="left", fontsize=10)
    _style(ax)
    figs["overview"] = _png(fig)

    # Flood depth small multiples (shared sequential scale)
    roles = [r for r in ("baseline", "stormwater", "zoning", "highend") if r in res.roles]
    depths = [_thin(res.role(r).flood_depth) for r in roles]
    vmax = max(1.0, float(np.nanpercentile(np.concatenate([d[d > 0] for d in depths if (d > 0).any()] or [np.ones(1)]), 98)))
    cmap = LinearSegmentedColormap.from_list("depth", MAP_DEPTH)
    ncols = 2 if len(roles) > 1 else 1
    nrows = -(-len(roles) // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.6 * ncols, 4.6 * nrows), facecolor=SURFACE, squeeze=False)
    axes = axes.ravel()
    for ax in axes[len(roles):]:
        ax.axis("off")
    for ax, role, d in zip(axes, roles, depths):
        r = res.role(role)
        _basemap(ax, hs, ext)
        im = ax.imshow(np.ma.masked_where(d <= 0.05, d), cmap=cmap, vmin=0, vmax=vmax, extent=ext, interpolation="nearest")
        ax.set_title(f"{ROLE_LABELS[role]}\n{r.stats['flooded_land_ha']:g} ha flooded", loc="left", fontsize=9)
        _style(ax)
    cb = fig.colorbar(im, ax=list(axes), shrink=0.5, pad=0.02)
    cb.set_label("Flood depth (m)")
    cb.outline.set_edgecolor(GRID)
    figs["flood"] = _png(fig)

    # Cloudburst ponding (bluespots), today and in the zoning case, on the same scale
    if res.role("baseline").pluvial_depth is not None:
        prs = [r for r in ("baseline", "zoning") if r in res.roles]
        pds = [_thin(res.role(r).pluvial_depth) for r in prs]
        pmax = max(0.5, float(np.nanpercentile(np.concatenate([d[d > 0] for d in pds if (d > 0).any()] or [np.ones(1)]), 98)))
        fig, axes = plt.subplots(1, len(prs), figsize=(4.6 * len(prs), 4.8), facecolor=SURFACE, squeeze=False)
        for ax, role, d in zip(axes.ravel(), prs, pds):
            st = res.role(role).stats
            _basemap(ax, hs, ext)
            im = ax.imshow(np.ma.masked_where(d <= 0.05, d), cmap=cmap, vmin=0, vmax=pmax, extent=ext, interpolation="nearest")
            ax.set_title(f"{ROLE_LABELS[role]}: {st['pluvial_mm']:g} mm\n{st['pluvial_flooded_ha']:g} ha ponded", loc="left", fontsize=9)
            _style(ax)
        cb = fig.colorbar(im, ax=list(axes.ravel()), shrink=0.6, pad=0.02)
        cb.set_label("Ponding depth (m)")
        cb.outline.set_edgecolor(GRID)
        figs["cloudburst"] = _png(fig)

    # Planning zones as small multiples: one hue, one zone per panel
    fig, axes = plt.subplots(2, 3, figsize=(9.3, 6.6), facecolor=SURFACE)
    one = LinearSegmentedColormap.from_list("z", [MAP_ZONE, MAP_ZONE])
    for ax, (code, (name, _, _)) in zip(axes.ravel(), ZONES.items()):
        m = _thin(res.zones == code, "mean") > 0.5
        _basemap(ax, hs, ext)
        ax.imshow(np.ma.masked_where(~m, m), cmap=one, extent=ext, interpolation="nearest", alpha=0.85)
        ax.set_title(f"{code}. {name}\n{res.summary['zones_ha'][name]:g} ha "
                     f"({res.summary['zones_pct'][name]:g}%)", loc="left", fontsize=9)
        _style(ax)
    figs["zones"] = _png(fig)

    # Stress test line
    st = res.stress_test
    if st:
        x = [s["rain_uplift_pct"] for s in st]
        y = [s["developed_flooded_ha"] for s in st]
        fig, ax = plt.subplots(figsize=(6.4, 3.4), facecolor=SURFACE)
        ax.set_facecolor(SURFACE)
        ax.plot(x, y, color=SERIES_1, lw=2, marker="o", ms=5, mec=SURFACE, mew=2)
        top = max(y) if max(y) > 0 else 1
        for c in res.summary["assumptions"]["cases"]:
            if c["gwl_c"] is None:
                continue
            u = c["rain_uplift_pct"]
            if x[0] <= u <= x[-1] * 1.05:
                ax.axvline(u, color=MUTED, lw=1, ls=(0, (3, 3)))
                ax.text(u, top * 1.04, c["name"], rotation=90, va="bottom", ha="center", fontsize=8, color=INK_2)
        ax.set_ylim(0, top * 1.45)
        ax.set_xlabel("Design-rainfall uplift over baseline (%)")
        ax.set_ylabel("Developed land flooded (ha)")
        ax.set_title("Stress test: plan performance vs rainfall uplift", loc="left", fontsize=10)
        ax.grid(axis="y", color=GRID, lw=0.8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(GRID)
        figs["stress"] = _png(fig)

    # Climate-model ensemble: one dot per model, one row per scenario and year (rows separate scenarios,
    # so one colour suffices); the median is a dark tick, present-day flooding a dashed line.
    if res.ensemble:
        groups: dict[tuple[int, str], list[float]] = {}
        for r in res.ensemble:
            groups.setdefault((r["year"], r["scenario"]), []).append(r["developed_flooded_ha"])
        keys = sorted(groups)
        fig, ax = plt.subplots(figsize=(6.4, 0.9 + 0.42 * len(keys)), facecolor=SURFACE)
        ax.set_facecolor(SURFACE)
        for i, k in enumerate(keys):
            v = np.array(groups[k])
            jitter = (np.arange(len(v)) % 5 - 2) * 0.06  # deterministic spread so equal values stay visible
            ax.scatter(v, i + jitter, s=36, color=SERIES_1, alpha=0.75, edgecolors=SURFACE, linewidths=1, zorder=3)
            ax.plot([np.median(v)] * 2, [i - 0.3, i + 0.3], color=INK, lw=2, solid_capstyle="round", zorder=4)
        plan = res.role("zoning").landuse  # the ensemble uses the planned land use, so compare like with like
        base = res.result(f"{res.roles['baseline'].split('/')[0]}/{plan}").stats["developed_flooded_ha"]
        ax.axvline(base, color=MUTED, lw=1, ls=(0, (3, 3)))
        ax.text(base, len(keys) - 0.45, " present climate", color=INK_2, fontsize=8, va="bottom")
        ax.set_yticks(range(len(keys)), [f"{y}  {_scenario_label(sc)}  ({len(groups[(y, sc)])})" for y, sc in keys])
        ax.set_ylim(-0.6, len(keys) - 0.1)
        ax.invert_yaxis()
        ax.set_xlabel("Developed land flooded (ha), planned land use")
        ax.set_title("Climate-model spread: one dot per model, tick = median", loc="left", fontsize=10)
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.tick_params(axis="y", length=0, colors=INK_2)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        figs["ensemble"] = _png(fig)
    return figs


def _scenario_label(scn: str) -> str:
    """ssp245 -> SSP2-4.5; other names unchanged."""
    if len(scn) == 6 and scn.lower().startswith("ssp") and scn[3:].isdigit():
        return f"SSP{scn[3]}-{scn[4]}.{scn[5]}"
    return scn


ENSEMBLE_NOTE = ("Each climate model reaches each warming level in a different year, so each gives its own "
                 "flood result for a target year. Spread here is timing only: rainfall scales from each model's global "
                 "warming level with one rain tier, and regional rainfall differences between models are not included. "
                 "Sea level follows the scenario's AR6 median.")
TIMING_NOTE = ("Year each model first reaches the case's warming level (20-year mean). Models that don't reach it "
               "within the data count as later than every year shown, so percentiles aren't biased by dropping them.")
ENSEMBLE_HEAD = ["Year", "Scenario", "Models", "GWL °C (min–max)", "Δ rain % (median)",
                 "Developed flooded ha: min", "median", "max", "Detention m³ (median)"]


TIMING_HEAD = ["Case", "GWL °C", "Scenario", "Reached by end of data", "10th percentile", "Median", "90th percentile"]


def _timing_rows(res: AnalysisResult) -> list[list]:
    ens = res.summary.get("ensemble") or {}
    yr = lambda y, t: y if y is not None else f"after {t['data_until']}"  # noqa: E731
    return [[t["case"], t["gwl_c"], _scenario_label(t["scenario"]), f"{t['reached']}/{t['models']}",
             yr(t["p10"], t), yr(t["median"], t), yr(t["p90"], t)] for t in ens.get("timing", [])]


def _ensemble_md(res: AnalysisResult) -> list[str]:
    ens = res.summary["ensemble"]
    out = ["", "## Climate-model ensemble", "", ENSEMBLE_NOTE, *[f"\n{n}" for n in ens.get("notes", [])]]
    if res.ensemble:
        out += ["", _md_table(ENSEMBLE_HEAD, _ensemble_rows(res))]
    if ens.get("timing"):
        out += ["", "### When each case's warming level arrives", "", TIMING_NOTE, "", _md_table(TIMING_HEAD, _timing_rows(res))]
    return out


def _ensemble_rows(res: AnalysisResult) -> list[list]:
    ens = res.summary.get("ensemble")
    if not ens:
        return []
    return [[e["year"], _scenario_label(e["scenario"]), f"{e['models']}/{e['models_in_scenario']}",
             f"{e['gwl_c']['min']:g}–{e['gwl_c']['max']:g}",
             e["rain_uplift_pct"]["median"], e["developed_flooded_ha"]["min"], e["developed_flooded_ha"]["median"],
             e["developed_flooded_ha"]["max"], f"{e['detention_m3']['median']:,.0f}"] for e in ens["spread"]]


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

def _case_rows(res: AnalysisResult) -> list[list]:
    rows = []
    for s in res.summary["cases"]:
        rows.append([s["label"], s["landuse"], s["gwl_c"], s["rain_tier"], s["precip_mm"],
                     f"{s['precip_change_pct']:+g}%", s["sea_level_rise_m"], f"{s['runoff_volume_m3']:,}",
                     s["flooded_land_ha"], s["developed_flooded_ha"]])
    return rows


CASE_HEAD = ["Case", "Land use", "GWL °C", "Rain tier", "Storm mm", "Δ rain", "SLR m",
             "Runoff m³", "Flooded ha", "Developed flooded ha"]
BASIN_HEAD = ["Basin", "Area ha", "Imperv. now %", "Imperv. plan %", "Detention central m³",
              "Detention upper m³", "GI central–upper ha", "GI opportunity ha", "Flooded now %", "Flooded zoning %"]


PEOPLE_HEAD = ["Case", "Land use", "Residents flooded (median)", "Range across products", "Riverine", "Coastal",
               "Coastal, also riverine", "In ≥ 0.5 m (indicative)", "In very dense cells"]
PEOPLE_NOTE = ("Residents living in the modelled 100-year flood extent, from gridded population: this is exposure, not "
               "displacement, and it ignores defences, pumps and evacuation. Gridded population undercounts informal and "
               "very dense settlements, which often lie in the most flood-prone places, so treat the numbers as a floor "
               "and read the range across products, not a single value. Depths are not validated, so the ≥ 0.5 m column "
               "is indicative only. Riverine and coastal flooding overlap where both reach: 'Coastal, also riverine' "
               "counts the residents in both, so the riverine and coastal columns are not to be added. See "
               "docs/population.md.")


def _people_rows(res: AnalysisResult) -> list[list]:
    n = lambda v: f"{v:,}"  # noqa: E731
    return [[c["label"], c["landuse"], n(c["people_flooded"]),
             f"{n(c['people_flooded_low'])}–{n(c['people_flooded_high'])}", n(c["people_riverine"]),
             n(c["people_coastal"]), n(c["people_coastal_and_riverine"]), n(c["people_deep"]),
             n(c["people_dense_flooded"])]
            for c in res.summary["cases"]]


CLOUD_HEAD = ["Case", "Land use", "Storm mm", "Ponded ha", "Held in hollows m³", "Spilled out m³",
              "Developed land ponded ha", "Residents ponded"]


def _cloud_note(res: AnalysisResult) -> str:
    c = res.summary["cloudburst"]
    return (f"A {c['storm_mm']:g} mm, {c['duration_h']:g}-hour storm (uplifted for each case at the "
            f"{c['duration_h']:g}-hour rate), minus {c['drainage_mm']:g} mm carried by drains on developed land, is run off "
            f"the land and filled into {c['bluespots']:,} hollows (bluespots at least "
            f"{c['bluespot_min_depth_m']:g} m deep, {c['bluespot_area_ha']:,.0f} ha, holding {c['capacity_m3']:,} m³ when "
            "full); overflow spills downhill to the next hollow. This is a screening of where water collects, not a "
            "simulation of flow or timing, and it is kept apart from the river and sea flooding above.")


def _cloud_rows(res: AnalysisResult) -> list[list]:
    n = lambda v: "–" if v is None else f"{v:,}"  # noqa: E731
    return [[c["label"], c["landuse"], c["pluvial_mm"], c["pluvial_flooded_ha"], n(c["pluvial_stored_m3"]),
             n(c["pluvial_spilled_m3"]), c["developed_pluvial_ha"], n(c["people_pluvial"])] for c in res.summary["cases"]]


def _people_zone_rows(res: AnalysisResult) -> list[list]:
    pop = res.summary["population"]
    return [[name, f"{pop['zones'][name]:,}"] for name, _, _ in ZONES.values()]


def _people_intro(res: AnalysisResult) -> str:
    pop = res.summary["population"]
    totals = ", ".join(f"{k} {v:,}" for k, v in pop["total"].items())
    lo, hi = pop["dense_uplift"]
    sb, sz = pop["sensitivity"]["baseline"], pop["sensitivity"]["zoning"]
    text = (f"Population maps: {totals} residents in the site; each figure below is the median across them. Very "
            f"dense areas have at least {pop['dense_people_km2']:,.0f} residents per km² over {pop['dense_block_m']:g} m "
            f"blocks; they hold {pop['dense_share_of_flooded_pct']:g}% of the residents flooded in the zoning case. "
            f"Sensitivity: field counts in mapped slums run about {lo:g}–{hi:g} times the gridded maps (Thomson et al. "
            f"2021), so if very dense areas are undercounted that much, exposure would be {sb[0]:,}–{sb[1]:,} today and "
            f"{sz[0]:,}–{sz[1]:,} in the zoning case.")
    inf = pop.get("informal")
    if inf:
        b, z = inf["by_role"]["baseline"], inf["by_role"]["zoning"]
        text += (f" Mapped informal settlements: {inf['area_ha']:,.0f} ha, of which {b['flooded_ha']:,.0f} ha floods "
                 f"today and {z['flooded_ha']:,.0f} ha in the zoning case; the population maps put "
                 f"{b['people_flooded_grid']:,} residents in the flooded part today")
        if "people_flooded_community" in b:
            text += (f", the community counts {b['people_flooded_community']:,} (of {inf['people_community']:,} "
                     f"counted in all mapped settlements, against {inf['people_grid']:,} on the population maps)")
        text += "."
    return text


def _basin_rows(res: AnalysisResult, n: int = 12) -> list[list]:
    return [[b["basin"], b["area_ha"], b["impervious_existing_pct"], b["impervious_plan_pct"],
             f"{b['detention_central_m3']:,}", f"{b['detention_upper_m3']:,}",
             f"{b['gi_footprint_central_ha']:g}–{b['gi_footprint_upper_ha']:g}", b["gi_opportunity_ha"],
             b["flooded_baseline_pct"], b["flooded_zoning_pct"]] for b in res.basin_table[:n]]


def _md_table(head: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def markdown_report(res: AnalysisResult, context: dict | None = None) -> str:
    s = res.summary
    a = s["assumptions"]
    lines = [
        "# Climate-forward hydrology screening",
        "",
        f"Site: {s['site_area_ha']:g} ha at {s['cellsize_m']:g} m cells; elevation "
        f"{s['elevation_range_m'][0]:g}–{s['elevation_range_m'][1]:g} m.",
        "",
        "## Insights",
        "",
    ]
    lines += [f"- **[{i['level'].upper()}] {i['title']}**: {i['detail']}" for i in res.insights]
    lines += ["", "## Climate cases", "", _md_table(CASE_HEAD, _case_rows(res)), "",
              *(["## People in the flood extent", "", PEOPLE_NOTE, "", _people_intro(res), "",
                 _md_table(PEOPLE_HEAD, _people_rows(res)), "",
                 _md_table(["Planning zone (zoning case)", "Residents"], _people_zone_rows(res)), ""]
                if s.get("population") else []),
              *(["## Cloudburst ponding", "", _cloud_note(res), "", _md_table(CLOUD_HEAD, _cloud_rows(res)), ""]
                if s.get("cloudburst") else []),
              "## Planning zones (zoning case)", "",
              _md_table(["Zone", "Guidance", "ha", "%"],
                        [[n, g, s["zones_ha"][n], s["zones_pct"][n]] for n, g, _ in ZONES.values()]),
              "", "## Stormwater by basin (largest storage need first)", "",
              _md_table(BASIN_HEAD, _basin_rows(res)), "",
              "## Stress test", "",
              _md_table(["Rain uplift %", "Runoff m³", "Detention m³", "Flooded ha", "Developed flooded ha", "Cases nearby"],
                        [[t["rain_uplift_pct"], f"{t['runoff_volume_m3']:,}", f"{t['detention_needed_m3']:,}",
                          t["flooded_land_ha"], t["developed_flooded_ha"], ", ".join(t["cases_near"])]
                         for t in res.stress_test]),
              *(["", "### The rainfall record's baseline", "", _record_note(s["rain_record"]), "",
                 _md_table(RECORD_HEAD, _record_rows(s["rain_record"]))] if s.get("rain_record") else []),
              *(_ensemble_md(res) if s.get("ensemble") else []),
              "", "## Assumptions and provenance", "",
              f"- Baseline record represents **+{a['baseline_gwl_c']:g} °C**; storm {a['storm_mm']:g} mm over "
              f"{a['storm_duration_h']:g} h; uplift {a['uplift_convention']}.",
              ]
    for t, v in a["rain_tiers"].items():
        lines.append(f"- Rain tier **{t}**: {v['rate_at_duration_pct_per_c']:g} %/°C at this duration. {v['provenance']}.")
    for c in a["cases"]:
        lines.append(f"- Case **{c['name']}**: {c['provenance']}.")
    if context:
        lines += ["", "## Data sources and level of detail", ""]
        d = context.get("detail", {})
        if d:
            lines.append(f"- Detail: **{d.get('tier_label', d.get('tier'))}** at {d.get('cell_m')} m cells ({d.get('reason', '')}).")
        lines += [f"- {i['layer']}: {i['source']}" + (f" ({i['licence']})" if i.get("licence") else "")
                  for i in context.get("inputs", [])]
        lines += ["", _md_table(["Setting", "Value", "Status", "Source"],
                                [[st["label"], f"{st['value']} {st['unit']}".strip(), st["status"], st["source"]]
                                 for st in context.get("settings", [])])]
        lines += [""] + [f"- {c}" for c in context.get("caveats", [])]
    lines += ["", LIMITATIONS, ""]
    return "\n".join(lines)


LIMITATIONS = (
    "**Limitations.** This is a planning screen, not a design model. Riverine extents use HAND with a "
    "hydraulic-geometry stage and must be calibrated against a known flood (e.g. effective FEMA 1%-AEP "
    "stage); coastal extents are connected bathtub fills without wave action or defences; runoff is "
    "event-volume SCS-CN without routing or timing. Built-in sea-level and pathway values are AR6 global "
    "means, some from prior knowledge - replace with regional, vertical-land-motion-inclusive curves. "
    "Results are aggregated to basins because a fine grid does not imply precise climate information."
)


def _html_table(head: list[str], rows: list[list]) -> str:
    th = "".join(f"<th>{html.escape(h)}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def _context_html(context: dict | None) -> str:
    if not context:
        return ""
    d = context.get("detail", {})
    parts = ["<h2>Data sources and level of detail</h2>"]
    if d:
        parts.append(f'<p class="note"><strong>{html.escape(str(d.get("tier_label", d.get("tier"))))}</strong> at '
                     f'{html.escape(str(d.get("cell_m")))} m cells. {html.escape(str(d.get("reason", "")))}</p>')
    rows = [[i["layer"], i["source"], i.get("licence", "")] for i in context.get("inputs", [])]
    if rows:
        parts.append(_html_table(["Layer", "Source", "Licence"], rows))
    st = [[x["label"], f"{x['value']} {x['unit']}".strip(), x["status"], x["source"]] for x in context.get("settings", [])]
    if st:
        parts.append(_html_table(["Setting", "Value", "Status", "Source"], st))
    cav = "".join(f"<li>{html.escape(c)}</li>" for c in context.get("caveats", []))
    if cav:
        parts.append(f'<ul class="note">{cav}</ul>')
    hints = "".join(f"<li><strong>{html.escape(k)}</strong>: {html.escape(v)}</li>"
                    for k, v in context.get("hints", {}).items())
    if hints:
        parts.append(f'<p class="note">Better local data to swap in:</p><ul class="note">{hints}</ul>')
    return "".join(parts)


def html_report(res: AnalysisResult, context: dict | None = None) -> str:
    s = res.summary
    figs = _figures(res)
    img = lambda k, alt: (f'<figure><img alt="{html.escape(alt)}" src="data:image/png;base64,{figs[k]}"></figure>'  # noqa: E731
                          if k in figs else "")
    icon = {"critical": "▲", "warning": "●", "info": "■"}
    insights = "".join(
        f'<li class="{i["level"]}"><span class="tag">{icon[i["level"]]} {i["level"]}</span>'
        f'<strong>{html.escape(i["title"])}</strong><p>{html.escape(i["detail"])}</p></li>'
        for i in res.insights
    )
    a = s["assumptions"]
    prov = "".join(
        f"<li><strong>{html.escape(t)}</strong> rain tier: {v['rate_at_duration_pct_per_c']:g} %/°C at "
        f"{a['storm_duration_h']:g} h. {html.escape(v['provenance'])}.</li>" for t, v in a["rain_tiers"].items()
    ) + "".join(f"<li><strong>{html.escape(c['name'])}</strong>: {html.escape(c['provenance'])}.</li>" for c in a["cases"])
    zones_rows = [[n, g, s["zones_ha"][n], s["zones_pct"][n]] for n, g, _ in ZONES.values()]
    cloud_html = "" if not s.get("cloudburst") else (
        f'<h2>Cloudburst ponding</h2><p class="note">{html.escape(_cloud_note(res))}</p>'
        f"{img('cloudburst', 'Cloudburst ponding depth today and in the zoning case')}{_html_table(CLOUD_HEAD, _cloud_rows(res))}")
    people_html = "" if not s.get("population") else (
        f'<h2>People in the flood extent</h2><p class="note">{html.escape(PEOPLE_NOTE)}</p>'
        f'<p class="note">{html.escape(_people_intro(res))}</p>{_html_table(PEOPLE_HEAD, _people_rows(res))}'
        f"{_html_table(['Planning zone (zoning case)', 'Residents'], _people_zone_rows(res))}")
    ens = res.summary.get("ensemble")
    ensemble_html = "" if not ens else (
        f'<h2>Climate-model ensemble</h2><p class="note">{html.escape(ENSEMBLE_NOTE)}</p>'
        + "".join(f'<p class="note">{html.escape(n)}</p>' for n in ens.get("notes", []))
        + (f"{img('ensemble', 'Developed land flooded for each climate model, by scenario and year')}"
           f"{_html_table(ENSEMBLE_HEAD, _ensemble_rows(res))}" if res.ensemble else "")
        + (f'<h3>When each case\'s warming level arrives</h3><p class="note">{html.escape(TIMING_NOTE)}</p>'
           f"{_html_table(TIMING_HEAD, _timing_rows(res))}" if ens.get("timing") else ""))
    rr = res.summary.get("rain_record")
    record_html = "" if not rr else (f"<h3>The rainfall record's baseline</h3><p class=\"note\">{html.escape(_record_note(rr))}</p>"
                                     f"{_html_table(RECORD_HEAD, _record_rows(rr))}")
    stress_rows = [[t["rain_uplift_pct"], f"{t['runoff_volume_m3']:,}", f"{t['detention_needed_m3']:,}",
                    t["flooded_land_ha"], t["developed_flooded_ha"], ", ".join(t["cases_near"])] for t in res.stress_test]
    stats = [
        ("Site area", f"{s['site_area_ha']:g} ha"),
        ("Climate-emergent flood", f"{s['climate_emergent_flood_ha']:g} ha"),
        ("Storage need", f"{s['detention_central_m3']:,}–{s['detention_upper_m3']:,} m³"),
        ("Preferred development", f"{s['zones_pct'][ZONES[6][0]]:g}%"),
    ]
    tiles = "".join(f'<div class="tile"><span>{html.escape(k)}</span><b>{html.escape(v)}</b></div>' for k, v in stats)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hydrology screening report</title>
<style>
:root {{ --bg:#f9f9f7; --surface:#fcfcfb; --ink:#0b0b0b; --ink2:#52514e; --muted:#898781; --line:#e1e0d9;
  --critical:#d03b3b; --warning:#b97800; --info:#2a78d6; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#0d0d0d; --surface:#1a1a19;
  --ink:#f0efec; --ink2:#c3c2b7; --line:#2c2c2a; --warning:#fab219; --info:#3987e5; --critical:#e66767; color-scheme: dark; }} }}
:root[data-theme="dark"] {{ --bg:#0d0d0d; --surface:#1a1a19; --ink:#f0efec; --ink2:#c3c2b7; --line:#2c2c2a;
  --warning:#fab219; --info:#3987e5; --critical:#e66767; color-scheme: dark; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; }}
main {{ max-width:1080px; margin:0 auto; padding:24px 16px 64px; }}
h1 {{ font-size:26px; margin:0 0 4px; }} h2 {{ font-size:18px; margin:36px 0 10px; }}
.sub {{ color:var(--ink2); margin:0 0 20px; }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; }}
.tile {{ background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:12px 14px; }}
.tile span {{ display:block; color:var(--ink2); font-size:13px; }} .tile b {{ font-size:22px; font-weight:600; }}
ul.ins {{ list-style:none; padding:0; margin:0; display:grid; gap:10px; }}
ul.ins li {{ background:var(--surface); border:1px solid var(--line); border-left:4px solid var(--info);
  border-radius:8px; padding:10px 14px; }}
ul.ins li.critical {{ border-left-color:var(--critical); }} ul.ins li.warning {{ border-left-color:var(--warning); }}
ul.ins p {{ margin:4px 0 0; color:var(--ink2); }}
.tag {{ text-transform:uppercase; font-size:11px; letter-spacing:.05em; color:var(--ink2); margin-right:8px; }}
figure {{ margin:0; background:#fcfcfb; border:1px solid var(--line); border-radius:10px; padding:8px; overflow:hidden; }}
figure img {{ max-width:100%; height:auto; display:block; margin:0 auto; }}
.tw {{ overflow-x:auto; border:1px solid var(--line); border-radius:8px; background:var(--surface); }}
table {{ border-collapse:collapse; width:100%; font-size:13px; font-variant-numeric:tabular-nums; }}
th, td {{ text-align:left; padding:6px 10px; border-bottom:1px solid var(--line); white-space:nowrap; }}
th {{ color:var(--ink2); font-weight:600; }}
.note {{ color:var(--ink2); font-size:14px; }}
</style></head>
<body><main>
<h1>Climate-forward hydrology screening{(': ' + html.escape(context['title'])) if context and context.get('title') else ''}</h1>
<p class="sub">{s['site_area_ha']:g} ha site · {s['cellsize_m']:g} m grid · baseline rainfall record at
+{a['baseline_gwl_c']:g} °C · {a['storm_mm']:g} mm / {a['storm_duration_h']:g} h design storm</p>
<div class="tiles">{tiles}</div>
<h2>Insights</h2><ul class="ins">{insights}</ul>
<h2>Terrain and drainage</h2>{img('overview', 'Hillshaded terrain with the extracted stream network')}
<h2>Flood hazard by planning role</h2>
<p class="note">Stormwater infrastructure is sized to the central case, flood zones are drawn from the upper case, and critical facilities are kept out of the high-end footprint.</p>
{img('flood', 'Flood depth maps for each planning role on a shared scale')}
{_html_table(CASE_HEAD, _case_rows(res))}
{cloud_html}
{people_html}
<h2>Planning zones</h2>{img('zones', 'One map panel per planning zone')}
{_html_table(['Zone', 'Guidance', 'ha', '%'], zones_rows)}
<h2>Stress test</h2>
<p class="note">Rainfall uplift is swept independently of any scenario to find where the plan begins to fail; dashed lines show where each climate case falls.</p>
{img('stress', 'Developed land flooded versus design-rainfall uplift')}
{_html_table(['Rain uplift %', 'Runoff m³', 'Detention m³', 'Flooded ha', 'Developed flooded ha', 'Cases nearby'], stress_rows)}
{record_html}
{ensemble_html}
<h2>Stormwater by basin</h2>{_html_table(BASIN_HEAD, _basin_rows(res))}
{_context_html(context)}
<h2>Assumptions and provenance</h2><ul class="note">{prov}</ul>
<p class="note">{html.escape(LIMITATIONS.replace('**', ''))}</p>
</main></body></html>
"""
