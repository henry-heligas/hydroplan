#!/usr/bin/env bash
# Final Chicago run (stream threshold 15 km², stage 1 m, Bulletin 75 rainfall) and its comparisons.
set -u
cd "$(dirname "$0")/../.."
D=data/reference/chicago; P=$D/population; F=data/local/chicago
docker compose up -d > /dev/null 2>&1
uv run hydroplan region run --plan-file out/chicago_st15_plan.json --out out/chicago --accept-placeholders \
    --set storm_mm=217.7 --set baseline_gwl_c=1.1 --flood-stage-m 1 \
    --dem $D/usgs_3dep_13_n42w088.tif --dem $D/usgs_3dep_13_n43w088.tif \
    --burn $F/osm/waterways.geojson --burn-where "waterway IN ('river','canal','stream','drain')" \
    --population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif \
    --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 \
    --ensemble-screen 0.25 --db || echo "RUN FAILED"
uv run hydroplan compare out/chicago $F/fema/sfha_1pct.geojson --name fema-sfha --extent $F/fema/firm_panels.geojson --cases baseline,zoning
uv run hydroplan compare out/chicago $D/jrc_rp100_depth.tif --name jrc-rp100 --component riverine --focus-km 0.5 --cases baseline
uv run hydroplan compare out/chicago $D/aqueduct_inunriver_historical_000000000WATCH_1980_rp00100.tif --name aqueduct-river-rp100 --component riverine --cases baseline
uv run hydroplan compare-points out/chicago $F/311/aaf_2023-07.geojson --name basement-311-2023 --label-field community_area
uv run hydroplan compare-network out/chicago $F/osm/waterways.geojson --name osm-waterways
echo "chicago done"
