# Flood screening in seven cities: an overview

A non-technical summary of the hydroplan studies of Cagayan de Oro (Philippines), San Diego–Tijuana (USA and Mexico), Mumbai (India), a Philippine urban suite of Metro Manila, Cebu City and Davao City, and Chicago (USA), carried out in October and November 2026 as academic work for students. The technical write-ups are in the site pages listed at the end; key terms are defined in the [glossary](glossary.md), and the climate science is summarised in [climate-models.md](climate-models.md).

**Update (hydroplan 0.7, December 2026).** All the studies were rerun after an audit of every climate and method number. The rain rates per °C are now Australian Rainfall and Runoff 2024's published values; each rainfall record carries the warming of its own years, with a range; the high-end case is SSP5-8.5 (4.4 °C, 1.60 m of sea-level rise by 2100) instead of +4 °C with 2 m; and the river flood height scales with drainage area by a published exponent (0.26, was 0.30). Studies including San Diego–Tijuana and Cagayan de Oro had used a baseline meant for another rainfall record, which understated their climate uplift; the affected studies' 2100 runoff increases are now 8–20 points higher. Matches against the reference maps held: every best score below moved by 0.01 or less. The figures below are from the 0.7 runs; [CHANGELOG](../CHANGELOG.md) and [rainfall-records.md](rainfall-records.md) give the detail.

## Introduction

Floods cause more damage than any other natural hazard, and climate change is making both heavy rain and high seas more frequent. Cities need to know where flooding is likely today and how that will change, so they can decide where to build, what to protect, and how big to make drains and storage.

Detailed flood studies answer those questions well, but they are slow and expensive and need local data many cities don't have. **Screening** asks a simpler question: using only free global data, can we map where flooding is likely, show how climate change shifts it, and know how far to trust the answer?

These seven studies test that question in very different places: a tropical river city hit by a deadly storm, a dry cross-border coast, and a flat, densely built megacity with large tides. The last three form a suite in one country, the Philippines, where the same national data (PAGASA rainfall records and Project NOAH flood maps) lets the method be compared across a sinking capital region on a bay, a narrow coastal city under steep hills, and a city on a large river south of the main typhoon belt. Chicago, last, tests the method where floods come mostly from sewers rather than rivers.

## Methods

Each study follows the same steps.

1. **Terrain.** Start from a map of ground heights (a DEM). The default is the free 30 m Copernicus model. Where better data was available, the studies used a version with buildings and trees removed (FABDEM).
2. **Where water goes.** Trace which way water runs downhill from every point, to find the channels and how much land drains into each.
3. **How much water.** Take the 100-year, 24-hour rainstorm for the site and estimate how much of it runs off, given soils and how built-up the land is.
4. **River flooding.** For every point, measure its height above the nearest channel. Points below the river's flood height flood, and bigger rivers rise higher. This method is called HAND.
5. **Coastal flooding.** Flood every low point connected to the sea that lies below the 100-year coastal water level (a "bathtub" model).
6. **Climate cases.** Repeat for 2050 and 2100 using global warming levels: heavier rain (8% more per °C of warming for a 24-hour storm in the central case, from Australian Rainfall and Runoff 2024), counted from the warming already in the site's rainfall record, and IPCC sea-level rise. A high-end case uses SSP5-8.5's end-of-century warming (4.4 °C) and its low-confidence 83rd-percentile sea level (1.60 m by 2100). For 2050, the paths of 33 climate models show the range.
7. **Check against independent maps.** Compare results with official flood maps (FEMA, Project NOAH), global flood maps (JRC, Aqueduct), satellite images of real floods, and records of where floods happened. The main score, the critical success index (CSI), measures how much the two maps overlap.
8. **Calibrate.** One setting, the river's flood height, is adjusted at each site to best match a local reference map. A second reference not used for that adjustment checks the result.
9. **Planning zones.** Turn the results into six land categories, from keep-free-for-water to preferred for development.

## Results

| Site | Setting | Best match to an official map (CSI) | Real floods located | Climate change by 2100 (upper case: +2.9 °C, 1 m sea-level rise) |
|---|---|---|---|---|
| Cagayan de Oro | Large upland river basin reaching the sea | 0.49 (Project NOAH 100-year map) | not tested | By 2100: runoff +52%, river flooding +7%; little low coast |
| San Diego–Tijuana | Semi-arid canyons and mesas | 0.43 (FEMA flood zones, US side) | 75% of 2024 flood high-water marks, against 8% by chance | By 2100: runoff +68%, river flooding +18%, coastal flooding nearly doubles |
| Mumbai | Flat reclaimed city, monsoon, large tides | 0.61 (JRC global map only) | no usable records | By 2100: coastal flooding more than doubles, river flooding +6% |
| Metro Manila | Low, sinking capital region between a bay and a lake | 0.51 (Project NOAH 100-year map) | 56% of flooding seen by satellite in August 2026, against 50% by chance | By 2100: runoff +43%, river flooding +7%, coastal flooding more than triples |
| Cebu City | Narrow coastal plain under steep hills | 0.34 (Project NOAH 100-year map) | 45% of flooding seen by satellite after Typhoon Tino, against 18% by chance | By 2100: runoff +49%, river flooding +9%, coastal flooding nearly quadruples |
| Davao City | Large river reaching a sheltered gulf | 0.36 (Project NOAH 100-year map) | not tested | By 2100: runoff +54%, river flooding +8%; little low coast |
| Chicago | Flat sewered city on an old lake bed | 0.10 (FEMA flood zones) | 38% of July 2023 basement-flood reports, against 17% by chance | By 2100: runoff +33%, flooding +9%; no sea coast |

Highlights:
- **Cagayan de Oro:** flood extents matched Project NOAH's maps well, but modelled depths were 1.5–2 m too deep.
- **San Diego–Tijuana:** the best-validated site. Modelled depths at the 2024 flood's high-water marks were within half a metre for 70% of points.
- **Mumbai:** the least validated. Street-level waterlogging at underpasses and junctions, Mumbai's chronic problem, is below what this method can see.
- **Metro Manila:** half of the developed land lies in the 100-year flood extent, matching Project NOAH's map well. The coastal level, taken from the tide-gauge record, is the same level a global coastal model prefers. Sinking ground, not yet in the model, is the region's fastest-moving risk.
- **Cebu City:** satellite images after Typhoon Tino confirmed the flooded areas better than chance, but the coastal level rests on a rough estimate, and a global model suggests it could be twice as high.
- **Chicago:** the river method stops working here. It floods about four times FEMA's area, much of it in low hollows that drain only through sewers, yet those hollows are where basements flooded in July 2023. A cloudburst (bluespot) analysis would suit the city better.
- **Davao City:** the study found and fixed an error in the method, where a river running at sea level was counted twice. NOAH's and JRC's maps disagree on the best flood height, so the result is a compromise.

**People in the flood extent.** Counted from three open population maps, about 8.8 million residents of the Metro Manila box live inside today's modelled 100-year flood extent, along with 7.1 million in Greater Mumbai, 900,000 in Metro Cebu, 660,000 in Davao, 420,000 in Cagayan de Oro, 95,000 around San Diego–Tijuana and 780,000 in Chicago (mostly on low ground prone to sewer flooding). These count **exposure**: people whose homes the flood map reaches. They don't count displacement, and they ignore defences and pumps. The population maps undercount informal and very dense settlements: in Malabon, residents' own counts were 3.4 times the maps' figure. The study pages show a range for each city, and what exposure would be if very dense areas held two to three times as many people. See [population.md](population.md).

## Discussion

**What worked.** With free global data and one calibrated setting per site, the screening reproduced official 100-year flood extents with a CSI of about 0.4–0.5 at three sites, and 0.34–0.36 at Cebu and Davao. At San Diego and Cebu it located real floods far better than chance; at Manila, only slightly better. Rivers and channels in the model follow the mapped ones closely at every site.

**What didn't.**
- **Depths are unreliable** except at San Diego (too deep at all four Philippine sites), so the maps say *where* rather than *how deep*.
- **Small-scale flooding** in streets, underpasses and drains depends on pipes and pumps the model doesn't know about.
- **Wave run-up** on steep coasts needs a different method.
- **The flood height varies five-fold between sites** (1 m in dry San Diego to 7 m at Cagayan de Oro), so the method can't be applied anywhere without local calibration.

**What the climate cases show.**
- At every coastal site, **sea-level rise** changes the flooded area the most, and it's also the most certain projection.
- **Heavier rain** mostly increases the volume of water to manage, and so the storage needed, rather than the area that floods.
- Across climate models, the **year** a warming level arrives varies by decades. Planning to a warming level, not a date, is more robust.

**Lessons for anyone using the method.**
1. Calibrate at each site against a local map, and check against a second one.
2. Use bare-earth terrain wherever possible, essential on steep islands and in dense cities.
3. Set the coastal level from local tide records or official flood elevations before calibrating the river.
4. Check observation data (such as the positions of reported flood spots) before scoring against it.
5. Treat a high score against a coarse global map as consistency, not proof.

**Limits.** These are screening results for teaching and early planning. They don't replace engineering flood studies, and they shouldn't be used to decide individual properties or insurance.

## The studies in detail

- [Cagayan de Oro](cagayan-de-oro.md)
- [San Diego–Tijuana](san-diego-tijuana.md)
- [Mumbai](mumbai.md)
- [Metro Manila](metro-manila.md)
- [Cebu City](cebu-city.md)
- [Davao City](davao-city.md)
- [Chicago](chicago.md)
- [GIS handoff packages](handoff.md)
