# Davao City, Philippines

Eighth study site, in the Philippine urban suite with [Metro Manila](metro-manila.md) and [Cebu City](cebu-city.md). Davao City's urban core lies on the Davao Gulf between the mouths of the Davao River, which drains a large upland basin reaching towards Bukidnon, and the shorter Matina and Talomo rivers to the south-west. The study box covers the city's built-up area and its nearer hills, not the whole 2,400 km² municipality. Mindanao lies south of the main typhoon track, so Davao's floods come mostly from intense local downpours, such as the night flash flood on the Matina and Talomo in June 2011. Runs date from 28 October 2026; the results below are from the hydroplan 0.7 rerun of December 2026.

**Update (hydroplan 0.7, December 2026).** The study was rerun on hydroplan 0.7, which takes its climate and method numbers from published values. The baseline warming is now the Davao record's own, 0.65 °C (range 0.46–0.87 °C), instead of 0.6 °C, so the 2050 rain uplift falls from +11.4% to +10.9%. With Australian Rainfall and Runoff 2024's upper rate (15% per °C at 24 hours, was 14%), the 2100 upper uplift rises from +34.8% to +36.6%. The high-end case, now SSP5-8.5 (4.4 °C) with 1.60 m of sea-level rise instead of +4 °C with 2 m, rises from +56.1% to +68.9%. River flood heights now grow with drainage area by an exponent of 0.26 instead of 0.30: present-day flooded land rises 4.3% (15,445 to 16,109 ha), developed land flooded 3.6% (3,445 to 3,568 ha) and residents in the flood extent 3.4% (640,000 to 661,000). Stormwater storage needed falls 3.8% in 2050 (12.7 to 12.2 million m³) and rises 5.1% in 2100 upper (39.4 to 41.4 million m³). High-end coastal flooding falls from 874 to 609 ha. The match with the reference maps held: CSI 0.36 against NOAH 100-year and 0.43 against JRC before and after, and 0.15 to 0.16 against Aqueduct's river map.

**Bottom line.**
- **Extents match NOAH moderately.** Against Project NOAH's 100-year map the run scores CSI 0.36 (hit rate 0.58), and 0.43 against JRC's global map near the Davao River. In the calibration sweep NOAH and JRC preferred different stages (NOAH 8–10 m, JRC 3–5 m), and both curves were flat, so the 6 m used is a compromise.
- **The return periods line up.** NOAH 100-year 0.36, 25-year 0.22, 5-year 0.20.
- **Coastal flooding is small.** The 1.43 m level comes from the JICA–DPWH flood master plan's 100-year tide. Only 125 ha floods from the coast today, rising to 305 ha with 1.01 m of sea-level rise. Aqueduct's coastal map shows almost none.
- **A bug in the toolset was found here and fixed.** The Davao River's lower channel sits at sea level on FABDEM, so it was classed as sea up to mid-city, and the river's upstream catchment was added twice (3,418 km² at the mouth instead of 1,593). The fix doesn't change Cagayan de Oro or San Diego–Tijuana. On rivers this large the flood stage is already at its cap, so Davao's results barely moved.
- **Not validated against an observed flood:** no satellite flood extent covering the city was found.

## Setup

| Setting | Value | Source / status |
|---|---|---|
| Area | Box 125.4607–125.7648 E, 6.9222–7.2239 N (gazetteer extent of the urban area); 30 m grid, 650 km² of land | |
| Terrain | **FABDEM V1-2**, tiles N06E125 and N07E125 | CC BY-NC-SA 4.0, non-commercial; academic use |
| 100-year 24-h rainfall | **202.1 mm** | PAGASA rainfall-intensity curves for Davao (airport, 26 years), Table 2 of the UP DREAM flood-mapping report for the Davao River basin (2015); the same table is in the Phil-LiDAR 1 Lasang River report. ERA5 gave 161 mm. The JICA–DPWH master plan's 180 mm is a basin average including a 10% climate allowance, a different quantity |
| Baseline warming | +0.65 °C (range 0.46–0.87 °C) | PAGASA Davao record (`rain_record=pagasa-davao`): the mean warming of its 26 years, which end between 2000 and 2014 (the years aren't published); see [rainfall-records.md](rainfall-records.md). Was +0.6 °C, the mid-point of the record |
| Flood stage | **6 m** at 10 km² | Calibrated to NOAH 100-year and JRC 100-year (below) |
| Stage–area exponent | **0.26** | How the flood stage grows with drainage area: the published central value, range 0.16–0.36 ([method-sensitivity.md](method-sensitivity.md)). Was 0.30 before hydroplan 0.7 |
| Coastal 100-year level | **1.43 m** above MSL | JICA–DPWH Master Plan and Feasibility Study on Flood Control and Drainage in Davao City (2023). The highest level in the 2006 gauge report converts to about 1.36 m |
| Upstream inflow | 2,070 km² at 35 points; the largest is 1,593 km² (the Davao River) | After the fix described above |
| Channel burning | OpenStreetMap drains and streams (2,756 waterways in all) | |
| Climate cases | Present day; 2050 central (SSP2-4.5, 2.0 °C, +10.9% rain, 0.2 m sea-level rise); 2100 upper (2.88 °C, +36.6% rain, 1.01 m); high-end (SSP5-8.5, 4.4 °C; 1.60 m sea-level rise; +68.9% rain) | Rain per °C at 24 hours from Australian Rainfall and Runoff 2024 (8% central, 15% upper); sea level from IPCC AR6 Table 9.9 |
| Climate models | 33 screened CMIP6 models, 4 scenarios, 2050 | Models within ±0.25 °C of the long-term warming of 1.38 °C in 2025 |

Output: `out/davao/`, from `tools/runs/rerun_0_7.sh`. Database run 126 holds this run.

## Reference data

| Reference | Shows | Licence | Used for |
|---|---|---|---|
| **Project NOAH flood hazard, 5/25/100-year** (Davao del Sur file, which includes Davao City) | Flood extent, three depth classes | ODbL (bettergovph mirror) | Calibration (100-year); return-period and depth checks |
| JRC GloFAS river hazard, 100-year | River depth, 90 m; only the Davao River is large enough | CC BY 4.0 | Calibration (with NOAH) |
| WRI Aqueduct river and coastal, 100-year | ~1 km depth | Free with attribution | Held-out river check |
| OpenStreetMap waterways (2,756) | Rivers, streams, drains | ODbL | Burning; network check |

Searched for and not found: satellite flood extents for Davao on HDX (none for 2011, 2017 or the July 2026 Talomo floods) and the master plan's own flood maps as GIS data.

## Results

### Calibration of the flood stage

Riverine flooding, NOAH over the whole box and JRC within 0.5 km of its flooding:

| Stage (m) | 1 | 2 | 3 | 4 | 5 | **6** | 8 | 10 |
|---|---|---|---|---|---|---|---|---|
| NOAH 100-year | 0.25 | 0.35 | 0.39 | 0.41 | 0.42 | **0.43** | 0.43 | 0.43 |
| JRC 100-year | 0.29 | 0.42 | 0.43 | 0.43 | 0.43 | **0.43** | 0.42 | 0.41 |

The best joint stage is 8 m; 6 m is within 0.01 of the best on both references, so it's used. In the sweep, NOAH's error bias was closest to 1 at 8 m (1.05) and 0.78 at 6 m.

Swept with hydroplan 0.5 (stage exponent 0.30). The 6 m stage was kept, and at 0.7 it scores CSI 0.36 against NOAH 100-year and 0.43 against JRC 100-year. In the final run NOAH's error bias is 1.47: more false alarms than misses.

### Scores of the final run

| Reference | Hit rate | FAR | CSI | Error bias | Run ha | Reference ha |
|---|---|---|---|---|---|---|
| NOAH 100-year, riverine | 0.58 | 0.51 | **0.36** | 1.47 | 15,998 | 13,397 |
| NOAH 25-year | 0.59 | 0.74 | 0.22 | 4.06 | 15,998 | 7,124 |
| NOAH 5-year | 0.63 | 0.78 | 0.20 | 6.07 | 15,998 | 5,601 |
| JRC 100-year, riverine (within 0.5 km) | 0.81 | 0.52 | 0.43 | 4.64 | 4,922 | 2,915 |
| Aqueduct 100-year river (held out) | 0.67 | 0.83 | 0.16 | 9.67 | 9,081 | 2,335 |

- **Channels:** OpenStreetMap waterways (918 km) have a model channel within 60 m along 73% of their length. The Davao River has a model channel along 94% of its length, the Lipadas 90%, the Matina 74%, the Talomo 62%; all four are flooded alongside along 89–99%.
- **Depths:** 45% of shared cells fall in NOAH's depth class against 43% by chance. The run is too deep in NOAH's shallow areas, as at the other Philippine sites. (Checked on the October run; not repeated at 0.7.)

### Climate and planning

- **Flooding by case:** present-day flooded land is 16,109 ha (25% of the land), almost all riverine. 3,568 ha of the 9,020 ha of developed land floods today.
- **Rain, not the sea, drives change here:** flooded land grows from 16,109 ha today to 17,550 ha in the 2100 upper case (+36.6% rain and 1.01 m of sea-level rise), while coastal flooding stays under 1,000 ha even in the high-end case (609 ha with 1.60 m).
- **Developed-land flooding responds little to rain:** it rises from 3,568 ha to 3,879 ha (+8.7%) at +60% rain; 84% of the extra flooding falls on undeveloped land.
- **The baseline's range:** across the Davao record's 0.46–0.87 °C, the 2100-upper rain uplift runs from 32.4% to 40.2%, and developed land flooded (rain only, today's sea level) from 3,752 to 3,791 ha.
- **Climate-model spread (2050):** developed land flooded is 3,619–3,708 ha across all models and scenarios (±1.2%).
- **Planning zones:** 55% preferred development, 24% Conserve, 7% limit disturbance, 6% blue network, 6% green infrastructure, 2% Adapt.
- **The JICA–DPWH master plan** targets the 100-year flood on the Davao, Matina and Talomo rivers by 2045, with 10% more rainfall for climate change. The screening's 2050 central case adds 11% to rainfall, so the two use similar climate allowances.

## Next steps

- **Flood marks or extents from the 2011 Matina flood and the July 2026 Talomo floods**, from the city disaster office, for an observed check.
- **The master plan's flood hazard maps** as GIS layers, from DPWH Region XI.
- **Short-duration rain:** the 2011 flood came from a three-hour downpour; a 3-hour design storm (128 mm in 1 hour, 186 mm in 6 hours at 100 years on PAGASA's Davao curve) would suit the Matina and Talomo better than a 24-hour total.

## Reproduce

```bash
B=125.4607,6.9222,125.7648,7.2239
uv run hydroplan region plan "$B" --detail standard --save out/davao_standard_plan.json
uv run python tools/fetch_reference_data.py --bbox=$B --out data/reference/davao --skip unosat,eosrs,uhslc,cmip6
uv run python tools/fetch_osm_waterways.py --bbox=$B --out data/local/davao/osm
uv run python tools/fetch_noah_hazard.py --province DavaoDelSur --bbox=$B --out data/local/davao/noah --layers flood_100yr,flood_25yr,flood_5yr,surge_ssa4
uv run python tools/fetch_population.py --bbox=$B --iso PHL --out data/reference/davao/population
# FABDEM tiles N06E125 and N07E125 from N00E120-N10E130_FABDEM_V1-2.zip (University of Bristol)
FAB=(--dem data/reference/fabdem/N06E125_FABDEM_V1-2.tif --dem data/reference/fabdem/N07E125_FABDEM_V1-2.tif)
BURN=(--burn data/local/davao/osm/waterways.geojson --burn-where "waterway IN ('drain','stream')")
SET=(--set storm_mm=202.1 --set rain_record=pagasa-davao --set coastal_level_m=1.43)
P=data/reference/davao/population
POP=(--population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif --population worldpop_2025=$P/worldpop_2025.tif
     --informal data/local/davao/informal/raw/x/kyc_cln_data_Davao_Philippines.shp:pop)
# The calibration sweep was run with hydroplan 0.5 (stage exponent 0.30, --set baseline_gwl_c=0.6)
uv run hydroplan region calibrate --plan-file out/davao_standard_plan.json --accept-placeholders "${SET[@]}" "${FAB[@]}" "${BURN[@]}" \
    --reference noah100=data/local/davao/noah/flood_100yr.gpkg --reference jrc100=data/reference/davao/jrc_rp100_depth.tif \
    --component riverine --stages 1,2,3,4,5,6,8,10 --out out/dav_cal
uv run hydroplan region run --plan-file out/davao_standard_plan.json --out out/davao --accept-placeholders "${SET[@]}" \
    --flood-stage-m 6 "${FAB[@]}" "${BURN[@]}" "${POP[@]}" --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 \
    --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 --ensemble-screen 0.25   # add --db to load it into the results database
for rp in 100 25 5; do uv run hydroplan compare out/davao data/local/davao/noah/flood_${rp}yr.gpkg --name noah-${rp}yr --component riverine --cases baseline; done
uv run hydroplan compare out/davao data/reference/davao/jrc_rp100_depth.tif --name jrc-rp100 --component riverine --focus-km 0.5 --cases baseline
uv run hydroplan compare out/davao data/reference/davao/aqueduct_inunriver_historical_000000000WATCH_1980_rp00100.tif --name aqueduct-river-rp100 --component riverine --cases baseline
uv run hydroplan compare-network out/davao data/local/davao/osm/waterways.geojson --name osm-waterways
uv run python tools/depth_class_check.py out/davao data/local/davao/noah/flood_100yr.gpkg
```
