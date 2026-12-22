# Climate models: where the science stands

A general-audience primer on the climate science behind the hydroplan studies: what climate models are, what they agree on, where they disagree, and how the studies turn their projections into flood cases. Written in October 2026; the climate values were updated in December 2026. Facts are from the IPCC Sixth Assessment Report (AR6, 2021–2023) unless noted. The sources are listed at the end, each with its id in the owner's reference library.

## What a climate model is

A climate model is a computer program that simulates the atmosphere, oceans, land surface and sea ice together. It divides the planet into a three-dimensional grid, typically 50–250 km across, and steps the equations of physics forward in time: how air and water move, how sunlight and heat radiation pass through the atmosphere, how water evaporates, condenses and falls as rain. Processes smaller than a grid cell, such as individual clouds and thunderstorms, are represented by simplified rules called parameterisations. These are the largest source of difference between models.

Models are tested by how well they reproduce the past: the seasons, the global temperature record since the 1800s, the cooling after large volcanic eruptions, and past climates such as the last ice age. They are not fitted to the temperature record the way a statistical model would be.

## How models are compared: CMIP

Around 50 modelling centres worldwide run the same set of experiments under the **Coupled Model Intercomparison Project (CMIP)**, so their results can be compared like for like. Each phase feeds an IPCC assessment:

- **CMIP5** (around 2011–2013) fed the Fifth Assessment Report (AR5, 2013–2014).
- **CMIP6** (around 2016–2021) fed AR6. It is the generation these studies use.
- **CMIP7** is in preparation, with a first set of experiments planned to inform the Seventh Assessment cycle (AR7), whose reports are expected later this decade.

## Scenarios: SSPs

Models need a story of future emissions. AR6 uses **Shared Socioeconomic Pathways (SSPs)**. Each name pairs a storyline about society (SSP1 to SSP5) with the climate forcing reached by 2100 (in W/m²). The four used in these studies:

| Scenario | Emissions | Best-estimate warming, 2081–2100 | Very likely range |
|---|---|---|---|
| SSP1-2.6 | Low: net zero CO₂ after 2050 | 1.8 °C | 1.3–2.4 °C |
| SSP2-4.5 | Intermediate: roughly current policies | 2.7 °C | 2.1–3.5 °C |
| SSP3-7.0 | High: rivalry, slow decarbonisation | 3.6 °C | 2.8–4.6 °C |
| SSP5-8.5 | Very high: fossil-fuelled growth | 4.4 °C | 3.3–5.7 °C |

Warming is relative to 1850–1900, from IPCC AR6 WG1 Table SPM.1 ([AR6 WG1 Summary for Policymakers](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf) [ref S2120]). Its ranges are *very likely* ranges (5th–95th percentile). Policy assessments since AR6 generally place current policies between SSP2-4.5 and SSP3-7.0 by 2100; SSP5-8.5 is now widely seen as unlikely, but it remains useful as a high-end test. Australian Rainfall and Runoff uses it that way, "to notionally represent a plausible upper bound on the projected climate impacts" ([ARR v4.2 Book 1](https://www.arr-software.org/pdfs/ARR_190514_Book1_V4.2.pdf) [ref S2144]).

## Where we are now

- The world was about **1.1 °C** warmer in 2011–2020 than in 1850–1900 (AR6), and long-term warming reached about **1.4 °C** by 2025. Human-induced warming was 1.37 °C in 2025 (Forster et al. 2026, *Indicators of Global Climate Change 2025*, ESSD 18, 3889: [IGCC 2025](https://essd.copernicus.org/articles/18/3889/2026/) [ref S2102]; [data file](https://raw.githubusercontent.com/ClimateIndicator/data/v2026.06.02/data/anthropogenic_warming/Assessment-Update-2025_GMST_headlines.csv) [ref S2109]). The Copernicus Climate Change Service's three long-term estimates are 1.38, 1.41 and 1.38 °C ([C3S Global Climate Highlights 2025](https://climate.copernicus.eu/sites/default/files/custom-uploads/GCH-2025/GCH2025-full-report.pdf) [ref S2107]). hydroplan places *today* at **1.38 °C in 2025**, the middle of these. One year's observed temperature is noisier than the long-term level: IGCC's observed 2025 is 1.39 °C, after 1.51 °C in 2024.
- 2024 was the first calendar year above 1.5 °C. The Paris Agreement's 1.5 °C refers to a 20-year average, which AR6 expected to be crossed in the early 2030s in all scenarios.
- Warming is close to proportional to total CO₂ emitted, so it stops rising only when emissions reach net zero.

## What models agree on, and what they don't

**Agree:** the world warms with emissions; land warms faster than the ocean; heavy rainfall gets heavier almost everywhere; sea level keeps rising for centuries.

**Disagree:**
- **How much warming per tonne of CO₂.** This is the climate sensitivity: the eventual warming from doubling CO₂. AR6 assessed it as *likely* 2.5–4 °C, best estimate 3 °C, from several lines of evidence. CMIP6 models span about 1.8–5.6 °C, and several run hotter than the assessed range.
- **Regional rainfall.** Models broadly agree that extremes intensify, but they differ on where average rainfall rises or falls, and on monsoon and tropical-storm changes.

## The "hot model" problem and warming levels

Because some CMIP6 models warm faster than observations support, averaging all models for a given year and scenario overstates warming. AR6 dealt with this partly by organising results by **global warming level (GWL)**: report what the world looks like at +1.5, +2, +3 °C, whichever year that happens.

The hydroplan studies follow that approach:
1. Each climate case is defined by its warming level (for example +2.0 °C for 2050 under SSP2-4.5).
2. Rainfall and sea level are set from that level, not from any single model's local output.
3. For the ensemble, each of the 34 models' own path gives the year it reaches each level, which shows how much the *timing* depends on the model.
4. Models whose 2025 warming is more than 0.25 °C from the present long-term warming level are screened out.

## Heavier rain

Warmer air holds more moisture, about **7% more per °C** (the Clausius–Clapeyron rate). IPCC AR6 says that "extreme daily precipitation events are projected to intensify by about 7% for each 1°C of global warming (high confidence)", with no numeric range ([AR6 WG1 SPM](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf), B.2.4 [ref S2120]). For short bursts it gives no number: a majority of the available convection-permitting simulations project increases "similar to or higher than the C-C scaling rate" ([AR6 WG1 Chapter 11](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter11.pdf) [ref S2131]).

The studies use the rates of **Australian Rainfall and Runoff (ARR) v4.2**, Book 1, Chapter 6, published in August 2024 ([DCCEEW FAQ on the chapter update](https://arr.ga.gov.au/contact-us/Climate-Change-Considerations-FAQs.pdf) [ref S2106]): Table 1.6.1 for storms of 1 hour or less and 24 hours or more, and Table 1.6.5 for the durations between ([ARR v4.2 Book 1](https://www.arr-software.org/pdfs/ARR_190514_Book1_V4.2.pdf) [ref S2144]). They are percentages per °C of **global** warming, compounded over the warming above the rainfall record's own level, as in ARR's worked examples: a 300 mm, 24-hour rainfall with 2.4 °C more warming becomes 361 mm (300 × 1.08^2.4). The central case uses ARR's central (median) estimate; the lower and upper cases use the edges of its ~66 % *likely* range.

| Storm duration | Lower (%/°C) | Central (%/°C) | Upper (%/°C) | ARR table |
|---|---|---|---|---|
| 1 h or less | 7 | 15 | 28 | 1.6.1 |
| 1.5 h | 6.1 | 13.7 | 25.6 | 1.6.5 |
| 2 h | 5.5 | 12.8 | 24.0 | 1.6.5 |
| 3 h | 4.7 | 11.8 | 22.0 | 1.6.5 |
| 4.5 h | 4.0 | 10.8 | 20.3 | 1.6.5 |
| 6 h | 3.6 | 10.2 | 19.2 | 1.6.5 |
| 9 h | 3.1 | 9.5 | 17.8 | 1.6.5 |
| 12 h | 2.7 | 9.0 | 16.9 | 1.6.5 |
| 18 h | 2.3 | 8.4 | 15.7 | 1.6.5 |
| 24 h or more | 2 | 8 | 15 | 1.6.1 |

- The river and coastal screenings use 24-hour design storms, so they take the last row: 8% per °C in the central case and 15% in the upper case. The cloudburst screenings use 1-hour storms and take the first row: 15% and 28%.
- Between rows hydroplan interpolates in the logarithm of duration. That is its own assumption; ARR publishes only the rows.
- ARR wrote its rates for Australia: they are "designed for application across mainland Australia and Tasmania". The studies apply them elsewhere as global scaling rules. They don't capture regional changes in storm tracks, monsoons or tropical cyclones, which can raise or lower local rainfall further.

## Rising seas

Sea level rises as the ocean warms and expands, and as glaciers and ice sheets melt. Global mean rise relative to 1995–2014, in metres, from IPCC AR6 WG1 Chapter 9, Table 9.9 ([AR6 WG1 Chapter 9](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter09.pdf) [ref S2127]). Each cell is the median with the *likely* range (17th–83rd percentile) in brackets.

| Scenario | 2050 | 2100 |
|---|---|---|
| SSP1-1.9 | 0.18 (0.15–0.23) | 0.38 (0.28–0.55) |
| SSP1-2.6 | 0.19 (0.16–0.25) | 0.44 (0.32–0.62) |
| SSP2-4.5 | 0.20 (0.17–0.26) | 0.56 (0.44–0.76) |
| SSP3-7.0 | 0.22 (0.18–0.27) | 0.68 (0.55–0.90) |
| SSP5-8.5 | 0.23 (0.20–0.29) | 0.77 (0.63–1.01) |
| SSP5-8.5, low confidence | 0.24 (0.20–0.40) | 0.88 (0.63–1.60) |

- hydroplan also stores the table's 2030 and 2090 values, and draws straight lines between the years, starting from zero in 2005, the middle of 1995–2014.
- The last row is not a *likely* range: it adds ice-sheet processes that AR6 has low confidence in. Above the *likely* range, AR6 says a rise "approaching 2 m by 2100 and 5 m by 2150 under a very high GHG emissions scenario (SSP5-8.5) (low confidence)" "cannot be ruled out due to deep uncertainty in ice-sheet processes" ([AR6 WG1 SPM](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf), B.5.3 [ref S2120]).
- Figure SPM.8 draws that possibility as a dashed curve, the 83rd percentile of the low-confidence SSP5-8.5 projections: 1.60 m by 2100 in Table 9.9. The figure plots it relative to 1900; Table 9.9 and hydroplan use 1995–2014.
- **The studies' high-end storyline** pairs that curve (0.15 m in 2030, 0.40 m in 2050, 1.30 m in 2090, 1.60 m in 2100) with SSP5-8.5's best-estimate warming for 2081–2100, 4.4 °C (Table SPM.1). AR6 uses 4 °C as one of the warming levels it reports, but it does not pair 4 °C with 2 m of sea-level rise.
- Rise continues for centuries even if warming stops. It is the slowest and most certain climate change.
- Local rise differs from the global mean: land subsidence (important in Mumbai and other delta and reclaimed cities), ocean currents and the gravitational effects of melting ice all shift it. The studies use the global values.

## Three kinds of uncertainty

Projections are uncertain for three reasons, whose importance changes with the time horizon (Hawkins and Sutton, 2009):
1. **Internal variability:** natural ups and downs of weather and ocean cycles. It dominates the next decade or two, and locally.
2. **Model uncertainty:** different models give different answers for the same emissions. It's large through mid-century.
3. **Scenario uncertainty:** what humanity emits. It dominates by 2100.

The studies show the first two through the model ensemble (2050) and the third through the scenario cases and the high-end storyline.

## From global models to local floods

Global models are far too coarse for a city's flood map. Three approaches bridge the gap:
- **Dynamical downscaling:** running a regional climate model at 3–25 km inside the global one (the CORDEX programme coordinates this).
- **Statistical downscaling:** relating local station records to the large-scale model output.
- **Scaling rules:** applying per-degree rates to an observed design storm and adding projected sea-level rise. **This is what hydroplan does.** It's transparent and cheap, and it works anywhere, but it misses regional rainfall changes.

## What this means for reading the studies

- Rainfall uplift mostly changes **runoff volumes and stormwater storage**. On flat or confined ground, flood extents change little because the rivers already fill their floodplains.
- Sea-level rise changes **coastal flood extents** substantially at every coastal site, and it's the most certain projection.
- The model ensemble shows that the **year** a warming level arrives varies by decades between models. Planning to a warming level, not a date, is more robust.
- None of this covers changes in tropical cyclone frequency or intensity, which matter at Cagayan de Oro and Mumbai.

## Sources

Each source was fetched and checked by the owner's reference library; its id there is in brackets.

- Australian Rainfall and Runoff v4.2, Book 1, Chapter 6, Tables 1.6.1 and 1.6.5 and worked examples: [ARR v4.2 Book 1](https://www.arr-software.org/pdfs/ARR_190514_Book1_V4.2.pdf) [ref S2144]
- Australian Department of Climate Change, Energy, the Environment and Water (DCCEEW), FAQ on the ARR climate change chapter update: [DCCEEW FAQ](https://arr.ga.gov.au/contact-us/Climate-Change-Considerations-FAQs.pdf) [ref S2106]
- IPCC AR6 Working Group I, Summary for Policymakers: Table SPM.1, B.2.4, B.5.3 and Figure SPM.8: [AR6 WG1 SPM](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf) [ref S2120]
- IPCC AR6 Working Group I, Chapter 9, *Ocean, Cryosphere and Sea Level Change*, Table 9.9: [AR6 WG1 Chapter 9](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter09.pdf) [ref S2127]
- IPCC AR6 Working Group I, Chapter 11, *Weather and Climate Extreme Events in a Changing Climate*: [AR6 WG1 Chapter 11](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter11.pdf) [ref S2131]
- Forster et al. 2026, *Indicators of Global Climate Change 2025*, ESSD 18, 3889: [IGCC 2025](https://essd.copernicus.org/articles/18/3889/2026/) [ref S2102], and its human-induced warming headlines file: [IGCC headlines v2026.06.02](https://raw.githubusercontent.com/ClimateIndicator/data/v2026.06.02/data/anthropogenic_warming/Assessment-Update-2025_GMST_headlines.csv) [ref S2109]
- Copernicus Climate Change Service, *Global Climate Highlights 2025*: [C3S Global Climate Highlights 2025](https://climate.copernicus.eu/sites/default/files/custom-uploads/GCH-2025/GCH2025-full-report.pdf) [ref S2107]
