#!/usr/bin/env bash
# Sensitivity: Chicago cloudburst with no drainage allowance (sewers already full), scored against July 2023 basement reports.
set -u
cd "$(dirname "$0")/../.."
D=data/reference/chicago; C=data/local/chicago
uv run hydroplan region run --plan-file out/chicago_st15_plan.json --out out/chi_cb_nodrain --accept-placeholders \
    --set storm_mm=217.7 --set baseline_gwl_c=1.1 --flood-stage-m 1 \
    --dem $D/usgs_3dep_13_n42w088.tif --dem $D/usgs_3dep_13_n43w088.tif \
    --burn $C/osm/waterways.geojson --burn-where "waterway IN ('river','canal','stream','drain')" \
    --cloudburst-mm 80 --cloudburst-hours 1 --drainage-mm 0 > out/logs/chi_cb_nodrain.log 2>&1 || echo "NODRAIN RUN FAILED"
uv run hydroplan compare-points out/chi_cb_nodrain $C/311/aaf_2023-07.geojson --name basement-311-2023-pluvial --component pluvial --label-field community_area
echo "nodrain done"
