"""Stream burning, local DEMs and flood-stage calibration."""

import dataclasses
from types import SimpleNamespace

import numpy as np
import pytest

from hydroplan.climate import default_cases
from hydroplan.pipeline import AnalysisConfig, run_analysis
from hydroplan.synthetic import coastal_valley

CFG = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, stream_threshold_km2=0.05, flood_stage_m=1.5,
                     stage_ref_area_km2=1.0)


def test_burning_steers_flow_but_not_heights():
    inputs = coastal_valley(n=60)
    dem = inputs.dem
    plain = run_analysis(inputs, CFG)
    # A mapped "drain" running straight down the western hillside, where no channel forms on its own.
    burn = np.zeros(dem.shape)
    burn[5:55, 8] = 1
    burned = run_analysis(dataclasses.replace(inputs, burn=dem.like(burn)), CFG)
    line = burn > 0
    assert np.nanmean(burned.acc_cells[line]) > 3 * np.nanmean(plain.acc_cells[line])
    assert burned.streams[line].mean() > plain.streams[line].mean()
    np.testing.assert_array_equal(burned.filled.data, plain.filled.data)  # outputs keep the true terrain
    assert np.nanmin(burned.hand) >= 0


def test_local_dem_mosaic(tmp_path):
    rasterio = pytest.importorskip("rasterio")
    from rasterio.transform import from_origin

    from hydroplan.region.sources import read_local_dem

    for i, (west, val) in enumerate(((-77.0, 10.0), (-76.9, 20.0))):
        with rasterio.open(tmp_path / f"t{i}.tif", "w", driver="GTiff", width=10, height=10, count=1, dtype="float32",
                           crs="EPSG:4326", transform=from_origin(west, 18.1, 0.01, 0.01), nodata=-9999) as dst:
            dst.write(np.full((10, 10), val, np.float32), 1)
    dem, grid = read_local_dem([str(tmp_path / "t0.tif"), str(tmp_path / "t1.tif")], (-77.0, 18.0, -76.7, 18.1), 0.01)
    assert dem[:, :8].mean() == pytest.approx(10.0) and dem[:, 12:18].mean() == pytest.approx(20.0)
    assert (dem[:, 22:] == 0).all()  # beyond the files: sea


def test_calibration_recovers_known_stage(tmp_path):
    rasterio = pytest.importorskip("rasterio")
    from rasterio.transform import from_origin

    from hydroplan.calibrate import Reference, calibrate_stage

    inputs = coastal_valley(n=60)
    dem = inputs.dem
    crs = "EPSG:32618"
    inputs.dem.crs = rasterio.crs.CRS.from_string(crs).to_wkt()
    truth = run_analysis(inputs, dataclasses.replace(CFG, flood_stage_m=2.5)).role("baseline").riverine_depth
    north = dem.yll + dem.shape[0] * dem.cellsize
    ref = tmp_path / "ref.tif"
    with rasterio.open(ref, "w", driver="GTiff", width=dem.shape[1], height=dem.shape[0], count=1, dtype="float32",
                       crs=crs, transform=from_origin(dem.xll, north, dem.cellsize, dem.cellsize)) as dst:
        dst.write(truth.astype("float32"), 1)
    mg = SimpleNamespace(crs=crs, shape=dem.shape, transform=from_origin(dem.xll, north, dem.cellsize, dem.cellsize),
                         cell=dem.cellsize, west=dem.xll, north=north)
    prep = SimpleNamespace(inputs=inputs, cfg=CFG, catalog=default_cases(), mg=mg)
    result = calibrate_stage(prep, [Reference("truth", str(ref), focus_km=None)], [1.0, 1.5, 2.5, 4.0])
    assert result["best_joint"] == 2.5
    assert next(r for r in result["sweep"] if r["value"] == 2.5)["truth"]["critical_success_index"] == 1.0
