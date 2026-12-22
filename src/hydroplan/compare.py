"""Compare a run's flood extents with a reference flood map: ``hydroplan compare``.

The reference can be a depth or 0/1 raster (any CRS, read only around the
site) or flood polygons (GeoPackage, shapefile, GeoJSON). Both maps are put on
a common grid in the run's CRS: the run grid, coarsened by an integer factor
to roughly the reference's resolution so neither map is judged at a detail it
doesn't have. A comparison cell counts as flooded when at least half of it is.

Scores use the binary contingency table common in flood-map validation (Wing
et al. 2017, doi:10.1002/2016WR020180; Bates & De Roo 2000), over land only
(the sea and the blue network are masked):

* hit rate          A / (A + C)       share of the reference flood the run also floods
* false alarm ratio B / (A + B)       share of the run's flood the reference doesn't flood
* critical success  A / (A + B + C)   overlap over everything either map floods
* bias              B / C             >1 the run over-predicts, <1 it under-predicts

where A = flooded in both, B = run only, C = reference only.

``extent`` (polygons) limits scoring to the area the reference covers, such
as a satellite scene's analysis extent; ``focus_km`` limits it to the
neighbourhood of the reference's flooding, for maps that model only some rivers.

Outputs go to ``<run>/compare/<name>/``: ``metrics.json`` and, per case, an
agreement raster (1 both, 2 run only, 3 reference only, 0 dry in both) with a
QGIS style.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass

import numpy as np

from .pipeline import FLOOD_MIN_DEPTH_M, M2_PER_HA, PERCENT

COMPONENTS = {"total": "flood_depth", "riverine": "riverine_depth", "coastal": "coastal_depth",
              "pluvial": "pluvial_depth"}
# Point checks may also use "any": river or sea flooding, or cloudburst ponding
POINT_COMPONENTS = (*COMPONENTS, "any")

# definition: agreement raster code for flooded in both, this program's output format (module docstring)
AGREE_BOTH = 1
# definition: agreement raster code for flooded in the run only (module docstring)
AGREE_RUN_ONLY = 2
# definition: agreement raster code for flooded in the reference only (module docstring)
AGREE_REFERENCE_ONLY = 3
# definition: agreement raster nodata (outside the scored land), the largest uint8 value
AGREE_NODATA = 255
# definition: agreement code -> (label, colour) for the agreement raster's QGIS style. The colours pass a palette check
# (OKLab x100, all pairs at AGREEMENT_OPACITY, simulated colour blindness; below 6 fails, below 15 for full colour
# vision): worst colour-blind pair 13.7 (protanopia), normal-vision minimum 26.2. The former green #2f9e44 was 5.8
# from the orange for protanopia.
AGREEMENT = {AGREE_BOTH: ("Flooded in both", "#1b7837"), AGREE_RUN_ONLY: ("Run only", "#f08c00"),
             AGREE_REFERENCE_ONLY: ("Reference only", "#7b2cbf")}
# definition: 8-bit alpha of a fully opaque colour in a QGIS style
ALPHA_OPAQUE = 255
# assumption: display choice, agreement rasters are drawn at 85% opacity in QGIS
AGREEMENT_OPACITY = 0.85
VECTOR_EXTS = (".gpkg", ".shp", ".geojson", ".json", ".zip")

# assumption: a comparison cell counts as flooded (or as land, or as covered by the reference) when at least half of it is
BLOCK_MAJORITY = 0.5
# definition: the streams raster is 0/1 (output format), so cells above the midpoint are stream cells
BINARY_MIDPOINT = 0.5
# definition: metres in a kilometre
M_PER_KM = 1000
# assumption: scores (hit rate, false alarm ratio, CSI, bias, chance, skill) are reported to 3 decimals
SCORE_DECIMALS = 3
# assumption: approximate metres per degree of longitude at the equator (scaled by the cosine of latitude)
M_PER_DEG_LON_EQUATOR = 111_320
# assumption: approximate metres per degree of latitude
M_PER_DEG_LAT = 110_540
# assumption: the site's bounds are densified with 21 points per edge when reprojected to the reference's CRS
BOUNDS_DENSIFY_PTS = 21
# assumption: the reference raster is read 3 of its pixels beyond the site's bounds
REFERENCE_PAD_PX = 3
# assumption: compare-network matches a mapped waterway to a model channel or flood within 60 m
NETWORK_BUFFER_M = 60.0
# assumption: compare-points checks each observed flood location within 30, 100 and 250 m of modelled flooding
POINT_BUFFERS_M = (30.0, 100.0, 250.0)


def _wet(run_dir: str, component: str, case: str, landuse: str) -> np.ndarray:
    """Cells flooded deeper than FLOOD_MIN_DEPTH_M in a run's raster for ``component``."""
    import rasterio

    names = ["flood_depth", "pluvial_depth"] if component == "any" else [COMPONENTS[component]]
    wet = None
    for n in names:
        path = os.path.join(run_dir, "rasters", f"{n}_{case}_{landuse}.tif")
        if not os.path.exists(path):
            if n == "pluvial_depth":
                raise FileNotFoundError(f"{path} not found: run with a cloudburst storm (--cloudburst-mm) first")
            raise FileNotFoundError(f"{path} not found (component rasters need output format 1.2+; rerun the analysis)")
        with rasterio.open(path) as src:
            w = np.nan_to_num(src.read(1)) > FLOOD_MIN_DEPTH_M
        wet = w if wet is None else wet | w
    return wet


@dataclass
class Scores:
    both_ha: float
    run_only_ha: float
    reference_only_ha: float
    run_ha: float
    reference_ha: float
    hit_rate: float | None
    false_alarm_ratio: float | None
    critical_success_index: float | None
    bias: float | None


def scores(run: np.ndarray, ref: np.ndarray, mask: np.ndarray, cell_ha: float) -> Scores:
    a = int(np.count_nonzero(run & ref & mask))
    b = int(np.count_nonzero(run & ~ref & mask))
    c = int(np.count_nonzero(~run & ref & mask))
    ratio = lambda n, d: round(n / d, SCORE_DECIMALS) if d else None  # noqa: E731
    return Scores(
        both_ha=round(a * cell_ha, 2), run_only_ha=round(b * cell_ha, 2), reference_only_ha=round(c * cell_ha, 2),
        run_ha=round((a + b) * cell_ha, 2), reference_ha=round((a + c) * cell_ha, 2),
        hit_rate=ratio(a, a + c), false_alarm_ratio=ratio(b, a + b), critical_success_index=ratio(a, a + b + c),
        bias=ratio(b, c),
    )


def block_fraction(a: np.ndarray, k: int) -> np.ndarray:
    """Mean of ``a`` over k x k blocks (edges padded with zeros, so partial blocks count as partly dry)."""
    if k == 1:
        return a.astype(float)
    nr, nc = a.shape
    p = np.zeros((-(-nr // k) * k, -(-nc // k) * k))
    p[:nr, :nc] = a
    return p.reshape(p.shape[0] // k, k, p.shape[1] // k, k).mean(axis=(1, 3))


def _resolution_m(src) -> float:
    """Approximate pixel size of a raster in metres (geographic CRS converted at the raster's centre latitude)."""
    rx, ry = abs(src.transform.a), abs(src.transform.e)
    if src.crs and src.crs.is_geographic:
        lat = math.radians((src.bounds.top + src.bounds.bottom) / 2)
        return math.sqrt(rx * M_PER_DEG_LON_EQUATOR * math.cos(lat) * ry * M_PER_DEG_LAT)
    return math.sqrt(rx * ry)


def reference_on_grid(path: str, grid, threshold: float, band: int = 1, layer: str | None = None) -> tuple[np.ndarray, float]:
    """Reference flooded fraction (0-1) on the run's fine grid, and the reference resolution in metres.

    ``grid`` is an open rasterio dataset for the run grid. Raster cells count as
    flooded where value > ``threshold``; nodata counts as dry.
    """
    import rasterio
    from rasterio.warp import Resampling, reproject, transform_bounds
    from rasterio.windows import from_bounds

    if path.lower().endswith(VECTOR_EXTS):
        return _vector_on_grid(path, grid, layer), grid.res[0]

    out = np.zeros(grid.shape, dtype=np.float32)
    with rasterio.open(path) as src:
        w, s, e, n = transform_bounds(grid.crs, src.crs, *grid.bounds, densify_pts=BOUNDS_DENSIFY_PTS)
        pad = REFERENCE_PAD_PX * max(abs(src.transform.a), abs(src.transform.e))
        win = from_bounds(w - pad, s - pad, e + pad, n + pad, src.transform).round_offsets().round_lengths()
        win = win.intersection(rasterio.windows.Window(0, 0, src.width, src.height))
        data = src.read(band, window=win, masked=True)
        wet = np.where(np.ma.getmaskarray(data), 0.0, (np.ma.filled(data, 0) > threshold)).astype(np.float32)
        reproject(wet, out, src_transform=src.window_transform(win), src_crs=src.crs,
                  dst_transform=grid.transform, dst_crs=grid.crs, resampling=Resampling.average)
        res_m = _resolution_m(src)
    return out, res_m


def _vector_on_grid(path: str, grid, layer: str | None) -> np.ndarray:
    import pyogrio
    import shapely
    from rasterio.features import rasterize
    from rasterio.warp import transform_geom

    info = pyogrio.read_info(path, layer=layer)
    _, _, wkb, _ = pyogrio.raw.read(path, layer=layer, read_geometry=True, columns=[])
    geoms = [shapely.geometry.mapping(g) for g in shapely.from_wkb(list(wkb)) if g is not None and not g.is_empty]
    if info["crs"] and geoms:
        geoms = transform_geom(info["crs"], grid.crs, geoms)
    if not geoms:
        return np.zeros(grid.shape, dtype=np.float32)
    return rasterize(((g, 1) for g in geoms), out_shape=grid.shape, transform=grid.transform, fill=0,
                     dtype="uint8").astype(np.float32)


def _result_keys(summary: dict, cases: list[str] | None) -> list[str]:
    roles = summary["roles"]
    keys = [f"{c['case']}/{c['landuse']}" for c in summary["cases"]]
    if not cases:
        return list(dict.fromkeys(roles.values()))
    out = []
    for c in cases:
        k = roles.get(c, c)
        if k not in keys:
            raise ValueError(f"unknown case {c!r}: use a role ({', '.join(roles)}) or one of {keys}")
        out.append(k)
    return out


def compare_run(run_dir: str, reference: str, name: str, *, component: str = "total", threshold: float = FLOOD_MIN_DEPTH_M,
                cases: list[str] | None = None, band: int = 1, layer: str | None = None, cell_m: float | None = None,
                focus_km: float | None = None, extent: str | None = None, extent_layer: str | None = None,
                description: str = "") -> dict:
    """Score the run's flood extents against ``reference``; write metrics and agreement rasters. Returns the metrics."""
    import rasterio
    from rasterio.transform import Affine

    from . import gis
    from .region.sources import dilate

    if component not in POINT_COMPONENTS:
        raise ValueError(f"component must be one of {sorted(POINT_COMPONENTS)}")
    with open(os.path.join(run_dir, "summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)["summary"]
    keys = _result_keys(summary, cases)

    with rasterio.open(os.path.join(run_dir, "rasters", "planning_zones.tif")) as grid:
        zones = grid.read(1)
        land = (zones > 0) & (zones != 1)  # site land, excluding the sea, waterbodies and channels
        ref_fine, ref_res_m = reference_on_grid(reference, grid, threshold, band, layer)
        # Polygons of the area the reference actually covers (e.g. a satellite scene's analysis extent)
        ext_fine = _vector_on_grid(extent, grid, extent_layer) if extent else None
        run_cell = grid.res[0]
        profile = grid.profile
        k = max(1, round((cell_m or ref_res_m) / run_cell))
        cell = run_cell * k
        t = grid.transform
        out_t = Affine(t.a * k, t.b, t.c, t.d, t.e * k, t.f)

    mask = block_fraction(land, k) >= BLOCK_MAJORITY
    if ext_fine is not None:
        mask &= block_fraction(ext_fine, k) >= BLOCK_MAJORITY
    ref = block_fraction(ref_fine, k) >= BLOCK_MAJORITY
    if not (ref & mask).any():
        raise ValueError(f"the reference shows no flooding on the site's land (threshold {threshold}); "
                         "check the file covers the area and the threshold suits its units")
    if focus_km:
        mask &= dilate(ref, math.ceil(focus_km * M_PER_KM / cell))

    out_dir = os.path.join(run_dir, "compare", name)
    os.makedirs(out_dir, exist_ok=True)
    results = {}
    for key in keys:
        case, landuse = key.split("/")
        run_wet = block_fraction(_wet(run_dir, component, case, landuse), k) >= BLOCK_MAJORITY
        results[key] = asdict(scores(run_wet, ref, mask, cell * cell / M2_PER_HA))

        agree = np.zeros(mask.shape, dtype=np.uint8)
        agree[run_wet & ref] = AGREE_BOTH
        agree[run_wet & ~ref] = AGREE_RUN_ONLY
        agree[~run_wet & ref] = AGREE_REFERENCE_ONLY
        agree[~mask] = AGREE_NODATA
        apath = os.path.join(out_dir, f"agreement_{case}_{landuse}.tif")
        with rasterio.open(apath, "w", driver="GTiff", width=agree.shape[1], height=agree.shape[0], count=1,
                           dtype="uint8", crs=profile["crs"], transform=out_t, nodata=AGREE_NODATA, compress="deflate") as dst:
            dst.write(agree, 1)
        with open(os.path.splitext(apath)[0] + ".qml", "w", encoding="utf-8") as fh:
            fh.write(gis._raster_qml([(0.0, "#ffffff", 0, "Dry in both")]
                                     + [(float(v), col, ALPHA_OPAQUE, lbl) for v, (lbl, col) in AGREEMENT.items()], "EXACT",
                                     AGREEMENT_OPACITY))

    metrics = {
        "name": name,
        "description": description,
        "reference": os.path.abspath(reference) if os.path.exists(reference) else reference,
        "reference_resolution_m": round(ref_res_m, 1),
        "reference_threshold": threshold,
        "component": component,
        "comparison_cell_m": round(cell, 1),
        "focus_km": focus_km,
        "extent": os.path.abspath(extent) if extent else None,
        "land_ha": round(float(np.count_nonzero(mask)) * cell * cell / M2_PER_HA, 1),
        "cases": results,
    }
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    return metrics


# ---------------------------------------------------------------------------
# Channel network vs mapped waterways (e.g. OpenStreetMap gullies and drains)
# ---------------------------------------------------------------------------

def compare_network(run_dir: str, lines: str, name: str, *, buffer_m: float = NETWORK_BUFFER_M, case: str = "baseline",
                    layer: str | None = None, name_field: str = "name", kind_field: str = "waterway") -> dict:
    """How well the run's channels and flooding follow mapped waterways.

    Each mapped line is sampled every half cell. A sample is *captured* when a
    model stream cell lies within ``buffer_m``, and *flooded* when the result for
    ``case`` (a role or case/landuse key) floods any cell within ``buffer_m``.
    Results are length-weighted, overall, by waterway kind and by name. Also
    reported: the share of model stream cells within ``buffer_m`` of a mapped
    waterway (low values may just mean the map is incomplete).

    Writes ``<run>/compare/<name>/network.gpkg`` (the lines, in the run CRS, with
    ``captured_pct`` and ``flooded_pct``) and ``metrics.json``.
    """
    import pyogrio
    import pyogrio.raw
    import rasterio
    import shapely
    from rasterio.features import rasterize
    from rasterio.warp import transform_geom

    from .region.sources import dilate

    with open(os.path.join(run_dir, "summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)["summary"]
    key = _result_keys(summary, [case])[0]
    c_name, landuse = key.split("/")
    with rasterio.open(os.path.join(run_dir, "rasters", "streams.tif")) as g:
        streams = g.read(1) > BINARY_MIDPOINT
        crs, t, shape, cell = g.crs, g.transform, g.shape, g.res[0]
    with rasterio.open(os.path.join(run_dir, "rasters", "planning_zones.tif")) as src:
        analysed = src.read(1) > 0  # cells inside the site (zone 0 = outside)
    with rasterio.open(os.path.join(run_dir, "rasters", f"flood_depth_{c_name}_{landuse}.tif")) as src:
        wet = src.read(1) > FLOOD_MIN_DEPTH_M
    k = max(1, math.ceil(buffer_m / cell))
    near_stream, near_wet = dilate(streams, k), dilate(wet, k)

    info = pyogrio.read_info(lines, layer=layer)
    fields = [f for f in (name_field, kind_field) if f in list(info["fields"])]
    _, _, wkb, data = pyogrio.raw.read(lines, layer=layer, columns=fields)
    attrs = {f: data[i] for i, f in enumerate(fields)}
    geoms = [shapely.geometry.shape(gj) for gj in
             transform_geom(info["crs"] or "EPSG:4326", crs, [shapely.geometry.mapping(g) for g in shapely.from_wkb(list(wkb))])]

    rows = []
    for i, geom in enumerate(geoms):
        length = geom.length
        if length <= 0:
            continue
        n = max(2, int(length / (cell / 2)) + 1)
        pts = shapely.line_interpolate_point(geom, np.linspace(0, length, n))
        xs, ys = shapely.get_x(pts), shapely.get_y(pts)
        cols = np.floor((xs - t.c) / t.a).astype(int)  # north-up grid
        rws = np.floor((ys - t.f) / t.e).astype(int)
        inside = (rws >= 0) & (rws < shape[0]) & (cols >= 0) & (cols < shape[1])
        inside[inside] = analysed[rws[inside], cols[inside]]
        if not inside.any():
            continue
        r, c = rws[inside], cols[inside]
        seg_len = length * inside.mean()
        rows.append({
            "name": str(attrs.get(name_field, [""] * len(geoms))[i] or ""),
            "kind": str(attrs.get(kind_field, [""] * len(geoms))[i] or ""),
            "length_m": seg_len,
            "captured": float(near_stream[r, c].mean()),
            "flooded": float(near_wet[r, c].mean()),
            "geom": geom,
        })
    if not rows:
        raise ValueError("no mapped waterways fall inside the run grid")

    def agg(rs):
        L = sum(r["length_m"] for r in rs)
        return {"length_km": round(L / M_PER_KM, 2),
                "captured_pct": round(PERCENT * sum(r["captured"] * r["length_m"] for r in rs) / L, 1),
                "flooded_pct": round(PERCENT * sum(r["flooded"] * r["length_m"] for r in rs) / L, 1)}

    by = lambda f: {k_: agg([r for r in rows if r[f] == k_]) for k_ in sorted({r[f] for r in rows})}  # noqa: E731
    mapped = rasterize(((r["geom"], 1) for r in rows), out_shape=shape, transform=t, fill=0, all_touched=True,
                       dtype="uint8").astype(bool)
    stream_cells = int(streams.sum())
    metrics = {
        "name": name, "lines": os.path.abspath(lines), "case": key, "buffer_m": buffer_m,
        "overall": agg(rows),
        "model_streams_near_mapped_pct": round(PERCENT * float((streams & dilate(mapped, k)).sum()) / max(1, stream_cells), 1),
        "by_kind": by("kind"),
        "by_name": {k_: v for k_, v in sorted(by("name").items(), key=lambda kv: -kv[1]["length_km"]) if k_},
    }
    out_dir = os.path.join(run_dir, "compare", name)
    os.makedirs(out_dir, exist_ok=True)
    gpkg = os.path.join(out_dir, "network.gpkg")
    if os.path.exists(gpkg):
        os.remove(gpkg)
    pyogrio.raw.write(gpkg, np.array([shapely.to_wkb(r["geom"]) for r in rows], dtype=object),
                      [np.array([r["name"] for r in rows], dtype=object), np.array([r["kind"] for r in rows], dtype=object),
                       np.array([round(r["length_m"], 1) for r in rows]),
                       np.array([round(PERCENT * r["captured"], 1) for r in rows]),
                       np.array([round(PERCENT * r["flooded"], 1) for r in rows])],
                      ["name", "kind", "length_m", "captured_pct", "flooded_pct"], layer="waterways", driver="GPKG",
                      geometry_type="MultiLineString", promote_to_multi=True, crs=crs.to_wkt())
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    return metrics


# ---------------------------------------------------------------------------
# Point observations of flooding (e.g. agency flood-event records)
# ---------------------------------------------------------------------------

def compare_points(run_dir: str, points: str, name: str, *, buffers_m: tuple[float, ...] = POINT_BUFFERS_M,
                   case: str = "baseline", layer: str | None = None, label_field: str = "Location",
                   component: str = "total") -> dict:
    """Share of observed flood locations with modelled flooding within each buffer, against chance.

    *Chance* is the share of site land with modelled flooding within the same
    buffer: what randomly placed points would score. Skill shows as a hit rate
    clearly above chance. Points outside the analysed site are ignored.

    Writes ``<run>/compare/<name>/points.gpkg`` (each point with ``hit_<buffer>m``)
    and ``metrics.json``.
    """
    import pyogrio
    import pyogrio.raw
    import rasterio
    import shapely
    from rasterio.warp import transform_geom

    from .region.sources import dilate

    with open(os.path.join(run_dir, "summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)["summary"]
    key = _result_keys(summary, [case])[0]
    c_name, landuse = key.split("/")
    with rasterio.open(os.path.join(run_dir, "rasters", "planning_zones.tif")) as g:
        zones = g.read(1)
        crs, t, cell = g.crs, g.transform, g.res[0]
    wet = _wet(run_dir, component, c_name, landuse)
    site, land = zones > 0, (zones > 0) & (zones != 1)

    info = pyogrio.read_info(points, layer=layer)
    fields = list(info["fields"])
    _, _, wkb, data = pyogrio.raw.read(points, layer=layer)
    labels = data[fields.index(label_field)] if label_field in fields else np.array([""] * len(wkb), dtype=object)
    geoms = [shapely.geometry.shape(gj) for gj in
             transform_geom(info["crs"] or "EPSG:4326", crs, [shapely.geometry.mapping(g) for g in shapely.from_wkb(list(wkb))])]
    xs, ys = np.array([p.x for p in geoms]), np.array([p.y for p in geoms])
    cols = np.floor((xs - t.c) / t.a).astype(int)
    rows = np.floor((ys - t.f) / t.e).astype(int)
    inside = (rows >= 0) & (rows < site.shape[0]) & (cols >= 0) & (cols < site.shape[1])
    inside[inside] = site[rows[inside], cols[inside]]
    if not inside.any():
        raise ValueError("no observation points fall inside the analysed site")
    r, c = rows[inside], cols[inside]

    out = {"name": name, "points": os.path.abspath(points), "case": key, "component": component,
           "observations": int(inside.sum()),
           "outside_site": int((~inside).sum()), "buffers": {}}
    hits = {}
    for b in buffers_m:
        near = dilate(wet, max(0, math.ceil(b / cell) - 1)) if b > cell / 2 else wet
        hits[b] = near[r, c]
        chance = float(near[land].mean())
        rate = float(hits[b].mean())
        out["buffers"][f"{b:g}m"] = {"hit_rate": round(rate, SCORE_DECIMALS), "chance": round(chance, SCORE_DECIMALS),
                                    "hits": int(hits[b].sum()),
                                    "skill": round((rate - chance) / (1 - chance), SCORE_DECIMALS)
                                    if chance < 1 else None}
    out_dir = os.path.join(run_dir, "compare", name)
    os.makedirs(out_dir, exist_ok=True)
    gpkg = os.path.join(out_dir, "points.gpkg")
    if os.path.exists(gpkg):
        os.remove(gpkg)
    keep = np.flatnonzero(inside)
    pyogrio.raw.write(gpkg, np.array([shapely.to_wkb(geoms[i]) for i in keep], dtype=object),
                      [np.asarray(labels, dtype=object)[keep]] + [hits[b].astype(np.int64) for b in buffers_m],
                      ["label"] + [f"hit_{b:g}m" for b in buffers_m], layer="observations", driver="GPKG",
                      geometry_type="Point", crs=crs.to_wkt())
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    return out
