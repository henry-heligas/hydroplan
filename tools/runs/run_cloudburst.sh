#!/usr/bin/env bash
# Rerun Chicago and Mumbai with cloudburst (bluespot) screening added, then test it against recorded flooding.
#   Chicago: NOAA Atlas 14 at Midway, 100-year 1-hour 80 mm; drains carry the 5-year 1-hour storm, 47 mm.
#   Mumbai: 100-year 1-hour 208 mm from the 600 mm 24-hour value by IMD's one-third rule; drains 25 mm/h.
set -u
cd "$(dirname "$0")/../.."
docker compose up -d > /dev/null 2>&1
ENS=(--ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 --ensemble-screen 0.25)
W="waterway IN ('drain','stream')"
D=data/reference/chicago; P=$D/population; C=data/local/chicago
uv run hydroplan region run --plan-file out/chicago_st15_plan.json --out out/chicago --accept-placeholders \
    --set storm_mm=217.7 --set baseline_gwl_c=1.1 --flood-stage-m 1 \
    --dem $D/usgs_3dep_13_n42w088.tif --dem $D/usgs_3dep_13_n43w088.tif \
    --burn $C/osm/waterways.geojson --burn-where "waterway IN ('river','canal','stream','drain')" \
    --population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif "${ENS[@]}" \
    --cloudburst-mm 80 --cloudburst-hours 1 --drainage-mm 47 --db > out/logs/cb_chicago.log 2>&1 || echo "CHICAGO RUN FAILED"
for comp in pluvial any; do
  uv run hydroplan compare-points out/chicago $C/311/aaf_2023-07.geojson --name basement-311-2023-$comp --component $comp --label-field community_area
done
uv run hydroplan compare-points out/chicago $C/311/aaf_2023-07.geojson --name basement-311-2023 --label-field community_area
uv run hydroplan compare out/chicago $C/fema/sfha_1pct.geojson --name fema-sfha --extent $C/fema/firm_panels.geojson --cases baseline,zoning
uv run hydroplan compare out/chicago $D/jrc_rp100_depth.tif --name jrc-rp100 --component riverine --focus-km 0.5 --cases baseline
F=data/reference/fabdem; MP=data/reference/mumbai/population; M=data/local/mumbai
uv run hydroplan region run --plan-file out/mumbai_standard_plan.json --out out/mumbai --accept-placeholders \
    --set storm_mm=600 --set coastal_level_m=2.6 --set baseline_gwl_c=0.4 --flood-stage-m 4 \
    --dem $F/N18E072_FABDEM_V1-2.tif --dem $F/N19E072_FABDEM_V1-2.tif --burn $M/osm/waterways.geojson --burn-where "$W" \
    --population ghs_pop_2020=$MP/ghs_pop_2020.tif --population hrsl=$MP/hrsl.tif --informal $M/informal/slumClusters.geojson "${ENS[@]}" \
    --cloudburst-mm 208 --cloudburst-hours 1 --drainage-mm 25 --db > out/logs/cb_mumbai.log 2>&1 || echo "MUMBAI RUN FAILED"
for comp in pluvial any; do
  uv run hydroplan compare-points out/mumbai $M/spots/flood_spots.geojson --name flood-spots-$comp --component $comp --label-field name
done
uv run hydroplan compare-points out/mumbai $M/spots/flood_spots.geojson --name flood-spots --label-field name
uv run hydroplan compare out/mumbai data/reference/mumbai/jrc_rp100_depth.tif --name jrc-rp100 --component riverine --focus-km 0.5 --cases baseline,zoning
uv run hydroplan compare out/mumbai data/reference/mumbai/aqueduct_inuncoast_historical_nosub_hist_rp0100_0.tif --name aqueduct-coast-rp100 --component coastal --focus-km 2 --cases baseline
echo "cloudburst runs done"
