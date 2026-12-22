# Cebu City, Philippines

Seventh study site, in the Philippine urban suite with [Metro Manila](metro-manila.md) and [Davao City](davao-city.md). Cebu City and its neighbours (Mandaue, Lapu-Lapu on Mactan island, Talisay) occupy a narrow coastal plain under steep hills that rise to over 900 m within about 15 km of the shore. The rivers are short and fast: the Butuanon, Mahiga, Guadalupe, Kinalumsan and Bulacao drain the city, and the Mananga and Kotkot rise in the hills behind it. Typhoon Kalmaegi (Tino) brought flash floods in November 2025 that killed dozens in Metro Cebu. Runs date from 28 October 2026; the results below are from the hydroplan 0.7 rerun of December 2026.

**Update (hydroplan 0.7, December 2026).** The study was rerun on hydroplan 0.7, which takes its climate and method numbers from published values. The baseline warming is now the Mactan record's own, 0.66 °C (range 0.51–0.82 °C), instead of 0.5 °C. A warmer baseline leaves less warming to add, so the 2050 rain uplift falls from +12.2% to +10.9%. In 2100 upper it barely moves (+36.6% to +36.4%), because Australian Rainfall and Runoff 2024's upper rate (15% per °C at 24 hours, was 14%) offsets the baseline. The high-end case, now SSP5-8.5 (4.4 °C) with 1.60 m of sea-level rise instead of +4 °C with 2 m, rises from +58.2% to +68.7%. River flood heights now grow with drainage area by an exponent of 0.26 instead of 0.30: present-day flooded land rises 4.0% (8,375 to 8,713 ha), developed land flooded 4.3% (3,654 to 3,811 ha) and residents in the flood extent 4.2% (867,000 to 904,000). Stormwater storage needed falls 11.3% in 2050 (14.5 to 12.9 million m³) and 0.6% in 2100 upper (43.8 to 43.6 million m³). High-end coastal flooding falls from 2,962 to 2,419 ha. The match with the reference maps held: CSI 0.34 against NOAH 100-year before and after, 0.25 to 0.24 against Aqueduct's river map, 0.14 against its coastal map; 45% of the flooding seen after Tino is inside the run's extent (was 44%), against 18% by chance.

**Bottom line.**
- **Extents match NOAH moderately.** Against Project NOAH's 100-year map the run scores CSI 0.34 (hit rate 0.54), with a little more flooded area than NOAH (error bias 1.27). The calibration curve was flat from 3 to 6 m in the sweep, so the 4 m stage is loosely constrained. No global river map covers these small rivers (JRC maps only rivers over 500 km²).
- **The return periods line up.** The run matches NOAH's 100-year map (0.34) better than its 25-year (0.16) or 5-year (0.13) maps.
- **The observed flood check shows skill.** Two days after Tino, a Sentinel-2 image still showed 277 ha of flooding in the box. 45% of it is inside the run's extent, which covers 18% of the land: 2.6 times chance.
- **The coastal level is the largest uncertainty.** No extreme-value analysis of Cebu's tide gauge was found. The 1.5 m used is a rough conversion of the highest level in a 2006 gauge report; Aqueduct's coastal map prefers about 3 m. At 1.5 m, 464 ha floods from the coast today.
- **The city's flood exposure is concentrated:** 35% of developed land is inside the 100-year extent, mostly along the lower Butuanon and Mahiga and on the reclaimed shore.

## Setup

| Setting | Value | Source / status |
|---|---|---|
| Area | Box 123.767–124.0145 E, 10.195–10.4385 N (Cebu City with Mandaue, Lapu-Lapu, Talisay and Consolacion's edge; gazetteer extent); 30 m grid, 492 km² of land | |
| Terrain | **FABDEM V1-2**, tiles N10E123 and N10E124 | CC BY-NC-SA 4.0, non-commercial; academic use |
| 100-year 24-h rainfall | **265.7 mm** | PAGASA rainfall-intensity curves for Mactan (37 years), as tabulated in the Phil-LiDAR 1 (University of San Carlos) flood-mapping reports for the Mananga and Sapangdaku rivers. A Kotkot River report shows 316.3 mm for "Mactan Point", but its table has internal errors. ERA5 gave 238 mm. Tino's 183 mm at Mactan was about a 20-year event on this curve |
| Baseline warming | +0.66 °C (range 0.51–0.82 °C) | PAGASA Mactan record (`rain_record=pagasa-mactan`): the mean warming of its 37 years, which fall between 1972–2008 and 1980–2016; see [rainfall-records.md](rainfall-records.md). Was +0.5 °C, the mid-point of the record |
| Flood stage | **4 m** at 10 km² | Calibrated to NOAH 100-year (below) |
| Stage–area exponent | **0.26** | How the flood stage grows with drainage area: the published central value, range 0.16–0.36 ([method-sensitivity.md](method-sensitivity.md)). Was 0.30 before hydroplan 0.7 |
| Coastal 100-year level | **1.5 m** above MSL | **Rough estimate:** highest observed level 3.25 m above tide-staff zero (13 July 1987, GLOSS national report 2006), converted using PSMSL datum notes. Mean tide range is 1.02 m |
| Upstream inflow | 75 km² at most | The box takes in most of the hills where the rivers rise |
| Channel burning | OpenStreetMap drains and streams (580 waterways in all) | As at the other sites |
| Climate cases | Present day; 2050 central (SSP2-4.5, 2.0 °C, +10.9% rain, 0.2 m sea-level rise); 2100 upper (2.88 °C, +36.4% rain, 1.01 m); high-end (SSP5-8.5, 4.4 °C; 1.60 m sea-level rise; +68.7% rain) | Rain per °C at 24 hours from Australian Rainfall and Runoff 2024 (8% central, 15% upper); sea level from IPCC AR6 Table 9.9 |
| Climate models | 33 screened CMIP6 models, 4 scenarios, 2050 | Models within ±0.25 °C of the long-term warming of 1.38 °C in 2025 |

Output: `out/cebu/`, from `tools/runs/rerun_0_7.sh`. Database run 124 holds this run.

## Reference data

| Reference | Shows | Licence | Used for |
|---|---|---|---|
| **Project NOAH flood hazard, 5/25/100-year** (Cebu) | Flood extent, three depth classes | ODbL (bettergovph mirror) | Calibration (100-year); return-period and depth checks |
| WRI Aqueduct river and coastal, 100-year | ~1 km depth | Free with attribution | Held-out river check; coastal sweep |
| **PhilSA Sentinel-2 flood polygons, 6 November 2025** | Water still standing two days after Tino | CC BY (HDX) | Observed-flood check |
| OpenStreetMap waterways (580) | Rivers, streams, drains | ODbL | Burning; network check |

JRC's global river map shows no flooding here, because none of the rivers reaches its 500 km² threshold. PhilSA's Sentinel-1 maps from 4 November, during the flood, stop west of Cebu City. The 2017 Metro Cebu flood master plan wasn't found as a public document.

## Results

### Calibration of the flood stage

Riverine flooding against NOAH 100-year, over the whole box:

| Stage (m) | 1 | 2 | 3 | **4** | 5 | 6 | 8 | 10 |
|---|---|---|---|---|---|---|---|---|
| CSI | 0.25 | 0.31 | 0.33 | **0.34** | 0.34 | 0.34 | 0.33 | 0.33 |
| Error bias | 0.25 | 0.54 | 0.84 | 1.17 | 1.48 | 1.78 | 2.34 | 2.86 |

The best is 0.339 at 5 m; 4 m is within 0.01 and has the more balanced error bias.

Swept with hydroplan 0.5 (stage exponent 0.30). The calibrated stage was kept, and at 0.7 it scores CSI 0.34 against NOAH 100-year (error bias 1.27).

### Coastal level

At a 4 m stage, coastal flooding against Aqueduct (within 2 km of its flooding, 90 m cells):

| Coastal level (m above MSL) | 0.8 | 1.0 | **1.5** | 2.0 | 2.5 | 3.0 | 4.0 |
|---|---|---|---|---|---|---|---|
| CSI | 0.01 | 0.02 | **0.14** | 0.35 | 0.46 | 0.51 | 0.47 |

Aqueduct floods far more of the Mandaue and Mactan shore than the run does at 1.5 m. Its 100-year storm tides come from a global surge model on a 1 km grid; Cebu is exposed to typhoon surge (Haiyan's surge reached 5 m or more on Leyte, 150 km away), so a 100-year level near 2.5–3 m is plausible. The run keeps the gauge-based estimate, as at Mumbai, and the 2100 upper case (1.5 + 1.01 m) shows roughly what a 2.5 m level would flood.

Swept with hydroplan 0.5. Coastal flooding doesn't depend on the stage exponent, and the 0.7 run scores the same CSI 0.14 at 1.5 m.

### Scores of the final run

| Reference | Hit rate | FAR | CSI | Error bias | Run ha | Reference ha |
|---|---|---|---|---|---|---|
| NOAH 100-year, riverine | 0.54 | 0.52 | **0.34** | 1.27 | 8,466 | 7,528 |
| NOAH 25-year | 0.55 | 0.82 | 0.16 | 5.56 | 8,466 | 2,772 |
| NOAH 5-year | 0.57 | 0.86 | 0.13 | 8.11 | 8,466 | 2,092 |
| Aqueduct 100-year river (held out) | 0.41 | 0.63 | 0.24 | 1.19 | 5,189 | 4,670 |
| Aqueduct 100-year coastal (within 2 km, 90 m) | 0.15 | 0.25 | 0.14 | 0.06 | 343 | 1,745 |
| PhilSA, 6 Nov 2025 (after Tino), all flooding | 0.45 | 0.99 | 0.01 | 56.7 | 8,713 | 277 |

- **Observed floods:** the Tino image was taken two days after the peak, when most flash flooding had drained, so the false-alarm ratio means little; the hit rate against the run's 18% share of land is the useful measure.
- **Channels:** OpenStreetMap waterways (375 km) have a model channel within 60 m along 78% of their length. The rivers (not burned) are well placed: the Mananga has a model channel along 94% of its length, the Guadalupe 94%, the Butuanon 75%, the Kinalumsan 67%.
- **Depths:** 37% of shared cells fall in NOAH's depth class against 31% by chance, with depths too deep in NOAH's shallow areas, as at the other Philippine sites. (Checked on the October run; not repeated at 0.7.)

### Climate and planning

- **Flooding by case:** present-day flooded land is 8,713 ha (18% of the land), 8,466 ha of it riverine and 464 ha coastal. 3,811 ha of the 10,896 ha of developed land floods today.
- **Sea-level rise nearly quadruples coastal flooding by 2100:** 720 ha with 0.2 m (2050), 1,729 ha with 1.01 m (2100 upper), 2,419 ha with 1.60 m (high end). With the coastal level uncertain, read these as a range of possible shorelines, not dates.
- **Rain matters more here than in Manila:** in the stress test, developed-land flooding rises from 3,811 ha to 4,240 ha at +50% rain and 4,373 ha at +70%, the step nearest the high-end case (+68.7%): 14.7% more, against 10.7% in Manila at the same step. Steep, short catchments respond to more rain with wider flooding, not just deeper.
- **The baseline's range:** across the Mactan record's 0.51–0.82 °C, the 2100-upper rain uplift runs from 33.4% to 39.3%, and developed land flooded (rain only, today's sea level) from 4,119 to 4,165 ha.
- **Climate-model spread (2050):** developed land flooded is 3,887–4,038 ha across all models and scenarios (±1.9%).
- **Planning zones:** 31% preferred development, 38% limit disturbance (steep hills), 17% Conserve, 6% blue network, 5% green infrastructure, 2% Adapt.

## Next steps

- **A Cebu storm-tide level:** a 100-year extreme from the Cebu tide gauge (UHSLC 379, PSMSL 394), or from COAST-RP or GTSR, to replace the rough estimate.
- **The 2017 Metro Cebu flood master plan** (DPWH), for its design levels and flood maps.
- **Tino flood marks** along the Butuanon and in Bacayan, from the city disaster office, for a point check closer to the peak than the satellite image.

## Reproduce

```bash
B=123.767,10.195,124.0145,10.4385
uv run hydroplan region plan "$B" --detail standard --save out/cebu_standard_plan.json
uv run python tools/fetch_reference_data.py --bbox=$B --out data/reference/cebu --skip unosat,eosrs,uhslc,cmip6
uv run python tools/fetch_osm_waterways.py --bbox=$B --out data/local/cebu/osm
uv run python tools/fetch_noah_hazard.py --province Cebu --bbox=$B --out data/local/cebu/noah --layers flood_100yr,flood_25yr,flood_5yr,surge_ssa4
uv run python tools/fetch_population.py --bbox=$B --iso PHL --out data/reference/cebu/population
# FABDEM tiles N10E123 and N10E124 from N10E120-N20E130_FABDEM_V1-2.zip (University of Bristol)
# PhilSA 20251106_1023_fld_s2_shp.zip (HDX), features in the box -> data/local/cebu/philsa_tino/flood_20251106.gpkg
FAB=(--dem data/reference/fabdem/N10E123_FABDEM_V1-2.tif --dem data/reference/fabdem/N10E124_FABDEM_V1-2.tif)
BURN=(--burn data/local/cebu/osm/waterways.geojson --burn-where "waterway IN ('drain','stream')")
SET=(--set storm_mm=265.7 --set rain_record=pagasa-mactan --set coastal_level_m=1.5)
P=data/reference/cebu/population
POP=(--population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif --population worldpop_2025=$P/worldpop_2025.tif)
# The two calibration sweeps were run with hydroplan 0.5 (stage exponent 0.30, --set baseline_gwl_c=0.5)
uv run hydroplan region calibrate --plan-file out/cebu_standard_plan.json --accept-placeholders "${SET[@]}" "${FAB[@]}" "${BURN[@]}" \
    --reference noah100=data/local/cebu/noah/flood_100yr.gpkg --component riverine --stages 1,2,3,4,5,6,8,10 --out out/ceb_cal
uv run hydroplan region calibrate --plan-file out/cebu_standard_plan.json --accept-placeholders "${SET[@]}" "${FAB[@]}" "${BURN[@]}" \
    --flood-stage-m 4 --parameter coastal_level_m --stages 0.8,1,1.5,2,2.5,3,4 --cell-m 90 \
    --reference aq-coast=data/reference/cebu/aqueduct_inuncoast_historical_nosub_hist_rp0100_0.tif:2 --out out/ceb_cal_coast
uv run hydroplan region run --plan-file out/cebu_standard_plan.json --out out/cebu --accept-placeholders "${SET[@]}" \
    --flood-stage-m 4 "${FAB[@]}" "${BURN[@]}" "${POP[@]}" --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 \
    --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 --ensemble-screen 0.25   # add --db to load it into the results database
for rp in 100 25 5; do uv run hydroplan compare out/cebu data/local/cebu/noah/flood_${rp}yr.gpkg --name noah-${rp}yr --component riverine --cases baseline; done
uv run hydroplan compare out/cebu data/reference/cebu/aqueduct_inunriver_historical_000000000WATCH_1980_rp00100.tif --name aqueduct-river-rp100 --component riverine --cases baseline
uv run hydroplan compare out/cebu data/reference/cebu/aqueduct_inuncoast_historical_nosub_hist_rp0100_0.tif --name aqueduct-coast-rp100 \
    --component coastal --focus-km 2 --cell-m 90 --cases baseline
uv run hydroplan compare out/cebu data/local/cebu/philsa_tino/flood_20251106.gpkg --name philsa-tino --component total --cases baseline
uv run hydroplan compare-network out/cebu data/local/cebu/osm/waterways.geojson --name osm-waterways
uv run python tools/depth_class_check.py out/cebu data/local/cebu/noah/flood_100yr.gpkg
```
