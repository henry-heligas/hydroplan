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
            "update_time DATETIME DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')))"  # ISO 8601, as GeoPackage wants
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


def _graduated(attr: str, ranges: list[tuple[float, float, str]], symbols: list[str], levels: bool = False) -> str:
    """``ranges`` = [(lower, upper, label)], one symbol each. With ``levels``, QGIS draws the symbols' layers in order
    of their pass rather than feature by feature."""
    r = "".join(f'<range lower="{lo}" upper="{hi}" label="{escape(lbl)}" symbol="{i}" render="true"/>'
                for i, (lo, hi, lbl) in enumerate(ranges))
    return _qml(f'<renderer-v2 type="graduatedSymbol" attr="{attr}" graduatedMethod="GraduatedColor" forceraster="0" '
                f'symbollevels="{int(levels)}" enableorderby="0"><ranges>{r}</ranges><symbols>{"".join(symbols)}</symbols></renderer-v2>')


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


# ---------------------------------------------------------------------------
# A package's map: the ground under the results, the streets over them, the model's channels
# ---------------------------------------------------------------------------
# assumption: display choices for the QGIS project of a package (hydroplan.package). The ground is the owner's "99%
# invisible basemap", the ground of the City Connectivity paper's Figure 1: water #F2F5F7 and rivers #E7ECF0, barely
# off white land, so the flooding reads first. Streets and railways are drawn above the flooding, faint, so the
# reader can find a place in flooded land. Their widths are metres on the ground (QGIS "meters at scale"), the way
# urban-morpho-engine's style library draws them (railways_default.qml: 4 m wide, dashed 6;4 m), so the network
# thickens as one zooms in, like a drawing at a larger scale; a line never draws thinner than MIN_LINE_MM.
GROUND_LAND = "#ffffff"
GROUND_WATER = "#f2f5f7"
GROUND_RIVER = "#e7ecf0"
CONTEXT_GREY = "#a9a9a4"  # assumption: display choice, streets and railways over the flooding
CONTEXT_OPACITY = 0.7  # assumption: display choice, so a street over a flood shows as a faint line, not a cut
COASTLINE_MM = 0.2  # assumption: display choice, the coastline's width on the ground, in mm
WATERWAY_MM = 0.3  # assumption: display choice, the rivers' and streams' width on the ground, in mm
MIN_LINE_MM = 0.08  # assumption: display choice, the thinnest a line in metres on the ground may draw, in mm
LABEL_INK = "#4a6a8a"  # assumption: display choice, names of water in a muted blue, italic, as maps letter water
# assumption: display choice. Streets by OpenStreetMap highway class: (legend label, classes, width in metres on the
# ground, the largest scale denominator at which they show, None for every scale). Minor streets appear only from
# 1:25,000, secondary roads from 1:60,000, so a whole city does not turn grey.
STREET_CLASSES: list[tuple[str, tuple[str, ...], float, int | None]] = [
    ("Main roads", ("motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link"), 16.0, None),
    ("Secondary and tertiary roads", ("secondary", "secondary_link", "tertiary", "tertiary_link"), 9.0, 60000),
    ("Other streets", (), 5.0, 25000),  # every other class
]
# assumption: display choice, railways borrowed from urban-morpho-engine's railways_default.qml (a dashed grey line in
# metres on the ground), the dash taken from its 6;4 m to 60;40 m so it reads as a railway at a city's scale.
RAIL_WIDTH_M = 6.0
RAIL_DASH_M = (60.0, 40.0)  # assumption: display choice (above), dash and gap in metres on the ground
CHANNEL_MIN_MM = 0.15  # assumption: display choice, the thinnest the model's channels draw, in mm
# assumption: display choices for the model's channels by Strahler order, taken from the owner's own drawings of
# channels by Strahler order (9 December 2026: "more hierarchical/weighted for strahler order"). The tone deepens with
# the order as on the portfolio's axonometric (orders 1 to 4; a higher order takes the deepest). The width grows evenly
# with the order as on the portfolio's boards and sections: 0.2 + 0.15 x order, in points. On the map the width is
# metres on the ground, scaled so that order 1 is one grid cell wide (the run leaves its channel cells out of the flood
# sources, and a channel narrower than its cell would leave a dry line down a flooded river); the boards' width in
# points is the least a channel draws, so the orders still read when one zooms out. Higher orders draw on top, as the
# owner's own QGIS transit styles draw the busiest routes over the rest.
CHANNEL_TONES = ("#9ec3cf", "#76a9b9", "#4f8fa2", "#2a6a7d")
CHANNEL_WIDTH_PT = (0.2, 0.15)  # assumption: display choice (above), the base and the step per order, in points
ORDER_HALF = 0.5  # definition: an order's class reaches half an order either side of it, so each whole order is one class
MIN_MM_PLACES = 3  # definition: a channel's least width is written to the thousandth of a millimetre
PT_MM = 25.4 / 72  # definition: one typographic point in millimetres
# assumption: display choice, street names borrowed from urban-morpho-engine's style library (streets_edges_labels.qml):
# 10 m tall on the ground in #323232, on a 2 m halo of #fafafa, laid along the line, so they grow with the streets,
# which are drawn in metres on the ground too. Two changes: a street split at every junction is named once (its lines
# merge by name, as the water's do); and a name smaller than STREET_LABEL_MIN_PX on the screen is not drawn, so the
# names come in from about 1:7,500 instead of crowding a whole city. Water names win where the two collide.
STREET_LABEL_M = 10.0
STREET_LABEL_HALO_M = 2.0
STREET_LABEL_INK = "#323232"
STREET_LABEL_HALO = "#fafafa"
STREET_LABEL_MIN_PX = 5  # assumption: display choice (above), the smallest name drawn, in screen pixels
STREET_LABEL_PRIORITY = 3  # assumption: display choice, QGIS label priority (0 to 10), below the water's 5


def _scale_mm(min_mm: float) -> str:
    """QGIS map-unit scale text: no scale limits, a minimum size in mm, no maximum."""
    return f"3x:0,0,1,{min_mm},0,0"


def _line_m(colour: str, width_m: float, min_mm: float = MIN_LINE_MM, dash_m: tuple[float, float] | None = None,
            cap: str = "flat", name: str = "0", opacity: float = 1.0, level: int = 0) -> str:
    """A line whose width (and dash) are metres on the ground; ``level`` is its pass when symbol levels are on."""
    o = _opts(line_color=_rgba(colour), line_style="solid", line_width=f"{width_m}",
              line_width_unit="RenderMetersInMapUnits", width_map_unit_scale=_scale_mm(min_mm),
              capstyle=cap, joinstyle="round", use_custom_dash="1" if dash_m else "0",
              customdash=";".join(f"{d:g}" for d in dash_m) if dash_m else "5;2",
              customdash_unit="RenderMetersInMapUnits", customdash_map_unit_scale="3x:0,0,0,0,0,0")
    return (f'<symbol type="line" name="{name}" alpha="{opacity}" clip_to_extent="1" force_rhr="0">'
            f'{_layer("SimpleLine", o, level)}</symbol>')


def _plain_fill(colour: str, name: str = "0") -> str:
    o = _opts(color=_rgba(colour), style="solid", outline_color=_rgba(colour), outline_style="no",
              outline_width="0", outline_width_unit="MM")
    return _symbol("fill", _layer("SimpleFill", o), name)


def _rules(rules: list[tuple[str, str, str, int | None]]) -> str:
    """Rule-based renderer: ``rules`` = [(filter, label, symbol XML, largest scale denominator or None)]."""
    r = "".join(f'<rule key="r{i}" filter={_attr(f)} label={_attr(lbl)} symbol="{i}"'
                + (f' scalemaxdenom="{d}"' if d else "") + "/>" for i, (f, lbl, _, d) in enumerate(rules))
    s = "".join(sym.replace('name="0"', f'name="{i}"', 1) for i, (_, _, sym, _) in enumerate(rules))
    return _qml(f'<renderer-v2 type="RuleRenderer" forceraster="0" symbollevels="0" enableorderby="0">'
                f'<rules key="root">{r}</rules><symbols>{s}</symbols></renderer-v2>')


def _attr(text: str) -> str:
    return f'"{escape(text, quote=True)}"'


def _sql_list(values: tuple[str, ...] | list[str]) -> str:
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


def street_style() -> str:
    named = [c for _, classes, _, _ in STREET_CLASSES for c in classes]
    rules = []
    for label, classes, width, denom in STREET_CLASSES:
        where = f'"highway" IN ({_sql_list(classes)})' if classes else f'"highway" NOT IN ({_sql_list(named)})'
        rules.append((where, label, _line_m(CONTEXT_GREY, width, opacity=CONTEXT_OPACITY), denom))
    labeling = (
        '<labeling type="simple"><settings calloutType="simple">'
        f'<text-style fieldName="name" isExpression="0" fontSize="{STREET_LABEL_M:g}" '
        'fontSizeUnit="RenderMetersInMapUnits" fontSizeMapUnitScale="3x:0,0,0,0,0,0" fontItalic="0" '
        f'textColor="{_rgba(STREET_LABEL_INK)}" textOpacity="1" fontWeight="50" multilineHeight="1" capitalization="0">'
        f'<text-buffer bufferDraw="1" bufferSize="{STREET_LABEL_HALO_M:g}" bufferSizeUnits="RenderMetersInMapUnits" '
        f'bufferSizeMapUnitScale="3x:0,0,0,0,0,0" bufferColor="{_rgba(STREET_LABEL_HALO)}" bufferOpacity="1" '
        'bufferNoFill="1" bufferJoinStyle="128"/></text-style>'
        '<text-format wrapChar="" multilineAlign="0" autoWrapLength="0" plussign="0"/>'
        f'<placement placement="2" placementFlags="9" dist="0" distUnits="MM" repeatDistance="0" '
        f'priority="{STREET_LABEL_PRIORITY}" overrunDistance="0"/>'
        '<rendering scaleVisibility="0" mergeLines="1" obstacle="1" labelPerPart="0" displayAll="0" '
        'upsidedownLabels="0" limitNumLabels="0" minFeatureSize="0" drawLabels="1" fontLimitPixelSize="1" '
        f'fontMinPixelSize="{STREET_LABEL_MIN_PX}" fontMaxPixelSize="10000"/>'
        "</settings></labeling>")
    return _with_labeling(_rules(rules), labeling)


def _with_labeling(qml: str, labeling: str) -> str:
    """``qml`` with a <labeling> element added and its labels switched on."""
    head, tail = qml.rsplit("</qgis>", 1)
    head = head.replace('styleCategories="Symbology"', 'styleCategories="Symbology|Labeling" labelsEnabled="1"', 1)
    return f"{head}{labeling}</qgis>{tail}"


def water_labels(qml: str, where: str, field: str = "name") -> str:
    """``qml`` with labels added: the ``field`` of the features ``where`` selects, in italic blue, curved along the
    line, merged across segments."""
    labeling = (
        '<labeling type="rule-based"><rules key="root"><rule key="l0" filter=' + _attr(where) + ' description="Names">'
        '<settings calloutType="simple">'
        f'<text-style fieldName={_attr(field)} isExpression="0" fontSize="8" fontSizeUnit="Point" fontItalic="1" '
        f'textColor="{_rgba(LABEL_INK)}" textOpacity="1" fontWeight="50" multilineHeight="1" capitalization="0">'
        '<text-buffer bufferDraw="1" bufferSize="0.7" bufferSizeUnits="MM" bufferColor="255,255,255,255" '
        'bufferOpacity="0.85" bufferNoFill="1" bufferJoinStyle="128"/></text-style>'
        '<text-format wrapChar="" multilineAlign="0" autoWrapLength="0" plussign="0"/>'
        '<placement placement="3" placementFlags="10" dist="0.5" distUnits="MM" maxCurvedCharAngleIn="25" '
        'maxCurvedCharAngleOut="-25" repeatDistance="0" priority="5" overrunDistance="0"/>'
        '<rendering scaleVisibility="0" mergeLines="1" obstacle="1" labelPerPart="0" displayAll="0" '
        'upsidedownLabels="0" limitNumLabels="0" minFeatureSize="0" drawLabels="1"/>'
        "</settings></rule></rules></labeling>")
    return _with_labeling(qml, labeling)


def channel_style(cell_m: float) -> str:
    """The model's channels one grid cell wide, in the rivers' flood colour. The run leaves its channel cells out of
    the flood sources (the stage is set through each cell's drainage cell, and a channel cell has none), so without
    them a flooded river would show a dry line down its middle."""
    return _single(_line_m(FLOOD_SOURCES["river"][0], cell_m, min_mm=CHANNEL_MIN_MM, cap="round"))


def strahler_channel_style(cell_m: float, orders: list[int]) -> str:
    """The model's channels weighted and toned by Strahler order (CHANNEL_TONES, CHANNEL_WIDTH_PT): one class for each
    order in ``orders``, order 1 one grid cell wide, the highest order drawn on top."""
    base, step = CHANNEL_WIDTH_PT
    ranges, symbols = [], []
    for i, o in enumerate(sorted(set(orders)) or [1]):
        pt = base + step * o
        tone = CHANNEL_TONES[min(o, len(CHANNEL_TONES)) - 1]
        ranges.append((o - ORDER_HALF, o + ORDER_HALF, f"Order {o}"))
        symbols.append(_line_m(tone, cell_m * pt / (base + step), min_mm=round(pt * PT_MM, MIN_MM_PLACES), cap="round",
                               name=str(i), level=o))
    return _graduated("strahler", ranges, symbols, levels=True)


# The ground and context styles a package reference may name ("style" in its config): (QML, place), where "ground"
# lies under the results and "over" above them.
def basemap_styles() -> dict[str, tuple[str, str]]:
    return {
        "land": (_single(_plain_fill(GROUND_LAND)), "ground"),
        "sea": (_single(_plain_fill(GROUND_WATER)), "ground"),
        "water": (_single(_plain_fill(GROUND_WATER)), "ground"),
        "coastline": (_single(_line(GROUND_RIVER, COASTLINE_MM)), "ground"),
        "waterways": (_single(_line(GROUND_RIVER, WATERWAY_MM)), "ground"),
        "streets": (street_style(), "over"),
        "railways": (_single(_line_m(CONTEXT_GREY, RAIL_WIDTH_M, dash_m=RAIL_DASH_M, opacity=CONTEXT_OPACITY)), "over"),
    }
