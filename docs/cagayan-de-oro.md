# Cagayan de Oro, Philippines

Second study site; the first is not published here. Cagayan de Oro sits where the Cagayan de Oro and Iponan rivers, draining the Bukidnon uplands, reach Macajalar Bay. Tropical Storm Washi (Sendong) on 16–17 December 2011 put an estimated 5,000 m³/s through the city and killed over a thousand people across northern Mindanao. Runs date from 27 October 2026, hydroplan 0.5 plus the unreleased changes in the changelog. The main run was redone on hydroplan 0.7 on 10 December 2026.

**Update (hydroplan 0.7, December 2026).** The main run was redone on hydroplan 0.7 with the same storm, inputs and calibrated stage. It had kept a baseline warming of 0.83 °C, the value meant for ERA5, although its storm comes from PAGASA Lumbia, whose years held 0.65 °C (range 0.46–0.87; [rainfall-records.md](rainfall-records.md)). A lower baseline leaves more warming to add, so the earlier rain uplifts were understated. Rain rates now follow Australian Rainfall and Runoff 2024 (at 24 hours, 8 %/°C central and 15 %/°C upper, was 14), the high-end case is SSP5-8.5's 4.4 °C with 1.60 m of sea-level rise instead of +4 °C with 2 m, and the stage–area exponent is 0.26 instead of 0.30 ([method-sensitivity.md](method-sensitivity.md)). The 2050 and 2100 sea levels are unchanged. Rain uplifts rise from +9.4% to +10.9% (2050 central), from +30.8% to +36.6% (2100 upper) and from +51.5% to +68.9% (high-end). Present-day flooded land grows 4.4%, from 7,743 to 8,082 ha; that comes from the exponent, since present-day river extents don't depend on rainfall. Developed land flooded in the 2100 upper case goes from 2,141 to 2,245 ha. The storage needed to hold today's runoff volume rises from 7.3 to 8.5 million m³ (2050 central) and from 24.1 to 28.7 million m³ (2100 upper). Residents in today's flood extent go from about 398,000 to 416,000 (median of three population maps). The match with the reference maps held: CSI 0.48 → 0.49 against NOAH 100-year and 0.50 → 0.51 against JRC 100-year. The sections below give the 0.7 results, except the calibration sweep, the depth check and the coastal sweep, which were run on hydroplan 0.5 and not repeated.

**Bottom line.**
- **Extents are good.** After calibration, the run reproduces Project NOAH's 100-year flood extent: CSI 0.49, with nearly the same total area (8,046 against 7,857 ha; bias 1.07). It matches the held-out JRC 100-year map at CSI 0.51.
- **Return periods line up.** The 100-year run matches NOAH's 100-year map better than its 25- or 5-year maps.
- **The first site's calibration transferred in direction:** its flood stage improved the uncalibrated run here before any local calibration. But this site needs double that stage.
- **Depths are not usable.** No single stage matches both NOAH's extents and its depth classes. At the calibrated stage, depths run 1.5–2 m too deep in NOAH's shallow areas.
- **Coastal flooding is unvalidated:** no credible 100-year water level was found.

## Setup

| Setting | Value | Source / status |
|---|---|---|
| Area | Cagayan de Oro city box (124.534–124.760 E, 8.371–8.594 N); 396 km² of land at 30 m | Gazetteer (GeoNames extent) |
| 100-year 24-h rainfall | **227.3 mm** | PAGASA Lumbia rainfall curves, as tabulated in the UP DREAM flood-mapping report (Table 2). Cross-check: 213.7–231.6 mm (Mabao & Cabahug 2014). ERA5 gave 281 mm |
| Baseline warming | 0.65 °C (range 0.46–0.87), PAGASA Lumbia | Mean warming over the record's years, 26 years ending 2000–2014 ([rainfall-records.md](rainfall-records.md)). Runs before 0.7 used 0.83 °C, the value meant for ERA5 |
| Upstream inflow | 3,797 km² entering at 30 points; largest drainage area in the run is 1,774 km² at the Cagayan de Oro River | Coarse 250 m routing. Published basin area is 1,364–1,563 km², so the model is 14–30% high, about 3–7% more flood stage on the main river (stage ∝ area^0.26) |
| Channel burning | OSM `drain` and `stream` lines | `--burn-where "waterway IN ('drain','stream')"` |
| Flood stage | **7 m** at 10 km², capped at 8 m | Calibrated to NOAH 100-year (below) |
| Stage–area exponent | 0.26 | Published central value ([method-sensitivity.md](method-sensitivity.md)). The stage was calibrated at 0.30 |
| Coastal level | 1.5 m | **Placeholder** |
| Climate cases | Present day; 2050 central (2.0 °C, 0.2 m sea-level rise); 2100 upper (2.88 °C, 1.01 m); high-end (SSP5-8.5, 4.4 °C; 1.60 m sea-level rise) | Rain rates from Australian Rainfall and Runoff 2024 |
| Climate models | 33 screened CMIP6 models, 4 scenarios, 2050 | As at the first study site |

Output: `out/cdo/`, rerun on hydroplan 0.7; run 127 in the results database (it replaced the earlier run).

## Reference data

| Reference | Shows | Licence / access | Used for |
|---|---|---|---|
| **Project NOAH flood hazard, 5/25/100-year** (Misamis Oriental) | Flood extent with depth classes 0.1–0.5, 0.5–1.5 and > 1.5 m | ODbL; NOAH has no direct download, so via the `bettergovph` Hugging Face mirror (`tools/fetch_noah_hazard.py`) | Calibration (100-year); depth check; return-period check |
| JRC GloFAS river hazard v2.1, 50/100/200-year | River depth, 90 m, rivers ≥ 500 km² | CC BY 4.0 | Held-out test |
| WRI Aqueduct river and coastal, 100-year | ~900 m depth | Free with attribution | Held-out test (river); coastal level check |
| OpenStreetMap waterways (332) | Rivers, streams, drains | ODbL | Burning; network check |
| NOAH storm-surge advisory 2 | Surge scenario (not a return period) | ODbL | Fetched, not yet used |
| **UP DREAM / Phil-LiDAR 1 flood hazard, 5/25/100-year** | FLO-2D on a 10 m LiDAR DTM, depth classes; Cagayan de Oro and Iponan basins | Phil-LiDAR 1 licence: non-transferable, "use, demonstration and educational purposes", confidentiality clauses | **Not used yet**: the licence needs your review |
| JICA preparatory survey (Cagayan de Oro flood warning) | Sendong peak water levels at bridges, m above MSL (e.g. Pelaez Bridge 18.2–19.6 m) | Public report PDF | Planned: a check of absolute water levels (bridge locations not yet retrieved) |

## Results

### Calibration of the flood stage

Swept on inputs prepared once (`region calibrate`), scoring present-day river flooding over the whole site against NOAH 100-year. NOAH covers the whole province, so absence there means dry. JRC was scored within 1 km of its own flooding and not used to choose the stage.

| Stage (m) | 2 | 3 | 3.5 | 4 | 5 | 6 | **7** | 8 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| NOAH 100-year CSI | 0.36 | 0.41 | 0.42 | 0.44 | 0.46 | 0.47 | **0.48** | 0.49 | 0.49 |
| JRC 100-year CSI (held out) | 0.34 | 0.39 | 0.41 | 0.43 | 0.45 | 0.47 | **0.48** | 0.49 | 0.50 |

These sweeps were run with hydroplan 0.5 (stage exponent 0.30); the calibrated stage was kept, and at 0.7 it scores CSI 0.49 against NOAH 100-year and 0.51 against JRC 100-year.

The curve flattens above about 7 m. Raising the 8 m cap on river stage (6–20 m) moved NOAH CSI only between 0.47 and 0.50, so the default cap was kept. **The stage is site-specific:** the first study site calibrated to 3.5 m and Cagayan de Oro to 7 m. Using that 3.5 m here already improved on the default (JRC CSI 0.35 → 0.42), so the direction transferred, but the value did not. That fits Cagayan de Oro's flashier regime: Sendong put about 5,000 m³/s through ~1,300 km².

### Scores of the calibrated run

| Reference | Hit rate | FAR | CSI | Bias | Run ha | Reference ha |
|---|---|---|---|---|---|---|
| **NOAH 100-year** (calibration target, whole site) | 0.66 | 0.35 | **0.49** | 1.07 | 8,046 | 7,857 |
| NOAH 25-year | 0.72 | 0.56 | 0.38 | 3.36 | 8,046 | 4,874 |
| NOAH 5-year | 0.76 | 0.67 | 0.30 | 6.46 | 8,046 | 3,492 |
| **JRC 100-year** (held out, within 1 km) | 0.77 | 0.40 | **0.51** | 2.13 | 5,519 | 4,359 |
| JRC 50 / 200-year | 0.77 / 0.76 | 0.43 / 0.37 | 0.49 / 0.52 | | | |
| Aqueduct river 100-year (~900 m) | 0.71 | 0.55 | 0.38 | 3.00 | 3,287 | 2,076 |
| Uncalibrated run on hydroplan 0.5 (stage 2 m, ERA5 rainfall, no burning) vs NOAH 100-year | 0.41 | 0.26 | 0.35 | 0.24 | 4,307 | 7,859 |

Scores are for the run on hydroplan 0.7, except the last row. Before 0.7 the calibrated run scored CSI 0.48 against NOAH 100-year and 0.50 against JRC 100-year.

- **Return periods line up.** The 100-year run matches NOAH's 100-year map best and its 5-year map worst, and it overshoots the more frequent maps (bias 3.4 and 6.5), as it should.
- **Channels:** mapped waterways have a model channel within 60 m along 73% of their length (Cagayan de Oro River 90%, Iponan 88%) and flooding alongside along 89%.

### Depths: one stage can't fit both extent and depth

Present-day river depths were compared with NOAH's depth classes where both maps flood (`tools/depth_class_check.py`). This check was run on hydroplan 0.5 (stage exponent 0.30) and not repeated on 0.7:

| Run | Extent CSI vs NOAH 100-year | Same depth class (chance) | Median depth where NOAH says 0.1–0.5 / 0.5–1.5 / > 1.5 m |
|---|---|---|---|
| Stage 2 m (default) | 0.35 | 49% (38%) | 0.75 / 0.91 / 1.49 m |
| Stage 3.5 m (first site's calibration) | 0.42 | 49% (41%) | 1.23 / 1.45 / 2.37 m |
| **Stage 7 m (calibrated)** | **0.48** | 45% (42%) | **2.34 / 2.69 / 3.26 m** |

The stage-based method (HAND) raises extent and depth together. NOAH's two-dimensional model spreads broad, shallow water that a single stage can't reproduce. Depths keep the right order at every stage, but matching NOAH's extent costs 1.5–2 m of excess depth in its shallow areas.

**For planning use:**
- Take flood zones and extents from the calibrated run.
- Treat its depths as relative, not absolute.
- The Conserve/Adapt split (0.5 m threshold) is therefore biased towards Conserve.

A depth-aware method (e.g. lateral decay of depth with distance from the channel, or a 2D solver for the floodplain) is the next modelling step.

### Coastal

Aqueduct's coastal 100-year map floods about 15 km² of the box. Sweeping our coastal level against it at its own ~900 m resolution (`region calibrate --parameter coastal_level_m --cell-m 900`), it matches only at 4–5 m. That's implausible for Macajalar Bay, and more likely reflects Aqueduct's coarse SRTM terrain. So the coastal level stays a placeholder. NOAH's storm-surge advisory maps are scenarios, not return periods. The PSMSL Macabalan gauge (station 2154, 2011–2024, monthly) can give mean sea level and tidal datum, but not extremes.

### Climate models (2050, planned land use = existing)

| Scenario | Models | Developed land flooded, ha (min–median–max) | Storage to hold today's runoff volume (median) |
|---|---|---|---|
| SSP1-2.6 | 19/28* | 2,143 – 2,158 – 2,172 | 8.3 million m³ |
| SSP2-4.5 | 28/28 | 2,149 – 2,163 – 2,177 | 9.7 million m³ |
| SSP3-7.0 | 27/27 | 2,158 – 2,169 – 2,188 | 11.1 million m³ |
| SSP5-8.5 | 32/32 | 2,161 – 2,176 – 2,196 | 12.9 million m³ |

\* As at the first study site, the other SSP1-2.6 models have no 2050 warming level in the data and are probably cooler, so this row leans warm.

The pattern repeats the first site's. Flood extent on developed land barely moves across models (about ±1.2%), while the storage need rises 57% from SSP1-2.6 to SSP5-8.5. The stress test finds no tipping point here: developed land flooded rises steadily, from 2,116 ha at today's rainfall to 2,287 ha at +60% (+8%) and 2,324 ha at +80% (+10%). The city's flood extent is set by its valleys, so more rain adds little to it.

## Next steps

1. **DREAM LiDAR flood maps (needs your decision).** These are the best reference for depths: FLO-2D on 10 m LiDAR terrain. Their licence is restrictive (non-transferable, educational use, confidentiality). If you accept it for this academic work, I'll use them for a second calibration and a stronger depth check. The data must not be redistributed.
2. **Sendong water levels at bridges** (JICA): compare the model's water-surface elevation at Pelaez and other bridges with observed peaks, once bridge locations are retrieved (OpenStreetMap's API was busy).
3. **A depth-aware floodplain method**, so extent and depth can both be calibrated.
4. **Requests:** DREAM LiDAR DTM (lipad.dream.upd.edu.ph), NAMRIA 5 m IfSAR, and PAGASA gauge records for the river.

## Reproduce

```bash
B=124.534,8.371,124.76,8.594
uv run hydroplan region plan "Cagayan de Oro" --detail standard --save out/cdo_standard_plan.json
uv run python tools/fetch_reference_data.py --bbox=$B --out data/reference/cdo --skip unosat,eosrs,uhslc,cmip6
uv run python tools/fetch_osm_waterways.py --bbox=$B --out data/local/cdo/osm
uv run python tools/fetch_noah_hazard.py --province MisamisOriental --bbox=$B --out data/local/cdo/noah
# the stage sweep (run on hydroplan 0.5)
uv run hydroplan region calibrate --plan-file out/cdo_standard_plan.json --out out/cdo_calib_stage --accept-placeholders \
    --set storm_mm=227.3 --burn data/local/cdo/osm/waterways.geojson --burn-where "waterway IN ('drain','stream')" \
    --stages 2,3,3.5,4,5,6,7,8,10 --reference noah100=data/local/cdo/noah/flood_100yr.gpkg:0 \
    --reference jrc100=data/reference/cdo/jrc_rp100_depth.tif:1
# the run on hydroplan 0.7 (add --db to load it into the results database)
P=data/reference/cdo/population
uv run hydroplan region run --plan-file out/cdo_standard_plan.json --out out/cdo --accept-placeholders --set storm_mm=227.3 \
    --set rain_record=pagasa-lumbia --flood-stage-m 7 \
    --burn data/local/cdo/osm/waterways.geojson --burn-where "waterway IN ('drain','stream')" \
    --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 \
    --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 --ensemble-screen 0.25 \
    --population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif --population worldpop_2025=$P/worldpop_2025.tif
uv run hydroplan compare out/cdo data/local/cdo/noah/flood_100yr.gpkg --name noah-100yr --component riverine --cases baseline
uv run python tools/depth_class_check.py out/cdo data/local/cdo/noah/flood_100yr.gpkg
```
