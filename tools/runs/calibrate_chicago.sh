#!/usr/bin/env bash
# Calibrate Chicago's river flood stage against FEMA's 1% zones (scored inside the FIRM panels) and JRC.
set -u
cd "$(dirname "$0")/../.."
D=data/reference/chicago
uv run hydroplan region calibrate --plan-file out/chicago_standard_plan.json --out out/chi_cal --accept-placeholders \
    --dem $D/usgs_3dep_13_n42w088.tif --dem $D/usgs_3dep_13_n43w088.tif \
    --burn data/local/chicago/osm/waterways.geojson --burn-where "waterway IN ('drain','stream')" \
    --stages 0.5,1,1.5,2,3,4,5,6 --component total --extent data/local/chicago/fema/firm_panels.geojson \
    --reference fema=data/local/chicago/fema/sfha_1pct.geojson:0 --reference jrc100=$D/jrc_rp100_depth.tif:1
echo "calibration done"
