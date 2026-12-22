# Chicago, Illinois

Ninth study site. Chicago lies on the very flat bed of a former glacial lake beside Lake Michigan. The Chicago River was reversed in 1900 to flow away from the lake through the Sanitary and Ship Canal. The Des Plaines River crosses the west of the box and the Calumet system the south. Most of the city is served by combined sewers that carry rain and sewage together, and its floods are mostly sewer surcharge: water backing up into basements and ponding in streets and viaducts. On 2 July 2023 the National Weather Service recorded 8.96 in (228 mm) at Berwyn and 8.12 in at East Garfield Park, and residents filed thousands of "water in basement" reports. Runs date from 1 November 2026; the results below are from the rerun on hydroplan 0.7 in December 2026.

**Update (hydroplan 0.7, December 2026).** The study was rerun on hydroplan 0.7 with the same storm, stream threshold, stage and cloudburst storm. Bulletin 75's baseline warming is now 1.14 °C (0.92–1.27), the human-induced warming in 2017, the year the bulletin represents; it was 1.1 °C. Rain rates per °C now come from ARR 2024, and the high-end case is SSP5-8.5, 4.4 °C; 1.60 m sea-level rise (it was +4 °C with 2 m; sea level plays no part here). The stage–area exponent is 0.26 (was 0.30), which lowers the river stage on channels draining more than 10 km², and every channel here drains at least 15 km². A fix to the bluespot method changed the cloudburst storage by less than 0.1%. See [rainfall records](rainfall-records.md), [method sensitivity](method-sensitivity.md) and the [changelog](../CHANGELOG.md).
- **Rain uplift:** 2050 central +7.2% → +6.8%, 2100 upper +26.3% → +27.5%, high end +46.2% → +57.7%.
- **Flooded land today** falls from 21,753 to 20,799 ha, and developed land flooded from 15,509 to 14,954 ha. In the 2100 upper case, developed land flooded falls from 16,971 to 16,270 ha.
- **Storage** to hold today's runoff volume: 18.0 → 17.2 million m³ (2050 central), 66.5 → 69.7 million m³ (2100 upper).
- **People** in today's flood extent: about 800,000 → 781,000.
- **Cloudburst ponding** today is unchanged at 5,736 ha; in the 2100 upper case it moves from 12,699 to 12,574 ha.
- **The match with reference data held:** FEMA CSI 0.10 both times, JRC 0.20 → 0.17, and 38% of the basement reports still lie within 30 m of the run's flooding, against 17% by chance (skill 0.25 both times).

**Bottom line.**
- **This is where the river method stops working.** Against FEMA's 100-year zones the run scores only CSI 0.10, the lowest of the seven sites: it floods 20,800 ha where FEMA maps 4,670 ha.
  - **The method treats the flat lake plain as floodplain.** Over a quarter of the flooded land, about 5,700 ha in the run before 0.7, is filled hollows in the terrain. The method floods these at any stage, but in Chicago they drain only through sewers.
  - **FEMA maps river flooding only:** the 1% flood from the regulated rivers and canals, which is narrow inside the city.
- **The run still finds where basements flooded.** For the July 2023 storm, 38% of 7,866 "water in basement" reports lie within 30 m of the run's flooding, against 17% by chance. Within 250 m it's 52% against 31%. The hollows the method floods are where sewer flooding concentrates.
- **It needed a site-specific setting.** With the default stream threshold (0.25 km²) the model drew a channel on almost every block and flooded half the city. Here only land draining 15 km² or more counts as a channel, matching a city whose small streams were long ago replaced by sewers.
- **About 781,000 residents** (746,000–815,000 across two population maps) live in the run's present-day flood extent. Given the FEMA comparison, read this as people living on low ground prone to ponding and sewer flooding, not in river floodplain.
- **Lake Michigan isn't modelled as a coast.** Its level has no sea-level-rise trend, and FEMA maps the lake hazard as waves on a narrow lakefront strip.

## Setup

| Setting | Value | Source / status |
|---|---|---|
| Area | Box 87.94–87.52 °W, 41.64–42.03 °N: the City of Chicago with O'Hare and inner suburbs; 30 m grid, 1,241 km² of land | |
| Terrain | **USGS 3DEP 1/3 arc-second** (about 10 m) bare-earth lidar DEM, tiles n42w088 and n43w088, run at 30 m | Public domain; NAVD88 |
| 100-year 24-h rainfall | **217.7 mm (8.57 in)** | Illinois State Water Survey Bulletin 75, Northeast section (Cook County), the state's regulatory standard since 2020. Data 1948–2017, trend-adjusted to represent 2017. NOAA Atlas 14 Volume 2 gives 177.5 mm at O'Hare and 185.2 mm at Midway (stationary, about 2004). ERA5 gave 131.5 mm |
| Baseline warming | **+1.14 °C** (0.92–1.27) | Human-induced warming in 2017, the year Bulletin 75 represents: `rain_record=isws-bulletin75`, see [rainfall records](rainfall-records.md). Until 0.7 it was 1.1 °C |
| Stream threshold | **15 km²** (default 0.25 km²) | Chosen from the calibration below |
| Flood stage | **1 m** at 10 km², stage–area exponent 0.26 | Best fit to FEMA, with the exponent then in use (0.30). 0.26 is the published central value ([method sensitivity](method-sensitivity.md)) |
| Coastal level | none | Lake Michigan: record monthly mean 177.5 m IGLD85 (1986, 2020); FEMA 1% stillwater 177.8–178.0 m NAVD88 on the lakefront |
| Channel burning | OpenStreetMap rivers, canals, streams and drains | Rivers and canals included, so routing follows the reversed Chicago River |
| Population | GHS-POP 2020 and HRSL | WorldPop's US file (1.5 GB) not used |
| Climate cases | Present day; 2050 central (SSP2-4.5); 2100 upper (SSP2-4.5 warming, upper rain rate); high-end (SSP5-8.5, 4.4 °C; 1.60 m sea-level rise, which has no effect without a coast) | Rain rates per °C from ARR 2024 |
| Climate models | 33 screened CMIP6 models, 4 scenarios, 2050 | |

Output: `out/chicago/`, from hydroplan 0.7, with cloudburst screening. Database run 130 holds it; loading it replaced the run before 0.7, whose outputs are kept in `out/v0.6/chicago/`.

## Reference data

| Reference | Shows | Licence | Used for |
|---|---|---|---|
| **FEMA NFHL 1% flood zones** (1,415 polygons; Cook County FIRM effective 19 Aug 2008 as revised) and FIRM panels | Regulatory 100-year floodplain, mostly along rivers and canals, plus a lakefront VE strip | Public domain | Calibration; scored inside the panels |
| JRC GloFAS river hazard, 100-year | Rivers ≥ 500 km² | CC BY 4.0 | Calibration |
| WRI Aqueduct river, 100-year | ~1 km | Free with attribution | Held out (shows almost no flooding here) |
| **City of Chicago 311 "Water in Basement" reports, 2–8 July 2023** (7,866 after removing duplicates) | Where residents reported basement flooding | City of Chicago Data Portal terms (as is; not an open licence) | Observed check |
| OpenStreetMap waterways (1,426) | Rivers, canals, streams, drains | ODbL | Burning; network check |

There are no USGS high-water marks for any Chicago flood: the USGS Short-Term Network has no Chicago event. MWRD's inundation maps are available only on request.

## Results

### Calibration: stream threshold and stage

CSI against FEMA (inside the FIRM panels) and JRC (within 0.5 km of its flooding), and the area the run floods at the smallest stage tried:

| Stream threshold | FEMA best (stage) | JRC best (stage) | Run floods at 0.5 m |
|---|---|---|---|
| 0.25 km² (default) | 0.06 (0.5 m) | 0.33 (4 m) | 33,600 ha |
| 2 km² | 0.08 (0.5 m) | 0.34 (3–4 m) | 26,800 ha |
| 5 km² | 0.09 (0.5 m) | 0.37 (3 m) | 20,800 ha |
| **15 km²** | **0.10 (1 m)** | 0.38 (4 m) | 13,600 ha |

FEMA prefers small stages and large thresholds: the fewer cells the method floods, the better. Yet even the best setting floods about four times FEMA's area. JRC's coarse map prefers high stages and agrees moderately. The study follows FEMA, the local regulatory map: threshold 15 km², stage 1 m.

These sweeps were run in November 2026 with the stage exponent then in use, 0.30. The chosen setting was kept; on hydroplan 0.7 the final run scores CSI 0.10 against FEMA and 0.17 against JRC.

**Where the extra flooding is.** In the run before 0.7, 5,660 of the 21,750 flooded hectares had a height above the nearest drainage of zero. They lie in filled hollows: about 1,390 patches, of which the eight largest are 240–670 ha each. The method fills each hollow to its brim before measuring height above the channel, so it floods them at any stage. On Chicago's lake plain these are low areas that drain only through sewers and pumps, which is why the basement reports cluster in them.

### Scores of the final run

| Reference | Hit rate | FAR | CSI | Error bias | Run ha | Reference ha |
|---|---|---|---|---|---|---|
| FEMA 1% zones (in panels) | 0.49 | 0.89 | **0.10** | 7.73 | 20,799 | 4,673 |
| JRC 100-year, riverine (within 0.5 km) | 0.19 | 0.40 | 0.17 | 0.16 | 4,760 | 14,826 |

- **Basement flooding, July 2023.** Of 7,866 "water in basement" reports, 38% lie within 30 m of the run's present-day flooding against 17% by chance, 44% within 100 m against 23%, and 52% within 250 m against 31% (skill 0.25–0.30). Reports carry reporting bias, though: people report where they own basements and know to call 311.
- **Channels.** Rivers and canals are well placed: the Des Plaines has a model channel along 90% of its length, the North Branch of the Chicago River 84% and the Sanitary and Ship Canal 100%. Streams and drains mostly aren't, by design, because the 15 km² threshold leaves no channel on small catchments.

### Climate and planning

- **Flooding by case:** 20,799 ha floods today (17% of land), 22,750 ha in the 2100 upper case and 24,930 ha in the high-end case. 14,954 of 78,306 ha of developed land floods today.
- **Rainfall is the climate signal here.** Bulletin 75's 217.7 mm becomes 233 mm in 2050 (central) and 278 mm in 2100 (upper). The 2050 value is close to Bulletin 76's own projection of 8.91 in (226 mm) under SSP2-4.5 *(reported)*. The 2100 upper case uses the upper rain rate, so its 278 mm lies above Bulletin 76's 9.43 in (240 mm) for 2100. Runoff rises 8% by 2050 and 33% by 2100. Developed-land flooding starts climbing noticeably at about +40% rain.
- **Climate-model spread (2050):** developed land flooded is 15,089–15,788 ha across all models (±2.3%).
- **People:** about 781,000 residents in today's extent, 840,000 in the 2100 upper case and 912,000 in the high-end case. Only 1% live in very dense areas, so the sensitivity band adds little: 790,000–799,000.
- **Planning zones:** 58% preferred development, 11% Conserve, 4% Adapt, 8% green infrastructure, 19% blue network (largely the lake and canals).

### Cloudburst screening

The run also includes the [cloudburst (bluespot) screening](cloudburst.md): an 80 mm, 1-hour storm (NOAA Atlas 14, 100-year, Midway), minus the 47 mm the sewers carry (the 5-year, 1-hour storm) on built-up land.
- **Ponding:** about 5,700 ha today, including 3,100 ha of built-up land where about 150,000 people live, rising to 12,600 ha in the 2100 upper case (123 mm).
- **Against the July 2023 basement reports:** ponding does no better than chance (3% within 30 m, against 5%), and nor does a version with no drainage allowance (7% against 10%; run before 0.7 and not rerun).
- **Why:** basement flooding here is sewer surcharge spread across neighbourhoods, while the deepest hollows on a 30 m grid are quarries, cuts and forest-preserve lowlands. The [cloudburst page](cloudburst.md) discusses what would make it work: 1 m lidar, buildings and sewer catchments.

## What the screening can't see

Chicago's flood risk is governed by pipes. Rain and sewage share about 360 square miles of combined sewers, which generally handle at most a 5-year storm. The Tunnel and Reservoir Plan (TARP) stores overflow:
- 110 miles of deep rock tunnels;
- the Thornton reservoir, 7.9 billion gallons;
- the McCook reservoir, 3.5 billion gallons now, rising to 10 billion when its second stage is finished, expected in 2032.

On 2 July 2023, local sewers and drop shafts filled while McCook was only 17% full. None of this is in a terrain-based screening, and IDNR found that over 90% of Illinois urban flood damage claims in 2007–2014 were outside mapped floodplains *(reported)*. The cloudburst approach (filling and spilling the terrain's hollows with short, intense rain, minus a drainage allowance) is the better tool for Chicago, and the hollows found here are its starting point.

## Next steps

- **Cloudburst (bluespot) screening** with a 1–3 hour storm (NOAA Atlas 14 or Bulletin 75 short durations) and a 5-year sewer allowance.
- **The 311 record as a time series:** the "water in basement" dataset runs from December 2018. The August 2025 storm is the second-largest month in it.
- **MWRD's Stormwater Inundation Mapping Application** data, on request, for a modelled pluvial reference.

## Reproduce

```bash
B=-87.94,41.64,-87.52,42.03
uv run hydroplan region plan "$B" --detail standard --save out/chicago_standard_plan.json
# stream threshold 15 km² (min basin 30 km²): out/chicago_st15_plan.json, a copy with detail.params changed
bash tools/runs/fetch_chicago.sh          # JRC/Aqueduct, OSM waterways, FEMA NFHL zones and panels, GHS-POP and HRSL
# USGS 3DEP 1/3 arc-second tiles n42w088 and n43w088 (prd-tnm.s3.amazonaws.com), clipped -> data/reference/chicago/
uv run python tools/fetch_chicago_311.py --start 2023-07-02 --end 2023-07-08 --out data/local/chicago/311/aaf_2023-07.geojson
bash tools/runs/calibrate_chicago.sh            # default threshold (November 2026, stage exponent 0.30)
bash tools/runs/calibrate_chicago_threshold.sh  # thresholds 2, 5 and 15 km² (same)
# final run on hydroplan 0.7, with cloudburst screening (as in tools/runs/rerun_0_7.sh)
D=data/reference/chicago; P=$D/population; C=data/local/chicago
uv run hydroplan region run --plan-file out/chicago_st15_plan.json --out out/chicago --accept-placeholders \
    --set storm_mm=217.7 --set rain_record=isws-bulletin75 --flood-stage-m 1 \
    --dem $D/usgs_3dep_13_n42w088.tif --dem $D/usgs_3dep_13_n43w088.tif \
    --burn $C/osm/waterways.geojson --burn-where "waterway IN ('river','canal','stream','drain')" \
    --population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif \
    --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 \
    --ensemble-screen 0.25 --cloudburst-mm 80 --cloudburst-hours 1 --drainage-mm 47
uv run hydroplan compare out/chicago $C/fema/sfha_1pct.geojson --name fema-sfha --extent $C/fema/firm_panels.geojson --cases baseline,zoning
uv run hydroplan compare out/chicago $D/jrc_rp100_depth.tif --name jrc-rp100 --component riverine --focus-km 0.5 --cases baseline
uv run hydroplan compare out/chicago $D/aqueduct_inunriver_historical_000000000WATCH_1980_rp00100.tif --name aqueduct-river-rp100 --component riverine --cases baseline
uv run hydroplan compare-points out/chicago $C/311/aaf_2023-07.geojson --name basement-311-2023 --label-field community_area
for comp in pluvial any; do
  uv run hydroplan compare-points out/chicago $C/311/aaf_2023-07.geojson --name basement-311-2023-$comp --component $comp --label-field community_area
done
uv run hydroplan compare-network out/chicago $C/osm/waterways.geojson --name osm-waterways
bash tools/runs/chicago_cloudburst_nodrain.sh   # cloudburst sensitivity with no drainage allowance (November 2026, before 0.7)
```
