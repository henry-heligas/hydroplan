#!/usr/bin/env bash
# Chicago is flat and sewered: test larger stream thresholds (only real channels carry a flood stage),
# burning the mapped rivers and canals so routing follows the reversed Chicago River.
set -u
cd "$(dirname "$0")/../.."
D=data/reference/chicago
for t in 2 5 15; do
  uv run hydroplan region calibrate --plan-file out/chicago_st${t}_plan.json --out out/chi_cal_st$t --accept-placeholders \
      --dem $D/usgs_3dep_13_n42w088.tif --dem $D/usgs_3dep_13_n43w088.tif \
      --burn data/local/chicago/osm/waterways.geojson --burn-where "waterway IN ('river','canal','stream','drain')" \
      --stages 0.5,1,1.5,2,3,4,5 --component total --extent data/local/chicago/fema/firm_panels.geojson \
      --reference fema=data/local/chicago/fema/sfha_1pct.geojson:0 --reference jrc100=$D/jrc_rp100_depth.tif:1 \
      > out/logs/chi_cal_st$t.log 2>&1 &
done
wait
echo "threshold sweep done"
