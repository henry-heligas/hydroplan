# Mumbai, India

Fifth study site. Greater Mumbai (the area of the Brihanmumbai Municipal Corporation, BMC) is a set of former islands joined by reclamation, low and very flat, with the forested hills of Sanjay Gandhi National Park to the north. Four short rivers (Mithi, Dahisar, Oshiwara, Poisar) and hundreds of nallahs (open drains) carry monsoon rain to tidal creeks. The tide range is about 3.6 m at springs, so high tide often blocks outfalls during heavy rain. On 26 July 2005, Santacruz recorded 944 mm in a day. Runs date from 28 October 2026; the results below are from the rerun on hydroplan 0.7 in December 2026, which hydroplan 0.8 reproduced exactly.

**Update (depth check, 12 December 2026).** The depths of the two 0.8 runs were checked before counting people by how deep the water is ("Depth check" below). River depths don't hold: they don't match JRC's where both flood, and they follow a flood stage that the calibration can't pin down. Sea depths hold as far as their two inputs do: each is the 2.6 m level less the ground. So only the sea's flooding is sorted into hazard classes, by depth alone (hydroplan output format 1.8, `summary["hazard_classes"]`). Every class is a floor: speed of water is not modelled.

**Update (hydroplan 0.8, 11 December 2026).** The study was rerun on hydroplan 0.8 on both terrains (`tools/runs/mumbai_terrains_0_8.sh`): FABDEM at its 4 m stage as before, and the Copernicus surface model at its own calibrated stage, 5 m (the smallest within 0.01 of its best CSI in the sweep below). On FABDEM every figure of the 0.7 run, and every score against the references, is unchanged. Three things are new.
- **Sea and river flooding mostly overlap.** Mumbai is an estuary: the low land the sea reaches is largely the land the rivers and nallahs flood. Of the 4,698 ha flooded from the sea today, 3,100 ha (66%) also floods from the rivers, and in the 2100 upper case 8,436 of 10,737 ha (79%). Of the 109,666 people in today's coastal flooding, 55,822 are also in the riverine flooding (median of the two population products). The coastal and riverine figures must not be added; the flooded-land totals count this land once. hydroplan 0.8 records the overlap in `cases.csv` and maps each cell's source (sea, river, both, rain) in `flood_source_*.tif` and the `flood_sources` layer.
- **The terrain decides how far the sea reaches, much less how much floods in all.** On Copernicus, whose buildings and trees raise the land, flooded land in all is 6% smaller than on FABDEM, but coastal flooding is 35% smaller today and 45% smaller in the 2100 upper case:

  | Case | Flooded land, Copernicus / FABDEM (ha) | From the sea, Copernicus / FABDEM (ha) | Also riverine | People in the sea's flooding, Copernicus / FABDEM |
  |---|---|---|---|---|
  | Present | 27,145 / 29,008 | 3,065 / 4,698 | 72% / 66% | 14,693 / 109,666 |
  | 2050 central | 27,946 / 29,716 | 3,871 / 5,441 | 75% / 69% | 20,621 / 146,382 |
  | 2100 upper | 29,486 / 31,361 | 5,857 / 10,737 | 78% / 79% | 62,878 / 638,325 |
  | High end | 30,762 / 32,834 | 7,903 / 14,834 | 82% / 81% | 122,174 / 1,413,792 |

  The sea's flooding on Copernicus lies mostly inside FABDEM's: scored against the FABDEM run's coastal flooding, 88% of it falls inside today and 91% in the 2100 upper case, and it covers 61% and 53% of FABDEM's (CSI 0.56 and 0.51). Against JRC's river map the terrains score alike (CSI 0.63 on Copernicus, 0.61 on FABDEM). Against Aqueduct's coastal map FABDEM scores better (0.31 against 0.22), but Aqueduct is itself a 1 km global model without defences, and no observed flood extent exists to settle which terrain is right. Coastal figures from this study should be quoted as the range between the two terrains.
- **The run records the terrain it used.** Before 0.8, a run on a local terrain file still listed Copernicus as its terrain, with Copernicus's caveat, in its report's sources; the 0.7 run in `out/mumbai/` did. 0.8 names the local file and its licence (FABDEM: CC BY-NC-SA 4.0, non-commercial).

**Update (hydroplan 0.7, December 2026).** The study was rerun on hydroplan 0.7 with the same storm, stage, coastal level and cloudburst storm. The rainfall record's baseline warming is now 0.33 °C (0.19–0.49), the mean over the Colaba and Santacruz record years; it was 0.4 °C, the warming at the records' mid-point. Rain rates per °C now come from ARR 2024, the high-end case is SSP5-8.5, 4.4 °C; 1.60 m sea-level rise (it was +4 °C with 2 m), and the stage–area exponent is 0.26 (was 0.30). The lower exponent raises the river stage on channels draining less than 10 km² and lowers it on larger ones; here the net effect is more flooding. A fix to the bluespot method changed the cloudburst storage by less than 0.1%. See [rainfall records](rainfall-records.md), [method sensitivity](method-sensitivity.md) and the [changelog](../CHANGELOG.md).
- **Rain uplift:** 2050 central +13.1% → +13.7%, 2100 upper +38.4% → +42.8%, high end +60.3% → +76.6%.
- **Flooded land today** rises from 28,057 to 29,008 ha, and developed land flooded from 10,117 to 10,571 ha. In the 2100 upper case, developed land flooded rises from 10,909 to 11,455 ha.
- **Sea level:** coastal flooding in the high-end case falls from 18,245 to 14,834 ha with the lower sea level. The other cases are unchanged.
- **Storage** to hold today's runoff volume: 47.3 → 49.6 million m³ (2050 central), 139.0 → 155.0 million m³ (2100 upper).
- **People** in today's flood extent: 6.73 million → 7.07 million.
- **Cloudburst ponding:** 4,103 → 4,100 ha today, 4,396 ha in the 2100 upper case both times.
- **The match with reference data held:** JRC CSI 0.61 and Aqueduct coastal 0.31 both times, the channel checks unchanged, and the flooding spots still show no skill within 30–100 m.

**Bottom line.**
- **The river stage is only loosely constrained.** Against the JRC global 100-year river map, agreement levels off from a 4 m stage upward (CSI 0.59–0.62 on every terrain variant). The 4 m used is the smallest stage within 0.01 of the best CSI, not a sharp optimum.
- **No local check at the street scale was possible.** The only open list of flooding spots, a hobby compilation citing the BMC 2023 flood map, places named locations a median 1 km from where OpenStreetMap puts them, and the model shows no skill on it (hit rate at 30–100 m equal to or below chance). The spots are also no lower than their surroundings on 30 m terrain. Mumbai's chronic waterlogging at subways and junctions is a drainage-capacity and tide-locking problem below the resolution of this method.
- **The coastal level is the largest uncertainty.** It's set to 2.6 m above mean sea level, the highest water level recorded at Apollo Bandar. Aqueduct's 1 km coastal map prefers 4 m, and mean high water springs is 1.9 m. At 2.6 m, 4,700 ha floods from the coast today; at Aqueduct's preferred level the model reaches about twice as much of Aqueduct's flooding (hit rate 0.71 against 0.36).
- **The terrain matters as much on the coast.** On the Copernicus surface model the sea floods 35% less land today and 45% less in the 2100 upper case than on bare-earth FABDEM, while flooded land in all changes by 6% (update for 0.8, above). Nothing observed says which is right, so coastal figures are a range.
- **Sea-level rise is the main climate signal.** 1 m of sea-level rise more than doubles coastal flooding (4,698 → 10,737 ha), while +14% rainfall by 2050 adds 3% to developed-land flooding.
- **Not validated:** observed flood extents (none open for 2005, 2017, 2019 or 2021) and depths. River depths don't match JRC's (rank correlation 0.10–0.16 where both flood) and aren't used; sea depths are the 2.6 m level less the ground.

## Setup

| Setting | Value | Source / status |
|---|---|---|
| Area | Box 72.77 to 73.00 E, 18.89 to 19.28 N (Greater Mumbai, without Thane and Navi Mumbai); 30 m grid, 702 km² site | |
| Terrain | **FABDEM V1-2** bare-earth (Copernicus with buildings and trees removed), tiles N18E072 and N19E072 | CC BY-NC-SA 4.0, non-commercial; academic use. Copernicus scored the same on rivers and lower on the coast (below) |
| 100-year 24-h rainfall | **600 mm** | IMD records, GEV fits in Jagtap (2014, Current Science 106:698): 100-year daily maximum 528 mm at Colaba (1901–2004) and 532 mm at Santacruz (1950–2004, 95% CI 276–787), × 1.13 for a running 24 h. With 2005 included, Santacruz rises to 723 mm. ERA5 gave 278 mm |
| Baseline warming | **+0.33 °C** (0.19–0.49) | Mean warming over the record years, Colaba 1901–2004 (0.25 °C) and Santacruz 1950–2004 (0.41 °C): `rain_record=imd-mumbai`, see [rainfall records](rainfall-records.md). Until 0.7 it was 0.4 °C, the mid-point of the records (about 1977) |
| Flood stage | **4 m** at 10 km², stage–area exponent 0.26 | Calibrated to JRC 100-year (below), with the exponent then in use (0.30). 0.26 is the published central value ([method sensitivity](method-sensitivity.md)) |
| Coastal 100-year level | **2.6 m** above MSL | Highest recorded level at Apollo Bandar, 5.1 m above chart datum, with MSL at 2.5 m (NIO report SP-30/2017 for MCGM, Table 3.1, from NHO charts). MHWS is 1.9 m above MSL. No published 100-year still-water level was found |
| Upstream inflow | 26 km² at most (the box takes in the hills where the rivers rise) | |
| Channel burning | OpenStreetMap drains and streams (959 lines); rivers not burned | As at Cagayan de Oro |
| Climate cases | Present day; 2050 central (SSP2-4.5, 0.2 m sea-level rise); 2100 upper (SSP2-4.5 warming, upper rain rate, 1.01 m); high-end (SSP5-8.5, 4.4 °C; 1.60 m sea-level rise) | Rain rates per °C from ARR 2024 |
| Climate models | 33 screened CMIP6 models, 4 scenarios, 2050 | As at the other sites |

Output: `out/mumbai_fabdem_080/` and `out/mumbai_copernicus_080/` from hydroplan 0.8 (not loaded into the database). Before them: `out/mumbai/`, from hydroplan 0.7, with cloudburst screening. Database run 131 holds it; loading it replaced the run before 0.7, whose outputs are kept in `out/v0.6/mumbai/`. FABDEM's heights are relative to EGM2008, which is taken as mean sea level; the local offset at Mumbai was not checked.

## Reference data

| Reference | Shows | Used for |
|---|---|---|
| **JRC GloFAS river flood hazard, 100-year depth** (≈90 m) | Modelled river flooding, including the tidal creek flats | Stage calibration; depth check |
| WRI Aqueduct coastal, 100-year, historical (≈1 km) | Modelled coastal flooding, no defences | Coastal sensitivity |
| Rasta-Radar `flood_spots.json` (90 points, 57 in the box) | Flooding spots with severity and typical depth, hand-placed, citing "BMC flood map 2023" and news reports | Point check (indicative only) |
| OpenStreetMap waterways (1,057 lines) | Rivers, nallahs, creeks | Burning; network check |
| PSMSL station 43, Mumbai (Apollo Bandar) | Monthly mean sea level 1878–2024 | Context; not used in the run |

Searched for and not found as open data: observed flood extents for 2005, 2017, 2019 or 2021 (no Copernicus EMS, UNOSAT or Sentinel Asia product covers Mumbai; the Global Flood Database's 2005 event flags 28 pixels in the box); the BMC's flooding-spot coordinates (news gives only counts, 386 to about 500); flood hazard maps from BMC, IIT Bombay or the iFLOWS-Mumbai system; and lidar (BMC holds a 20 cm DEM that isn't released). There is no UHSLC tide-gauge record for Mumbai.

## Results

### Terrain and stage

Riverine flooding against JRC 100-year, scored within 0.5 km of JRC's flooding, rainfall 600 mm, coastal level 2.6 m:

| Stage (m) | 1 | 2 | 3 | **4** | 5 | 6 | 8 |
|---|---|---|---|---|---|---|---|
| Copernicus | 0.39 | 0.48 | 0.54 | 0.58 | 0.60 | 0.61 | 0.62 |
| Copernicus + burn | 0.40 | 0.49 | 0.55 | 0.59 | 0.61 | 0.62 | 0.62 |
| FABDEM | 0.42 | 0.53 | 0.57 | 0.59 | 0.60 | 0.60 | 0.59 |
| **FABDEM + burn** | 0.44 | 0.54 | 0.58 | **0.60** | 0.60 | 0.60 | 0.59 |

- **Agreement levels off above 4 m.** Higher stages raise the hit rate but also the false alarms. JRC's 90 m map, which includes the creek flats and salt pans, can't separate 4 m from 8 m.
- **FABDEM is used** because it scores the same on rivers and better on the coast: at 4 m, coastal agreement with Aqueduct is CSI 0.31 on FABDEM against 0.22 on Copernicus. In a dense city the surface model's rooftops raise reclaimed land.
- **These sweeps were run in October 2026** with the stage exponent then in use, 0.30. The 4 m stage and FABDEM were kept; on hydroplan 0.7 the final run scores CSI 0.61 against JRC.

### Coastal level

At a 4 m stage on FABDEM with burning, coastal flooding against Aqueduct (within 2 km of its flooding):

| Coastal level (m above MSL) | 1.5 | 1.9 (MHWS) | **2.6** (record) | 3.4 | 4.0 |
|---|---|---|---|---|---|
| CSI | 0.04 | 0.10 | **0.33** | 0.45 | 0.49 |
| Hit rate / false alarms | 0.04 / 0.48 | 0.10 / 0.33 | 0.36 / 0.21 | 0.57 / 0.32 | 0.71 / 0.39 |

(The calibration sweep scores on its own prepared grid, so its 0.33 at 2.6 m differs slightly from the final run's 0.31 below.) Aqueduct prefers higher levels, but it's a 1 km grid with no defences, and its own still-water levels weren't checked. The run keeps the observed record maximum, 2.6 m. A level of 3.4 m (MHWS plus the 1.5 m maximum surge NIO modelled for the 2001 cyclone) is a plausible upper value. COAST-RP (Dullaart et al. 2021) has 100-year storm-tide levels for this coast and would settle the choice; its server didn't respond during this study.

### Scores of the final run

| Reference | Hit rate | FAR | CSI | Error bias | Run ha | Reference ha |
|---|---|---|---|---|---|---|
| JRC 100-year, riverine (within 0.5 km) | 0.83 | 0.30 | **0.61** | 2.03 | 21,357 | 18,125 |
| Aqueduct 100-year coastal (within 2 km) | 0.31 | 0.00 | 0.31 | 0.00 | 2,997 | 9,558 |

- **Channels:** OpenStreetMap waterways (490 km) have a model channel within 60 m along 75% of their length. The rivers weren't burned, so they're an independent check: the Mithi has a model channel along 82% of its length, the Dahisar 82%, the Oshiwara 91%.
- **Flooding spots** (57 inside the box): hit rate 0.35 within 30 m against 0.46 by chance, 0.61 within 100 m against 0.62. No skill. Within 250 m it's 0.89 against 0.80, a small margin on 57 points whose coordinates are about 1 km off. The coordinates are the main problem: 19 spot names that OpenStreetMap could find sit a median 1,033 m from the listed point (3 within 250 m), and even exact matches (Milan Subway, King's Circle) are 0.7–0.9 km away. The spots also aren't lower than their surroundings: on FABDEM, their elevation ranks at the 52nd percentile of land within 250 m.
- **Depths:** see "Depth check" below. The check before 0.7 (model 1.5 m shallower on median, r = 0.01) is replaced.

### Depth check

Today's river depths against JRC's 100-year depth map (`data/reference/mumbai/jrc_rp100_depth.tif`, the file the `jrc-rp100` comparison scores against), over land both flood, on the run's 30 m grid. Depths in metres; read only, from the runs on disk. On 90 m blocks, as the comparison scores, the picture is the same.

| Run (river part only) | Land both flood | Run median (quartiles) | JRC median (quartiles) | 0.5 m or more, run / JRC | Rank correlation |
|---|---|---|---|---|---|
| Copernicus, 5 m stage | 13,936 ha | 2.06 (1.52–2.81) | 3.03 (1.63–4.08) | 95% / 96% | 0.14 |
| FABDEM, 4 m stage | 14,186 ha | 1.71 (1.29–2.38) | 2.94 (1.53–4.04) | 95% / 95% | 0.11 |
| Copernicus, 4 m (October run, exponent 0.30) | 12,654 ha | 1.48 (1.08–2.12) | 3.08 (1.66–4.13) | 91% / 96% | 0.12 |
| FABDEM, 4 m (October run, exponent 0.30) | 13,902 ha | 1.53 (1.13–2.26) | 2.94 (1.53–4.05) | 93% / 95% | 0.10 |

- **River depths don't hold.** Both maps call almost all shared flooding deep. But they don't agree where: rank correlation is 0.10–0.16, and only 24–28% of cells fall in the same hazard class. The two terrains don't agree with each other either (40% in the same class).
- **The depth follows a stage the calibration can't fix.** Depth is the stage less the height above the nearest channel. That height is about 0.5 m or less for half the flooded land, so 88–92% of the river flooding is 0.5 m deep or more at either stage. From 4 m to 5 m on Copernicus, agreement with JRC's extent moves only from 0.59 to 0.61. Land 2 m deep or more goes from 28% to 53% of the shared flooding. (The 4 m run is October's, with exponent 0.30; on FABDEM that change alone moves the share from 32% to 37%.) A 30 m terrain doesn't see the nallahs' channels, so the stage stands above about street level.
- **JRC is no check on these depths.** It maps only rivers draining 500 km² or more; the largest catchment in these runs is 76–78 km². Over its 17,000 ha in the city its water surface stands a median 6.7–7.9 m above sea level, and it is deeper still than the run. At four Philippine sites the river depths also ran too deep in NOAH's shallow areas ([Cagayan de Oro](cagayan-de-oro.md)).
- **Sea depths are the level less the ground.** Where only the sea floods, depth equals 2.6 m less the filled terrain to 1 cm in 99.5% of cells on FABDEM and 96% on Copernicus. The rest are pits, where the unfilled ground is lower. Median depth there is 1.1 m on both terrains. Where both terrains flood from the sea, their depths differ by a median 0.13 m today (0.19 m in 2100). 61–64% of those cells fall in the same class. Aqueduct's 1 km map is 1.5–1.8 m deeper on median where both flood, close to the 1.4 m its preferred 4 m level adds.
- **So sea depths depend on two inputs.** The level moves every depth one for one. Spring high water, 1.9 m, would take 0.7 m off. 3.4 m, spring high water plus the surge NIO modelled for the 2001 cyclone, would add 0.8 m. The terrain decides how far the sea reaches, and so how many people. FABDEM's heights are taken as mean sea level unchecked, and no sea walls or tide duration are modelled.

### How deep the sea stands

Residents in the sea's flooding by AIDR hazard class, read from still-water depth alone ([ref S2186] Table 2). Every class is a floor: speed of water is not modelled, and fast water would put a place in a higher class. Median of the two population maps, with the smaller and larger in brackets; thousands of people. River flooding isn't classed.

| Class (depth) | Means | Today, Copernicus | Today, FABDEM | 2100 upper, Copernicus | 2100 upper, FABDEM |
|---|---|---|---|---|---|
| H1 (to 0.3 m) | generally safe | 2.9 (1.9–3.9) | 28.7 (25.2–32.2) | 11.0 (7.1–15.0) | 189.0 (148.7–229.4) |
| H2 (to 0.5 m) | unsafe for small vehicles | 1.9 (1.1–2.7) | 20.0 (15.0–25.0) | 9.5 (6.0–13.0) | 110.9 (81.5–140.3) |
| H3 (to 1.2 m) | unsafe for vehicles, children and the elderly | 5.1 (3.5–6.8) | 25.2 (18.6–31.8) | 22.0 (15.2–28.8) | 224.7 (170.0–279.3) |
| H4 (to 2 m) | unsafe for vehicles and people | 2.9 (2.5–3.2) | 10.3 (9.2–11.4) | 12.2 (8.4–16.0) | 71.7 (51.5–91.9) |
| H5 (to 4 m) | buildings vulnerable to damage | 1.8 (1.7–1.9) | 25.2 (22.9–27.6) | 7.7 (6.6–8.8) | 41.8 (36.4–47.1) |
| H6 (deeper) | buildings vulnerable to failure | 0.1 (0.0–0.2) | 0.3 (0.0–0.5) | 0.4 (0.2–0.7) | 0.3 (0.0–0.5) |
| All | | 14.7 | 109.7 | 62.9 | 638.3 |

- **The terrain matters more than the population map.** Today the sea reaches 7.5 times as many people on FABDEM as on Copernicus. FABDEM puts the ground of its 25,000 people in water 2–4 m deep at sea level (median 0 m). Copernicus, which keeps buildings, puts the same ground at a median 10 m (weighted by people), and the sea reaches a tenth of them. Quote each class as the range between the terrains.
- **The level matters as much.** At 3.4 m every depth is 0.8 m more, and more land floods; at 1.9 m, 0.7 m less.
- Made by `tools/runs/mumbai_hazard_classes.py`. It applies the function a 1.8 run uses to the 0.8 runs' coastal depth and population rasters, because a new region run would need the network. It checks that the classes add up to each run's coastal land and people. Output: `out/mumbai_hazard_classes/`.

### Climate and planning

- **Flooding by case:** present-day flooded land is 29,008 ha (41% of the site), 27,410 ha of it from the rivers and nallahs and 4,698 ha coastal (they overlap). 10,571 ha of the 23,082 ha of developed land floods today.
- **Sea level dominates the climate signal:** coastal flooding rises to 5,441 ha with 0.2 m of rise (2050), 10,737 ha with 1.01 m (2100 upper), and 14,834 ha with 1.60 m (high end).
- **Rainfall moves the extent little:** in the stress test, developed-land flooding rises from 10,571 ha today to 11,600 ha at +60% rain, and starts climbing noticeably only at about +70%, close to the high-end case (+77%). On land this flat, a 4 m stage already floods most low ground near channels, so more rain mostly deepens it.
- **Climate-model spread (2050):** developed land flooded is 10,784–11,066 ha across all models and scenarios (±1.3%).
- **Planning zones:** 37% preferred development, 41% Conserve, 7% limit disturbance (hills), 10% blue network, 4% Adapt, 2% green infrastructure. With a loosely constrained stage and no depth check, the split between Conserve (deep) and Adapt (shallow) shouldn't be read literally.

### Cloudburst screening

A later run added the [cloudburst (bluespot) screening](cloudburst.md). The storm is 208 mm in an hour, derived from the 600 mm daily value by IMD's one-third rule; the peak hour on 26 July 2005 was 190 mm. The drainage allowance is 25 mm, the drains' original design capacity.
- **Ponding:** 4,100 ha today, where about 580,000 people live. Almost all of the city's 1,153 hollows fill, and most of the water runs off to the creeks and the sea, so the ponded area barely grows with climate change.
- **Against the flooding spots:** no skill (7% within 30 m, against 7% by chance), as the spots' 1 km location errors would predict.
- **Output:** part of the 0.7 run in `out/mumbai/`; database run 131.

## Across three sites

| | Cagayan de Oro | San Diego–Tijuana | Mumbai |
|---|---|---|---|
| Setting | Wet tropical, large upland catchment | Semi-arid mesas and canyons | Flat reclaimed megacity, monsoon, large tides |
| Terrain used | Copernicus 30 m | Copernicus 50 m | FABDEM 30 m |
| Calibrated stage | 7 m | 1 m | 4 m (loosely constrained) |
| Coastal level | Placeholder | 2.5 m (CoSMoS) | 2.6 m (record at Apollo Bandar) |
| Best reference, CSI | NOAH 100-year 0.49 | FEMA 0.43 | JRC 0.61 (global, coarse) |
| Observed floods | — | 75% hit (8% chance) | no skill (spot coordinates ~1 km off) |
| Depths | too deep | realistic | disagree with JRC |

Scores are from the hydroplan 0.7 runs. The depth checks are from the earlier runs and weren't recomputed.

New lessons from Mumbai:
1. **A flat calibration curve means the reference can't constrain the stage.** Report the plateau and choose by a stated rule, here the smallest stage within 0.01 of the best.
2. **A high CSI against a coarse global map isn't local validation.** JRC's 0.61 here is the highest of the three sites but rests on a 90 m model, not observations.
3. **Check point data before scoring it.** Geocoding a sample of names showed the spot list was too coarse for 30 m cells, which explains the absent skill better than the model does.
4. **Urban waterlogging at subways and junctions** needs drain capacity, pumping and tide-locked outfalls, which this screening method doesn't represent.

## Next steps

- **BMC's flooding-spot list with coordinates** (about 500 locations), from the BMC Disaster Management Unit, is the most useful single dataset to request.
- **COAST-RP** storm-tide levels to replace the record-maximum coastal level.
- **Satellite extents:** Sentinel-1 scenes from the July 2021 or July 2024 floods could be classified for an observed extent, although radar sees little in dense streets.
- **The iFLOWS-Mumbai** outputs or the BMC 20 cm DEM, through an academic data-sharing agreement.

## Reproduce

```bash
B=72.77,18.89,73.00,19.28
uv run hydroplan region plan "$B" --detail standard --save out/mumbai_standard_plan.json
uv run python tools/fetch_reference_data.py --bbox=$B --out data/reference/mumbai --skip unosat,eosrs,uhslc,cmip6
uv run python tools/fetch_osm_waterways.py --bbox=$B --out data/local/mumbai/osm
# FABDEM tiles N18E072 and N19E072, extracted from N10E070-N20E080_FABDEM_V1-2.zip (University of Bristol)
# Flood spots: https://raw.githubusercontent.com/M0izz/Rasta-Radar/main/backend/flood_spots.json -> data/local/mumbai/spots/
FAB=(--dem data/reference/fabdem/N18E072_FABDEM_V1-2.tif --dem data/reference/fabdem/N19E072_FABDEM_V1-2.tif)
BURN=(--burn data/local/mumbai/osm/waterways.geojson --burn-where "waterway IN ('drain','stream')")
# stage sweep: run in October 2026 with stage exponent 0.30 (hydroplan 0.7 uses 0.26)
uv run hydroplan region calibrate --plan-file out/mumbai_standard_plan.json --accept-placeholders \
    --set storm_mm=600 --set coastal_level_m=2.6 --set baseline_gwl_c=0.4 "${FAB[@]}" "${BURN[@]}" \
    --reference jrc100=data/reference/mumbai/jrc_rp100_depth.tif --component riverine --stages 1,2,3,4,5,6,8 --out out/mum_cal_fab_burn
# final run on hydroplan 0.7, with population and cloudburst screening (as in tools/runs/rerun_0_7.sh)
P=data/reference/mumbai/population
uv run hydroplan region run --plan-file out/mumbai_standard_plan.json --out out/mumbai --accept-placeholders \
    --set storm_mm=600 --set coastal_level_m=2.6 --set rain_record=imd-mumbai --flood-stage-m 4 "${FAB[@]}" "${BURN[@]}" \
    --population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif \
    --informal data/local/mumbai/informal/slumClusters.geojson \
    --ensemble data/reference/cmip6_pathways.csv --ensemble-years 2050 --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 \
    --ensemble-screen 0.25 --cloudburst-mm 208 --cloudburst-hours 1 --drainage-mm 25
uv run hydroplan compare out/mumbai data/reference/mumbai/jrc_rp100_depth.tif --name jrc-rp100 --component riverine --focus-km 0.5 --cases baseline,zoning
uv run hydroplan compare out/mumbai data/reference/mumbai/aqueduct_inuncoast_historical_nosub_hist_rp0100_0.tif \
    --name aqueduct-coast-rp100 --component coastal --focus-km 2 --cases baseline
uv run hydroplan compare-points out/mumbai data/local/mumbai/spots/flood_spots.geojson --name flood-spots --label-field name
for comp in pluvial any; do
  uv run hydroplan compare-points out/mumbai data/local/mumbai/spots/flood_spots.geojson --name flood-spots-$comp --component $comp --label-field name
done
uv run hydroplan compare-network out/mumbai data/local/mumbai/osm/waterways.geojson --name osm-waterways
# hydroplan 0.8: both terrains with the same settings, and the Copernicus run's coastal flooding scored against FABDEM's
bash tools/runs/mumbai_terrains_0_8.sh
# the sea's flooding by hazard class (output format 1.8), from the 0.8 runs' rasters
uv run python tools/runs/mumbai_hazard_classes.py out/mumbai_copernicus_080 out/mumbai_fabdem_080 --out out/mumbai_hazard_classes
```
