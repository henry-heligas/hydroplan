"""GeoPackage/QGIS export and the PostGIS results store.

Database tests run only when HYDROPLAN_DB_URL is set (CI provides a PostGIS
service; locally use `docker compose up -d`). Each removes the run it loads.
"""

import os
import sqlite3
import xml.etree.ElementTree as ET

import numpy as np
import pytest

pytest.importorskip("pyogrio")
pytest.importorskip("rasterio")

from rasterio.crs import CRS  # noqa: E402

from hydroplan import gis  # noqa: E402
from hydroplan.pipeline import AnalysisConfig, run_analysis  # noqa: E402
from hydroplan.report import write_outputs  # noqa: E402
from hydroplan.synthetic import coastal_valley  # noqa: E402


@pytest.fixture(scope="module")
def run_dir(tmp_path_factory):
    inputs = coastal_valley(n=60)
    inputs.dem.crs = CRS.from_epsg(32618).to_wkt()  # the synthetic grid sits at UTM-like coordinates
    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, coastal_level_m=1.5, stream_threshold_km2=0.05,
                         flood_stage_m=1.5, stage_ref_area_km2=1.0)
    res = run_analysis(inputs, cfg)
    out = tmp_path_factory.mktemp("run")
    write_outputs(res, str(out))
    return out, res


def test_geopackage_layers_match_grid(run_dir):
    import pyogrio
    import pyogrio.raw

    out, res = run_dir
    gpkg = str(out / gis.GPKG_NAME)
    layers = dict(pyogrio.list_layers(gpkg))
    assert {"planning_zones", "flood_extents", "basins", "streams"} <= set(layers)
    assert CRS.from_user_input(pyogrio.read_info(gpkg, layer="basins")["crs"]).to_epsg() == 32618

    # Zone polygons follow cell edges, so their area equals the grid area exactly.
    meta, _, wkb, fields = pyogrio.raw.read(gpkg, layer="planning_zones")
    import shapely

    poly_ha = shapely.area(shapely.from_wkb(wkb)) / 1e4
    np.testing.assert_allclose(poly_ha, fields[list(meta["fields"]).index("area_ha")], atol=0.01)
    assert pyogrio.read_info(gpkg, layer="basins")["features"] == len(res.basin_table)


def test_qgis_styles_are_stored_and_valid_xml(run_dir):
    out, _ = run_dir
    con = sqlite3.connect(out / gis.GPKG_NAME)
    rows = con.execute("SELECT f_table_name, f_geometry_column, useAsDefault, styleQML FROM layer_styles").fetchall()
    assert {r[0] for r in rows} == set(gis.VECTOR_STYLES)
    assert all(r[1] == "geom" and r[2] == 1 for r in rows)
    for *_, qml in rows:
        ET.fromstring(qml.split("\n", 1)[1])  # skip the DOCTYPE line
    sidecars = {os.path.basename(p) for p in (out / "rasters").glob("*.qml")}
    assert {"planning_zones.qml", "climate_emergent_flood.qml", "flood_depth_2100-upper_proposed.qml"} <= sidecars
    for p in (out / "rasters").glob("*.qml"):
        ET.fromstring(p.read_text().split("\n", 1)[1])


def _qml(text: str) -> ET.Element:
    return ET.fromstring(text.split("\n", 1)[1])  # skip the DOCTYPE line


def test_flood_sources_are_drawn_opaque_in_colours_colour_blind_readers_can_tell_apart(run_dir):
    # A palette check (OKLab x100, all pairs, simulated colour blindness) put the sea (#184f95) and the old overlap
    # purple (#7b2cbf) 7.1 apart for protanopia when opaque, 5.6 at 0.85 opacity and 3.8 at 0.63; below 6 fails.
    # With #c2407a the closest pair is 8.6 opaque but only 6.4 at 0.85, so the sources are drawn opaque.
    out, _ = run_dir
    assert {k: c for k, (c, _) in gis.FLOOD_SOURCES.items()} == {
        "sea": "#184f95", "river": "#6da7ec", "both": "#c2407a", "rain": "#e8a33d"}

    # The raster sidecar (and the same QML for handoff packages): every class opaque, dry cells transparent.
    for qml in ((out / "rasters" / "flood_source_2100-upper_proposed.qml").read_text(),
                gis.raster_style("flood_source_baseline_existing")):
        root = _qml(qml)
        assert float(root.find(".//rasterrenderer").get("opacity")) == 1.0
        items = {it.get("label"): (it.get("color"), int(it.get("alpha"))) for it in root.iter("item")}
        assert items == {"not flooded": ("#ffffff", 0), "Sea only": ("#184f95", 255), "River only": ("#6da7ec", 255),
                         "Sea and river": ("#c2407a", 255), "Rain ponding only": ("#e8a33d", 255)}

    # The depth rasters keep their 0.85, so the map below shows through.
    depth = _qml((out / "rasters" / "flood_depth_2100-upper_proposed.qml").read_text())
    assert float(depth.find(".//rasterrenderer").get("opacity")) == gis.CLASS_OPACITY == 0.85

    # The GeoPackage layer's default style (also PostGIS's): opaque fills in the same colours.
    con = sqlite3.connect(out / gis.GPKG_NAME)
    (style,) = con.execute("SELECT styleQML FROM layer_styles WHERE f_table_name = 'flood_sources'").fetchone()
    root = _qml(style)
    labels = [c.get("label") for c in root.iter("category")]
    fills = [o.get("value") for o in root.iter("Option") if o.get("name") == "color"]
    assert dict(zip(labels, fills)) == {"Sea only": "24,79,149,255", "River only": "109,167,236,255",
                                        "Sea and river": "194,64,122,255", "Rain ponding only": "232,163,61,255"}
    assert style == gis.VECTOR_STYLES["flood_sources"]


def _layers(symbol: ET.Element) -> list[tuple[int, str, int]]:
    """(rendering pass, "fill" or "line", fill alpha) for each layer of a QGIS fill symbol."""
    found = []
    for layer in symbol.iter("layer"):
        opts = {o.get("name"): o.get("value") for o in layer.iter("Option") if o.get("name")}
        kind = "fill" if opts["style"] == "solid" else "line"
        assert kind == "fill" or opts["outline_style"] == "solid"
        found.append((int(layer.get("pass")), kind, int(opts["color"].split(",")[3])))
    return found


def test_flood_extents_are_drawn_opaque_and_nested_so_every_extent_shows(run_dir):
    # A palette check (OKLab x100, all pairs, simulated colour blindness) put high-end #7b2cbf 3.1 from zoning #184f95
    # for deuteranopia at the layer's fill alpha 140, and the two lightest blues 9.8 apart for full colour vision. With
    # high-end #7a1f2b, drawn opaque, the worst colour-blind pair is 18.2 (deuteranopia) and the normal-vision minimum 19.2.
    out, res = run_dir
    assert {k: c for k, (c, _) in gis.EXTENTS.items()} == {
        "baseline": "#9ec5f4", "stormwater": "#3987e5", "zoning": "#184f95", "highend": "#7a1f2b",
        "climate_emergent": "#e8590c"}
    assert gis.EXTENTS["highend"][1] == "High-end storyline"

    con = sqlite3.connect(out / gis.GPKG_NAME)
    (style,) = con.execute("SELECT styleQML FROM layer_styles WHERE f_table_name = 'flood_extents'").fetchone()
    assert style == gis.VECTOR_STYLES["flood_extents"]  # and so PostGIS and handoff packages, built from the same
    root = _qml(style)
    assert root.find("renderer-v2").get("symbollevels") == "1"  # QGIS draws every symbol layer in order of its pass
    extent_of = {c.get("symbol"): c.get("value") for c in root.iter("category")}
    layers = {extent_of[s.get("name")]: _layers(s) for s in root.iter("symbol")}
    fill = {e: p for e, ls in layers.items() for p, kind, _ in ls if kind == "fill"}
    line = {e: p for e, ls in layers.items() for p, kind, _ in ls if kind == "line"}

    # Fills are opaque and nested: the largest extent underneath, today's on top, so each ring shows at full strength.
    assert all(alpha == 255 for ls in layers.values() for _, kind, alpha in ls if kind == "fill")
    assert sorted(fill, key=fill.get) == ["highend", "zoning", "stormwater", "baseline"]
    # Climate-emergent land is zoning minus baseline: as a fill it and baseline would cover zoning whatever the order,
    # so it is a line only, above everything.
    assert "climate_emergent" not in fill and line["climate_emergent"] == max(p for ls in layers.values() for p, *_ in ls)
    # Every extent's line lies above every fill, the largest on top, so an extent that adds no land to a smaller one
    # still shows as a line rather than being hidden entirely.
    assert set(line) == set(gis.EXTENTS) and min(line.values()) > max(fill.values())
    assert sorted((e for e in line if e != "climate_emergent"), key=line.get) == ["baseline", "stormwater", "zoning", "highend"]

    # On this run every fill shows somewhere: each role extent floods land the extents drawn above it don't.
    above = np.zeros(res.zones.shape, bool)
    for role in ["baseline", "stormwater", "zoning", "highend"]:
        flooded = res.role(role).flooded
        assert (flooded & ~above).any(), role
        above |= flooded

    # The high-end raster: the same colour, opaque like the layer.
    root = _qml((out / "rasters" / "highend_flood.qml").read_text())
    assert float(root.find(".//rasterrenderer").get("opacity")) == 1.0
    assert [(it.get("color"), it.get("label")) for it in root.iter("item")] == [("#7a1f2b", "High-end storyline")]


def test_loader_reads_only_the_layers_a_geopackage_holds(run_dir, tmp_path):
    import pyogrio.raw

    from hydroplan import db, spec

    out, _ = run_dir
    assert set(db.gpkg_layers(str(out / gis.GPKG_NAME))) == set(spec.GPKG_LAYERS)
    # A run written before format 1.7 has no flood_sources layer; loading it must not fail on that
    old = tmp_path / "old.gpkg"
    for layer in ("planning_zones", "flood_extents", "basins", "streams"):
        meta, _, wkb, fields = pyogrio.raw.read(str(out / gis.GPKG_NAME), layer=layer)
        pyogrio.raw.write(str(old), wkb, fields, list(meta["fields"]), layer=layer, driver="GPKG",
                          geometry_type=meta["geometry_type"], crs=meta["crs"])
    assert db.gpkg_layers(str(old)) == {k: v for k, v in db.GEO_LAYERS.items() if k != "flood_sources"}


# --- PostGIS ---------------------------------------------------------------------------

@pytest.fixture()
def conn():
    if not os.environ.get("HYDROPLAN_DB_URL"):
        pytest.skip("set HYDROPLAN_DB_URL (e.g. after `docker compose up -d`) to test the results store")
    from hydroplan import db

    with db.connect() as c:
        yield c


def test_load_run_into_postgis(run_dir, conn):
    from hydroplan import db

    out, res = run_dir
    try:
        run_id = db.load_run(str(out), conn, "pytest run")
        assert db.load_run(str(out), conn, "pytest run") != run_id  # reloading replaces the run
        run_id = conn.execute("SELECT run_id FROM hydroplan.runs WHERE run_key = %s", (os.path.realpath(out),)).fetchone()[0]
        q = lambda sql: conn.execute(sql, (run_id,)).fetchall()  # noqa: E731

        assert q("SELECT ST_SRID(footprint) FROM hydroplan.runs WHERE run_id = %s") == [(4326,)]
        # Geodesic areas in 4326 agree with grid areas (UTM scale error is well under 1%).
        for code, grid_ha, geo_ha in q("SELECT code, area_ha, ST_Area(geom::geography) / 1e4 "
                                       "FROM hydroplan.planning_zones WHERE run_id = %s"):
            assert geo_ha == pytest.approx(grid_ha, rel=0.01), code
        assert q("SELECT count(*) FROM hydroplan.basins WHERE run_id = %s AND ST_IsValid(geom)") == [(len(res.basin_table),)]
        roles = dict(q("SELECT unnest(roles), case_name || '/' || landuse FROM hydroplan.cases WHERE run_id = %s"))
        assert roles == res.roles
        dev = q("SELECT zoning_developed_flooded_ha FROM hydroplan.run_overview WHERE run_id = %s")[0][0]
        assert dev == res.role("zoning").stats["developed_flooded_ha"]
        assert q("SELECT count(*) FROM hydroplan.insights WHERE run_id = %s") == [(len(res.insights),)]
        # Format 1.7: the overlap columns and the flood-source polygons
        both = dict(q("SELECT case_name || '/' || landuse, coastal_and_riverine_ha FROM hydroplan.cases WHERE run_id = %s"))
        assert both == {r.key: r.stats["coastal_and_riverine_ha"] for r in res.results}
        import pyogrio

        n_src = pyogrio.read_info(str(out / gis.GPKG_NAME), layer="flood_sources")["features"]
        assert n_src and q("SELECT count(*) FROM hydroplan.flood_sources WHERE run_id = %s") == [(n_src,)]
        for key, src, grid_ha, geo_ha in q("SELECT case_key, source, sum(area_ha), sum(ST_Area(geom::geography)) / 1e4 "
                                           "FROM hydroplan.flood_sources WHERE run_id = %s GROUP BY 1, 2"):
            assert geo_ha == pytest.approx(grid_ha, rel=0.01), (key, src)
        styles = conn.execute("SELECT f_table_name FROM public.layer_styles WHERE f_table_schema = 'hydroplan' "
                              "AND useasdefault").fetchall()
        assert {s[0] for s in styles} == set(gis.VECTOR_STYLES)
    finally:
        conn.execute("DELETE FROM hydroplan.runs WHERE run_key = %s", (os.path.realpath(out),))
        conn.commit()

