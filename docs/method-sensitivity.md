# Method parameters and their sensitivity

Six of hydroplan's method parameters now rest on published values. Each default is the evidence's central value; a low and a high from the published range can be run one at a time as a sensitivity. The evidence is in the owner's reference library (research notes "Flood screening scenario evidence", `runoff_method.md`, December 2026). `[ref S…]` is the library's source id.

| Parameter | `AnalysisConfig` field | Low | Central | High | Units |
|---|---|---|---|---|---|
| Stage-area exponent | `stage_area_exponent` | 0.16 | **0.26** (was 0.3) | 0.36 | dimensionless |
| Green-infrastructure storage depth | `gi_storage_depth_m` | 0.30 | **0.457** (was 0.6) | 2.0 | m |
| Deep-flood threshold | `deep_flood_m` | 0.3 | **0.5** | 1.2 | m |
| Initial abstraction ratio | `ia_ratio` | – | **0.2** | – | fraction of S |
| Soil group where soils are unknown | `default_hsg` | 2 (B) | **3 (C)** | 4 (D) | group, 1–4 = A–D |
| Impervious fraction per land-cover class | none (`runoff.LANDCOVER`) | – | 0.85 / 0.65 / 0.30 | – | fraction |

The initial abstraction ratio has no range. Its alternative, 0.05 with converted curve numbers, is a different method, not a bound.

The same table is in code as `pipeline.METHOD_SCENARIOS`. To run one parameter at its low or high:

```python
from hydroplan.pipeline import with_method
cfg_low = with_method(cfg, "stage_area_exponent", "low")   # every other setting unchanged
cfg_alt = with_method(cfg, "ia_ratio", "alternative")      # Ia = 0.05 S with converted curve numbers
```

Move one parameter at a time. The lows and highs are the ends of a published range, not a joint worst case.

## Stage-area exponent

**What it does.** Each drainage cell's flood stage is `flood_stage_m × (A / stage_ref_area_km2) ^ exponent`, where A is the cell's drainage area. The exponent is the product of two published exponents: depth ~ Q^f (hydraulic geometry) and Q ~ A^θ (regional flood equations).

**Published values.**

- f = 0.40: Leopold & Maddock (1953), *The hydraulic geometry of stream channels and some physiographic implications*, USGS Professional Paper 252, the average at-a-station exponent over 20 cross sections; their downstream average is also 0.4. <https://pubs.usgs.gov/pp/0252/report.pdf> [ref S2165]
- f = 0.384 and 0.421: Eaton (2010 preprint, *Treatise on Fluvial Geomorphology*), fits to compiled downstream bankfull data. <https://blogs.ubc.ca/beaton/files/2015/02/Eaton-2010-TiFG.pdf> [ref S2171]
- θ, twelve published flood discharge–area exponents, sorted: 0.421, 0.516, 0.572, 0.599, 0.605, 0.642, 0.674, 0.708, 0.736, 0.800, 0.851, 0.855. Median 0.658.
  - West Virginia, USGS SIR 2010-5033, 1 % equations: 0.855, 0.800, 0.674. <https://pubs.usgs.gov/sir/2010/5033/pdf/sir2010-5033.pdf> [ref S2175]
  - Tennessee, USGS SIR 2024-5130, 1 % equations: 0.708, 0.736, 0.642, 0.572. <https://pubs.usgs.gov/publication/sir20245130/full> [ref S2177]
  - Arizona, USGS SIR 2014-5211, Table 9, 1 % rows: 0.599, 0.421, 0.516, 0.605. <https://pubs.usgs.gov/sir/2014/5211/downloads/sir2014-5211.pdf> [ref S2182]
  - United Kingdom, FEH QMED equation, Kjeldsen et al. (2008), Environment Agency SC050050, Table 4.5: 0.851. <https://assets.publishing.service.gov.uk/media/602e5c0f8fa8f54331b080e6/Improving_the_FEH_Statistical_Procedures_for_Flood_Frequency_Estimation_Technical_Report.pdf> [ref S2179]

**Low / central / high.**

| Case | f | θ | f × θ |
|---|---|---|---|
| Low | 0.384 (Eaton) | 0.421 (Arizona, Colorado Plateau) | 0.162 → **0.16** |
| Central | 0.40 (Leopold & Maddock) | 0.658 (median of the twelve) | 0.263 → **0.26** |
| High | 0.421 (Eaton) | 0.855 (West Virginia, Eastern Panhandle) | 0.360 → **0.36** |

The old 0.3 came from 0.4 × 0.75; the 0.75 had no source.

**Caveats.** The UK value is for the median annual flood (about a 2-year flood), not the 1 % flood; the eleven US values alone have a median of 0.642, which also gives 0.26. Five of the US exponents (three in Tennessee, two in Arizona) come from equations with a second variable held fixed. Leopold & Maddock's averages lean toward semiarid rivers, and Eaton's fits are at bankfull flow. Where a USGS StreamStats region covers a site, its own 1 % equation gives θ directly.

**What it changes.** Riverine flooding only: stage, `riverine_flooded_ha`, `flooded_land_ha`, `deep_flooded_ha`, the people counts, and the Conserve and Adapt zones. Coastal flooding is unaffected. A lower exponent raises the stage of streams smaller than the reference area and lowers it on larger ones. At the default 10 km² reference area, the stage at 1 km² and 100 km² is 0.69 and 1.45 at the low, 0.55 and 1.82 at the central, and 0.44 and 2.29 at the high value (0.50 and 2.00 at the old 0.3).

## Green-infrastructure storage depth

**What it does.** Each basin's green-infrastructure footprint is its detention volume divided by this depth (`gi_footprint_central_ha`, `gi_footprint_upper_ha`). The Minnesota manual sizes bioretention the same way, area = volume / ponded depth.

**Published values.**

- Central 0.457 m: the Minnesota Stormwater Manual caps bioretention ponding at 18 inches whatever the soil's infiltration rate (18 in = 0.4572 m). This is the deepest bioretention storage a manual allows. Its limits for a 48-hour drawdown run from 18 in on group A soils down to 9.6 in on group C. *Design criteria for bioretention*, <https://stormwater.pca.state.mn.us/index.php/Design_criteria_for_bioretention> [ref S2195]
- Low 0.30 m: United Utilities, *S104 SuDS guidance document: bio-retention* (v1, October 2022): surface storage normally at most 150–300 mm, citing CIRIA C753 chapter 18. 0.30 m is the top of that range. <https://cumbria.unitedutilities.com/globalassets/documents/builders--developers-docs/s104-suds-guidance-document-bio-retention.v1.pdf> [ref S2197]. CIRIA C753 itself could not be read.
- High 2.0 m: Buckinghamshire Council, *Design standards for SuDS components*: in ponds, wetlands, infiltration and detention basins, water should not normally exceed 2 m deep in the most extreme design event. <https://www.buckinghamshire.gov.uk/environment/flooding-and-flood-risk-management/submitting-a-surface-water-drainage-strategy-guidance/flooding-guidance-for-developers/design-standards-for-suds-components> [ref S2198]

No source gives the old 0.6 m. Storage in the filter medium's pore space is left out: no readable source for media porosity was found.

**What it changes.** Only the footprints; detention volumes are unchanged. The footprint scales with 1 / depth:

| Depth | Footprint vs the old 0.6 m | Footprint vs the new 0.457 m |
|---|---|---|
| 0.30 m (low) | 2.00× | 1.52× |
| **0.457 m (central)** | **1.31×** (0.6 / 0.457) | 1 |
| 2.0 m (high) | 0.30× | 0.23× |

So at the new default every reported GI footprint is **1.31 times** what it was at 0.6 m. In the demo, the total central footprint goes from about 4.0 ha to 5.2 ha, and the upper one from 13.3 ha to 17.4 ha.

## Deep-flood threshold

**What it does.** Land flooded at least this deep counts as deep: it goes to the Conserve zone rather than Adapt, and into `deep_flooded_ha` and `people_deep`.

**Published values.** Australian Institute for Disaster Resilience, *Guideline 7-3: Flood Hazard* (2017, second edition), Table 2, limiting still-water depths of the hazard classes. <https://knowledge.aidr.org.au/media/3518/adr-guideline-7-3.pdf> [ref S2186]

| Case | Depth | AIDR class |
|---|---|---|
| Low | 0.3 m | H1 limit: above it, no longer generally safe for vehicles, people and buildings |
| **Central** | **0.5 m** | H2 limit: unsafe for small vehicles (the value is unchanged, now with a source) |
| High | 1.2 m | H3 limit: unsafe for vehicles, children and the elderly |

Other sources put danger near the low value: the US National Weather Service says 12 inches (0.30 m) of rushing water carries away most cars ([Turn Around Don't Drown](https://www.weather.gov/safety/flood-turn-around-dont-drown), [ref S2193]), and the UK FD2320 guidance treats still water deeper than 0.25 m as danger to some ([EA and HR Wallingford supplementary note](https://n-somerset.gov.uk/sites/default/files/2024-08/CD%20K10%20Supplementary%20Note%20on%20Flood%20Hazard%20Ratings.pdf), [ref S2191]).

**Caveat.** These limits are for still or slow water. AIDR also limits depth × velocity (0.3 m²/s for H1, 0.6 for H2 and H3), so in fast water each threshold is lower. hydroplan has no velocity and can only use the still-water limits.

**What it changes.** `deep_flooded_ha`, `people_deep`, the split of flooded land between the Conserve and Adapt zones, and the master-plan conflict figures that use those zones. Flood extents do not change.

## Initial abstraction ratio

**What it does.** The curve-number method's initial abstraction, Ia = ratio × S.

**Published values.**

- 0.2 (central): NRCS TR-55, *Urban Hydrology for Small Watersheds* (2nd ed., 1986), equation 2-2, <https://ponce.sdsu.edu/tr55.pdf> [ref S2117]; and NRCS NEH Part 630 Chapter 10 (July 2004, the edition served today), equation 10-10, <https://directives.nrcs.usda.gov/sites/default/files2/1712930608/7300.pdf> [ref S2121]. Both say their curve numbers were built on 0.2 S, and that any other ratio needs a new set of curve numbers.
- 0.05 (alternative): Hawkins, Jiang, Woodward, Hjelmfelt and Van Mullem (2002 conference manuscript), *Runoff curve number method: examination of the initial abstraction ratio*, fitted 307 watersheds and plots and found a ratio near 0.05 fits better. <https://ponce.sdsu.edu/hawkins_initial_abstraction.pdf> [ref S2152]. The ASCE 2003 version (Woodward et al.) could be read only as a catalogue record [ref S2162]. No NRCS document adopting 0.05 was found.

**The conversion.** 0.05 is valid only with curve numbers converted by Hawkins et al.'s equation 9:

    CN0.05 = 100 / (1.879 × (100 / CN0.20 − 1) ^ 1.15 + 1)

Their Table 4 gives 90 → 86.95, 80 → 72.39 and 70 → 58.51 (the equation as printed gives 86.94, 72.38 and 58.51). `runoff.scs_runoff_depth` applies the conversion itself when the ratio is 0.05 (`runoff.cn_for_ia_ratio`). Any ratio other than 0.2 or 0.05 raises `ValueError`, because no published conversion exists for it. Never use 0.05 with unconverted TR-55 curve numbers: on forest in group C at 100 mm, that gives 44.0 mm of runoff against 30.5 mm converted and 32.7 mm at 0.2.

**What it changes.** Runoff depth and volume, so detention, GI footprints, the riverine stage (through each cell's scenario-to-baseline runoff ratio) and cloudburst ponding. At the default 100 mm storm on group C, the converted 0.05 case gives 1–7 % less runoff than 0.2; it gives more for small storms and low curve numbers.

## Soil group where soils are unknown

**What it does.** Cells with no soils raster, or with no valid group, get this group (`AnalysisConfig.default_hsg`, used by `runoff.curve_number`).

**Published values.** No NRCS or other agency rule sets a default group. TR-55 says to identify soils from a soil survey report [ref S2117]; NEH 630 Chapter 7 says that where the data are missing, the group is found by observing the soil in the field (<https://directives.nrcs.usda.gov/sites/default/files2/1712930597/11905.pdf>, [ref S2122]). In the global HYSOGs250m map (Ross et al. 2018, *Scientific Data*, <https://pmc.ncbi.nlm.nih.gov/articles/PMC5952866/>, [ref S2133]; data at <https://daac.ornl.gov/SOILS/guides/Global_Hydrologic_Soil_Group.html>, [ref S2135]), group C is the most common: 57.4 % of the area, then B 12.2 %, D 10.1 % and A 3.0 %, with the rest in dual groups.

**Low / central / high.** B / **C** / D. C is the most common group, not an agency default. The B and D bracket is a choice: no published guidance says to run several groups.

**What it changes.** Runoff on cells without soil data, mostly on pervious land. At 100 mm with Ia = 0.2 S, developed low intensity gives 36.0 / 52.5 / 63.2 mm for B / C / D, forest 12.8 / 32.7 / 44.8 mm, and developed high intensity 77.6 / 82.9 / 85.6 mm. Through runoff it moves detention, GI footprints and, through the runoff ratio, the riverine stage.

**Region runs.** `hydroplan region` fills missing soils with its own setting (`default_hsg` in `region/defaults.py`, applied in `region/runner.py`) before the analysis sees them. In a region run, that setting decides the group and `AnalysisConfig.default_hsg` has no effect.

## Impervious fraction per land-cover class

**Published values.** The three developed classes match NRCS TR-55 Table 2-2a's average percent impervious, row for row with their curve numbers [ref S2117]:

| Class | Fraction | TR-55 Table 2-2a row |
|---|---|---|
| Developed, high intensity | 0.85 | Commercial and business, 85 % |
| Developed, medium intensity | 0.65 | Residential, 1/8 acre or less (town houses), 65 % |
| Developed, low intensity | 0.30 | Residential, 1/3 acre, 30 % |

The open-space fraction 0.10 and barren 0.05 have no source. The wetland curve number, 98, is TR-55's value for paved parking lots, roofs and driveways; TR-55 has no wetland row.

**What it changes.** Only the reported basin imperviousness (`impervious_existing_pct`, `impervious_plan_pct`). Runoff uses the curve numbers, not these fractions, so this parameter has no sensitivity case.
