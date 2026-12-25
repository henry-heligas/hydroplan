"""hydroplan package: a GIS handoff folder from a run."""

import json
import sqlite3

import numpy as np
import pytest

pytest.importorskip("rasterio")
pytest.importorskip("pyogrio")

import pyogrio  # noqa: E402
import rasterio  # noqa: E402
from rasterio.crs import CRS  # noqa: E402

from hydroplan.compare import compare_run  # noqa: E402
from hydroplan.package import build_package  # noqa: E402
from hydroplan.pipeline import AnalysisConfig, run_analysis  # noqa: E402
from hydroplan.report import write_outputs  # noqa: E402
from hydroplan.synthetic import coastal_valley  # noqa: E402


@pytest.fixture(scope="module")
def run_dir(tmp_path_factory):
    inputs = coastal_valley(n=60)
    inputs.dem.crs = CRS.from_epsg(32618).to_wkt()
    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, coastal_level_m=1.5, stream_threshold_km2=0.05,
                         flood_stage_m=1.5, stage_ref_area_km2=1.0)
    out = tmp_path_factory.mktemp("run")
    write_outputs(run_analysis(inputs, cfg), str(out))
    with rasterio.open(out / "rasters" / "planning_zones.tif") as g:
        b = g.bounds
    lon, lat = rasterio.warp.transform("EPSG:32618", "EPSG:4326", [b.left, b.right], [b.bottom, b.top])
    (out / "plan.json").write_text(json.dumps({"aoi": {"bbox": [lon[0] - 0.01, lat[0] - 0.01, lon[1] + 0.01, lat[1] + 0.01]}}))
    compare_run(str(out), str(out / "rasters" / "flood_depth_present_existing.tif"), "self", cases=["baseline"])
    return out


@pytest.mark.filterwarnings("ignore::rasterio.errors.NotGeoreferencedWarning")  # listing a GeoPackage's rasters
def test_package_contents(run_dir, tmp_path):
    cfg = {"site": "demo", "title": "Demo valley", "run": str(run_dir), "epsg": 32618,
           "settings": ["Stage 1.5 m"], "validation_summary": ["Self-comparison CSI 1.0"],
           "caveats": ["Synthetic terrain"], "depth_caveat": "Depths illustrative", "intro": "A test package.",
           "doc": "docs/", "study_licence": "test only", "attribution": [], "disclaimer": "", "use_note": True,
           "references": [{"layer": "ref_own_zones", "path": str(run_dir / "hydroplan.gpkg"), "source_layer": "planning_zones",
                           "description": "Zones, as a stand-in reference", "source": "test", "licence": "test"}]}
    out = tmp_path / "pkg"
    res = build_package(cfg, str(out))
    gpkg = out / "demo.gpkg"
    layers = dict(pyogrio.list_layers(gpkg))
    assert {"planning_zones", "flood_extents", "basins", "streams", "ref_own_zones", "layer_catalog",
            "validation_scores", "handoff_meta", "cases"} <= set(layers)
    assert pyogrio.read_info(gpkg, layer="streams")["crs"] == "EPSG:32618"
    with rasterio.open(gpkg) as s:
        rasters = {x.split(":")[-1] for x in s.subdatasets}
    assert {"r_planning_zones", "r_flood_depth_present_existing", "val_self_agreement"} <= rasters
    with rasterio.open(f"GPKG:{gpkg}:r_flood_depth_present_existing") as r:
        assert r.crs.to_epsg() == 32618 and np.nanmax(r.read(1, masked=True)) > 0
    con = sqlite3.connect(gpkg)
    assert con.execute("SELECT csi FROM validation_scores WHERE comparison = 'self'").fetchone() == (1.0,)
    caveats = dict(con.execute("SELECT layer, caveat FROM layer_catalog").fetchall())
    assert caveats["r_flood_depth_present_existing"] == "Depths illustrative"
    assert len(list((out / "rasters").glob("*.tif"))) >= 40 and (out / "README.md").exists()
    readme = (out / "README.md").read_text()
    assert "Synthetic terrain" in readme and "EPSG:32618" in readme and res["layers"] == len(caveats)


def _base_cfg(run_dir):
    return {"site": "demo", "title": "Demo valley", "run": str(run_dir), "epsg": 32618, "settings": [],
            "validation_summary": [], "caveats": [], "depth_caveat": "", "intro": "", "doc": "docs/",
            "study_licence": "test only", "attribution": [], "disclaimer": "", "use_note": True}


@pytest.mark.parametrize("key", ["attribution", "disclaimer", "use_note"])
def test_package_needs_every_key_its_config_states(run_dir, tmp_path, key):
    """The owner's minimum bar: no inline default stands in for a configured value, so a config that leaves one
    out stops the package with the key's name."""
    cfg = {k: v for k, v in _base_cfg(run_dir).items() if k != key}
    with pytest.raises(KeyError, match=key):
        build_package(cfg, str(tmp_path / "pkg"))


@pytest.mark.filterwarnings("ignore::rasterio.errors.NotGeoreferencedWarning")
def test_package_withholds_references_it_may_not_pass_on(run_dir, tmp_path):
    ref = {"layer": "ref_restricted", "path": str(run_dir / "hydroplan.gpkg"), "source_layer": "planning_zones",
           "description": "A restricted map", "source": "An agency", "licence": "Research only",
           "redistribute": False, "url": "https://example.org/map"}
    cfg = {**_base_cfg(run_dir), "references": [ref], "scores_only": ["self"]}
    out = tmp_path / "pkg"
    build_package(cfg, str(out))
    gpkg = out / "demo.gpkg"
    assert "ref_restricted" not in dict(pyogrio.list_layers(gpkg))
    with rasterio.open(gpkg) as s:
        rasters = {x.split(":")[-1] for x in s.subdatasets}
    assert "val_self_agreement" not in rasters and "r_planning_zones" in rasters
    con = sqlite3.connect(gpkg)
    assert con.execute("SELECT csi FROM validation_scores WHERE comparison = 'self'").fetchone() == (1.0,)
    assert con.execute("SELECT count(*) FROM layer_catalog WHERE layer IN ('ref_restricted', 'val_self_agreement')"
                       ).fetchone() == (0,)
    meta = dict(con.execute("SELECT key, value FROM handoff_meta").fetchall())
    assert json.loads(meta["scores_only"]) == ["self"]
    assert json.loads(meta["withheld_references"])[0]["url"] == "https://example.org/map"
    readme = (out / "README.md").read_text()
    assert "## Referenced, not included" in readme and "https://example.org/map" in readme and "`self`" in readme


def test_package_refuses_unclear_withholding(run_dir, tmp_path):
    with pytest.raises(ValueError, match="doesn't have"):
        build_package({**_base_cfg(run_dir), "scores_only": ["no-such-comparison"]}, str(tmp_path / "a"))
    ref = {"layer": "ref_restricted", "path": str(run_dir / "hydroplan.gpkg"), "description": "", "source": "",
           "licence": "", "redistribute": False}
    with pytest.raises(ValueError, match="no url"):
        build_package({**_base_cfg(run_dir), "references": [ref]}, str(tmp_path / "b"))


@pytest.mark.filterwarnings("ignore::rasterio.errors.NotGeoreferencedWarning")
def test_package_keeps_flood_source_codes_whole(run_dir, tmp_path):
    out = tmp_path / "pkg"
    build_package({**_base_cfg(run_dir), "epsg": 32617}, str(out))  # the next zone west, so every raster is resampled
    paths = sorted((out / "rasters").glob("flood_source_*.tif"))
    assert paths
    for p in paths:
        with rasterio.open(p) as r:
            codes = r.read(1, masked=True).compressed()
        assert set(np.unique(codes)) <= {0, 1, 2, 3, 4}, p.name  # categories, not interpolated between them
        assert (codes > 0).any() and p.with_suffix(".qml").exists(), p.name


def _project(path):
    """The .qgs text of a .qgz, or of the project stored in a GeoPackage."""
    import io
    import xml.dom.minidom
    import zipfile

    if str(path).endswith(".gpkg"):
        con = sqlite3.connect(path)
        name, content = con.execute("SELECT name, content FROM qgis_projects").fetchone()
        data = bytes.fromhex(content)
    else:
        name, data = path.stem, path.read_bytes()
    text = zipfile.ZipFile(io.BytesIO(data)).read(f"{name}.qgs").decode()
    return text, xml.dom.minidom.parseString(text.split("\n", 1)[1])


@pytest.mark.filterwarnings("ignore::rasterio.errors.NotGeoreferencedWarning")
def test_package_opens_as_a_grouped_qgis_project(run_dir, tmp_path):
    cfg = {**_base_cfg(run_dir), "attribution": ["Terrain: a test DEM.", "Soils: a test map."]}
    out = tmp_path / "pkg"
    build_package(cfg, str(out))
    text, doc = _project(out / "demo.qgz")
    assert text == _project(out / "demo.gpkg")[0]  # the same project beside the GeoPackage and inside it
    ids = [n.getAttribute("id") for n in doc.getElementsByTagName("layer-tree-layer")]
    maplayer_ids = [m.getElementsByTagName("id")[0].firstChild.data for m in doc.getElementsByTagName("maplayer")]
    assert ids == maplayer_ids and len(set(ids)) == len(ids)
    assert all(len(i) > 10 for i in ids)  # QGIS replaces a shorter id, and the layer tree then loses the layer
    sources = [m.getElementsByTagName("datasource")[0].firstChild.data for m in doc.getElementsByTagName("maplayer")]
    assert all(s.startswith("./demo.gpkg|layername=") for s in sources)  # relative: the folder can move
    tables = {s.split("layername=")[1].split("|")[0] for s in sources}
    assert {"flood_sources", "flood_extents", "planning_zones", "streams", "basins", "layer_catalog"} <= tables
    groups = {g.getAttribute("name"): g for g in doc.getElementsByTagName("layer-tree-group") if g.getAttribute("name")}
    cases = groups["Where the flooding comes from"]
    assert cases.getAttribute("mutually-exclusive") == "1"
    shown = [n.getAttribute("name") for n in cases.getElementsByTagName("layer-tree-layer")
             if n.getAttribute("checked") == "Qt::Checked"]
    assert shown == ["Present day (present/existing)"]  # one case at a time, today's first
    assert doc.getElementsByTagName("authid")[0].firstChild.data == "EPSG:32618"
    for m in doc.getElementsByTagName("maplayer"):  # QGIS reads a layer's CRS only inside <srs>; bare, it has none
        srs = [n for n in m.childNodes if n.nodeName == "srs"]
        if m.getAttribute("geometry") == "No geometry":
            assert not srs
        else:
            assert srs[0].getElementsByTagName("authid")[0].firstChild.data == "EPSG:32618", m.getAttribute("id")
    props = doc.getElementsByTagName("properties")[0]
    measure = {n.nodeName: n.firstChild.data for tag in ("Measure", "Measurement")
               for n in props.getElementsByTagName(tag)[0].childNodes}
    assert measure == {"Ellipsoid": "EPSG:7030", "DistanceUnits": "meters", "AreaUnits": "ha"}
    # The model's channels, weighted and toned by Strahler order, order 1 one grid cell wide, the highest on top
    con = sqlite3.connect(out / "demo.gpkg")
    orders = sorted(o for (o,) in con.execute("SELECT DISTINCT strahler FROM streams WHERE strahler > 0"))
    cell_m = json.loads(dict(con.execute("SELECT key, value FROM handoff_meta").fetchall())["cell_m"])
    streams = next(m for m in doc.getElementsByTagName("maplayer")
                   if m.getElementsByTagName("datasource")[0].firstChild.data.endswith("layername=streams"))
    renderer = next(n for n in streams.childNodes if n.nodeName == "renderer-v2")  # the drawn style, not the menu's
    assert (renderer.getAttribute("type"), renderer.getAttribute("attr")) == ("graduatedSymbol", "strahler")
    assert renderer.getAttribute("symbollevels") == "1" and len(orders) >= 2
    assert [r.getAttribute("label") for r in renderer.getElementsByTagName("range")] == [f"Order {o}" for o in orders]
    widths, passes = [], []
    for sym in renderer.getElementsByTagName("symbols")[0].getElementsByTagName("symbol"):
        opts = {o.getAttribute("name"): o.getAttribute("value") for o in sym.getElementsByTagName("Option")}
        assert opts["line_width_unit"] == "RenderMetersInMapUnits"
        widths.append(float(opts["line_width"]))
        passes.append(int(sym.getElementsByTagName("layer")[0].getAttribute("pass")))
    assert widths[0] == pytest.approx(cell_m) and widths == sorted(set(widths)) and passes == sorted(set(passes))
    assert '<map-layer-style name="one grid cell wide">' in text
    stored = con.execute("SELECT styleQML FROM layer_styles WHERE f_table_name = 'streams'").fetchone()[0]
    assert 'attr="strahler"' in stored and 'symbollevels="1"' in stored  # the GeoPackage alone draws them the same
    rights = {m.getElementsByTagName("rights")[0].firstChild.data for m in doc.getElementsByTagName("maplayer")}
    assert rights == {"Terrain: a test DEM. Soils: a test map."}  # every layer carries the run's credit
    label = props.getElementsByTagName("CopyrightLabel")[0].getElementsByTagName("Label")[0].firstChild.data
    assert label == "Terrain: a test DEM.\nSoils: a test map."
    assert props.getElementsByTagName("NorthArrow")[0].getElementsByTagName("SvgPath")[0].firstChild.data.startswith("base64:")
    readme = (out / "README.md").read_text()
    assert "## Open the map" in readme and "- Terrain: a test DEM.\n- Soils: a test map." in readme
    assert "Credit: Terrain: a test DEM." in con.execute(
        "SELECT description FROM gpkg_contents WHERE table_name = 'flood_sources'").fetchone()[0]
    assert con.execute("SELECT count(*) FROM layer_styles WHERE update_time NOT LIKE '____-__-__T%Z'").fetchone() == (0,)


def test_package_from_a_run_geopackage_alone(run_dir, tmp_path):
    """A study's frozen copy of its run: the result layers and the references, styled as a map, with the recipes."""
    recipe = tmp_path / "zones.gpkg.json"
    recipe.write_text('{"file": "zones.gpkg"}')
    plan = json.loads((run_dir / "plan.json").read_text())
    osm = "Map data © OpenStreetMap contributors (ODbL 1.0)."
    gpkg = str(run_dir / "hydroplan.gpkg")
    refs = [{"layer": "base_roads", "title": "Streets", "path": gpkg, "source_layer": "streams", "style": "streets",
             "description": "Stand-in streets", "source": "test", "licence": "ODbL 1.0", "attribution": osm},
            {"layer": "ref_rivers", "title": "Rivers", "path": gpkg, "source_layer": "streams", "style": "waterways",
             "label": {"field": "strahler", "where": "\"strahler\" >= 2"},
             "description": "Stand-in rivers", "source": "test", "licence": "ODbL 1.0", "attribution": osm},
            {"layer": "ref_elsewhere", "title": "Nothing here", "path": gpkg, "source_layer": "streams",
             "where": "strahler > 99", "description": "Clips to nothing", "source": "test", "licence": "test"}]
    cfg = {**_base_cfg(run_dir), "run": str(run_dir / "hydroplan.gpkg"), "summary": str(run_dir / "summary.json"),
           "bbox": plan["aoi"]["bbox"], "attribution": "A test run.", "references": refs,
           "recipes": [str(recipe)], "map": {"case_titles": {"present/existing": "Today"}, "notice": "A screening."},
           "results_licence": "CC BY 4.0", "disclaimer": "Not for decisions."}
    out = tmp_path / "pkg"
    build_package(cfg, str(out))
    assert not (out / "rasters").exists() and not (out / "report.html").exists()
    assert (out / "recipes" / "zones.gpkg.json").exists()
    layers = dict(pyogrio.list_layers(out / "demo.gpkg"))
    assert {"flood_sources", "base_roads", "ref_rivers"} <= set(layers) and "validation_scores" not in layers
    con = sqlite3.connect(out / "demo.gpkg")
    licences = dict(con.execute("SELECT layer, licence FROM layer_catalog").fetchall())
    assert licences["flood_sources"] == "CC BY 4.0" and licences["base_roads"] == "ODbL 1.0"
    styled = dict(con.execute("SELECT f_table_name, styleQML FROM layer_styles").fetchall())
    assert 'labelsEnabled="1"' in styled["ref_rivers"] and "RuleRenderer" in styled["base_roads"]
    # street names as urban-morpho-engine draws them, in metres on the ground, not drawn while too small to read
    assert 'fieldName="name"' in styled["base_roads"] and 'fontSizeUnit="RenderMetersInMapUnits"' in styled["base_roads"]
    assert 'fontLimitPixelSize="1"' in styled["base_roads"]
    text, doc = _project(out / "demo.qgz")
    order = [g.getAttribute("name") for g in doc.getElementsByTagName("layer-tree-group") if g.getAttribute("name")]
    assert order.index("Streets and railways") < order.index("Where the flooding comes from") < order.index("Ground")
    assert "Today" in text and "RenderMetersInMapUnits" in text  # widths in metres on the ground
    assert "ref_elsewhere" not in text  # a reference with nothing in the area is not a broken layer on the map
    use = '<constraints type="Usage">Not for decisions.</constraints>'
    assert text.count(use) == text.count("<maplayer ") - 2  # the run's own layers, not the two references
    label = doc.getElementsByTagName("CopyrightLabel")[0].getElementsByTagName("Label")[0].firstChild.data
    assert label.startswith("A screening.\n") and "A test run." in label
    assert dict(con.execute("SELECT key, value FROM handoff_meta").fetchall())["disclaimer"] == "Not for decisions."
    readme = (out / "README.md").read_text()
    assert readme.count(osm) == 1 and "- A test run." in readme  # each credit once
    assert "## Read first\n\n**Not for decisions.**\n" in readme  # before the caveats
    assert "report.html" not in readme and "`recipes/`" in readme


def test_package_refuses_a_geopackage_run_without_its_summary_or_an_unknown_style(run_dir, tmp_path):
    with pytest.raises(ValueError, match="summary"):
        build_package({**_base_cfg(run_dir), "run": str(run_dir / "hydroplan.gpkg")}, str(tmp_path / "a"))
    ref = {"layer": "base_x", "path": str(run_dir / "streams.geojson"), "style": "neon", "description": "",
           "source": "", "licence": ""}
    with pytest.raises(ValueError, match="not one of"):
        build_package({**_base_cfg(run_dir), "references": [ref]}, str(tmp_path / "b"))
