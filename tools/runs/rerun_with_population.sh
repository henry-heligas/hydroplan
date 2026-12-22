#!/usr/bin/env bash
# Rerun the eight studies with gridded population (and informal-settlement maps where open), loading each into
# the results database. Resumable: a site whose summary.json already has population results is skipped.
#     nohup setsid bash tools/runs/rerun_with_population.sh > out/logs/rerun_population.log 2>&1 &
set -u
cd "$(dirname "$0")/../.."
F=data/reference/fabdem
W="waterway IN ('drain','stream')"
ENS=(--ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 --ensemble-scenarios ssp126,ssp245,ssp370,ssp585
     --ensemble-screen 0.25)

pop() {  # --population flags for every product fetched for this site
  local d=data/reference/$1/population
  for p in ghs_pop_2020 hrsl worldpop_2025; do [ -f "$d/$p.tif" ] && printf -- '--population %s=%s/%s.tif ' "$p" "$d" "$p"; done
}
done_already() {
  python3 -c "import json,sys; sys.exit(0 if json.load(open('out/$1/summary.json'))['summary'].get('population') else 1)" 2>/dev/null
}
run() {  # run SITE ARGS...
  local site=$1; shift
  if done_already "$site"; then echo "$(date -u +%T) $site: already has population, skipped"; return; fi
  echo "$(date -u +%T) $site: running"
  # shellcheck disable=SC2046
  if uv run hydroplan region run --accept-placeholders --db --out "out/$site" "${ENS[@]}" $(pop "$site") "$@" \
      > "out/logs/pop_$site.log" 2>&1; then
    echo "$(date -u +%T) $site: done; $(grep -m1 'People in the flood extent' "out/logs/pop_$site.log" | cut -c1-220)"
  else
    echo "$(date -u +%T) $site: FAILED, see out/logs/pop_$site.log"; tail -5 "out/logs/pop_$site.log"
  fi
}

docker compose up -d > /dev/null 2>&1
run cebu --plan-file out/cebu_standard_plan.json --set storm_mm=265.7 --set baseline_gwl_c=0.5 --set coastal_level_m=1.5 \
    --flood-stage-m 4 --dem $F/N10E123_FABDEM_V1-2.tif --dem $F/N10E124_FABDEM_V1-2.tif \
    --burn data/local/cebu/osm/waterways.geojson --burn-where "$W"
run manila --plan-file out/manila_standard_plan.json --set storm_mm=481.2 --set baseline_gwl_c=0.5 --set coastal_level_m=1.4 \
    --flood-stage-m 5 --dem $F/N14E120_FABDEM_V1-2.tif --dem $F/N14E121_FABDEM_V1-2.tif \
    --burn data/local/manila/osm/waterways.geojson --burn-where "$W" \
    --informal data/local/manila/informal/raw/x/kyc_cln_data_Malabon_Philippines.shp:pop
run davao --plan-file out/davao_standard_plan.json --set storm_mm=202.1 --set baseline_gwl_c=0.6 --set coastal_level_m=1.43 \
    --flood-stage-m 6 --dem $F/N06E125_FABDEM_V1-2.tif --dem $F/N07E125_FABDEM_V1-2.tif \
    --burn data/local/davao/osm/waterways.geojson --burn-where "$W" \
    --informal data/local/davao/informal/raw/x/kyc_cln_data_Davao_Philippines.shp:pop
run cdo --plan-file out/cdo_standard_plan.json --set storm_mm=227.3 --flood-stage-m 7 \
    --burn data/local/cdo/osm/waterways.geojson --burn-where "$W"
run sdtj --plan-file out/sdtj_standard_plan.json --set storm_mm=108 --set coastal_level_m=2.5 --flood-stage-m 1 \
    --burn data/local/sdtj/osm/waterways.geojson --burn-where "$W"
run mumbai --plan-file out/mumbai_standard_plan.json --set storm_mm=600 --set coastal_level_m=2.6 --set baseline_gwl_c=0.4 \
    --flood-stage-m 4 --dem $F/N18E072_FABDEM_V1-2.tif --dem $F/N19E072_FABDEM_V1-2.tif \
    --burn data/local/mumbai/osm/waterways.geojson --burn-where "$W" --informal data/local/mumbai/informal/slumClusters.geojson
echo "$(date -u +%T) all done"
