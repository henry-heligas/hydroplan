#!/usr/bin/env bash
# Mumbai on hydroplan 0.8, on both terrains, with the settings of the 0.7 run (docs/mumbai.md):
#   FABDEM V1-2 (bare earth) at its calibrated 4 m stage, as before;
#   Copernicus GLO-30 (surface model) at its own stage, 5 m: the smallest within 0.01 of its best CSI against JRC in
#   the October 2026 sweep (docs/mumbai.md, "Terrain and stage").
# Each run is scored against the same references as before. The Copernicus run's coastal flooding is then scored
# against the FABDEM run's, today and in 2100 (upper), to measure how far the two terrains agree on the sea's reach.
# Nothing is loaded into the results database; add --db to RUN_FLAGS once the results are accepted.
#     bash tools/runs/mumbai_terrains_0_8.sh
# Run from the checkout that holds data/ and out/mumbai_standard_plan.json (see docs/mumbai.md, "Reproduce").
set -u
HYDROPLAN=${HYDROPLAN:-"uv run hydroplan"}
RUN_FLAGS=${RUN_FLAGS:-}
P=data/reference/mumbai/population
F=data/reference/fabdem
SPOTS=data/local/mumbai/spots/flood_spots.geojson
WATERWAYS=data/local/mumbai/osm/waterways.geojson

run_one() {  # out dir, flood stage (m), then any terrain arguments
  local out=$1 stage=$2; shift 2
  $HYDROPLAN region run --plan-file out/mumbai_standard_plan.json --out "$out" --accept-placeholders $RUN_FLAGS \
    --set storm_mm=600 --set coastal_level_m=2.6 --set rain_record=imd-mumbai --flood-stage-m "$stage" \
    --burn "$WATERWAYS" --burn-where "waterway IN ('drain','stream')" \
    --population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif \
    --informal data/local/mumbai/informal/slumClusters.geojson \
    --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 \
    --ensemble-screen 0.25 --cloudburst-mm 208 --cloudburst-hours 1 --drainage-mm 25 "$@" || return 1
  $HYDROPLAN compare "$out" data/reference/mumbai/jrc_rp100_depth.tif --name jrc-rp100 --component riverine \
    --focus-km 0.5 --cases baseline,zoning || return 1
  $HYDROPLAN compare "$out" data/reference/mumbai/aqueduct_inuncoast_historical_nosub_hist_rp0100_0.tif \
    --name aqueduct-coast-rp100 --component coastal --focus-km 2 --cases baseline || return 1
  $HYDROPLAN compare-points "$out" "$SPOTS" --name flood-spots --label-field name || return 1
  for comp in pluvial any; do
    $HYDROPLAN compare-points "$out" "$SPOTS" --name flood-spots-$comp --component $comp --label-field name || return 1
  done
  $HYDROPLAN compare-network "$out" "$WATERWAYS" --name osm-waterways
}

run_one out/mumbai_fabdem_080 4 --dem $F/N18E072_FABDEM_V1-2.tif --dem $F/N19E072_FABDEM_V1-2.tif \
  > out/mumbai_fabdem_080.log 2>&1 || { echo "FABDEM run failed: out/mumbai_fabdem_080.log"; exit 1; }
run_one out/mumbai_copernicus_080 5 > out/mumbai_copernicus_080.log 2>&1 \
  || { echo "Copernicus run failed: out/mumbai_copernicus_080.log"; exit 1; }

# How far the terrains agree: the Copernicus run's coastal flooding, scored against the FABDEM run's
for c in present 2100-upper; do
  $HYDROPLAN compare out/mumbai_copernicus_080 out/mumbai_fabdem_080/rasters/coastal_depth_${c}_existing.tif \
    --name fabdem-coastal-$c --component coastal --cases $c/existing \
    --description "The same study on FABDEM (4 m stage): its $c coastal flooding, as a reference for how far the two terrains agree" \
    || exit 1
done
echo "done: out/mumbai_fabdem_080, out/mumbai_copernicus_080"
