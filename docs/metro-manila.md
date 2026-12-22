# Metro Manila, Philippines

Sixth study site and the first of the Philippine urban suite (with [Cebu City](cebu-city.md) and [Davao City](davao-city.md)). Metro Manila (the National Capital Region, 16 cities and a municipality) sits on a narrow neck of land between Manila Bay and Laguna de Bay. The Pasig River drains the lake to the bay through the city centre; the Marikina River brings rain from the Sierra Madre foothills, and the Tullahan, San Juan and Parañaque–Zapote systems drain the rest. Much of the bayside, CAMANAVA (Caloocan, Malabon, Navotas, Valenzuela) above all, is a metre or two above high tide and sinking. Tropical Storm Ketsana (Ondoy) put about 455 mm on Quezon City in a day in September 2009. Runs date from 28 October 2026; the results below are from the hydroplan 0.7 rerun of December 2026.

**Update (hydroplan 0.7, December 2026).** The study was rerun on hydroplan 0.7, which takes its climate and method numbers from published values. The baseline warming stays 0.5 °C, now the Science Garden record's own value, with a range of 0.37–0.66 °C; the record's end year isn't published, so it is the weakest baseline of the seven studies. Rain per °C comes from Australian Rainfall and Runoff 2024 (15% at 24 hours in the upper tier, was 14%), and the high-end case is SSP5-8.5 (4.4 °C) with 1.60 m of sea-level rise instead of +4 °C with 2 m. Rain uplift is unchanged in 2050 (+12.2%) and rises from +36.6% to +39.5% in 2100 upper and from +58.2% to +72.5% in the high-end case. River flood heights now grow with drainage area by an exponent of 0.26 instead of 0.30. Runoff today is the same, but present-day flooded land rises 3.8% (41,612 to 43,204 ha), developed land flooded 4.0% (28,273 to 29,394 ha) and residents in the flood extent 3.6% (8.47 to 8.78 million). Stormwater storage needed is unchanged in 2050 (53.1 million m³) and rises 7.9% in 2100 upper (159.0 to 171.4 million m³). With the lower sea level, high-end coastal flooding falls from 9,041 to 5,251 ha. The match with the reference maps held: CSI 0.51 against NOAH 100-year before and after, 0.56 to 0.57 against JRC, 0.26 against Aqueduct's coastal map; the satellite check's hit rate went from 54% to 56%, against 50% by chance (was 48%).

**Bottom line.**
- **Extents match the national hazard map well.** Against Project NOAH's 100-year flood map the run scores CSI 0.51 over the whole box (hit rate 0.75), and 0.57 against the JRC global map near its rivers. Both maps were used to calibrate the stage, so neither score is an independent test. The agreement curve was flat from 4 to 8 m in the calibration sweep, so the 5 m stage is loosely constrained.
- **The return periods line up.** The run, a 100-year design, matches NOAH's 100-year map better (0.51) than its 25-year (0.38) or 5-year (0.31) maps, as at Cagayan de Oro.
- **Half the city floods in the design event.** 50% of developed land in the box is inside the present-day 100-year extent, and the run floods somewhat more than NOAH does (error bias 1.89, more false alarms than misses).
- **The coastal level is independently supported.** The 1.4 m used is the highest level recorded at Manila South Harbor (Typhoon Pedring, 2011), and Aqueduct's coastal map, calibrated separately, prefers exactly 1.4 m.
- **The observed flood check is weak.** The run's extent covers 56% of the area a satellite saw flooded on 12 August 2026, against 50% by chance. Radar sees little flooding between buildings, and much of what it saw is fishponds and lakeshore.
- **Not modelled: land subsidence** of 1–4 cm a year along the bay (more in Bulacan), which over 25 years adds as much relative sea-level rise as the 2050 climate case.

## Setup

| Setting | Value | Source / status |
|---|---|---|
| Area | Box 120.90–121.14 E, 14.34–14.79 N: all of Metro Manila with edges of Bulacan, Rizal, Cavite and Laguna de Bay's western shore; 30 m grid, 869 km² of land excluding water | |
| Terrain | **FABDEM V1-2** bare-earth, tiles N14E120 and N14E121 | CC BY-NC-SA 4.0, non-commercial; academic use. Chosen as at Mumbai, since a surface model's rooftops raise a dense city |
| 100-year 24-h rainfall | **481.2 mm** | PAGASA rainfall-intensity curves for Science Garden, Quezon City, as tabulated in a DPWH data summary in JICA's report (Appendix 2-2, Fig. 1). Port Area gives 415.8 mm and NAIA 529.1 mm in the same source. ERA5 gave 272 mm |
| Baseline warming | +0.5 °C (range 0.37–0.66 °C) | PAGASA Science Garden record (`rain_record=pagasa-science-garden`): the mean warming of the record's years, from 1961 with the end year not published (2000–2017 assumed). The weakest baseline of the seven studies; see [rainfall-records.md](rainfall-records.md) |
| Flood stage | **5 m** at 10 km² | Calibrated to NOAH 100-year and JRC 100-year (below) |
| Stage–area exponent | **0.26** | How the flood stage grows with drainage area: the published central value, range 0.16–0.36 ([method-sensitivity.md](method-sensitivity.md)). Was 0.30 before hydroplan 0.7 |
| Coastal 100-year level | **1.4 m** above MSL | Highest level recorded at Manila South Harbor, 27 September 2011 (Pedring), 1947–2016 record, adopted as the design tide in JICA's Parañaque Spillway survey (Tables 3.2.12–3.2.15). Spring high water is 0.77 m |
| Upstream inflow | 753 km² entering at 39 points; the largest is 273 km² (Marikina) | |
| Channel burning | OpenStreetMap drains and streams; rivers not burned | As at Cagayan de Oro and Mumbai |
| Climate cases | Present day; 2050 central (SSP2-4.5, 2.0 °C, +12.2% rain, 0.2 m sea-level rise); 2100 upper (2.88 °C, +39.5% rain, 1.01 m); high-end (SSP5-8.5, 4.4 °C; 1.60 m sea-level rise; +72.5% rain) | Rain per °C at 24 hours from Australian Rainfall and Runoff 2024 (8% central, 15% upper); sea level from IPCC AR6 Table 9.9 |
| Climate models | 33 screened CMIP6 models, 4 scenarios, 2050 | As at the other sites: models within ±0.25 °C of the long-term warming of 1.38 °C in 2025 |

Output: `out/manila/`, from `tools/runs/rerun_0_7.sh`. Database run 125 holds this run. FABDEM's heights are relative to EGM2008, taken as mean sea level.

## Reference data

| Reference | Shows | Licence | Used for |
|---|---|---|---|
| **Project NOAH flood hazard, 5/25/100-year**, Metro Manila, Rizal, Bulacan and Cavite merged | Flood extent in three depth classes | ODbL (bettergovph mirror) | Calibration (100-year); return-period and depth checks |
| JRC GloFAS river hazard, 100-year | River depth, 90 m, rivers ≥ 500 km² | CC BY 4.0 | Calibration (with NOAH) |
| WRI Aqueduct river and coastal, 100-year | ~1 km depth | Free with attribution | Held-out checks; coastal sweep |
| **EOS-RS flood proxy map, Luzon, 12 August 2026** | Sentinel-1 radar "likely flooded" pixels after the habagat and Tropical Depressions Luis and Maymay | CC BY 4.0 (HDX) | Observed-flood check |
| OpenStreetMap waterways (6,179 lines) | Rivers, streams, drains, canals | ODbL | Burning; network check |

Searched for and not found as open data: MMDA's flood-prone street or flood-spot coordinates (news lists only), an observed extent for Ondoy 2009 or Carina 2024 over Manila, and a published extreme-value analysis of Manila Bay water levels with more than ten years of surge data.

## Results

### Calibration of the flood stage

Riverine flooding, scored over the whole box for NOAH and within 0.5 km of JRC's flooding:

| Stage (m) | 1 | 2 | 3 | 4 | **5** | 6 | 8 | 10 |
|---|---|---|---|---|---|---|---|---|
| NOAH 100-year | 0.31 | 0.43 | 0.48 | 0.51 | **0.52** | 0.52 | 0.52 | 0.51 |
| JRC 100-year | 0.35 | 0.47 | 0.53 | 0.55 | **0.56** | 0.56 | 0.55 | 0.55 |

Both references peak at 6 m, but 5 m is within 0.01 of the best on both, so the smaller stage is used (the Mumbai rule). NOAH's error bias is about 1 at 4 m and 1.5 at 5 m: the best-scoring stages already over-predict slightly.

Swept with hydroplan 0.5 (stage exponent 0.30). The calibrated stage was kept, and at 0.7 it scores CSI 0.51 against NOAH 100-year (error bias 1.89) and 0.57 against JRC 100-year.

### Coastal level

With the stage at 5 m, coastal flooding against Aqueduct (within 2 km of its flooding, on 90 m cells):

| Coastal level (m above MSL) | 0.8 | 1.0 | **1.4** | 1.8 | 2.2 | 2.6 | 3.0 |
|---|---|---|---|---|---|---|---|
| CSI | 0.13 | 0.18 | **0.26** | 0.25 | 0.21 | 0.17 | 0.13 |

Aqueduct, made independently with a global surge model, peaks at the recorded maximum. JICA's Parañaque Spillway survey also gives a statistical 100-year storm tide of about 1.8 m (spring high water plus a 100-year surge from 2007–2016 data) but rejected it as too short a record; 1.8 m scores nearly as well here.

Swept with hydroplan 0.5. Coastal flooding doesn't depend on the stage exponent, and the 0.7 run scores the same CSI 0.26 at 1.4 m.

### Scores of the final run

| Reference | Hit rate | FAR | CSI | Error bias | Run ha | Reference ha |
|---|---|---|---|---|---|---|
| NOAH 100-year, riverine | 0.75 | 0.38 | **0.51** | 1.89 | 42,615 | 34,943 |
| NOAH 25-year | 0.75 | 0.57 | 0.38 | 3.99 | 42,615 | 24,557 |
| NOAH 5-year | 0.77 | 0.66 | 0.31 | 6.23 | 42,615 | 19,166 |
| JRC 100-year, riverine (within 0.5 km) | 0.85 | 0.37 | 0.57 | 3.40 | 20,742 | 15,303 |
| Aqueduct 100-year river (held out) | 0.83 | 0.85 | 0.15 | 26.9 | 38,556 | 7,128 |
| Aqueduct 100-year coastal (within 2 km, 90 m) | 0.45 | 0.62 | 0.26 | 1.33 | 739 | 625 |
| EOS-RS, 12 Aug 2026, all flooding | 0.56 | 0.87 | 0.12 | 8.56 | 43,204 | 10,074 |

- **Observed floods:** the satellite map shows a single event, not a 100-year flood, so the hit rate is the fair measure: 56% of the observed flooding is inside the run's extent, which covers 50% of the land. Better than chance, but only just. EOS-RS warns that the product "may be less reliable over urban and vegetated areas", and the flooding it does show lies mostly in the Bulacan and Cavite fishponds and on the Laguna de Bay shore.
- **Channels:** OpenStreetMap waterways (1,545 km) have a model channel within 60 m along 60% of their length, and flooding alongside along 86%. The main rivers, which weren't burned, are well placed: the Pasig has a model channel along 93% of its length, the Marikina 93%, the Tullahan 87%. Canals and ditches score lowest, as expected for artificial channels.
- **Depths:** where both flood, the run puts 81% of NOAH's deepest class (> 1.5 m) in the deepest class, but only 11% of its shallowest (0.1–0.5 m) in the shallowest: 38% of cells in the same class against 33% by chance. As at Cagayan de Oro, depths run too deep and shouldn't be used. (Checked on the October run; not repeated at 0.7.)

### Climate and planning

- **Flooding by case:** present-day flooded land is 43,204 ha (50% of the land), almost all of it riverine, with 919 ha flooded from the coast. 29,394 ha of the 58,371 ha of developed land floods today.
- **Sea level matters most on the bay shore:** coastal flooding rises to 1,318 ha with 0.2 m of rise (2050), 3,174 ha with 1.01 m (2100 upper) and 5,251 ha with 1.60 m (high end). Subsidence at 1–4 cm a year isn't in these numbers and would bring them forward by decades in CAMANAVA.
- **Rainfall moves the extent modestly:** developed-land flooding rises from 29,394 ha to 32,198 ha (+9.5%) at +60% rain, and to 32,543 ha (+10.7%) at +70%, the step nearest the high-end case. With most low ground already flooded at 481 mm, more rain mostly deepens the water.
- **The baseline's range matters little:** across the record's 0.37–0.66 °C, the 2100-upper rain uplift runs from 36.4% to 42.0%, and developed land flooded (rain only, today's sea level) from 31,266 to 31,502 ha.
- **Climate-model spread (2050):** developed land flooded is 29,942–30,773 ha across all models and scenarios (±1.4%).
- **Planning zones:** 33% preferred development, 39% Conserve, 3% Adapt, 22% blue network (the Laguna de Bay shoreline and the river corridors), 2% green infrastructure. With depths too deep, the split between Conserve (deep) and Adapt (shallow) leans too far towards Conserve.

## Next steps

- **MMDA's flood-prone area inventory** with coordinates, from MMDA's Flood Control and Sewerage Management Office.
- **An observed extent for Ondoy (2009)**, from archived Landsat, ALOS or the DOST-ASTI flood maps, would test the 100-year extent against a near-100-year event.
- **Subsidence:** an InSAR velocity map (e.g. Espiritu et al. 2022) applied as land-level change for 2050 and 2100.
- **Pumping and floodgates:** the 56 drainage areas of the Metro Manila Flood Management Project are served by pumping stations, which the screening ignores; comparing the run with them would show where it overstates flooding.

## Reproduce

```bash
B=120.90,14.34,121.14,14.79
uv run hydroplan region plan "$B" --detail standard --save out/manila_standard_plan.json
uv run python tools/fetch_reference_data.py --bbox=$B --out data/reference/manila --skip unosat,eosrs,uhslc,cmip6
uv run python tools/fetch_osm_waterways.py --bbox=$B --out data/local/manila/osm
uv run python tools/fetch_noah_hazard.py --province MetroManila --bbox=$B --out data/local/manila/noah
uv run python tools/fetch_population.py --bbox=$B --iso PHL --out data/reference/manila/population
# Also Rizal, Bulacan and Cavite (100-year; Rizal 25/5-year too) into data/local/manila/noah_<province>,
# concatenated by return period into data/local/manila/noah_merged/flood_<rp>yr.gpkg
# FABDEM tiles N14E120 and N14E121 from N10E120-N20E130_FABDEM_V1-2.zip (University of Bristol)
# EOS-RS flood proxy map (HDX), light-blue pixels -> data/local/manila/eos_2026aug/flood_20260812.tif
FAB=(--dem data/reference/fabdem/N14E120_FABDEM_V1-2.tif --dem data/reference/fabdem/N14E121_FABDEM_V1-2.tif)
BURN=(--burn data/local/manila/osm/waterways.geojson --burn-where "waterway IN ('drain','stream')")
SET=(--set storm_mm=481.2 --set rain_record=pagasa-science-garden --set coastal_level_m=1.4)
P=data/reference/manila/population
POP=(--population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif --population worldpop_2025=$P/worldpop_2025.tif
     --informal data/local/manila/informal/raw/x/kyc_cln_data_Malabon_Philippines.shp:pop)
# The two calibration sweeps were run with hydroplan 0.5 (stage exponent 0.30, --set baseline_gwl_c=0.5)
uv run hydroplan region calibrate --plan-file out/manila_standard_plan.json --accept-placeholders "${SET[@]}" "${FAB[@]}" "${BURN[@]}" \
    --reference noah100=data/local/manila/noah_merged/flood_100yr.gpkg --reference jrc100=data/reference/manila/jrc_rp100_depth.tif \
    --component riverine --stages 1,2,3,4,5,6,8,10 --out out/man_cal
uv run hydroplan region calibrate --plan-file out/manila_standard_plan.json --accept-placeholders "${SET[@]}" "${FAB[@]}" "${BURN[@]}" \
    --flood-stage-m 5 --parameter coastal_level_m --stages 0.8,1,1.4,1.8,2.2,2.6,3 --cell-m 90 \
    --reference aq-coast=data/reference/manila/aqueduct_inuncoast_historical_nosub_hist_rp0100_0.tif:2 --out out/man_cal_coast
uv run hydroplan region run --plan-file out/manila_standard_plan.json --out out/manila --accept-placeholders "${SET[@]}" \
    --flood-stage-m 5 "${FAB[@]}" "${BURN[@]}" "${POP[@]}" --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 \
    --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 --ensemble-screen 0.25   # add --db to load it into the results database
for rp in 100 25 5; do uv run hydroplan compare out/manila data/local/manila/noah_merged/flood_${rp}yr.gpkg --name noah-${rp}yr --component riverine --cases baseline; done
uv run hydroplan compare out/manila data/reference/manila/jrc_rp100_depth.tif --name jrc-rp100 --component riverine --focus-km 0.5 --cases baseline
uv run hydroplan compare out/manila data/reference/manila/aqueduct_inunriver_historical_000000000WATCH_1980_rp00100.tif --name aqueduct-river-rp100 --component riverine --cases baseline
uv run hydroplan compare out/manila data/reference/manila/aqueduct_inuncoast_historical_nosub_hist_rp0100_0.tif --name aqueduct-coast-rp100 \
    --component coastal --focus-km 2 --cell-m 90 --cases baseline
uv run hydroplan compare out/manila data/local/manila/eos_2026aug/flood_20260812.tif --name eos-2026aug --component total --cases baseline
uv run hydroplan compare-network out/manila data/local/manila/osm/waterways.geojson --name osm-waterways
uv run python tools/depth_class_check.py out/manila data/local/manila/noah_merged/flood_100yr.gpkg
```
