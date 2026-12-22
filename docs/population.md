# People in the flood extent

How hydroplan counts the residents living where its flood maps reach, and why the numbers need care. Written in October 2026, with Chicago added in November and the study figures updated to hydroplan 0.7 in December.

**In short.** For each climate case the run reports how many residents live inside the modelled 100-year flood extent. Several open population maps are used, and the headline is their median with the low–high range beside it. This is **exposure, not displacement**: it counts people whose homes lie in the flood extent, not people who will be forced to move. Gridded population maps **undercount informal and very dense settlements**, which often sit in the most flood-prone places, so the numbers are a floor. Each run therefore also reports how many exposed residents live in very dense areas, and what exposure would be if those areas were undercounted as badly as field studies have found.

## What is counted

| Field (`cases.csv`) | Meaning |
|---|---|
| `people_total` | Residents in the site |
| `people_flooded` | Residents in the flood extent: the **median** across population maps |
| `people_flooded_low`, `people_flooded_high` | The smallest and largest of the maps |
| `people_riverine`, `people_coastal` | Residents in river and sea flooding (they overlap where both reach) |
| `people_coastal_and_riverine` | Residents in both river and sea flooding: the overlap. With one map, riverine + coastal − this = flooded; the medians across maps need not add up exactly. Since format 1.7 |
| `people_deep` | Residents in water at least 0.5 m deep. **Indicative only**: depths aren't validated and run too deep at the Philippine sites |
| `people_dense_flooded` | Flooded residents in very dense areas (below) |

The stress test and every climate-model member also carry `people_flooded`. `summary.json` has a `population` section with each map's totals, residents by planning zone, the very dense share, the sensitivity band and, where a settlement map was given, the informal-settlement results. The run's report has a "People in the flood extent" section, and each map is written as a `population_<product>` raster.

## The population maps

| Product | Year | Pixel | How it places people | Licence |
|---|---|---|---|---|
| **GHS-POP R2023A** (European Commission JRC) | 2020 | 3″ (~90 m) | Census counts spread over built-up volume mapped from satellite imagery | CC BY 4.0 |
| **HRSL** (Meta and CIESIN, Columbia University) | 2015–2020, by tile | 1″ (~30 m) | Census counts spread evenly over buildings detected in 2016 imagery | CC BY 4.0 |
| **WorldPop Global2 R2025A**, constrained (University of Southampton) | 2025 | 3″ (~90 m) | Census counts modelled with machine learning onto mapped settlement only; adjusted to UN national totals. An alpha release | CC BY 4.0 |

`tools/fetch_population.py` fetches all three for a box. GHS-POP and HRSL are read remotely, reading only the window that's needed. WorldPop's server doesn't allow that, so its whole country file is downloaded once and cached. WorldPop wasn't used for San Diego–Tijuana, where it would need the 1.5 GB US file and the Mexican one, or for Mumbai, where the 778 MB India file failed to download three times; those two sites have a range across two maps instead of three.

LandScan was left out: it measures where people are over a 24-hour day, not where they live, and its download needs registration.

**Resampling.** Each map's counts are turned into a density, resampled onto the 30 m analysis grid, multiplied back by the cell area, and rescaled so the grid holds exactly the people of the source pixels it covers. People in a pixel that straddles a river bank are spread across both sides, so some residents of riverside settlements land on the channel cells, which is where many of them live.

## Very dense areas

A cell counts as very dense when the ~90 m block around it holds at least **30,000 residents per km²** on that map. The block rather than the single 30 m cell is used because single cells of a resampled map are noisy. For scale, Metro Manila as a whole averages about 22,000 per km², and community counts in Malabon's informal settlements have a median of about 184,000 per km².

## Why the maps undercount informal settlements

- **The evidence.** Thomson et al. (2021, *Urban Science* 5:48, doi:10.3390/urbansci5020048) compared nine gridded products with community counts of slum residents by Slum Dwellers International (SDI) in Lagos, Port Harcourt and Nairobi. Every product heavily underestimated: the best, HRSL, captured only 39% of slum residents.
- **The same field data includes two of our cities.** Using the authors' published settlement table, the ratio of gridded population to the community count is:

  | City | Settlements | GHS-POP | WorldPop (constrained) | HRSL |
  |---|---|---|---|---|
  | Malabon, Metro Manila | 19 | 0.45 | 0.21 | 0.41 |
  | Davao | 22 | 0.70 | 0.71 | 0.82 |
  | All 12 cities in the study (median per settlement) | 406 | 0.35 | 0.41 | 0.49 |

  So in Malabon's mapped settlements the maps show a fifth to under half of the people the communities counted; in Davao's, about three quarters. (Ratios from the 2025 preprint's data, Thomson, Mahmoud et al., recomputed for this study.)
- **Why it happens.** These products are "top-down": they start from census counts for administrative areas and share them out. Density inside an area is capped by the area's average, built-up detection misses tightly packed roofs, and the census itself undercounts informal residents.
- **National counts are uncertain too:**
  - **Philippines:** the Philippine Statistics Authority publishes no count of informal settler families below the municipal level. Estimates for Metro Manila range from about 104,000 families in danger zones to 556,000 families, about 2.8 million people *(reported)*.
  - **India:** the 2011 Census counted 65.5 million slum residents against an expert committee's projection of 93 million, partly because only "notified" slums are counted in full *(reported)*.
- **It isn't one-directional.** In Brazil, WorldPop was within 6% overall across 1,703 deprived areas (de Mattos et al. 2020). In Sweden, gridded products *over*estimated flood exposure by 10–35%, because they spread people into empty land next to rivers (Karagiorgos et al. 2024, *Scientific Reports* 14:20410). Across 18 countries the choice of product changed flood exposure by up to 60% (Smith et al. 2019, *Nature Communications* 10:1814). That is why the studies report a range across products rather than one number.

## The sensitivity band

Each run reports what exposure would be if very dense areas held **2 to 3 times** what the maps show. The range is the inverse of the median ratios above, 0.35–0.49. The extra residents are added to the very dense cells only, never city-wide, because the maps are constrained to census or UN totals, so a city-wide uplift would double-count. Read the band as a "what if", not an estimate. For Metro Manila the Malabon ratios support the upper end; for Davao a smaller uplift fits.

## Informal-settlement maps

Where an open map of informal settlements exists, `--informal PATH[:FIELD]` adds:
- the flooded area of the settlements;
- the residents the population maps put in their flooded part;
- with a community count field, the community's own count, shared out over the flooded share of each settlement.

| Site | Map | Population | Licence |
|---|---|---|---|
| Metro Manila (Malabon only) | SDI KnowYourCity, 19 settlements, profiled 2017 | Community counts | No licence stated; used for research with attribution, not packaged |
| Davao City | SDI KnowYourCity, 22 settlements, profiled 2018–2019 | Community counts | As above |
| Mumbai | DataMeet slum clusters, 2,542 polygons digitised from the Slum Rehabilitation Authority map | None | CC BY-SA 2.5 India |

These maps cover only a fraction of each city's informal settlements: 19 of Malabon's, none elsewhere in Manila. Cebu, Cagayan de Oro and San Diego–Tijuana have no open map.

## Results for the seven studies

Residents in each run's present-day 100-year flood extent, as the median across the population maps with their range, and in the 2100 upper case. The last two columns are the share of 2100 exposure in very dense areas, and today's exposure if those areas held 2–3 times what the maps show.

Figures are from the hydroplan 0.7 reruns of December 2026; against the earlier runs, exposure today moved by −4.1% to +6.4% across the nine sites studied, seven of them published here.

| Site | Maps | Residents in the site | Exposed today | Range | Exposed, 2100 upper | In very dense areas | If dense areas are 2–3× |
|---|---|---|---|---|---|---|---|
| Metro Manila | 3 | 16.97 M | **8.78 M** (52%) | 8.73–9.74 M | 9.44 M | 59% | 13.9–19.1 M |
| Mumbai | 2 | 16.86 M | **7.07 M** (42%) | 6.96–7.17 M | 7.69 M | 90% | 13.4–19.8 M |
| Cebu City | 3 | 2.73 M | **904,000** (33%) | 867,000–1.03 M | 1.00 M | 34% | 1.21–1.52 M |
| Davao City | 3 | 1.69 M | **661,000** (39%) | 625,000–690,000 | 709,000 | 27% | 836,000–1.01 M |
| Cagayan de Oro | 3 | 875,000 | **416,000** (48%) | 407,000–444,000 | 441,000 | 16% | 483,000–550,000 |
| San Diego–Tijuana | 2 | 3.61 M | **94,900** (3%) | 94,800–95,100 | 122,000 | 1% | 96,200–97,400 |
| Chicago | 2 | 3.65 M | **781,000** (21%) | 746,000–815,000 | 840,000 | 1% | 790,000–799,000 |

Each site is a study box, not a city boundary: Metro Manila's box takes in parts of Bulacan, Rizal and Cavite, and Cebu's covers Mandaue, Lapu-Lapu and Talisay.

**Checks.**
- **Against the national hazard map.** Counting residents inside Project NOAH's own 100-year flood map, with the same population maps, gives a figure independent of this study's flood model:

  | Site | Screening's own extent | NOAH's map | Difference |
  |---|---|---|---|
  | Metro Manila | 8.78 M | 7.70 M | screening +14% |
  | Cebu City | 904,000 | 789,000 | screening +15% |
  | Davao City | 661,000 | 673,000 | screening −2% |
  | Cagayan de Oro | 416,000 | 496,000 | screening −16% |

  The two agree to within a fifth at every Philippine site. NOAH's counts don't depend on the screening run and weren't recomputed for 0.7.
- **Against community counts.** In Malabon, all 19 profiled settlements (28.6 ha) lie in the 100-year flood extent. Their own counts total 41,277 residents; the population maps put 12,188 there, a ratio of 3.4. In Davao, 46 of the 76.5 ha of profiled settlements flood today; the communities count 11,361 residents in the flooded part, the maps 5,196. Across all 22 Davao settlements the ratio is 1.6. Both match the literature's range for these cities and support the 2–3× band: the upper end for Manila, the lower for Davao.
- **Mumbai's slum clusters.** 1,429 of the 3,323 ha of mapped slum clusters (43%) flood today. The population maps put only 2.03 million people in all the clusters; the 2011 Census counted 5.2 million slum residents in Greater Mumbai *(reported)*, so here too the maps fall far short where people are most crowded.

**How to read these.**
- **Manila, Mumbai and Cebu** have the largest numbers and the most uncertainty. Most of the people exposed live in very dense areas, where the maps are weakest, and the screening ignores the pumps, floodgates and drains that protect much of these cities.
- **Chicago's** figure counts people on low ground that the river method floods but FEMA doesn't, because it drains only through sewers. Read it as exposure to ponding and sewer flooding, not to river flooding.
- **San Diego–Tijuana** exposes few people because its flooding is confined to narrow canyons and the Tijuana River valley.

## Exposure is not displacement

- **Exposed people may stay dry or stay put.** Being inside the modelled flood extent doesn't mean being flooded out. The extent ignores dikes, pumps and drains, and homes may be raised or have upper floors.
- **Displaced people may never have been exposed.** Pre-emptive evacuations move people from outside the flood extent too. IDMC's counts are of movements, not residents, and are rarely available for a single city. Each study page's Displacement tab sets out what IDMC has recorded.
- **Depth matters.** Being at risk of losing a home depends on depth and duration, building type, warning and a household's means. The depth column is indicative only.

## Local knowledge

The maps are a starting point for discussion with people who live in these places, not a replacement for it. Community counts can be added as a settlement map with `--informal`, and the run reports them beside the gridded figures. Corrections are especially useful in three forms:
- settlements missing from the maps;
- flood marks and depths from past events;
- where defences or pumps change who actually floods.

## Reproduce

```bash
uv run python tools/fetch_population.py --bbox=120.90,14.34,121.14,14.79 --iso PHL --out data/reference/manila/population
P=data/reference/manila/population
uv run hydroplan region run ... --population ghs_pop_2020=$P/ghs_pop_2020.tif --population hrsl=$P/hrsl.tif \
    --population worldpop_2025=$P/worldpop_2025.tif \
    --informal data/local/manila/informal/raw/x/kyc_cln_data_Malabon_Philippines.shp:pop
```

The commands for the studies other than Chicago are in `tools/runs/rerun_with_population.sh`, which skips sites that already have results. The hydroplan 0.7 runs of all seven, whose figures are given above, are in `tools/runs/rerun_0_7.sh`.
