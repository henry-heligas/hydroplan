"""GIS exports: a styled GeoPackage and QGIS styles for every run.

Each run gets ``hydroplan.gpkg`` with vector layers built from the result
grids (planning zones, flood extents, basins, streams). QGIS styles (QML) are
stored in the GeoPackage's ``layer_styles`` table and written as ``.qml``
sidecars next to the key rasters, so both open styled in QGIS. The same QML is
reused for PostGIS layers (:mod:`hydroplan.db`).

Polygons follow cell edges on purpose: results are a grid-scale screen, and
smoothing them would suggest precision the analysis doesn't have.
"""

from __future__ import annotations

import json
import os
import sqlite3
import warnings
from datetime import datetime, timezone
from html import escape

import numpy as np

from . import __version__, spec
from .pipeline import FLOOD_MIN_DEPTH_M, M2_PER_HA, ZONES, AnalysisResult

GPKG_NAME = spec.GPKG_NAME
_NUMPY_TYPES = {spec.INT: np.int64, spec.FLOAT: np.float64, spec.STR: object}

# Flood-extent layer: extent name (spec.EXTENTS) -> (colour, label)
EXTENTS: dict[str, tuple[str, str]] = {
    "baseline": ("#9ec5f4", "Present day"),
    "stormwater": ("#3987e5", "Stormwater sizing (central)"),
    "zoning": ("#184f95", "Flood zoning (upper)"),
    "highend": ("#7a1f2b", "High-end storyline"),
    "climate_emergent": ("#e8590c", "Climate-emergent (dry today, floods in zoning case)"),
}
# assumption: the flood extents are drawn opaque and nested, so colour-blind readers can tell them apart and each ring
# shows at full strength. A palette check (OKLab x100, all pairs, simulated colour blindness; below 6 fails, and below
# 15 fails for full colour vision) put the former high-end purple #7b2cbf 3.1 from zoning for deuteranopia at the
# layer's former fill alpha 140, and the two lightest blues 9.8 apart for full colour vision. With high-end #7a1f2b,
# opaque, the worst colour-blind pair is 18.2 (deuteranopia) and the normal-vision minimum 19.2. The fills run from the
# largest extent (first here, drawn underneath) up to today's; every extent's outline lies above all the fills, the
# largest on top, so an extent that adds no land to a smaller one still shows as a line. Climate-emergent land is
# zoning minus baseline: as a fill, it and baseline would cover zoning whatever the order, so it is a line only, above
# everything.
EXTENT_ORDER = ("highend", "zoning", "stormwater", "baseline")
EMERGENT_LINE_MM = 0.6  # assumption: display choice, width of the climate-emergent line in mm
OUTLINE_MM = 0.26  # assumption: display choice, width of a filled polygon's outline in mm
# Flood-source layer and raster: source name (spec.FLOOD_SOURCE_CODES) -> (colour, label). assumption: display choice;
# the overlap stands out in raspberry between the sea's dark blue and the rivers' light blue, drawn at SOURCE_OPACITY.
FLOOD_SOURCES: dict[str, tuple[str, str]] = {
    "sea": ("#184f95", "Sea only"),
    "river": ("#6da7ec", "River only"),
    "both": ("#c2407a", "Sea and river"),
    "rain": ("#e8a33d", "Rain ponding only"),
}
AREA_HA_DECIMALS = 3  # limit: decimal places of a polygon's area in hectares (flood extents and sources)
CLASS_ALPHA = 255  # definition: a class colour drawn fully opaque (QGIS alpha runs 0-255)
CLASS_OPACITY = 0.85  # assumption: layer opacity of the classed flood rasters, so the map below shows through
# assumption: the flood sources (raster and GeoPackage layer) are drawn opaque, so colour-blind readers can tell the sea
# from the overlap. A palette check (OKLab x100, all pairs, simulated colour blindness; below 6 fails, 6 to 8 needs a
# second cue) put the sea #184f95 and the former overlap purple #7b2cbf 7.1 apart for protanopia when opaque, 5.6 at
# 0.85 and 3.8 at 0.63 (the layer's former fill alpha 160). With #c2407a the closest pair is 8.6 (protanopia) and 26.3
# for normal vision when opaque, but only 6.4 at CLASS_OPACITY's 0.85.
SOURCE_OPACITY = 1.0
# assumption: display choice, (line width mm, colour) for Strahler orders 1, 2, ... ; the last class covers all
# higher orders.
STRAHLER_STYLE = [(0.25, "#9ec5f4"), (0.45, "#6da7ec"), (0.7, "#3987e5"), (1.0, "#2a78d6"),
                  (1.35, "#256abf"), (1.75, "#184f95"), (2.2, "#0d366b"), (2.7, "#0a2a55")]
# assumption: display choice, flood-depth style classes (upper bound m, colour, label)
DEPTH_CLASSES = [(0.5, "#cde2fb", "0.05–0.5 m"), (1.0, "#6da7ec", "0.5–1 m"),
                 (2.0, "#256abf", "1–2 m"), (float("inf"), "#0d366b", "> 2 m")]


def available() -> bool:
    try:
        import pyogrio  # noqa: F401
        import rasterio  # noqa: F401
        import shapely  # noqa: F401
    except ImportError:
        return False
    return True


# ---------------------------------------------------------------------------
# Vector layers
# ---------------------------------------------------------------------------

def _transform(res: AnalysisResult):
    from rasterio.transform import from_origin

    dem = res.inputs.dem
    return from_origin(dem.xll, dem.yll + dem.shape[0] * dem.cellsize, dem.cellsize, dem.cellsize)


def _polygonize(values: np.ndarray, mask: np.ndarray, transform) -> list[tuple[int, object]]:
    """(value, Polygon) for each 4-connected region of equal value under ``mask``."""
    from rasterio.features import shapes
    from shapely.geometry import shape

    return [(int(v), shape(g)) for g, v in shapes(values.astype(np.int32), mask=mask, transform=transform, connectivity=4)]


def _by_value(pairs) -> dict[int, object]:
    from shapely.geometry import MultiPolygon

    groups: dict[int, list] = {}
    for v, poly in pairs:
        groups.setdefault(v, []).append(poly)
    # Regions from one polygonize pass are disjoint, so no union is needed.
    return {v: MultiPolygon(polys) for v, polys in groups.items()}


def vector_layers(res: AnalysisResult) -> dict[str, dict]:
    """Layers as ``{name: {"geometry_type", "geoms": [shapely], "fields": {name: list}}}`` in the run's CRS."""
    from shapely.geometry import LineString, MultiPolygon

    from . import terrain

    t = _transform(res)
    ha = res.inputs.dem.cell_area / 1e4
    valid = res.inputs.dem.valid
    layers: dict[str, dict] = {}

    zones = _by_value(_polygonize(res.zones, res.zones > 0, t))
    codes = sorted(zones)
    layers["planning_zones"] = {
        "geometry_type": "MultiPolygon",
        "geoms": [zones[c] for c in codes],
        "fields": {
            "code": codes,
            "zone": [ZONES[c][0] for c in codes],
            "guidance": [ZONES[c][1] for c in codes],
            "area_ha": [round(float(np.count_nonzero(res.zones == c) * ha), 2) for c in codes],
        },
    }

    masks = {role: res.role(role).flooded for role in res.roles}
    masks["climate_emergent"] = res.climate_emergent
    geoms, f_ext, f_case, f_area = [], [], [], []
    for extent, m in masks.items():
        if extent not in EXTENTS:
            continue
        case = res.role(extent).key if extent in res.roles else res.role("zoning").key
        for _, poly in _polygonize(m.astype(np.int32), m & valid, t):
            geoms.append(MultiPolygon([poly]))
            f_ext.append(extent)
            f_case.append(case)
            f_area.append(round(poly.area / M2_PER_HA, AREA_HA_DECIMALS))
    layers["flood_extents"] = {
        "geometry_type": "MultiPolygon",
        "geoms": geoms,
        "fields": {"extent": f_ext, "case_key": f_case, "area_ha": f_area},
    }

    # One feature per connected patch of one source in one result, as for the flood extents.
    geoms, f_case, f_src, f_area = [], [], [], []
    for r in res.results:
        for code, poly in _polygonize(r.flood_source, (r.flood_source > 0) & valid, t):
            geoms.append(MultiPolygon([poly]))
            f_case.append(r.key)
            f_src.append(spec.FLOOD_SOURCE_CODES[code])
            f_area.append(round(poly.area / M2_PER_HA, AREA_HA_DECIMALS))
    layers["flood_sources"] = {
        "geometry_type": "MultiPolygon",
        "geoms": geoms,
        "fields": {"case_key": f_case, "source": f_src, "area_ha": f_area},
    }

    basins = _by_value(_polygonize(res.basins, res.basins > 0, t))
    rows = [r for r in res.basin_table if r["basin"] in basins]
    layers["basins"] = {
        "geometry_type": "MultiPolygon",
        "geoms": [basins[r["basin"]] for r in rows],
        "fields": {k: [r[k] for r in rows] for k in (res.basin_table[0] if res.basin_table else {"basin": 0})},
    }

    segs = list(terrain.stream_segments(res.inputs.dem, res.graph, res.streams, res.acc_cells, res.stream_order))
    layers["streams"] = {
        "geometry_type": "LineString",
        "geoms": [LineString([(x0, y0), (x1, y1)]) for x0, y0, x1, y1, *_ in segs],
        "fields": {"upstream_km2": [round(a, 4) for *_, a, _ in segs], "strahler": [o for *_, o in segs]},
    }
    return layers


def write_geopackage(res: AnalysisResult, path: str, label: str | None = None) -> str:
    """Write :func:`vector_layers`, the format metadata table and QGIS styles to a GeoPackage at ``path``.

    Layer names, field names and field types follow :mod:`hydroplan.spec`.
    """
    import pyogrio.raw
    import shapely

    if os.path.exists(path):
        os.remove(path)
    for name, layer in vector_layers(res).items():
        geoms = np.array(shapely.to_wkb(layer["geoms"]) if layer["geoms"] else [], dtype=object)
        fields = list(spec.GPKG_LAYERS[name].fields)
        data = [np.asarray(layer["fields"][f], dtype=_NUMPY_TYPES[spec.GPKG_LAYERS[name].fields[f]]) for f in fields]
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", "'crs' was not provided")  # synthetic/unreferenced grids
            pyogrio.raw.write(path, geoms, data, fields, layer=name, driver="GPKG",
                              geometry_type=layer["geometry_type"], crs=res.inputs.dem.crs)
    write_gpkg_meta(path, {
        "format_version": spec.FORMAT_VERSION,
        "hydroplan_version": __version__,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "label": label or "",
        "crs": res.inputs.dem.crs or "",
        "roles": json.dumps(res.roles),
    })
    write_gpkg_styles(path, VECTOR_STYLES)
    return path


def write_gpkg_meta(path: str, meta: dict[str, str]) -> None:
    """Key/value table ``hydroplan_meta``, registered as GeoPackage attributes so GDAL and QGIS list it."""
    con = sqlite3.connect(path)
    try:
        con.execute(f"CREATE TABLE IF NOT EXISTS {spec.GPKG_META_TABLE} (key TEXT PRIMARY KEY NOT NULL, value TEXT)")
        con.execute(
            "INSERT OR IGNORE INTO gpkg_contents (table_name, data_type, identifier, last_change) "
            "VALUES (?, 'attributes', ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))",
            (spec.GPKG_META_TABLE, spec.GPKG_META_TABLE),
        )
        con.executemany(f"INSERT OR REPLACE INTO {spec.GPKG_META_TABLE} (key, value) VALUES (?, ?)", list(meta.items()))
        con.commit()
    finally:
        con.close()


def read_gpkg_meta(path: str) -> dict[str, str]:
    """The ``hydroplan_meta`` table as a dict (empty for GeoPackages written before format 1.0)."""
    con = sqlite3.connect(path)
    try:
        return dict(con.execute(f"SELECT key, value FROM {spec.GPKG_META_TABLE}").fetchall())
    except sqlite3.OperationalError:
        return {}
    finally:
        con.close()


def write_gpkg_styles(path: str, styles: dict[str, str]) -> None:
    """Store QML styles as each layer's default in the GeoPackage ``layer_styles`` table (read by QGIS)."""
    con = sqlite3.connect(path)
    try:
        con.execute(
            "CREATE TABLE IF NOT EXISTS layer_styles (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "f_table_catalog TEXT(256), f_table_schema TEXT(256), f_table_name TEXT(256), "
            "f_geometry_column TEXT(256), styleName TEXT(30), styleQML TEXT, styleSLD TEXT, "
            "useAsDefault BOOLEAN, description TEXT, owner TEXT(30), ui TEXT(30), "
            "update_time DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        con.execute(
            "INSERT OR IGNORE INTO gpkg_contents (table_name, data_type, identifier, last_change) "
            "VALUES ('layer_styles', 'attributes', 'layer_styles', strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))"
        )
        layers = {r[0]: r[1] for r in con.execute("SELECT table_name, column_name FROM gpkg_geometry_columns")}
        for table, qml in styles.items():
            if table not in layers:
                continue
            con.execute("DELETE FROM layer_styles WHERE f_table_name = ?", (table,))
            con.execute(
                "INSERT INTO layer_styles (f_table_catalog, f_table_schema, f_table_name, f_geometry_column, "
                "styleName, styleQML, styleSLD, useAsDefault, description, owner, ui) "
                "VALUES ('', '', ?, ?, ?, ?, '', 1, 'hydroplan default', '', '')",
                (table, layers[table], f"hydroplan {table}", qml),
            )
        con.commit()
    finally:
        con.close()


def write_raster_styles(raster_paths: dict[str, str]) -> list[str]:
    """Write ``<raster>.qml`` sidecars, which QGIS loads automatically, for the key result rasters."""
    written = []
    for name, path in raster_paths.items():
        qml = raster_style(name)
        if qml and path.endswith((".tif", ".asc")):
            out = os.path.splitext(path)[0] + ".qml"
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(qml)
            written.append(out)
    return written


# ---------------------------------------------------------------------------
# QML (QGIS style) generation
# ---------------------------------------------------------------------------

def _rgba(hex_colour: str, alpha: int = 255) -> str:
    h = hex_colour.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + f",{alpha}"


def _opts(**kv: str) -> str:
    return "".join(f'<Option name="{k}" type="QString" value="{escape(str(v))}"/>' for k, v in kv.items())


def _layer(cls: str, opts: str, level: int = 0) -> str:
    """One symbol layer. With symbol levels on, QGIS draws every layer in order of its ``level`` (its pass)."""
    return f'<layer class="{cls}" enabled="1" locked="0" pass="{level}"><Option type="Map">{opts}</Option></layer>'


def _symbol(kind: str, layers: str, name: str = "0") -> str:
    return f'<symbol type="{kind}" name="{name}" alpha="1" clip_to_extent="1" force_rhr="0">{layers}</symbol>'


def _fill_layer(colour: str, alpha: int, outline: str | None = None, level: int = 0) -> str:
    o = _opts(color=_rgba(colour, alpha), style="solid",
              outline_color=_rgba(outline or colour), outline_style="solid" if outline else "no",
              outline_width=f"{OUTLINE_MM}", outline_width_unit="MM")
    return _layer("SimpleFill", o, level)


def _outline_layer(colour: str, width: float, level: int = 0) -> str:
    o = _opts(color=_rgba(colour, 0), style="no", outline_color=_rgba(colour), outline_style="solid",
              outline_width=f"{width}", outline_width_unit="MM")
    return _layer("SimpleFill", o, level)


def _fill(colour: str, alpha: int = 200, outline: str | None = None, name: str = "0") -> str:
    return _symbol("fill", _fill_layer(colour, alpha, outline), name)


def _outline(colour: str, width: float, name: str = "0") -> str:
    return _symbol("fill", _outline_layer(colour, width), name)


def _line(colour: str, width: float, name: str = "0") -> str:
    o = _opts(line_color=_rgba(colour), line_style="solid", line_width=f"{width}", line_width_unit="MM",
              capstyle="round", joinstyle="round")
    return _symbol("line", _layer("SimpleLine", o), name)


def _extent_symbol(extent: str, colour: str, name: str) -> str:
    """A flood extent drawn as EXTENT_ORDER says: fills nested from the largest up, then the outlines with the largest
    on top, then the climate-emergent line."""
    n = len(EXTENT_ORDER)
    if extent == "climate_emergent":
        return _symbol("fill", _outline_layer(colour, EMERGENT_LINE_MM, 2 * n), name)
    i = EXTENT_ORDER.index(extent)
    return _symbol("fill", _fill_layer(colour, CLASS_ALPHA, level=i) + _outline_layer(colour, OUTLINE_MM, 2 * n - 1 - i), name)


def _qml(body: str) -> str:
    return f"<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>\n<qgis version=\"3.34.0\" styleCategories=\"Symbology\">{body}</qgis>\n"


def _categorized(attr: str, cats: list[tuple[object, str, str]], symbol, levels: bool = False) -> str:
    """``cats`` = [(value, label, colour)]; ``symbol(value, colour, name)`` builds each symbol. With ``levels``, QGIS
    draws the symbols' layers in order of their pass rather than feature by feature."""
    c = "".join(f'<category value="{escape(str(v))}" label="{escape(lbl)}" symbol="{i}" render="true"/>'
                for i, (v, lbl, _) in enumerate(cats))
    s = "".join(symbol(v, col, str(i)) for i, (v, _, col) in enumerate(cats))
    return _qml(f'<renderer-v2 type="categorizedSymbol" attr="{attr}" forceraster="0" symbollevels="{int(levels)}" '
                f'enableorderby="0"><categories>{c}</categories><symbols>{s}</symbols></renderer-v2>')


def _graduated(attr: str, ranges: list[tuple[float, float, str]], symbols: list[str]) -> str:
    """``ranges`` = [(lower, upper, label)], one symbol each."""
    r = "".join(f'<range lower="{lo}" upper="{hi}" label="{escape(lbl)}" symbol="{i}" render="true"/>'
                for i, (lo, hi, lbl) in enumerate(ranges))
    return _qml(f'<renderer-v2 type="graduatedSymbol" attr="{attr}" graduatedMethod="GraduatedColor" forceraster="0" '
                f'symbollevels="0" enableorderby="0"><ranges>{r}</ranges><symbols>{"".join(symbols)}</symbols></renderer-v2>')


def _single(symbol: str) -> str:
    return _qml(f'<renderer-v2 type="singleSymbol" forceraster="0" symbollevels="0" enableorderby="0">'
                f"<symbols>{symbol}</symbols></renderer-v2>")


# assumption: display choices for the vector layers' QGIS styles: fill alpha 190 (zones), flood extents opaque and
# nested (EXTENT_ORDER), flood sources opaque (SOURCE_OPACITY), basin outline 0.4 mm; Strahler classes span each order
# +/- 0.5, the last up to 999.
VECTOR_STYLES: dict[str, str] = {
    "planning_zones": _categorized("code", [(c, n, col) for c, (n, _, col) in ZONES.items()],
                                   lambda _, col, name: _fill(col, 190, name=name)),
    "flood_extents": _categorized("extent", [(k, lbl, col) for k, (col, lbl) in EXTENTS.items()], _extent_symbol,
                                  levels=True),
    "flood_sources": _categorized("source", [(k, lbl, col) for k, (col, lbl) in FLOOD_SOURCES.items()],
                                  lambda _, col, name: _fill(col, round(SOURCE_OPACITY * CLASS_ALPHA), outline=col, name=name)),
    "basins": _single(_outline("#52514e", 0.4)),
    # Width and depth of colour grow with Strahler order: headwaters thin and light, trunk channels bold.
    "streams": _graduated("strahler", [(o - 0.5, o + 0.5 if o < len(STRAHLER_STYLE) else 999,
                                        f"Order {o}" if o < len(STRAHLER_STYLE) else f"Order {o}+")
                                       for o in range(1, len(STRAHLER_STYLE) + 1)],
                          [_line(col, w, name=str(i)) for i, (w, col) in enumerate(STRAHLER_STYLE)]),
}


def _raster_qml(items: list[tuple[float, str, int, str]], ramp: str, opacity: float = 1.0) -> str:
    """Single-band pseudocolour; ``items`` = [(value, colour, alpha, label)], ``ramp`` EXACT or DISCRETE."""
    its = "".join(f'<item value="{v}" color="{c}" alpha="{a}" label="{escape(lbl)}"/>' for v, c, a, lbl in items)
    finite = [v for v, *_ in items if np.isfinite(v)]
    lo, hi = min(finite), max(finite)
    return _qml(
        f'<pipe><rasterrenderer type="singlebandpseudocolor" band="1" opacity="{opacity}" alphaBand="-1" '
        f'classificationMin="{lo}" classificationMax="{hi}"><rastershader>'
        f'<colorrampshader colorRampType="{ramp}" classificationMode="1" clip="0" minimumValue="{lo}" maximumValue="{hi}">'
        f"{its}</colorrampshader></rastershader></rasterrenderer></pipe>"
    )


def raster_style(name: str) -> str | None:
    """QML for a result raster by its output name, or None to leave QGIS defaults."""
    if name == "planning_zones":
        return _raster_qml([(float(c), col, 255, n) for c, (n, _, col) in ZONES.items()], "EXACT", 0.8)
    if name.startswith(("flood_depth_", "riverine_depth_", "coastal_depth_")):
        items = [(FLOOD_MIN_DEPTH_M, "#ffffff", 0, "dry")] + [(v, c, CLASS_ALPHA, lbl) for v, c, lbl in DEPTH_CLASSES]
        return _raster_qml(items, "DISCRETE", CLASS_OPACITY)
    if name.startswith("flood_source_"):
        items = [(0.0, "#ffffff", 0, "not flooded")] + [
            (float(code), FLOOD_SOURCES[src][0], CLASS_ALPHA, FLOOD_SOURCES[src][1]) for code, src in spec.FLOOD_SOURCE_CODES.items()]
        return _raster_qml(items, "EXACT", SOURCE_OPACITY)
    if name == "climate_emergent_flood":
        return _raster_qml([(1.0, EXTENTS["climate_emergent"][0], 255, EXTENTS["climate_emergent"][1])], "EXACT")
    if name == "highend_flood":  # opaque, like the flood_extents layer (EXTENT_ORDER)
        return _raster_qml([(1.0, EXTENTS["highend"][0], 255, EXTENTS["highend"][1])], "EXACT")
    if name == "streams":
        return _raster_qml([(1.0, "#2a78d6", 255, "stream")], "EXACT")
    if name == "stream_order":
        n = len(STRAHLER_STYLE)
        items = [(0.5, "#ffffff", 0, "not a stream")] + [
            (o + 0.5 if o < n else float("inf"), col, 255, f"Order {o}" if o < n else f"Order {o}+")
            for o, (_, col) in enumerate(STRAHLER_STYLE, 1)]
        return _raster_qml(items, "DISCRETE")
    return None
