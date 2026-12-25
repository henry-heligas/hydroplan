"""A QGIS project for a package: the layers grouped, ordered and styled, with every layer's credit in its metadata.

The project is written twice, with the same XML: as ``<site>.qgz`` beside the GeoPackage (open it like any project) and
inside the GeoPackage's ``qgis_projects`` table (QGIS lists it under the GeoPackage in the Browser panel). Layer paths
are relative ("./<site>.gpkg|layername=<layer>"), so the folder can be moved or shared as it is.

The format is the one urban-morpho-engine's ``src/io/qgis_project.py`` took from a project QGIS 3.44 saved into a
GeoPackage: ``content`` is the hex text of a zip holding the .qgs file. Two things differ on purpose: layer ids are
fixed (the layer's name and its place), so the same package gives the same project; and the stored metadata names
the tool, not the person who ran it.
"""

from __future__ import annotations

import base64
import io
import json
import re
import sqlite3
import zipfile
from dataclasses import dataclass, field
from xml.sax.saxutils import escape, quoteattr

QGIS_VERSION = "3.34.0"  # assumption: the oldest QGIS the project is written for (the 3.34 long-term release)
# The corners of QGIS's map decorations (QgsDecorationItem::Placement, src/app/decorations, 3.34).
BOTTOM_LEFT = 0  # definition: QgsDecorationItem::BottomLeft
BOTTOM_RIGHT = 3  # definition: QgsDecorationItem::BottomRight
BOTTOM_CENTRE = 5  # definition: QgsDecorationItem::BottomCenter
# assumption: display choices for the map's furniture, the print portfolio's (the owner's rule: "The portfolio style
# one should be used everywhere"): one muted ink #7a7a7a, the scale bar bottom left and the north mark bottom right,
# the credit between them. The north mark is the portfolio's: an open circle of radius 1.4 mm in a 0.1 mm line, with
# one 0.2 mm tick from its centre to the top, no letter and no arrowhead. QGIS's own canvas scale bar cannot rank its
# ticks as the portfolio's does; its "tick down" style (a line with end ticks) is the nearest.
FURNITURE_INK = "122,122,122,255"
MARGIN_MM = 4  # assumption: display choice (above), the furniture's distance from the map's edges
SCALE_BAR_TICK_DOWN = 0  # definition: QgsDecorationScaleBar style 0, "Tick Down"
SCALE_BAR_PREFERRED_M = 1000  # assumption: display choice, a round length QGIS snaps from as one zooms
NORTH_MARK_MM = 3.0  # definition: the north mark's size, the circle 2.8 mm across and its line
NORTH_MARK_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="3mm" height="3mm" viewBox="0 0 3 3">'
                  '<circle cx="1.5" cy="1.5" r="1.4" fill="none" stroke="#7a7a7a" stroke-width="0.1"/>'
                  '<line x1="1.5" y1="1.5" x2="1.5" y2="0.1" stroke="#7a7a7a" stroke-width="0.2"/></svg>')
CREDIT_PT = 6.5  # assumption: display choice, the credit's type size in points
SCALE_BAR_PT = 7  # assumption: display choice, the scale bar's type size in points
ZIP_DATE = (1980, 1, 1, 0, 0, 0)  # definition: the earliest date a zip entry holds, fixed so a project gives the same bytes
# GeoPackage geometry type (gpkg_geometry_columns, upper case) -> (QGIS geometry family, QGIS wkbType name)
GEOMETRY = {"POINT": ("Point", "Point"), "MULTIPOINT": ("Point", "MultiPoint"),
            "LINESTRING": ("Line", "LineString"), "MULTILINESTRING": ("Line", "MultiLineString"),
            "POLYGON": ("Polygon", "Polygon"), "MULTIPOLYGON": ("Polygon", "MultiPolygon"),
            None: ("No geometry", "NoGeometry")}


@dataclass
class Layer:
    """One layer of the project: a GeoPackage table, optionally filtered, with its styles (name -> QML)."""

    table: str
    title: str
    geometry: str | None  # GeoPackage geometry type, None for a table without geometry
    styles: dict[str, str] = field(default_factory=dict)  # the first is the one drawn
    visible: bool = True
    subset: str = ""  # an OGR filter, e.g. "case_key" = 'present/existing'
    abstract: str = ""
    rights: str = ""  # the attribution line the layer needs
    licence: str = ""
    use: str = ""  # conditions of use (QGIS's usage constraint), e.g. what the results must not be used for


@dataclass
class Group:
    name: str
    layers: list[Layer]
    visible: bool = True
    exclusive: bool = False  # one layer at a time; ticking another unticks the first
    expanded: bool = True


def _qml_parts(qml: str) -> tuple[dict[str, str], str, str]:
    """(root attributes, inner XML, whole <qgis> element) of a QML text, kept as text so nothing is re-serialised."""
    start = re.search(r"<qgis\b([^>]*)>", qml)
    end = qml.rindex("</qgis>")
    attrs = dict(re.findall(r'(\w+)="([^"]*)"', start.group(1)))
    return attrs, qml[start.end():end], qml[start.start():end + len("</qgis>")]


def _source(gpkg_name: str, layer: Layer) -> str:
    src = f"./{gpkg_name}|layername={layer.table}"
    return f"{src}|subset={layer.subset}" if layer.subset else src


def _metadata(layer: Layer) -> str:
    """QGIS layer metadata (Layer Properties > Information): what the layer is, its conditions of use, its credit and
    its licence."""
    use = f'<constraints type="Usage">{escape(layer.use)}</constraints>' if layer.use else ""
    return ("<resourceMetadata>"
            f"<identifier>{escape(layer.table)}</identifier><parentidentifier></parentidentifier><language></language>"
            f"<type>dataset</type><title>{escape(layer.title)}</title><abstract>{escape(layer.abstract)}</abstract>"
            f"<links/><fees></fees>{use}<rights>{escape(layer.rights)}</rights><license>{escape(layer.licence)}</license>"
            "<encoding></encoding><extent/></resourceMetadata>")


def _maplayer(layer_id: str, layer: Layer, gpkg_name: str, srs: str) -> str:
    """One <maplayer>. The drawn style's elements go inline, as QGIS writes them; every other style is stored whole
    in the style manager, so it can be picked from the layer's Styles menu."""
    names = list(layer.styles)
    current = names[0] if names else ""
    attrs, inner = {}, ""
    if current:
        attrs, inner, _ = _qml_parts(layer.styles[current])
    for k in ("version", "styleCategories"):
        attrs.pop(k, None)
    family, wkb = GEOMETRY[layer.geometry.upper() if layer.geometry else None]
    attrs.update({"type": "vector", "geometry": family, "wkbType": wkb})
    attr_text = " ".join(f"{k}={quoteattr(v)}" for k, v in attrs.items())
    others = "".join(f"<map-layer-style name={quoteattr(n)}>{_qml_parts(layer.styles[n])[2]}</map-layer-style>"
                     for n in names[1:])
    manager = (f'<map-layer-style-manager current={quoteattr(current or "default")}>'
               f'<map-layer-style name={quoteattr(current or "default")}/>{others}</map-layer-style-manager>')
    return (f"<maplayer {attr_text}><id>{layer_id}</id>"
            f"<datasource>{escape(_source(gpkg_name, layer))}</datasource>"
            f"<layername>{escape(layer.title)}</layername>{f'<srs>{srs}</srs>' if layer.geometry else ''}"
            f"{_metadata(layer)}"
            f'<provider encoding="UTF-8">ogr</provider>{manager}{inner}</maplayer>')


def _srs(wkt: str, authid: str) -> str:
    """A CRS as QGIS writes one. It goes inside the element that names what it is the CRS of: <srs> for a layer,
    <projectCrs>, <destinationsrs> or <DefaultViewExtent> for the project. A layer's given bare is not read, and the
    layer opens with no CRS. The project reader ignores a CRS given only by authid, so the WKT goes in as well."""
    name = re.match(r'\s*\w+\["([^"]*)"', wkt)
    description = f"<description>{escape(name.group(1))}</description>" if name else ""
    return f"<spatialrefsys><wkt>{escape(wkt)}</wkt><authid>{escape(authid)}</authid>{description}</spatialrefsys>"


def ellipsoid_of(wkt: str) -> str:
    """The ellipsoid QGIS measures on, from a CRS's WKT: its authority code (EPSG:7030 for WGS 84), else its two
    axes ("PARAMETER:a:b"), else "NONE", which measures on the plane."""
    m = re.search(r'(?:SPHEROID|ELLIPSOID)\["[^"]*",\s*([0-9.eE+-]+),\s*([0-9.eE+-]+)(?:,\s*LENGTHUNIT\[[^\]]*\])?'
                  r'(?:,\s*(?:AUTHORITY|ID)\["(\w+)",\s*"?(\w+)"?\])?', wkt)
    if not m:
        return "NONE"
    a, rf, auth, code = m.groups()
    if auth and code:
        return f"{auth}:{code}"
    a, rf = float(a), float(rf)
    return f"PARAMETER:{a:.6f}:{a * (1 - 1 / rf) if rf else a:.6f}"


def build_project_xml(title: str, gpkg_name: str, groups: list[Group], crs_wkt: str, crs_authid: str,
                      extent: tuple[float, float, float, float], abstract: str = "", credit: str = "",
                      area_unit: str = "ha") -> str:
    """The .qgs text. ``groups`` run from the top of the layer list (drawn last, on top) down; ``extent`` is in the
    project CRS; ``credit`` goes on the map as QGIS's copyright label, bottom centre. QGIS measures on the CRS's
    ellipsoid, in metres, and areas in ``area_unit`` (QGIS's code: "ha", "m2", "km2")."""
    srs = _srs(crs_wkt, crs_authid)
    maplayers, tree = [], []
    for gi, group in enumerate(groups):
        children = []
        for li, layer in enumerate(group.layers):
            # QGIS keeps a layer id from the file only if it is longer than ten characters (QgsMapLayer::readLayerXml)
            # and makes up a new one otherwise, which the layer tree then cannot find: "basins_1_1" was lost.
            layer_id = f"hydroplan_{re.sub(r'[^A-Za-z0-9_]', '_', layer.table)}_{gi}_{li}"
            maplayers.append(_maplayer(layer_id, layer, gpkg_name, srs))
            checked = "Qt::Checked" if layer.visible else "Qt::Unchecked"
            children.append(f'<layer-tree-layer id="{layer_id}" name={quoteattr(layer.title)} providerKey="ogr" '
                            f'source={quoteattr(_source(gpkg_name, layer))} checked="{checked}" expanded="0"/>')
        exclusive = ""
        if group.exclusive:
            on = [i for i, la in enumerate(group.layers) if la.visible]
            exclusive = f' mutually-exclusive="1" mutually-exclusive-child="{on[0] if on else -1}"'
        tree.append(f'<layer-tree-group name={quoteattr(group.name)} '
                    f'checked="{"Qt::Checked" if group.visible else "Qt::Unchecked"}" '
                    f'expanded="{int(group.expanded)}"{exclusive}>{"".join(children)}</layer-tree-group>')
    xmin, ymin, xmax, ymax = extent
    box = f"<xmin>{xmin}</xmin><ymin>{ymin}</ymin><xmax>{xmax}</xmax><ymax>{ymax}</ymax>"
    credit_props = _furniture(credit)
    return (
        "<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>\n"
        f"<qgis projectname={quoteattr(title)} version=\"{QGIS_VERSION}\">"
        f'<homePath path=""/><title>{escape(title)}</title>'
        f"<projectCrs>{srs}</projectCrs>"
        f"<layer-tree-group>{''.join(tree)}</layer-tree-group>"
        f'<mapcanvas name="theMapCanvas" annotationsVisible="1"><units>meters</units><extent>{box}</extent>'
        f"<rotation>0</rotation><destinationsrs>{srs}</destinationsrs><rendermaptile>0</rendermaptile></mapcanvas>"
        f"<projectlayers>{''.join(maplayers)}</projectlayers>"
        # QGIS reads <projectCrs> only when ProjectionsEnabled is set
        '<properties><Paths><Absolute type="bool">false</Absolute></Paths>'
        f'<SpatialRefSys><ProjectionsEnabled type="int">1</ProjectionsEnabled></SpatialRefSys>'
        f'<Measure>{_entry("Ellipsoid", "QString", ellipsoid_of(crs_wkt))}</Measure>'
        f'<Measurement>{_entry("DistanceUnits", "QString", "meters")}{_entry("AreaUnits", "QString", area_unit)}'
        f'</Measurement>{credit_props}</properties>'
        f"<projectMetadata><identifier></identifier><parentidentifier></parentidentifier><language></language>"
        f"<type></type><title>{escape(title)}</title><abstract>{escape(abstract)}</abstract><links/>"
        f"<author>hydroplan</author></projectMetadata>"
        f'<ProjectViewSettings UseProjectScales="0" rotation="0"><Scales/>'
        f'<DefaultViewExtent xmin="{xmin}" ymin="{ymin}" xmax="{xmax}" ymax="{ymax}">{srs}</DefaultViewExtent>'
        "</ProjectViewSettings></qgis>"
    )


def _entry(key: str, kind: str, value) -> str:
    """One project entry, as QgsProject writes writeEntry(scope, "/key", value)."""
    text = ("true" if value else "false") if kind == "bool" else str(value)
    return f'<{key} type="{kind}">{escape(text)}</{key}>'


def _text_format(size_pt: float) -> str:
    return (f'<text-style fontSize="{size_pt}" fontSizeUnit="Point" textColor="{FURNITURE_INK}" textOpacity="1" '
            'fontWeight="50" multilineHeight="1"><text-buffer bufferDraw="1" bufferSize="0.6" bufferSizeUnits="MM" '
            'bufferColor="255,255,255,255" bufferOpacity="0.85"/></text-style>')


def _furniture(credit: str) -> str:
    """The map's decorations: scale bar bottom left, north mark bottom right, the credit between them."""
    margins = (_entry("MarginH", "int", MARGIN_MM) + _entry("MarginV", "int", MARGIN_MM)
               + _entry("MarginUnit", "QString", "MM"))
    scale = ("<ScaleBar>" + _entry("Enabled", "bool", True) + _entry("Placement", "int", BOTTOM_LEFT) + margins
             + _entry("Style", "int", SCALE_BAR_TICK_DOWN) + _entry("PreferredSize", "int", SCALE_BAR_PREFERRED_M)
             + _entry("Snapping", "bool", True) + _entry("Color", "QString", FURNITURE_INK)
             + _entry("OutlineColor", "QString", FURNITURE_INK) + _entry("TextFormat", "QString", _text_format(SCALE_BAR_PT))
             + "</ScaleBar>")
    svg = "base64:" + base64.b64encode(NORTH_MARK_SVG.encode()).decode()
    north = ("<NorthArrow>" + _entry("Enabled", "bool", True) + _entry("Placement", "int", BOTTOM_RIGHT) + margins
             + _entry("Size", "double", NORTH_MARK_MM) + _entry("SvgPath", "QString", svg)
             + _entry("Automatic", "bool", True) + _entry("Rotation", "int", 0)
             + _entry("Color", "QString", FURNITURE_INK) + _entry("OutlineColor", "QString", FURNITURE_INK)
             + "</NorthArrow>")
    label = ""
    if credit:
        label = ("<CopyrightLabel>" + _entry("Enabled", "bool", True) + _entry("Placement", "int", BOTTOM_CENTRE)
                 + margins + _entry("Label", "QString", credit) + _entry("Font", "QString", _text_format(CREDIT_PT))
                 + "</CopyrightLabel>")
    return scale + north + label


def _zipped(name: str, project_xml: str) -> bytes:
    """A .qgz: a zip holding ``<name>.qgs``, with a fixed date so the same project gives the same bytes."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        info = zipfile.ZipInfo(f"{name}.qgs", date_time=ZIP_DATE)
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, project_xml)
    return buffer.getvalue()


def write_qgz(path: str, name: str, project_xml: str) -> str:
    with open(path, "wb") as fh:
        fh.write(_zipped(name, project_xml))
    return path


def embed_project(gpkg_path: str, name: str, project_xml: str, modified: str) -> None:
    """Store the project in the GeoPackage as QGIS does ("Project > Save To > GeoPackage")."""
    meta = json.dumps({"last_modified_time": modified, "last_modified_user": "hydroplan"})
    con = sqlite3.connect(gpkg_path)
    try:
        con.execute("CREATE TABLE IF NOT EXISTS qgis_projects(name TEXT PRIMARY KEY, metadata BLOB, content BLOB)")
        con.execute("INSERT OR REPLACE INTO qgis_projects VALUES (?, ?, ?)", (name, meta, _zipped(name, project_xml).hex()))
        con.commit()
    finally:
        con.close()
