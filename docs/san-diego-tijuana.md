# San Diego–Tijuana

Third study site, after an unpublished first site and [Cagayan de Oro](cagayan-de-oro.md). The box spans both cities (−117.33 to −116.82 E, 32.35 to 32.86 N), with the San Diego, Sweetwater, Otay and Tijuana rivers and the Tijuana estuary at Imperial Beach. The Tijuana River drains about 4,450 km², 73% of it in Mexico. Runs date from 27 October 2026; the results below are from the rerun on hydroplan 0.7 in December 2026.

**Update (hydroplan 0.7, December 2026).** The study was rerun on hydroplan 0.7 with the same storm, flood stage and coastal level. The rainfall record's baseline warming is now 0.31 °C (0.25–0.39), the warming of the NOAA Atlas 14 Vol. 6 station years. The study had kept a 0.83 °C baseline meant for ERA5, so its rainfall uplift was understated. The high-end case is now SSP5-8.5, 4.4 °C; 1.60 m sea-level rise (it was +4 °C with 2 m), and the stage–area exponent is 0.26 (was 0.30). See [rainfall records](rainfall-records.md), [method sensitivity](method-sensitivity.md) and the [changelog](../CHANGELOG.md).
- **Rain uplift** rises in every case: 2050 central +9.4% → +13.9%, 2100 upper +30.8% → +43.2%, high end +51.5% → +77.1%.
- **Flooded land today** falls from 8,304 to 8,075 ha with the lower exponent, and developed land flooded from 3,775 to 3,662 ha. In the 2100 upper case, developed land flooded rises from 4,498 to 4,581 ha.
- **Storage** to hold today's runoff volume rises from 14.0 to 20.8 million m³ (2050 central) and from 47.0 to 66.7 million m³ (2100 upper).
- **People** in today's flood extent: about 99,000 → 95,000; in the 2100 upper case, 118,000 → 122,000.
- **High end:** coastal flooding falls from 3,278 to 2,763 ha with the lower sea level; total flooded land is about the same (11,198 → 11,187 ha).
- **The match with reference data held:** FEMA (within 0.5 km) CSI 0.43 both times, JRC 0.35 → 0.34, high-water marks 75% within ~100 m both times, CoSMoS 0.55 (present) and 0.51 (+1 m) unchanged. The CoSMoS +2 m score fell from 0.58 to 0.51 because it's scored against the high-end case, which now has 1.60 m of sea-level rise. The comparison no longer matches the case's sea level, so the drop isn't a loss of skill.

**Bottom line.**
- **The US side is the best-validated site so far.**
  - River flood extents agree with FEMA's 1% zones where FEMA has mapped (CSI 0.43) and with JRC (0.34).
  - 75% of USGS high-water marks from the January 2024 flood lie within ~100 m of modelled flooding, against 8% by chance.
  - In the October run, modelled depths at those marks were within ±0.5 m of observed for 70% of points (not recomputed on 0.7).
- **Coastal flooding was calibrated** against USGS CoSMoS for the present day (CSI 0.55) **and tested** with 1 m of sea-level rise (CSI 0.51). CoSMoS's 2 m map no longer matches a climate case: the high-end case now has 1.60 m.
- **The Tijuana side has no local validation:** there are no open floodplain maps or design rainfall for it.
- **This semi-arid site calibrates to a low flood stage (1 m)**, against 7 m in Cagayan de Oro.

## Setup

| Setting | Value | Source / status |
|---|---|---|
| Area | 1,842 km² of land at 50 m (2,118 km² at the 2 million-cell budget) | Box from the gazetteer extents of both cities |
| 100-year 24-h rainfall | **108 mm**, applied across the whole box | NOAA Atlas 14 Vol. 6: Lindbergh Field 103, El Cajon 118, Otay Mesa 103 mm. **Assumed for Tijuana too:** no verifiable Mexican value was found. ERA5 gave 91 mm |
| Baseline warming | **+0.31 °C** (0.25–0.39) | Warming over the years of the NOAA Atlas 14 Vol. 6 stations near the site (1850–2010, median end year 2006): `rain_record=noaa-atlas14-vol6`, see [rainfall records](rainfall-records.md). Until 0.7 the run used 0.83 °C, a default meant for ERA5 |
| Upstream inflow | 5,271 km² at 31 points; largest 2,434 km² (Tijuana River system) | 1° search box. This site exposed a bug in the closure check, now fixed |
| Channel burning | OSM `drain` and `stream` lines | As in the other sites |
| Flood stage | **1 m** at 10 km², stage–area exponent 0.26 | Calibrated to FEMA 1% zones with the exponent then in use (0.30). 0.26 is the published central value ([method sensitivity](method-sensitivity.md)) |
| Coastal 100-year level | **2.5 m** above the DEM's sea level | Calibrated to CoSMoS. NOAA's measured 1% level is 1.59 m above MSL, or 2.35 m above NAVD88 (see Coastal) |
| Climate cases | Present day; 2050 central (SSP2-4.5, 0.2 m sea-level rise); 2100 upper (SSP2-4.5 warming, upper rain rate, 1.01 m); high-end (SSP5-8.5, 4.4 °C; 1.60 m sea-level rise) | Rain rates per °C from ARR 2024 |
| Climate models | 33 screened CMIP6 models, 4 scenarios, 2050 | As in the other sites |

Output: `out/sdtj/`, from hydroplan 0.7. Database run 129 holds it; loading it replaced the run before 0.7, whose outputs are kept in `out/v0.6/sdtj/`.

## Reference data

All the US data is public domain.

| Reference | Shows | Used for |
|---|---|---|
| **FEMA National Flood Hazard Layer** (layer 28, `SFHA_TF='T'`, 987 polygons; FIRM panels for coverage) | Official 1%-annual-chance zones (AE, A, AO, AH, VE) on studied streams and the coast | Stage calibration; scored inside FIRM panels only (the US side) |
| **USGS STN high-water marks**, January 2024 flood (event 340): 48 marks, 39 overbank | Surveyed flood marks with depth above ground (Chollas Creek 25, West Paleta 7, others) | Locations and depths |
| **USGS CoSMoS 3.0 Phase 2**, 100-year storm, San Diego County, SLR 0 / 1 / 2 m | Coastal flood extents including waves and storm dynamics | Coastal calibration (SLR 0); held-out tests (1 m, 2 m) |
| **NOAA tide gauge 9410170** datums and exceedance levels | 1% level = MHHW + 0.74 m; MSL = NAVD88 + 0.765 m | The coastal level's physical anchor |
| NOAA Atlas 14 PFDS | 100-year 24-h rainfall | Design storm |
| JRC GloFAS 100-year (CC BY 4.0) | River depth, 90 m | Held-out test |
| OpenStreetMap waterways (1,791) | Rivers, streams, drains | Burning; network check |

On the Mexican side, CENAPRED services hold only one or two points per layer here. The IMPLAN Atlas de Riesgos de Tijuana 2024 is a PDF only. Aqueduct's river map shows no flooding on land in this box.

New tools for this site:
- `tools/fetch_arcgis_layer.py` fetches any public ArcGIS layer by bbox, with paging.
- `tools/fetch_usgs_hwm.py` fetches STN high-water marks.
- `region calibrate` gained `--component` and `--extent`.

## Results

### River flood stage

Present-day total flooding (river and coastal), scored inside FEMA's FIRM panels:

| Stage (m) | 0.5 | 0.75 | **1** | 1.5 | 2 | 3 | 5 |
|---|---|---|---|---|---|---|---|
| FEMA 1% CSI | 0.29 | 0.30 | **0.30** | 0.28 | 0.26 | 0.23 | 0.20 |
| JRC 100-year CSI (within 1 km) | 0.28 | 0.32 | **0.34** | 0.34 | 0.34 | 0.33 | 0.31 |

FEMA prefers 0.75 m and JRC 1.5 m, so the joint best is 1 m. Over FEMA's whole coverage, false alarms stay high (about 0.6) at every stage: the model floods every channel, while FEMA maps only studied streams. Scored within 0.5 km of FEMA's zones, the calibrated run reaches CSI 0.43 with a near-correct area (bias 1.3).

This sweep was run in October 2026 with the stage exponent then in use, 0.30. The 1 m stage was kept; on hydroplan 0.7 the final run scores CSI 0.32 against FEMA over its whole coverage and 0.34 against JRC within 1 km.

### Scores of the final run

| Reference | Hit rate | FAR | CSI | Bias |
|---|---|---|---|---|
| FEMA 1% zones, within 0.5 km | 0.63 | 0.43 | **0.43** | 1.27 |
| FEMA 1% zones, all FEMA coverage | 0.63 | 0.61 | 0.32 | 2.73 |
| JRC 100-year, within 1 km (held out) | 0.51 | 0.49 | 0.34 | 0.97 |
| CoSMoS 100-year coastal, present (calibration target) | 0.63 | 0.19 | 0.55 | 0.39 |
| CoSMoS 100-year + 1 m SLR vs the 2100-upper case (1.01 m) (held out) | 0.61 | 0.25 | **0.51** | 0.53 |
| CoSMoS 100-year + 2 m SLR vs the high-end case (1.60 m) (held out) | 0.54 | 0.10 | 0.51 | 0.14 |

The +2 m test scored CSI 0.58 when the high-end case had 2 m of sea-level rise. Since 0.7 that case has 1.60 m, so the run floods less than CoSMoS's 2 m map (bias 0.14, was 0.24). The comparison no longer matches the case's sea level, and the lower score isn't a loss of skill.

| High-water marks, January 2024 (48) | Within ~30 m | Within ~100 m | Within ~250 m |
|---|---|---|---|
| Hit rate (chance) | 0.40 (0.05) | **0.75 (0.08)** | 0.96 (0.21) |
| Skill | 0.37 | 0.73 | 0.95 |

Model channels follow 84% of mapped waterway length within 60 m: San Diego River 93%, Río Tijuana 98%, Sweetwater 91%, Arroyo Alamar 100%.

### Depths at high-water marks

From the October run (stage exponent 0.30). This check wasn't recomputed on 0.7, whose lower exponent changes the river stages.

At the 39 overbank marks, measured water depth above ground is 0.21–1.87 m (median 0.89 m). The model floods 33 of them within one 50 m cell. At those 33, comparing the present-day 100-year depth (deepest value within one cell) with the mark:

| Measure | Value |
|---|---|
| Median model − observed | **+0.10 m** |
| Median absolute error | 0.26 m |
| Within ±0.5 m | 70% |
| Rank correlation | 0.42 |

By creek, the model is slightly deep on Chollas Creek (median 1.38 m against 1.10 m observed) and close on West Paleta and Rolando creeks. The single San Diego River mark is badly overestimated (4.1 m against 0.4 m). The January 2024 storm was severe in places, but its return period at these creeks is unknown, so treat this as an indication. It still contrasts with Cagayan de Oro: at a low stage, depths stay realistic.

### Coastal

At NOAA's measured 1% still-water level, 1.59 m above mean sea level, the bathtub floods 529 ha against CoSMoS's 1,311 ha (CSI 0.37). Calibrating against CoSMoS gives 2.5 m (CSI 0.55). That's within 0.15 m of NOAA's 1% level expressed in NAVD88 (2.35 m), and MSL sits 0.77 m above NAVD88 at the gauge. The Copernicus DEM's heights are relative to EGM2008, whose zero probably lies closer to NAVD88 than to local mean sea level here. So most of the gap is likely **datum**, not missing wave physics. That's not verified, so read the 2.5 m as "NOAA's 1% level on the DEM's datum". The held-out test at +1 m shows the model's response to sea-level rise is right in shape (CSI 0.51; the +2 m test scored 0.58 while the high-end case still had 2 m), while it still floods less than CoSMoS (bias 0.39 today and 0.53 at +1 m), which includes waves and runup.

### Climate models (2050, existing land use)

| Scenario | Models | Developed land flooded, ha (min–median–max) | Storage to hold today's runoff volume (median) |
|---|---|---|---|
| SSP1-2.6 | 19/28* | 3,857 – 3,921 – 3,998 | 20.9 million m³ |
| SSP2-4.5 | 28/28 | 3,881 – 3,952 – 4,024 | 23.8 million m³ |
| SSP3-7.0 | 27/27 | 3,923 – 3,986 – 4,080 | 26.7 million m³ |
| SSP5-8.5 | 32/32 | 3,940 – 4,021 – 4,130 | 30.4 million m³ |

\* As at the other sites, this row leans warm.

The pattern holds at Cagayan de Oro too. Across models, developed-land flooding moves little (about ±3%), while storage needs rise 46% from SSP1-2.6 to SSP5-8.5. Unlike Cagayan de Oro, this site has a stress-test threshold: developed-land flooding starts climbing at about +30% rainfall, below the 2100-upper case (+43%). Coastal exposure roughly doubles with 1 m of sea-level rise (1,042 → 2,012 ha).

## Beside Cagayan de Oro

| | Cagayan de Oro | San Diego–Tijuana |
|---|---|---|
| Climate and terrain | Wet tropical; large upland catchment, flash floods | Semi-arid; mesas and canyons |
| Calibrated flood stage | 7 m | **1 m** |
| Best official reference | NOAH 100-year (province-wide) | FEMA 1% zones and CoSMoS |
| River extent CSI vs that reference | 0.49 | 0.43 (near FEMA zones) |
| JRC 100-year CSI | 0.51 | 0.34 |
| Observed flood points: hit within ~100 m (chance) | not available | **75% (8%)** |
| Depth check | **Too deep** by 1.5–2 m at the calibrated stage | **Realistic** (median +0.1 m) at the calibrated stage |
| Coastal | Placeholder | **Calibrated and tested** |

Scores are from the hydroplan 0.7 runs. The depth checks are from the earlier runs and weren't recomputed.

What carries across:
1. **Calibrate the flood stage per site.** The default 2 m is too high for semi-arid San Diego and too low for both tropical sites.
2. **Expect depth errors to grow with the calibrated stage.** Matching extents with a large stage inflates depths.
3. **Upstream inflow, drain burning and screened climate ensembles help everywhere.**
4. **Climate-model choice moves stormwater storage far more than flood extent** at all three sites.

## Next steps

- **Tijuana:** request IMPLAN's GIS layers for the 2024 Atlas de Riesgos and CONAGUA rainfall for Presa Rodríguez, to replace the Atlas 14 value assumed across the border.
- **Bare-earth terrain:** USGS 3DEP 1 m and 10 m DEMs are free for the US side, but `--dem` fills uncovered areas with sea level. The Mexican side needs Copernicus as a fallback first.
- **Datum:** convert the DEM to NAVD88 (or the coastal level to EGM2008) to confirm the coastal offset.

## Reproduce

```bash
B=-117.33,32.35,-116.82,32.86
uv run hydroplan region plan "$B" --detail standard --save out/sdtj_standard_plan.json
uv run python tools/fetch_reference_data.py --bbox=$B --out data/reference/sdtj --skip unosat,eosrs,uhslc,cmip6
uv run python tools/fetch_osm_waterways.py --bbox=$B --out data/local/sdtj/osm
N=https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer
uv run python tools/fetch_arcgis_layer.py --url $N/28 --bbox=$B --where "SFHA_TF='T'" --licence "FEMA NFHL, public domain" \
    --out data/local/sdtj/fema/sfha_1pct.geojson
uv run python tools/fetch_arcgis_layer.py --url $N/3 --bbox=$B --licence "FEMA NFHL, public domain" \
    --out data/local/sdtj/fema/firm_panels.geojson
uv run python tools/fetch_usgs_hwm.py --event 340 --bbox=$B --out data/local/sdtj/usgs_hwm_2024jan.geojson
# CoSMoS 100-year storm shapefiles: https://www.sciencebase.gov/catalog/item/57f1d572e4b0bc0bebfee144 -> data/local/sdtj/cosmos/raw
BURN=(--burn data/local/sdtj/osm/waterways.geojson --burn-where "waterway IN ('drain','stream')")
# stage sweep: run in October 2026 with stage exponent 0.30 (hydroplan 0.7 uses 0.26)
uv run hydroplan region calibrate --plan-file out/sdtj_standard_plan.json --out out/sdtj_calib_stage --accept-placeholders \
    --set storm_mm=108 --set coastal_level_m=1.59 "${BURN[@]}" --stages 0.5,0.75,1,1.5,2,3,4,5 --component total \
    --extent data/local/sdtj/fema/firm_panels.geojson --reference fema=data/local/sdtj/fema/sfha_1pct.geojson:0 \
    --reference jrc100=data/reference/sdtj/jrc_rp100_depth.tif:1
# final run on hydroplan 0.7 (as in tools/runs/rerun_0_7.sh); population rasters from tools/fetch_population.py
P=data/reference/sdtj/population
uv run hydroplan region run --plan-file out/sdtj_standard_plan.json --out out/sdtj --accept-placeholders \
    --set storm_mm=108 --set rain_record=noaa-atlas14-vol6 --set coastal_level_m=2.5 "${BURN[@]}" --flood-stage-m 1 \
    --population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif \
    --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 \
    --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 --ensemble-screen 0.25
uv run hydroplan compare-points out/sdtj data/local/sdtj/usgs_hwm_2024jan.geojson --name usgs-hwm-2024 --label-field waterbody
```
