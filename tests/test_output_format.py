"""The run output format contract (hydroplan.spec, docs/output-format.md).

Downstream tools rely on these names and types. If a test here fails because
you changed the format on purpose, bump spec.FORMAT_VERSION (major for breaking
changes, minor for additions), record the new fingerprint below, and update
docs/output-format.md and CHANGELOG.md.
"""

import json
import os
import re

import pytest

from hydroplan import spec
from hydroplan.pipeline import ZONES

ROOT = os.path.dirname(os.path.dirname(__file__))

# FORMAT_VERSION -> spec.fingerprint(). Add a line for each new version; never edit old ones.
FINGERPRINTS = {
    "1.0": "17a6e5b83cd339ba",
    "1.1": "e1e36bfec7092832",  # streams.strahler, stream_order raster
    "1.2": "110643bab1f95556",  # riverine_depth_* and coastal_depth_* rasters
    "1.3": "1f9978d3d218c57c",  # ensemble.csv and hydroplan.ensemble
    "1.4": "fef7db383b1502b7",
    "1.5": "f8160d4b1a86454c",  # cloudburst: pluvial_* fields on cases, pluvial_depth_* rasters  # residents (people_*) in cases, stress test and ensemble; population_* rasters
    "1.6": "f8160d4b1a86454c",  # summary["rain_record"], summary["assumptions"]["method"]: inside summary.json, outside the fingerprint
    "1.7": "e51e5c6dbef5a9b5",  # coastal_and_riverine_ha, people_coastal_and_riverine; flood_source_* rasters; flood_sources layer
    "1.8": "e51e5c6dbef5a9b5",  # summary["hazard_classes"]: inside summary.json, outside the fingerprint
}


def test_format_changes_bump_the_version():
    fp = spec.fingerprint()
    assert spec.FORMAT_VERSION in FINGERPRINTS, (
        f"record FORMAT_VERSION {spec.FORMAT_VERSION!r} with fingerprint {fp!r} in FINGERPRINTS")
    assert FINGERPRINTS[spec.FORMAT_VERSION] == fp, (
        f"the output format changed (fingerprint {fp}) but FORMAT_VERSION is still {spec.FORMAT_VERSION}: "
        "bump it, then add the new version and fingerprint to FINGERPRINTS")


def test_spec_matches_code_constants():
    from hydroplan import gis
    from hydroplan.db import GEO_LAYERS

    assert {c: n for c, (n, _, _) in ZONES.items()} == spec.ZONE_CODES
    assert tuple(gis.EXTENTS) == spec.EXTENTS
    assert set(gis.VECTOR_STYLES) == set(spec.GPKG_LAYERS)
    assert set(GEO_LAYERS) == set(spec.GPKG_LAYERS)


def test_schema_sql_defines_spec_tables():
    sql = open(os.path.join(ROOT, "src/hydroplan/sql/schema.sql"), encoding="utf-8").read()
    for table, cols in spec.DB_TABLES.items():
        m = re.search(rf"CREATE TABLE IF NOT EXISTS {spec.DB_SCHEMA}\.{table} \((.*?)\n\);", sql, re.S)
        assert m, f"schema.sql lacks table {table}"
        defined = re.findall(r"^\s{4}(\w+)\s", m.group(1), re.M)
        defined = [c for c in defined if c not in ("PRIMARY",)]
        if table == "runs":
            assert "format_version" in defined
        assert defined == list(cols), f"{table}: schema.sql has {defined}, spec has {list(cols)}"
    for view in spec.DB_VIEWS:
        assert f"CREATE OR REPLACE VIEW {spec.DB_SCHEMA}.{view}" in sql


def test_docs_cover_the_spec():
    doc = open(os.path.join(ROOT, "docs/output-format.md"), encoding="utf-8").read()
    assert f"Format version: **{spec.FORMAT_VERSION}**" in doc
    names = [*spec.GPKG_LAYERS, spec.GPKG_META_TABLE, *spec.GPKG_META_KEYS, *spec.EXTENTS, *spec.RASTERS,
             *spec.RASTER_PATTERNS, *spec.SUMMARY_KEYS, *spec.DB_TABLES, *spec.DB_VIEWS,
             *(f for layer in spec.GPKG_LAYERS.values() for f in layer.fields),
             *(c for cols in spec.DB_TABLES.values() for c in cols)]
    missing = sorted({n for n in names if f"`{n}`" not in doc})
    assert not missing, f"docs/output-format.md does not mention: {missing}"


# --- Real outputs against the spec ----------------------------------------------------------

@pytest.fixture(scope="module")
def run_dir(tmp_path_factory):
    pytest.importorskip("pyogrio")
    from hydroplan.pipeline import AnalysisConfig, run_analysis
    from hydroplan.report import write_outputs
    from hydroplan.synthetic import coastal_valley

    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, coastal_level_m=1.5, stream_threshold_km2=0.05,
                         flood_stage_m=1.5, stage_ref_area_km2=1.0, cloudburst_mm=80, drainage_mm=10)
    inputs = coastal_valley(n=60)
    z = inputs.dem.data  # a closed 3 x 3 pit on the western hillside, so the cloudburst ponds where nothing else floods
    z[29:32, 7:10] = z[28:33, 6:11].min() - 1.0
    res = run_analysis(inputs, cfg)
    out = tmp_path_factory.mktemp("run")
    write_outputs(res, str(out), {"title": "contract test"})
    return out, res


def test_run_files_and_summary(run_dir):
    out, res = run_dir
    for f in spec.RUN_FILES:
        assert (out / f).exists(), f
    doc = json.loads((out / "summary.json").read_text())
    assert tuple(doc) == spec.SUMMARY_KEYS
    assert doc["format_version"] == spec.FORMAT_VERSION
    assert set(doc["summary"]["roles"]) <= set(spec.EXTENTS)
    # format 1.8: the sea's flooding by depth-only hazard class, when the run has a coastal level
    assert set(doc["summary"]["hazard_classes"]["results"]) == {r.key for r in res.results}


def test_docs_describe_the_hazard_classes():
    doc = open(os.path.join(ROOT, "docs/output-format.md"), encoding="utf-8").read()
    assert "`hazard_classes`" in doc and "a floor: speed of water is not modelled" in doc


def test_rasters_match_spec(run_dir):
    out, res = run_dir
    names = {os.path.splitext(p.name)[0] for p in (out / "rasters").glob("*.tif")}
    expected = set(spec.RASTERS) | {
        pat.format(case=r.case.name, landuse=r.landuse) for pat in spec.RASTER_PATTERNS for r in res.results}
    assert names == expected


def test_geopackage_matches_spec(run_dir):
    import pyogrio

    from hydroplan import gis

    out, res = run_dir
    gpkg = str(out / spec.GPKG_NAME)
    layers = dict(pyogrio.list_layers(gpkg))
    assert {k for k, v in layers.items() if v is not None} == set(spec.GPKG_LAYERS)
    kinds = {spec.INT: "int64", spec.FLOAT: "float64", spec.STR: "object"}
    for name, layer in spec.GPKG_LAYERS.items():
        info = pyogrio.read_info(gpkg, layer=name)
        assert info["geometry_type"] == layer.geometry_type, name
        assert list(info["fields"]) == list(layer.fields), name
        assert [str(d) for d in info["dtypes"]] == [kinds[t] for t in layer.fields.values()], name

    extents = set(pyogrio.raw.read(gpkg, layer="flood_extents", columns=["extent"], read_geometry=False)[3][0])
    assert extents <= set(spec.EXTENTS)
    codes = set(pyogrio.raw.read(gpkg, layer="planning_zones", columns=["code"], read_geometry=False)[3][0])
    assert codes <= set(spec.ZONE_CODES)

    meta = gis.read_gpkg_meta(gpkg)
    assert set(meta) == set(spec.GPKG_META_KEYS)
    assert meta["format_version"] == spec.FORMAT_VERSION and meta["label"] == "contract test"
    assert json.loads(meta["roles"]) == res.roles


def test_database_matches_spec():
    if not os.environ.get("HYDROPLAN_DB_URL"):
        pytest.skip("set HYDROPLAN_DB_URL to check the live schema")
    from hydroplan import db

    with db.connect() as conn:
        db.init(conn)
        conn.commit()
        for table, cols in spec.DB_TABLES.items():
            rows = conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = %s AND table_name = %s "
                "ORDER BY ordinal_position", (spec.DB_SCHEMA, table)).fetchall()
            assert set(cols) <= {r[0] for r in rows}, table
        assert conn.execute("SELECT value FROM hydroplan.meta WHERE key = 'format_version'").fetchone() == (
            spec.FORMAT_VERSION,)


# --- flood sources: the raster and the GeoPackage layer agree with the case areas -------------

def _source_codes(out, key: str):
    """The ``flood_source`` raster of result ``key`` as an int array, -1 outside the site."""
    import numpy as np
    import rasterio

    case, landuse = key.split("/")
    with rasterio.open(out / "rasters" / f"flood_source_{case}_{landuse}.tif") as src:
        assert src.dtypes[0] == "float32" and src.nodata == -9999
        a = src.read(1, masked=True)
    return np.where(np.ma.getmaskarray(a), -1, a.filled(0)).astype(int)


def test_flood_source_rasters_agree_with_case_areas(run_dir):
    import numpy as np

    pytest.importorskip("rasterio")
    out, res = run_dir
    ha = res.inputs.dem.cell_area / 1e4
    valid = res.inputs.dem.valid
    rain = 0
    for r in res.results:
        codes = _source_codes(out, r.key)
        assert ((codes >= 0) == valid).all()  # nodata outside the site only
        assert set(np.unique(codes[valid])) <= {0, *spec.FLOOD_SOURCE_CODES}
        area = lambda *c, codes=codes: float(np.isin(codes, c).sum() * ha)  # noqa: E731
        s = r.stats
        assert area(1, 3) == pytest.approx(s["coastal_flooded_ha"], abs=0.01), r.key
        assert area(2, 3) == pytest.approx(s["riverine_flooded_ha"], abs=0.01), r.key
        assert area(3) == pytest.approx(s["coastal_and_riverine_ha"], abs=0.01), r.key
        assert area(1, 2, 3) == pytest.approx(s["flooded_land_ha"], abs=0.01), r.key
        assert area(4) <= s["pluvial_flooded_ha"] + 0.01, r.key  # ponding where neither sea nor river floods
        rain += area(4) > 0
        assert (out / "rasters" / f"flood_source_{r.case.name}_{r.landuse}.qml").exists()
    assert rain  # the fixture's cloudburst ponds somewhere dry


def test_flood_sources_layer_agrees_with_rasters(run_dir):
    import numpy as np
    import pyogrio.raw
    import shapely

    pytest.importorskip("rasterio")
    out, res = run_dir
    meta, _, wkb, fields = pyogrio.raw.read(str(out / spec.GPKG_NAME), layer="flood_sources")
    names = list(meta["fields"])
    keys, sources, area_ha = (np.asarray(fields[names.index(f)]) for f in ("case_key", "source", "area_ha"))
    geom_ha = shapely.area(shapely.from_wkb(wkb)) / 1e4
    np.testing.assert_allclose(geom_ha, area_ha.astype(float), atol=0.01)  # as the planning-zone test checks
    assert set(sources) <= set(spec.FLOOD_SOURCE_CODES.values())
    assert set(keys) == {r.key for r in res.results}
    ha = res.inputs.dem.cell_area / 1e4
    for r in res.results:
        codes = _source_codes(out, r.key)
        for code, name in spec.FLOOD_SOURCE_CODES.items():
            sel = (keys == r.key) & (sources == name)
            assert geom_ha[sel].sum() == pytest.approx((codes == code).sum() * ha, abs=0.01), (r.key, name)
