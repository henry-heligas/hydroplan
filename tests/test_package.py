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
           "doc": "docs/", "study_licence": "test only",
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
            "study_licence": "test only"}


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
