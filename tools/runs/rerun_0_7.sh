#!/usr/bin/env bash
# Rerun all seven studies on hydroplan 0.7 into a separate folder, so the results can be compared with out/ before they
# replace it. Every study names its rainfall record (docs/rainfall-records.md) instead of a hand-typed baseline.
# Nothing is loaded into the results database; add --db to RUN_FLAGS once the results are accepted.
#     HYDROPLAN="uv run --project /path/to/worktree hydroplan" OUT=out_0.7 bash tools/runs/rerun_0_7.sh
# Run from the checkout that holds data/ and the plan files in out/.
set -u
HYDROPLAN=${HYDROPLAN:-"uv run hydroplan"}
OUT=${OUT:-out_0.7}
RUN_FLAGS=${RUN_FLAGS:-}
mkdir -p "$OUT/logs"
F=data/reference/fabdem
W="waterway IN ('drain','stream')"
ENS=(--ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 --ensemble-scenarios ssp126,ssp245,ssp370,ssp585
     --ensemble-screen 0.25)

pop() {  # --population flags for every product fetched for this site
  local d=data/reference/$1/population
  for p in ghs_pop_2020 hrsl worldpop_2025; do [ -f "$d/$p.tif" ] && printf -- '--population %s=%s/%s.tif ' "$p" "$d" "$p"; done
}
run() {  # run SITE ARGS...
  local site=$1; shift
  echo "$(date -u +%T) $site: running"
  # shellcheck disable=SC2046,SC2086
  if $HYDROPLAN region run --accept-placeholders $RUN_FLAGS --out "$OUT/$site" "${ENS[@]}" $(pop "$site") "$@" \
      > "$OUT/logs/$site.log" 2>&1; then
    echo "$(date -u +%T) $site: done"
  else
    echo "$(date -u +%T) $site: FAILED, see $OUT/logs/$site.log"; tail -5 "$OUT/logs/$site.log"
  fi
}

# Open-Meteo's default blend, which uses the IFS forecast model from 2017.
run cebu --plan-file out/cebu_standard_plan.json --set storm_mm=265.7 --set rain_record=pagasa-mactan \
    --set coastal_level_m=1.5 --flood-stage-m 4 --dem $F/N10E123_FABDEM_V1-2.tif --dem $F/N10E124_FABDEM_V1-2.tif \
    --burn data/local/cebu/osm/waterways.geojson --burn-where "$W"
run manila --plan-file out/manila_standard_plan.json --set storm_mm=481.2 --set rain_record=pagasa-science-garden \
    --set coastal_level_m=1.4 --flood-stage-m 5 --dem $F/N14E120_FABDEM_V1-2.tif --dem $F/N14E121_FABDEM_V1-2.tif \
    --burn data/local/manila/osm/waterways.geojson --burn-where "$W" \
    --informal data/local/manila/informal/raw/x/kyc_cln_data_Malabon_Philippines.shp:pop
run davao --plan-file out/davao_standard_plan.json --set storm_mm=202.1 --set rain_record=pagasa-davao \
    --set coastal_level_m=1.43 --flood-stage-m 6 --dem $F/N06E125_FABDEM_V1-2.tif --dem $F/N07E125_FABDEM_V1-2.tif \
    --burn data/local/davao/osm/waterways.geojson --burn-where "$W" \
    --informal data/local/davao/informal/raw/x/kyc_cln_data_Davao_Philippines.shp:pop
run cdo --plan-file out/cdo_standard_plan.json --set storm_mm=227.3 --set rain_record=pagasa-lumbia --flood-stage-m 7 \
    --burn data/local/cdo/osm/waterways.geojson --burn-where "$W"
run sdtj --plan-file out/sdtj_standard_plan.json --set storm_mm=108 --set rain_record=noaa-atlas14-vol6 \
    --set coastal_level_m=2.5 --flood-stage-m 1 \
    --burn data/local/sdtj/osm/waterways.geojson --burn-where "$W"
# Chicago and Mumbai as in run_cloudburst.sh: with the cloudburst (bluespot) screen
D=data/reference/chicago; C=data/local/chicago
run chicago --plan-file out/chicago_st15_plan.json --set storm_mm=217.7 --set rain_record=isws-bulletin75 \
    --flood-stage-m 1 --dem $D/usgs_3dep_13_n42w088.tif --dem $D/usgs_3dep_13_n43w088.tif \
    --burn $C/osm/waterways.geojson --burn-where "waterway IN ('river','canal','stream','drain')" \
    --cloudburst-mm 80 --cloudburst-hours 1 --drainage-mm 47
M=data/local/mumbai
run mumbai --plan-file out/mumbai_standard_plan.json --set storm_mm=600 --set rain_record=imd-mumbai \
    --set coastal_level_m=2.6 --flood-stage-m 4 --dem $F/N18E072_FABDEM_V1-2.tif --dem $F/N19E072_FABDEM_V1-2.tif \
    --burn $M/osm/waterways.geojson --burn-where "$W" --informal $M/informal/slumClusters.geojson \
    --cloudburst-mm 208 --cloudburst-hours 1 --drainage-mm 25
echo "$(date -u +%T) all done"
