"""hydroplan compare: scoring a run against reference flood maps."""

import json

import numpy as np
import pytest

pytest.importorskip("rasterio")
pytest.importorskip("pyogrio")

import rasterio  # noqa: E402
from rasterio.crs import CRS  # noqa: E402
from rasterio.warp import Resampling, calculate_default_transform, reproject  # noqa: E402

from hydroplan.compare import block_fraction, compare_run, scores  # noqa: E402
from hydroplan.pipeline import AnalysisConfig, run_analysis  # noqa: E402
from hydroplan.report import write_outputs  # noqa: E402
from hydroplan.synthetic import coastal_valley  # noqa: E402


@pytest.fixture(scope="module")
def run_dir(tmp_path_factory):
    inputs = coastal_valley(n=80)
    inputs.dem.crs = CRS.from_epsg(32618).to_wkt()
    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, coastal_level_m=1.5, stream_threshold_km2=0.05,
                         flood_stage_m=1.5, stage_ref_area_km2=1.0)
    out = tmp_path_factory.mktemp("run")
    write_outputs(run_analysis(inputs, cfg), str(out))
    return out


def test_scores_contingency_table():
    run = np.array([1, 1, 0, 0, 1], bool)
    ref = np.array([1, 0, 1, 0, 1], bool)
    s = scores(run, ref, np.ones(5, bool), cell_ha=1.0)
    assert (s.both_ha, s.run_only_ha, s.reference_only_ha) == (2, 1, 1)
    assert s.hit_rate == pytest.approx(2 / 3, abs=1e-3) and s.false_alarm_ratio == pytest.approx(1 / 3, abs=1e-3)
    assert s.critical_success_index == 0.5 and s.bias == 1.0


def test_block_fraction():
    a = np.array([[1, 1, 0], [1, 0, 0]], float)
    np.testing.assert_allclose(block_fraction(a, 2), [[0.75, 0.0]])


def test_self_comparison_is_perfect(run_dir):
    ref = run_dir / "rasters" / "flood_depth_2100-upper_proposed.tif"
    m = compare_run(str(run_dir), str(ref), "self", cases=["zoning"])
    s = m["cases"]["2100-upper/proposed"]
    assert s["critical_success_index"] == 1.0 and s["false_alarm_ratio"] == 0.0 and s["hit_rate"] == 1.0
    assert (run_dir / "compare" / "self" / "agreement_2100-upper_proposed.tif").exists()
    assert (run_dir / "compare" / "self" / "agreement_2100-upper_proposed.qml").exists()
    assert json.loads((run_dir / "compare" / "self" / "metrics.json").read_text())["cases"].keys() == {"2100-upper/proposed"}


def test_agreement_colours_colour_blind_readers_can_tell_apart(run_dir):
    # A palette check (OKLab x100, all pairs at the rasters' 0.85 opacity, simulated colour blindness; below 6 fails)
    # put "Flooded in both" green #2f9e44 5.8 from "Run only" orange #f08c00 for protanopia (4.0 opaque). With #1b7837
    # the worst colour-blind pair is 13.7 (protanopia) and the normal-vision minimum 26.2. "Reference only" passes.
    import xml.etree.ElementTree as ET

    ref = run_dir / "rasters" / "flood_depth_2100-upper_proposed.tif"
    compare_run(str(run_dir), str(ref), "colours", cases=["zoning"])
    qml = (run_dir / "compare" / "colours" / "agreement_2100-upper_proposed.qml").read_text()
    root = ET.fromstring(qml.split("\n", 1)[1])
    assert float(root.find(".//rasterrenderer").get("opacity")) == 0.85
    assert {it.get("label"): it.get("color") for it in root.iter("item")} == {
        "Dry in both": "#ffffff", "Flooded in both": "#1b7837", "Run only": "#f08c00", "Reference only": "#7b2cbf"}


def test_reprojected_reference_still_agrees(run_dir, tmp_path):
    src_path = run_dir / "rasters" / "flood_depth_2100-upper_proposed.tif"
    dst_path = tmp_path / "ref_4326.tif"
    with rasterio.open(src_path) as src:
        t, w, h = calculate_default_transform(src.crs, "EPSG:4326", src.width, src.height, *src.bounds)
        prof = {**src.profile, "crs": "EPSG:4326", "transform": t, "width": w, "height": h}
        with rasterio.open(dst_path, "w", **prof) as dst:
            reproject(rasterio.band(src, 1), rasterio.band(dst, 1), resampling=Resampling.nearest)
    m = compare_run(str(run_dir), str(dst_path), "warped", cases=["zoning"])
    s = m["cases"]["2100-upper/proposed"]
    assert s["critical_success_index"] > 0.8
    # The higher-end case floods more than the reference: hit rate stays high, false alarms appear.
    m = compare_run(str(run_dir), str(dst_path), "warped", cases=["highend"])
    s = m["cases"]["high-end/proposed"]
    assert s["hit_rate"] > 0.9 and s["false_alarm_ratio"] > 0


def test_vector_reference_and_coarsening(run_dir):
    gpkg = run_dir / "hydroplan.gpkg"
    m = compare_run(str(run_dir), str(gpkg), "vector", cases=["highend"], layer="flood_extents", cell_m=30)
    assert m["comparison_cell_m"] == 30.0  # 10 m grid coarsened 3x
    assert m["cases"]["high-end/proposed"]["critical_success_index"] > 0.8


def test_unknown_case_and_empty_reference(run_dir, tmp_path):
    ref = run_dir / "rasters" / "flood_depth_2100-upper_proposed.tif"
    with pytest.raises(ValueError, match="unknown case"):
        compare_run(str(run_dir), str(ref), "x", cases=["2070-whatever"])
    with pytest.raises(ValueError, match="no flooding"):
        compare_run(str(run_dir), str(ref), "x", threshold=1e6)


def test_extent_limits_scoring(run_dir, tmp_path):
    import pyogrio.raw
    import shapely

    with rasterio.open(run_dir / "rasters" / "planning_zones.tif") as g:
        b = g.bounds
        crs = g.crs.to_wkt()
    half = shapely.box(b.left, b.bottom, (b.left + b.right) / 2, b.top)  # western half of the site
    ext = tmp_path / "extent.gpkg"
    pyogrio.raw.write(str(ext), np.array([shapely.to_wkb(half)], dtype=object), [], [], layer="extent",
                      driver="GPKG", geometry_type="Polygon", crs=crs)
    ref = run_dir / "rasters" / "flood_depth_2100-upper_proposed.tif"
    full = compare_run(str(run_dir), str(ref), "full", cases=["zoning"])
    west = compare_run(str(run_dir), str(ref), "west", cases=["zoning"], extent=str(ext))
    assert west["land_ha"] < full["land_ha"] * 0.7
    assert west["cases"]["2100-upper/proposed"]["critical_success_index"] == 1.0


def test_compare_network_captures_own_channels(run_dir, tmp_path):
    import pyogrio.raw
    import shapely

    from hydroplan.compare import compare_network

    feats = json.loads((run_dir / "streams.geojson").read_text())["features"]
    lines = [shapely.LineString(f["geometry"]["coordinates"]) for f in feats]
    with rasterio.open(run_dir / "rasters" / "planning_zones.tif") as g:
        crs = g.crs.to_wkt()
        b = g.bounds
    on = tmp_path / "on.gpkg"
    pyogrio.raw.write(str(on), np.array(shapely.to_wkb(lines), dtype=object), [np.array(["own"] * len(lines), dtype=object)],
                      ["name"], layer="w", driver="GPKG", geometry_type="LineString", crs=crs)
    m = compare_network(str(run_dir), str(on), "own", buffer_m=15)
    assert m["overall"]["captured_pct"] > 99 and m["model_streams_near_mapped_pct"] > 99
    # A line along the top edge of the site, far from the valley's channels, is not captured.
    edge = shapely.LineString([(b.left + 50, b.top - 15), (b.left + 250, b.top - 15)])
    off = tmp_path / "off.gpkg"
    pyogrio.raw.write(str(off), np.array([shapely.to_wkb(edge)], dtype=object), [np.array(["edge"], dtype=object)],
                      ["name"], layer="w", driver="GPKG", geometry_type="LineString", crs=crs)
    assert compare_network(str(run_dir), str(off), "off", buffer_m=15)["overall"]["captured_pct"] < 50


def test_compare_points_hits_and_chance(run_dir, tmp_path):
    import pyogrio.raw
    import shapely

    from hydroplan.compare import compare_points

    with rasterio.open(run_dir / "rasters" / "flood_depth_present_existing.tif") as src:
        wet = src.read(1) > 0.05
        t, crs = src.transform, src.crs.to_wkt()
    rows, cols = np.nonzero(wet)
    pts = [shapely.Point(t.c + (c + 0.5) * t.a, t.f + (r + 0.5) * t.e) for r, c in zip(rows[::25], cols[::25])]
    p = tmp_path / "obs.gpkg"
    pyogrio.raw.write(str(p), np.array(shapely.to_wkb(pts), dtype=object),
                      [np.array([f"p{i}" for i in range(len(pts))], dtype=object)], ["Location"], layer="obs",
                      driver="GPKG", geometry_type="Point", crs=crs)
    m = compare_points(str(run_dir), str(p), "obs", buffers_m=(5.0, 30.0))
    assert m["observations"] == len(pts)
    assert m["buffers"]["5m"]["hit_rate"] == 1.0  # every point sits on a flooded cell
    assert 0 < m["buffers"]["5m"]["chance"] < m["buffers"]["30m"]["chance"] < 1
    assert m["buffers"]["5m"]["skill"] == 1.0
