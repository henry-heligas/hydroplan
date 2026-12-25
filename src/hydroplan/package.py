"""Build a GIS handoff package for a study: ``hydroplan package CONFIG --out DIR``.

A package is one folder that a GIS user can open without knowing hydroplan:

* ``<site>.gpkg`` in a standard projected CRS (e.g. the site's UTM zone):
  result layers, key result rasters, validation layers (agreement rasters,
  scored observation points and waterways), reference layers used for
  validation, the run's tables, and two catalogue tables:
  ``layer_catalog`` (every layer with its description, source, licence and
  caveat) and ``handoff_meta`` (settings, scores, caveats).
* ``rasters/``: every run raster as a GeoTIFF in the same CRS, with QGIS styles.
* ``<site>.qgz``: a QGIS project of the package, its layers grouped and styled over a quiet ground, with every
  layer's credit in its metadata and on the map (:mod:`hydroplan.qgis`). The same project is stored in the
  GeoPackage, so the GeoPackage alone opens as the map.
* ``README.md``: contents, CRS, settings, validation, caveats, licences and credits.
* ``report.html`` and the run's CSV tables.
* ``recipes/``: how each input file was made, to make it again from its source (config ``"recipes"``).

``run`` is a run folder, or a run's GeoPackage alone (a frozen copy a study keeps): then the package holds the
result layers and the references only, and the config names the run's ``summary`` and its ``bbox``.

A reference whose licence doesn't allow passing it on is marked
``"redistribute": false`` with a ``"url"``: it is left out and listed in the
README with where to get it. Comparisons named in ``"scores_only"`` keep their
scores but lose their maps, points and lines, which would reproduce it.

The config is a JSON file; see ``handoff/configs/*.json`` and ``docs/handoff.md``.
"""

from __future__ import annotations

import csv
import glob
import json
import os
import shutil
import sqlite3
from datetime import datetime, timezone

import numpy as np

from . import __version__, qgis, spec
from .gis import (
    VECTOR_STYLES,
    basemap_styles,
    channel_style,
    raster_style,
    strahler_channel_style,
    water_labels,
    write_gpkg_styles,
)

RESULT_LAYERS = {
    "planning_zones": "Planning zones under the zoning case (code 1-6; see docs/output-format.md)",
    "flood_extents": "Flood extents by planning role, plus climate-emergent flooding",
    "flood_sources": "Where each case's flooding comes from: the sea only, rivers only, both or rain ponding only",
    "basins": "Basins with the stormwater table (runoff, detention, green-infrastructure footprint)",
    "streams": "Drainage network, two-point segments with upstream area and Strahler order",
}
# rasters stored inside the GeoPackage (the full set is in rasters/)
GPKG_RASTERS = {
    "planning_zones": ("Planning zone code (0 = outside the site)", "uint8", "nearest"),
    "stream_order": ("Strahler stream order (0 = not a stream)", "uint8", "nearest"),
    "hand_m": ("Height above nearest drainage, m", "float32", "bilinear"),
    "climate_emergent_flood": ("1 = dry today, flooded in the zoning case", "uint8", "nearest"),
}
ROLE_TEXT = {"baseline": "present day", "stormwater": "stormwater-sizing case", "zoning": "flood-zoning case",
             "highend": "high-end storyline"}


# ---------------------------------------------------------------------------
# Writing helpers
# ---------------------------------------------------------------------------

# The licence column of the run's own layers points to the README, which states the study's licence (config "study_licence").
RUN_LAYER_LICENCE = "This study (see README)"
SOURCES_GROUP = "Where the flooding comes from"  # the map's group of flood_sources, one layer per case
# assumption: 21 points along each edge when a lon/lat box is reprojected, so its curved edges are covered (the default
# of rasterio's transform_bounds)
DENSIFY_POINTS = 21
POINT_TYPE_IDS = frozenset({0, 4})  # definition: shapely's geometry type ids of Point and MultiPoint
LINE_TYPE_IDS = frozenset({1, 5})  # definition: shapely's geometry type ids of LineString and MultiLineString
UINT8_NODATA = 255  # definition: the nodata value given to integer rasters, the largest 8-bit value
UINT8_MAX_VALUE = 254  # definition: the largest data value of integer rasters, one below UINT8_NODATA


def _to_epsg_vector(src: str, gpkg: str, layer_out: str, epsg: int, bbox4326=None, layer: str | None = None,
                    where: str | None = None, columns: list[str] | None = None) -> int:
    """Copy a vector layer into ``gpkg`` reprojected to ``epsg``; clipped to ``bbox4326`` (lon/lat) if given."""
    import pyogrio
    import pyogrio.raw
    import shapely
    from rasterio.warp import transform_bounds, transform_geom

    info = pyogrio.read_info(src, layer=layer)
    src_crs = info["crs"] or "EPSG:4326"
    read_bbox = transform_bounds("EPSG:4326", src_crs, *bbox4326, densify_pts=DENSIFY_POINTS) if bbox4326 else None
    meta, _, wkb, data = pyogrio.raw.read(src, layer=layer, where=where, columns=columns, bbox=read_bbox)
    geoms = shapely.from_wkb(list(wkb))
    if read_bbox is not None:  # fast rectangle clip; province-wide polygons would otherwise be copied whole
        geoms = shapely.clip_by_rect(geoms, *read_bbox)
    keep = [i for i, g in enumerate(geoms) if g is not None and not g.is_empty]
    if not keep:
        return 0
    mapped = transform_geom(src_crs, f"EPSG:{epsg}", [shapely.geometry.mapping(geoms[i]) for i in keep])
    out = np.array([shapely.to_wkb(shapely.geometry.shape(m)) for m in mapped], dtype=object)
    gtypes = {shapely.get_type_id(geoms[i]) for i in keep}
    gtype = ("MultiPoint" if gtypes <= POINT_TYPE_IDS else "MultiLineString" if gtypes <= LINE_TYPE_IDS else "MultiPolygon")
    fields = [f for f in meta["fields"]]
    cols = [np.asarray(d)[keep] for d in data]
    pyogrio.raw.write(gpkg, out, cols, fields, layer=layer_out, driver="GPKG", geometry_type=gtype,
                      promote_to_multi=True, crs=f"EPSG:{epsg}")
    return len(keep)


def _reproject_raster(src_path: str, epsg: int, resampling: str, dtype: str | None = None, bbox4326=None):
    """(array, profile) of ``src_path`` reprojected to ``epsg`` at its own resolution, optionally clipped."""
    import rasterio
    from rasterio.warp import Resampling, calculate_default_transform, reproject, transform_bounds
    from rasterio.windows import from_bounds

    with rasterio.open(src_path) as src:
        dst_crs = f"EPSG:{epsg}"
        src_t, bounds, width, height = src.transform, tuple(src.bounds), src.width, src.height
        window = None
        if bbox4326 is not None:
            bounds = transform_bounds("EPSG:4326", src.crs, *bbox4326, densify_pts=DENSIFY_POINTS)
            window = from_bounds(*bounds, src.transform).round_offsets().round_lengths()
            src_t, width, height = src.window_transform(window), int(window.width), int(window.height)
        # Keep a projected raster's cell size; let GDAL pick the metric size for a lon/lat one.
        res = {} if src.crs.is_geographic else {"resolution": src.res[0]}
        t, w, h = calculate_default_transform(src.crs, dst_crs, width, height, *bounds, **res)
        dt = dtype or src.dtypes[0]
        nodata = src.nodata if dt.startswith("float") else (UINT8_NODATA if src.nodata is None or src.nodata < 0 else src.nodata)
        out = np.full((h, w), nodata if nodata is not None else 0, dtype=dt)
        # boundless keeps the grid aligned where the clip runs past the source (see fetch_reference_data.clip)
        data = src.read(1, window=window, boundless=window is not None,
                        fill_value=src.nodata if src.nodata is not None else 0)
        if not dt.startswith("float"):
            data = np.where(data == src.nodata, nodata, np.clip(np.nan_to_num(data), 0, UINT8_MAX_VALUE)).astype(dt) \
                if src.nodata is not None else np.clip(np.nan_to_num(data), 0, UINT8_MAX_VALUE).astype(dt)
        reproject(data, out, src_transform=src_t, src_crs=src.crs, src_nodata=nodata if not dt.startswith("float") else src.nodata,
                  dst_transform=t, dst_crs=dst_crs, dst_nodata=nodata, resampling=getattr(Resampling, resampling))
        prof = {"driver": "GTiff", "width": w, "height": h, "count": 1, "dtype": dt, "crs": dst_crs, "transform": t,
                "nodata": nodata, "compress": "deflate", "tiled": True}
    return out, prof


def _write_gpkg_raster(gpkg: str, table: str, data: np.ndarray, prof: dict, description: str) -> None:
    import rasterio

    opts = {"RASTER_TABLE": table, "APPEND_SUBDATASET": "YES", "RASTER_DESCRIPTION": description}
    if data.dtype.kind == "f":
        opts["TILE_FORMAT"] = "TIFF"  # float rasters need TIFF tiles in GeoPackage
    with rasterio.open(gpkg, "w", driver="GPKG", width=prof["width"], height=prof["height"], count=1,
                       dtype=str(data.dtype), crs=prof["crs"], transform=prof["transform"], nodata=prof["nodata"],
                       **opts) as dst:
        dst.write(data, 1)


def _write_table(gpkg: str, table: str, rows: list[dict], description: str = "") -> None:
    """A plain attribute table registered in gpkg_contents (QGIS and GDAL list it as a layer)."""
    if not rows:
        return
    cols = list(dict.fromkeys(k for r in rows for k in r))
    types = {c: _sql_type([r.get(c) for r in rows]) for c in cols}  # typed columns, so GDAL reads them cleanly
    con = sqlite3.connect(gpkg)
    try:
        con.execute(f'DROP TABLE IF EXISTS "{table}"')
        con.execute(f'CREATE TABLE "{table}" (fid INTEGER PRIMARY KEY AUTOINCREMENT, '
                    + ", ".join(f'"{c}" {types[c]}' for c in cols) + ")")
        con.executemany(f'INSERT INTO "{table}" (' + ", ".join(f'"{c}"' for c in cols) + ") VALUES ("
                        + ", ".join("?" for _ in cols) + ")",
                        [[_sql(r.get(c)) for c in cols] for r in rows])
        con.execute("DELETE FROM gpkg_contents WHERE table_name = ?", (table,))
        con.execute("INSERT INTO gpkg_contents (table_name, data_type, identifier, description, last_change) "
                    "VALUES (?, 'attributes', ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))", (table, table, description))
        con.commit()
    finally:
        con.close()


def _sql_type(values: list) -> str:
    """INTEGER, REAL or TEXT for a column, from its non-empty values (CSV numbers arrive as text)."""
    vals = [v for v in values if v not in (None, "")]
    def is_num(v, kind):
        try:
            return kind(v) == kind(v) and (kind is float or float(v).is_integer())
        except (TypeError, ValueError):
            return False
    if vals and all(not isinstance(v, bool) and is_num(v, int) and "." not in str(v) for v in vals):
        return "INTEGER"
    if vals and all(not isinstance(v, (list, dict, bool)) and is_num(v, float) for v in vals):
        return "REAL"
    return "TEXT"


def _sql(v):
    if isinstance(v, (list, dict)):
        return json.dumps(v)
    if isinstance(v, (np.integer, np.floating)):
        return v.item()
    return v


def _read_csv(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------
# Validation results
# ---------------------------------------------------------------------------

def _validation_rows(run: str, notes: dict) -> list[dict]:
    """One row per comparison in ``<run>/compare``: scores and a description."""
    rows = []
    for mpath in sorted(glob.glob(os.path.join(run, "compare", "*", "metrics.json"))):
        name = os.path.basename(os.path.dirname(mpath))
        with open(mpath, encoding="utf-8") as fh:
            m = json.load(fh)
        base = {"comparison": name, "description": notes.get(name, m.get("description", ""))}
        if "cases" in m:
            for key, sc in m["cases"].items():
                rows.append({**base, "kind": "extent", "case": key, "component": m.get("component"),
                             "comparison_cell_m": m.get("comparison_cell_m"), "focus_km": m.get("focus_km"),
                             "hit_rate": sc["hit_rate"], "false_alarm_ratio": sc["false_alarm_ratio"],
                             "csi": sc["critical_success_index"], "bias": sc["bias"],
                             "run_ha": sc["run_ha"], "reference_ha": sc["reference_ha"]})
        elif "buffers" in m:
            for b, sc in m["buffers"].items():
                rows.append({**base, "kind": f"points within {b}", "case": m["case"], "hit_rate": sc["hit_rate"],
                             "chance": sc["chance"], "skill": sc["skill"], "observations": m["observations"]})
        elif "overall" in m:
            o = m["overall"]
            rows.append({**base, "kind": "network", "case": m["case"], "length_km": o["length_km"],
                         "channel_nearby_pct": o["captured_pct"], "flooded_alongside_pct": o["flooded_pct"]})
    return rows


# ---------------------------------------------------------------------------
# Package
# ---------------------------------------------------------------------------

def _summary(config: dict, folder: str | None) -> dict:
    path = config.get("summary") or os.path.join(folder, "summary.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _bbox(config: dict, folder: str | None) -> tuple:
    if config.get("bbox"):
        return tuple(config["bbox"])
    plan = os.path.join(folder, "plan.json") if folder else ""
    if not plan or not os.path.exists(plan):
        raise ValueError("the config needs a lon/lat \"bbox\" when the run has no plan.json")
    with open(plan, encoding="utf-8") as fh:
        return tuple(json.load(fh)["aoi"]["bbox"])


def build_package(config: dict, out_dir: str, progress=None) -> dict:
    import pyogrio
    import rasterio

    say = progress or (lambda m: None)
    run, site, epsg = config["run"], config["site"], int(config["epsg"])
    # A run is its folder, or its GeoPackage alone (a frozen copy a study keeps, with the run's summary beside it).
    folder = None if run.lower().endswith(".gpkg") else run
    run_gpkg = run if folder is None else os.path.join(run, spec.GPKG_NAME)
    if folder is None and not config.get("summary"):
        raise ValueError("a run given as its GeoPackage alone needs \"summary\": the run's summary.json")
    doc = _summary(config, folder)
    summary = doc["summary"]
    bbox = _bbox(config, folder)
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    if folder:
        os.makedirs(os.path.join(out_dir, "rasters"))
    gpkg = os.path.join(out_dir, f"{site}.gpkg")
    catalog: list[dict] = []
    run_lines = _lines(config.get("attribution", ""))
    run_credit = " ".join(run_lines)

    results_licence = config.get("results_licence") or RUN_LAYER_LICENCE

    def add(layer, kind, description, source="hydroplan run", licence=None, caveat="", attribution=None):
        licence = results_licence if licence is None else licence
        catalog.append({"layer": layer, "kind": kind, "description": description, "source": source,
                        "licence": licence, "caveat": caveat,
                        "attribution": run_credit if attribution is None else attribution})

    caveat_depth = config["depth_caveat"]
    roles = summary["roles"]
    # ---- result vectors -------------------------------------------------------------------------
    say("Result layers")
    present = {name for name, _ in pyogrio.list_layers(run_gpkg)}
    for layer, desc in RESULT_LAYERS.items():
        if layer in present:  # flood_sources since output format 1.6
            _to_epsg_vector(run_gpkg, gpkg, layer, epsg, layer=layer)
            add(layer, "vector", desc, caveat=caveat_depth if layer == "planning_zones" else "")
    write_gpkg_styles(gpkg, VECTOR_STYLES)

    validation: list[dict] = []
    scores_only = set(config.get("scores_only", []))
    if folder:
        # ---- rasters: all as GeoTIFF, key ones inside the GeoPackage ----------------------------------------
        say("Rasters")
        in_gpkg = dict(GPKG_RASTERS)
        for role, key in roles.items():
            case, landuse = key.split("/")
            in_gpkg[f"flood_depth_{case}_{landuse}"] = (f"Flood depth, m, {ROLE_TEXT.get(role, role)} ({key})", "float32", "bilinear")
        for path in sorted(glob.glob(os.path.join(run, "rasters", "*.tif"))):
            name = os.path.splitext(os.path.basename(path))[0]
            categorical = name in ("planning_zones", "stream_order", "streams", "basins", "climate_emergent_flood",
                                   "highend_flood") or name.startswith("flood_source_")
            data, prof = _reproject_raster(path, epsg, "nearest" if categorical else "bilinear")
            with rasterio.open(os.path.join(out_dir, "rasters", f"{name}.tif"), "w", **prof) as dst:
                dst.write(data, 1)
            qml = raster_style(name)
            if qml:
                with open(os.path.join(out_dir, "rasters", f"{name}.qml"), "w", encoding="utf-8") as fh:
                    fh.write(qml)
            if name in in_gpkg:
                desc, dt, rs = in_gpkg[name]
                d2, p2 = _reproject_raster(path, epsg, rs, dtype=dt)
                _write_gpkg_raster(gpkg, f"r_{name}", d2, p2, desc)
                add(f"r_{name}", "raster", desc, caveat=caveat_depth if name.startswith("flood_depth") else "")
        add("rasters/*.tif", "GeoTIFF folder", "Every run raster (depth and runoff per case, river and coastal depth, "
            "terrain derivatives); units in docs/output-format.md", caveat=caveat_depth)

        # ---- validation layers --------------------------------------------------------------------------
        say("Validation layers")
        notes = config.get("validation_notes", {})
        # Comparisons against a reference that may not be passed on: their maps, points and lines would reproduce
        # it, so only their scores go in (validation_scores).
        known = {os.path.basename(c) for c in glob.glob(os.path.join(run, "compare", "*")) if os.path.isdir(c)}
        if scores_only - known:
            raise ValueError(f"scores_only names comparisons the run doesn't have: {sorted(scores_only - known)}; "
                             f"it has {sorted(known)}")
        for cdir in sorted(glob.glob(os.path.join(run, "compare", "*"))):
            if not os.path.isdir(cdir) or os.path.basename(cdir) in scores_only:
                continue
            name = os.path.basename(cdir).replace("-", "_")
            desc = notes.get(os.path.basename(cdir), "")
            for tif in sorted(glob.glob(os.path.join(cdir, "agreement_*.tif"))):
                case = os.path.splitext(os.path.basename(tif))[0].removeprefix("agreement_")
                if case != roles["baseline"].replace("/", "_") and len(glob.glob(os.path.join(cdir, "agreement_*.tif"))) > 1:
                    continue  # keep the present-day agreement map for multi-case comparisons
                d, p = _reproject_raster(tif, epsg, "nearest", dtype="uint8")
                layer = f"val_{name}_agreement"
                _write_gpkg_raster(gpkg, layer, d, p, f"Agreement with {desc or name} (1 both, 2 run only, 3 reference only)")
                add(layer, "raster", f"Agreement, {case}: 1 flooded in both, 2 run only, 3 reference only, 0 dry. {desc}",
                    source="hydroplan compare")
            for vec, kind in (("points.gpkg", "observations"), ("network.gpkg", "waterways")):
                vp = os.path.join(cdir, vec)
                if os.path.exists(vp):
                    n = _to_epsg_vector(vp, gpkg, f"val_{name}_{kind}", epsg)
                    add(f"val_{name}_{kind}", "vector", f"{n} {kind} scored against the run ({'hit_<buffer>m = 1 if modelled flooding nearby' if kind == 'observations' else 'captured_pct = model channel nearby; flooded_pct = flooding alongside'}). {desc}",
                        source="hydroplan compare")
        validation = _validation_rows(run, notes)

    # ---- reference layers ---------------------------------------------------------------------------
    say("Reference layers")
    withheld = []
    ground = basemap_styles()
    drawn: dict[str, tuple[str, str]] = {}  # reference layer -> (QML, "ground" or "over"), for the map
    for ref in config.get("references", []):
        if not ref.get("redistribute", True):
            if not ref.get("url"):
                raise ValueError(f"{ref['layer']} is withheld (redistribute: false) but has no url saying where to get it")
            withheld.append({k: ref[k] for k in ("layer", "description", "source", "licence", "url")})
            say(f"  {ref['layer']}: referenced, not included")
            continue
        if ref.get("style") and ref["style"] not in ground:
            raise ValueError(f"{ref['layer']}: style {ref['style']!r} is not one of {sorted(ground)}")
        if ref["path"].lower().endswith((".tif", ".tiff")):
            # "nearest" for class rasters (e.g. surge depth classes), bilinear for continuous values
            d, p = _reproject_raster(ref["path"], epsg, ref.get("resampling", "bilinear"), bbox4326=bbox)
            _write_gpkg_raster(gpkg, ref["layer"], d, p, ref["description"])
            n = "raster"
        else:
            n = _to_epsg_vector(ref["path"], gpkg, ref["layer"], epsg, bbox4326=bbox, layer=ref.get("source_layer"),
                                where=ref.get("where"))
            if ref.get("style") and n:
                qml, place = ground[ref["style"]]
                if ref.get("label"):
                    qml = water_labels(qml, ref["label"]["where"], ref["label"].get("field", "name"))
                drawn[ref["layer"]] = (qml, place)
                write_gpkg_styles(gpkg, {ref["layer"]: qml})
        add(ref["layer"], "raster" if n == "raster" else "vector", ref["description"], ref["source"], ref["licence"],
            ref.get("caveat", ""), attribution=ref.get("attribution", ""))
        say(f"  {ref['layer']}: {n}")

    # ---- tables -------------------------------------------------------------------------------------
    if folder:
        for table, fname, desc in (("cases", "cases.csv", "Per-case statistics"),
                                   ("basin_table", "basins.csv", "Stormwater by basin"),
                                   ("stress_test", "stress_test.csv", "Rainfall stress test"),
                                   ("ensemble", "ensemble.csv", "Climate-model ensemble members")):
            rows = _read_csv(os.path.join(run, fname))
            if rows:
                _write_table(gpkg, table, rows, desc)
                add(table, "table", desc)
                shutil.copy(os.path.join(run, fname), out_dir)
        _write_table(gpkg, "validation_scores", validation, "Scores against every reference")
        add("validation_scores", "table", "Scores of the run against every reference (extent CSI, point skill, network)")
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    meta = {
        "site": config["title"], "package_created_utc": created,
        "hydroplan_version": __version__, "output_format": spec.FORMAT_VERSION, "crs": f"EPSG:{epsg}",
        "run_crs": "local Lambert azimuthal equal-area (WKT in the original run)", "settings": config.get("settings", []),
        "validation_summary": config.get("validation_summary", []), "caveats": config.get("caveats", []),
        "disclaimer": config.get("disclaimer", ""), "roles": roles, "cell_m": summary["cellsize_m"],
        "run_hydroplan_version": gis_meta(run_gpkg).get("hydroplan_version", ""),
        "withheld_references": withheld, "scores_only": sorted(scores_only),
    }
    _write_table(gpkg, "handoff_meta", [{"key": k, "value": json.dumps(v) if not isinstance(v, str) else v}
                                        for k, v in meta.items()], "Package metadata")
    add("handoff_meta", "table", "Settings, validation summary, caveats and CRS for this package")
    add("layer_catalog", "table", "This list: every layer with its description, source, licence and credit")
    _write_table(gpkg, "layer_catalog", catalog, "Every layer with its description, source, licence and credit")
    _describe_layers(gpkg, catalog)

    # ---- the map --------------------------------------------------------------------------------------
    say("QGIS project")
    credits = _credits(config, catalog)
    channels = _channel_styles(gpkg, float(summary["cellsize_m"]))
    if channels:  # the GeoPackage opened alone draws the channels as the map does
        write_gpkg_styles(gpkg, {"streams": next(iter(channels.values()))})
    project = _project(config, gpkg, catalog, roles, float(summary["cellsize_m"]), epsg, bbox, drawn, credits)
    qgis.embed_project(gpkg, site, project, created[:19])
    qgis.write_qgz(os.path.join(out_dir, f"{site}.qgz"), site, project)

    if folder:
        for f in ("report.html", "summary.json"):
            shutil.copy(os.path.join(run, f), out_dir)
    recipes = config.get("recipes", [])
    if recipes:
        os.makedirs(os.path.join(out_dir, "recipes"))
        for r in recipes:
            shutil.copy(r, os.path.join(out_dir, "recipes", os.path.basename(r)))
    with open(os.path.join(out_dir, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(readme(config, meta, catalog, validation, credits, bool(folder),
                        [os.path.basename(r) for r in recipes]))
    return {"gpkg": gpkg, "layers": len(catalog), "validation_rows": len(validation)}


def gis_meta(path: str) -> dict[str, str]:
    from .gis import read_gpkg_meta
    return read_gpkg_meta(path)


def _describe_layers(gpkg: str, catalog: list[dict]) -> None:
    """Each layer's description in the GeoPackage itself (gpkg_contents), with the credit it needs."""
    con = sqlite3.connect(gpkg)
    try:
        for c in catalog:
            text = c["description"] + (f" Credit: {c['attribution']}" if c["attribution"] else "") \
                + (f" Licence: {c['licence']}." if c["licence"] else "")
            con.execute("UPDATE gpkg_contents SET description = ? WHERE table_name = ?", (text, c["layer"]))
        con.commit()
    finally:
        con.close()


def _lines(text: str | list[str]) -> list[str]:
    """A credit given as one line or a list of lines."""
    return [t for t in ([text] if isinstance(text, str) else list(text)) if t]


def _credits(config: dict, catalog: list[dict]) -> list[str]:
    """Every credit line the package's layers need, once each, the study's own first."""
    lines = _lines(config.get("attribution", ""))
    run_credit = " ".join(lines)
    for c in catalog:
        if c["attribution"] and c["attribution"] != run_credit and c["attribution"] not in lines:
            lines.append(c["attribution"])
    return lines


def _channel_styles(gpkg: str, cell_m: float) -> dict[str, str]:
    """The styles of the model's channels on the map, the one drawn first: by Strahler order, for the orders the
    package holds; and one grid cell wide in the rivers' flood colour. Empty if the package has no streams."""
    con = sqlite3.connect(gpkg)
    try:
        if not con.execute("SELECT 1 FROM gpkg_contents WHERE table_name = 'streams'").fetchone():
            return {}
        orders = [o for (o,) in con.execute("SELECT DISTINCT strahler FROM streams WHERE strahler > 0")]
    finally:
        con.close()
    return {"by Strahler order": strahler_channel_style(cell_m, orders), "one grid cell wide": channel_style(cell_m)}


# The map's groups, top of the layer list first; a style named here is one of gis.basemap_styles().
OVER_ORDER = ("railways", "streets")
GROUND_ORDER = ("waterways", "coastline", "water", "sea", "land")


def _project(config: dict, gpkg: str, catalog: list[dict], roles: dict, cell_m: float, epsg: int, bbox: tuple,
             drawn: dict[str, tuple[str, str]], credits: list[str]) -> str:
    from rasterio.crs import CRS
    from rasterio.warp import transform_bounds

    rows = {c["layer"]: c for c in catalog}
    con = sqlite3.connect(gpkg)
    try:
        geoms = dict(con.execute("SELECT table_name, geometry_type_name FROM gpkg_geometry_columns").fetchall())
    finally:
        con.close()
    drawn = {n: v for n, v in drawn.items() if n in geoms}
    rows = {n: c for n, c in rows.items() if c["kind"] != "vector" or n in geoms}  # a reference that clipped to nothing
    styles_of = {r["layer"]: r.get("style") for r in config.get("references", [])}
    titles = {r["layer"]: r.get("title", r["layer"]) for r in config.get("references", [])}
    m = config.get("map", {})
    disclaimer = config.get("disclaimer", "")

    def layer(table, title, styles, visible=True, subset=""):
        c = rows[table]
        return qgis.Layer(table, title, geoms.get(table), styles, visible, subset, abstract=c["description"],
                          rights=c["attribution"], licence=c["licence"],
                          use=disclaimer if c["source"] == "hydroplan run" else "")

    def order(names, place, rank):
        picked = [n for n in names if n in drawn and drawn[n][1] == place]
        return sorted(picked, key=lambda n: rank.index(styles_of[n]) if styles_of[n] in rank else len(rank))

    groups: list[qgis.Group] = []
    over = order(list(drawn), "over", OVER_ORDER)
    if over:
        groups.append(qgis.Group("Streets and railways", [layer(n, titles[n], {"default": drawn[n][0]}) for n in over]))
    drainage = []
    if "streams" in rows:
        drainage.append(layer("streams", "Streams and drains by Strahler order, as the model traces them",
                              _channel_styles(gpkg, cell_m)))
    if "basins" in rows:
        drainage.append(layer("basins", "Basins", {"default": VECTOR_STYLES["basins"]}, visible=False))
    if drainage:
        groups.append(qgis.Group("The model's drainage", drainage))
    if "flood_sources" in rows:
        case_titles = m.get("case_titles", {})
        cases = [layer("flood_sources", case_titles.get(key, f"{ROLE_TEXT.get(role, role).capitalize()} ({key})"),
                       {"default": VECTOR_STYLES["flood_sources"]}, visible=role == "baseline",
                       subset=f"\"case_key\" = '{key}'") for role, key in roles.items()]
        groups.append(qgis.Group(m.get("sources_group", SOURCES_GROUP), cases, exclusive=True))
    if "flood_extents" in rows:
        groups.append(qgis.Group("How far the flooding reaches", [
            layer("flood_extents", "Flood extents, every case", {"default": VECTOR_STYLES["flood_extents"]}, visible=False)]))
    if "planning_zones" in rows:
        groups.append(qgis.Group("Planning zones", [
            layer("planning_zones", "Planning zones (flood-zoning case)", {"default": VECTOR_STYLES["planning_zones"]},
                  visible=False)]))
    catalog = [c for c in catalog if c["layer"] in rows]
    checks = [c["layer"] for c in catalog if c["layer"].startswith("val_") and c["kind"] == "vector"]
    if checks:
        groups.append(qgis.Group("Checks against other data", [layer(n, n, {}, visible=False) for n in checks],
                                 expanded=False))
    plain = [c["layer"] for c in catalog if c["layer"] in titles and c["layer"] not in drawn and c["kind"] == "vector"]
    if plain:
        groups.append(qgis.Group("Reference layers", [layer(n, titles[n], {}, visible=False) for n in plain],
                                 expanded=False))
    ground = order(list(drawn), "ground", GROUND_ORDER)
    if ground:
        groups.append(qgis.Group("Ground", [layer(n, titles[n], {"default": drawn[n][0]}) for n in ground],
                                 expanded=False))
    groups.append(qgis.Group("Sources, licences and credits", [layer("layer_catalog", "Every layer's source, licence and credit", {})],
                             expanded=False))
    extent = transform_bounds("EPSG:4326", f"EPSG:{epsg}", *bbox, densify_pts=DENSIFY_POINTS)
    title = m.get("title", config["title"])
    abstract = "\n\n".join(p for p in (m.get("abstract", config.get("intro", "")), disclaimer,
                                         "Credits:\n" + "\n".join(credits)) if p)
    credit = "\n".join(p for p in (m.get("notice", ""), m.get("credit") or "\n".join(credits)) if p)
    return qgis.build_project_xml(title, os.path.basename(gpkg), groups, CRS.from_epsg(epsg).to_wkt(),
                                  f"EPSG:{epsg}", extent, abstract=abstract, credit=credit)


def readme(config: dict, meta: dict, catalog: list[dict], validation: list[dict], credits: list[str] | None = None,
           whole_run: bool = True, recipes: list[str] | None = None) -> str:
    site = config["site"]
    lines = [f"# {config.get('heading') or config['title'] + ': flood screening handoff'}", "",
             config["intro"], "",
             f"Built {meta['package_created_utc'][:10]} with hydroplan {meta['hydroplan_version']} "
             f"(output format {meta['output_format']}). Everything is in **{meta['crs']}** "
             f"(metres); the analysis ran on a {meta['cell_m']:g} m grid.", "",
             "## Open the map", "",
             f"Open `{site}.qgz` in QGIS 3.34 or later (double-click it, or Project > Open). Or open the GeoPackage "
             f"alone: in the Browser panel, expand `{site}.gpkg` and double-click the project `{site}` stored in it.",
             "",
             f"The layers come in groups. \"{config.get('map', {}).get('sources_group', SOURCES_GROUP)}\" shows "
             "one case at a time: tick another case to switch. Some layers start switched off, such as the flood "
             "extents and the planning zones; tick them to see them. Each layer's source, licence and credit are in "
             "its properties (Layer Properties > Information) and in the layer `layer_catalog`.", "",
             "## Read first", ""]
    if config.get("disclaimer"):
        lines += [f"**{config['disclaimer']}**", ""]
    lines += [f"- {c}" for c in config.get("caveats", [])]
    lines += ["", "## How it was set up", ""] + [f"- {s}" for s in config.get("settings", [])]
    lines += ["", "## How well it validated", ""] + [f"- {s}" for s in config.get("validation_summary", [])]
    lines += [""]
    if whole_run:
        lines += ["Full scores: the `validation_scores` table. "]
    lines += [f"Study write-up: `{config['doc']}` in the hydroplan repository.", "",
              "## What's in the package", "",
              f"- `{site}.qgz`: the map, a QGIS project of the layers below.",
              f"- `{site}.gpkg`: every layer below in one file, with the same project stored in it. Each layer opens "
              "with its style."]
    if whole_run:
        lines += ["- `rasters/`: every run raster as a GeoTIFF, with `.qml` styles for the key ones.",
                  "- `report.html`: the run's report (maps, tables, climate-model spread).",
                  "- `cases.csv`, `basins.csv`, `stress_test.csv`, `ensemble.csv`, `summary.json`: the run's tables."]
    if recipes:
        lines += ["- `recipes/`: how each input file was made, and how to make it again from its source: "
                  + ", ".join(f"`{r}`" for r in recipes) + "."]
    lines += ["", "| Layer | Kind | Description | Source | Licence |", "|---|---|---|---|---|"]
    for c in catalog:
        desc = c["description"] + (f" **Caveat:** {c['caveat']}" if c["caveat"] else "")
        lines.append(f"| `{c['layer']}` | {c['kind']} | {desc} | {c['source']} | {c['licence']} |")
    lines += ["", "## Key codes", "",
              "- `planning_zones.code`: 1 blue network, 2 Conserve (deep zoning-case flooding), 3 Adapt (shallow), "
              "4 limit disturbance (steep), 5 green-infrastructure opportunity, 6 preferred development.",
              "- `flood_extents.extent`: baseline (present), stormwater, zoning, highend, climate_emergent.",
              "- `flood_sources.source`: sea, river, both (sea and river), rain (rain ponding only); one set per "
              "`case_key`."]
    if whole_run:
        lines += ["- Agreement rasters (`val_*_agreement`): 1 flooded in both, 2 run only, 3 reference only, 0 dry in both."]
    lines += ["- Full field reference: `docs/output-format.md` in the hydroplan repository.", "",
              "## Licences and use", "",
              f"Results of this study: {config['study_licence']}. "
              "Reference layers keep their own licences (table above)."]
    if config.get("use_note", True) is True:
        lines += ["Layers marked for research or academic use are for coursework and research only; cite the source "
                  "and don't republish them."]
    elif config.get("use_note"):
        lines += [config["use_note"]]
    lines += [""]
    if credits:
        lines += ["## Credits", "", "Keep these lines with any map or copy made from this package:", ""]
        lines += [f"- {c}" for c in credits] + [""]
    if meta["withheld_references"]:
        lines += ["## Referenced, not included", "",
                  "The study used these layers, but their licences don't allow passing them on, so the package leaves "
                  "them out. View or request them from their source.", "",
                  "| Layer | Description | Source | Licence | Where to get it |", "|---|---|---|---|---|"]
        lines += [f"| `{w['layer']}` | {w['description']} | {w['source']} | {w['licence']} | {w['url']} |"
                  for w in meta["withheld_references"]]
        lines.append("")
    if meta["scores_only"]:
        names = ", ".join(f"`{n}`" for n in meta["scores_only"])
        lines += [f"Comparisons given as scores only (the `validation_scores` table): {names}. Their agreement maps, "
                  "scored points and scored lines are left out, because they would reproduce the reference.", ""]
    if config.get("not_included"):
        lines += ["## Not included", ""] + [f"- {s}" for s in config["not_included"]] + [""]
    return "\n".join(lines)
