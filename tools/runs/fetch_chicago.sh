#!/usr/bin/env bash
# Fetch the Chicago study inputs (re-runnable; each step is skipped once its output exists).
set -u
cd "$(dirname "$0")/../.."
B=-87.94,41.64,-87.52,42.03
N=https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer
step() { local out=$1; shift; if [ -e "$out" ]; then echo "skip $out"; else echo "run $out"; "$@" || echo "FAILED $out"; fi; }
step data/reference/chicago/jrc_rp100_depth.tif uv run python tools/fetch_reference_data.py --bbox=$B --out data/reference/chicago --skip unosat,eosrs,uhslc,cmip6
step data/local/chicago/osm/waterways.geojson uv run python tools/fetch_osm_waterways.py --bbox=$B --out data/local/chicago/osm
step data/local/chicago/fema/sfha_1pct.geojson uv run python tools/fetch_arcgis_layer.py --url $N/28 --bbox=$B --where "SFHA_TF='T'" \
    --licence "FEMA NFHL, public domain" --out data/local/chicago/fema/sfha_1pct.geojson
step data/local/chicago/fema/firm_panels.geojson uv run python tools/fetch_arcgis_layer.py --url $N/3 --bbox=$B --licence "FEMA NFHL, public domain" \
    --out data/local/chicago/fema/firm_panels.geojson
step data/reference/chicago/population/hrsl.tif uv run python tools/fetch_population.py --bbox=$B --out data/reference/chicago/population --products ghs_pop_2020,hrsl
echo "all done"
