# Hydrologically Relevant Climate Projections: State of the Science (as of 2026-10-26)

> Method note: Research was done on 2026-10-26 with web search only. Every direct page fetch (WebFetch and curl) failed. DNS resolution failed and the egress proxy returned 403 for water.noaa.gov, civilgeo.com and nature.com. As a result, the 2026 status findings rest on search-result summaries of those pages, not on full-text reads. Items marked **[PK]** are well-established figures I took from prior knowledge of the named primary source. They were not re-fetched this session, so verify them before hard-coding them as tool defaults. Everything else was surfaced in this session's search results.

---

## 1. Extreme precipitation scaling (CC, super-CC, AR6 numbers)

### Takeaway
Daily extremes scale at roughly the Clausius–Clapeyron rate (about 7% per °C of warming). Short-duration (hourly and sub-daily) convective extremes often scale faster, at about 10–15% per °C and locally up to about 2×CC. For planning, use about 7% per °C for durations of 24 hours or longer and about 10–15% per °C for durations of 1 hour or shorter. AR6 puts the 1-in-10-year daily event at +10.5% at 1.5°C, +14% at 2°C and +30% at 4°C of global warming.

### Cited Findings
- The CC relation implies that saturation specific humidity rises about 7% per K near the surface. Some sub-daily studies show apparent scaling above 7% per K in some locations, and convective-cloud dynamics are a plausible explanation. Source: Fowler et al. 2021, "Anthropogenic intensification of short-duration rainfall extremes," *Nat Rev Earth Environ* 2, 107–122 — [PDF](https://www.met.reading.ac.uk/~sgs02rpa/PAPERS/Fowler21NatureRev.pdf); [Princeton record](https://collaborate.princeton.edu/en/publications/towards-advancing-scientific-knowledge-of-climate-change-impacts-/)
- A convection-permitting model over Western Europe with uniform warming gave hourly extreme intensity increases of about 11% per °C for moderate to high extremes — [EGU24-20249](https://meetingorganizer.copernicus.org/EGU24/EGU24-20249.html) (as summarized in search results)
- In Australia, observed changes in the magnitude of hourly extremes are close to or above double the expected CC scaling — [Barbero/HAL rsta.2019.0544](https://hal.inrae.fr/hal-03319658/file/rsta.2019.0544_barbero.pdf) (search summary)
- Sub-daily intensification is roughly consistent with CC at the regional scale but larger at local scales — [CORDIS INTENSE project 617329](https://cordis.europa.eu/project/id/617329/reporting)
- The classic "2×CC" (about 14% per °C) hourly scaling at De Bilt is from Lenderink & van Meijgaard 2008, *Nature Geoscience* 1:511, doi:10.1038/ngeo262 **[PK]**. The search could not confirm that Fowler 2021 itself states "14%". Attribute the 14% figure to Lenderink & van Meijgaard, not to Fowler.
- AR6 WG1 SPM.6 uses as its daily precipitation extreme the 1-in-10-year event over land relative to 1850–1900 — [IPCC Fig SPM.6](https://www.ipcc.ch/report/ar6/wg1/figures/summary-for-policymakers/figure-spm-6). The values by global warming level (GWL) are:
  - +1°C: 1.3× as frequent, +6.7% intensity
  - +1.5°C: 1.5×, +10.5%
  - +2°C: 1.7×, +14.0%
  - +4°C: 2.7×, +30.2%

  The 1.5°C and 4°C values were confirmed via the [Actuaries Institute summary](https://www.actuaries.asn.au/research-analysis/ipcc-ar6-hotter-wetter-faster-stronger). The 1°C and 2°C values are **[PK]** from the SPM.6 figure.
- AR6 Fig 11.7 gives the change in frequency of both 10-year and 50-year Rx1day events by GWL — [IPCC Fig 11.7](https://www.ipcc.ch/report/ar6/wg1/figures/chapter-11/figure-11-7/). See also [Fig 11.6](https://www.ipcc.ch/report/ar6/wg1/figures/chapter-11/figure-11-6) and [Fig 11.15](https://www.ipcc.ch/report/ar6/wg1/figures/chapter-11/figure-11-15/).
- AR6 SPM B.2.2: extreme daily precipitation events are projected to intensify by about 7% per 1°C of global warming (high confidence) — [IPCC AR6 WG1 SPM](https://www.ipcc.ch/report/ar6/wg1/chapter/summary-for-policymakers/) **[PK]**
- Precipitation extremes are becoming more frequent in most locations (very likely), which means more frequent and larger pluvial floods — [WMO Bulletin 71(1)](https://wmo.int/resources/wmo-bulletin/wmo-bulletin-vol-71-1-2022/regional-trends-extreme-events-ipcc-2021-report)
- Duration dependence in an official guideline: Australian Rainfall and Runoff (ARR) Book 1 Ch.6 (August 2024) gives a central +15% per °C for 1-hour bursts and +8% per °C for 24-hour bursts, interpolated in between. The "likely" range for the shortest durations is 7–28% per °C — [ARR Climate Change FAQ](https://arr.ga.gov.au/contact-us/Climate-Change-Considerations-FAQs.pdf); [createdigital](https://createdigital.org.au/rainfall-guidelines-tackling-changing-climate/); [Wasko slides](https://awschool.com.au/content/uploads/Climate-Change-updates-to-ARR_Conrad-Wasko.pdf)

### Inferences
- A suggested toolset default is a duration-dependent scaling rate: about 15% per °C at 1 hour or less, falling log-linearly to about 7–8% per °C at 24 hours or more. Multiply the rate by the local warming (or the GWL difference relative to the baseline period of the IDF data). This matches ARR 2024 and the super-CC literature. Expose the rate as a user parameter.
- At a given GWL, rarer events (50-year vs 10-year) show larger *frequency* multipliers. Percent changes in *intensity* are broadly similar across return periods, with somewhat larger changes for rarer events in many studies.

### Gaps
- Exact AR6 Ch.11 percent changes for 50-year daily events by GWL could not be retrieved, because Fig 11.7 was not fetchable.
- Regional super-CC maps (e.g. US hourly scaling by region) were not retrieved.

---

## 2. Design-storm / IDF updates (NOAA Atlas 15, US states, UK, Australia, Canada)

### Takeaway
As of October 2026, **NOAA Atlas 14 is still the official US standard**. NOAA Atlas 15 has not been published. The latest reported timeline is preliminary CONUS data for peer review around September 2026, final CONUS in 2027 and oCONUS in 2028, which slips the original 2026/2027 plan. Elsewhere, climate uplift is already codified:
- **UK:** Environment Agency peak-rainfall allowances by management catchment, updated in September 2025.
- **Australia:** ARR 2024, at 8–15% per °C.
- **US states:** some apply 10–20% or larger factors, or use downscaled climate-adjusted IDF tools.

### Cited Findings
- **NOAA Atlas 15 status (as of about late September 2026).** Preliminary CONUS data were expected in September 2026 for peer review. CONUS publication is expected in 2027 and oCONUS in 2028. Atlas 14 remains NOAA's current standard and authoritative source. Source: CivilGeo article published about 33 days before 2026-10-26 — [CivilGeo](https://www.civilgeo.com/rainfall-data-in-transition-noaa-atlas-14-to-atlas-15/) (search summary; fetch failed).
- **Earlier official plan.** NOAA's 2024 announcement had CONUS publication in 2026 and the rest of the US in 2027. The NOAA Atlas 15 page said preliminary data would be released for peer review "in the beginning of 2026" — [NOAA news release](https://www.noaa.gov/news-release/update-to-us-precipitation-frequency-standards-now-accounts-for-climate-trends); [NOAA Atlas 15 info page](https://water.noaa.gov/about/atlas15); [CONUS peer-review questions PDF](https://www.weather.gov/media/owp/precip-frequency/noaa_atlas15_peer_review_questions_conus.pdf)
- **Delay.** The project had a "brief delay" and then "moves ahead" — [ASFPM/floods.org](https://www.floods.org/news-views/policy-matters/after-brief-delay-noaas-atlas-15-project-moves-ahead/); [WaterISAC](https://www.waterisac.org/tlpclear-noaas-atlas-15-update-moving-ahead-to-update-us-precipitation-estimates)
- **Atlas 15 structure.** Volume 1 gives present-day estimates that account for temporal changes in the historical record (non-stationary). When published, it supersedes Atlas 14. Volume 2 is to provide future-climate projections. Sources: the search summary of NOAA material, plus [Mid-Atlantic RISA primer](https://www.midatlanticrisa.org/climate-primers/atlas-15.html) and the [AGU 2023 abstract](https://ui.adsabs.harvard.edu/abs/2023AGUFM.H23C..01S/abstract). How Volume 2 delivers its projections (e.g. adjustment factors by GWL or scenario) is my understanding **[PK]** and was not verified this session.
- **Minnesota DOT** has a flood-resilience page that addresses Atlas 14 → Atlas 15 and climate factors for hydraulics — [MnDOT](https://www.dot.mn.gov/bridge/hydraulics/flood-resilience.html) (contents not retrieved).
- **Maryland (MDE).** MDE links a "Projected Precipitation IDF Curve Data Tool" for the Mid-Atlantic, hosted on RCC ACIS — [MDE Climate Change Resources](https://mde.maryland.gov/programs/water/WetlandsandWaterways/pages/ClimateChangeResources.aspx). The Tetra Tech / Chesapeake Bay Trust method works as follows:
  - start from an Atlas 14 baseline;
  - take LOCA-downscaled daily GCM output;
  - adjust the GEV fit with equidistant quantile mapping;
  - recompute the IDF curves.

  Sources: [Butcher 10-min overview](https://www.chesapeakebay.net/files/documents/butcher-idf-cbpmodeling-10minoverview_2.pdf); [Butcher IDF presentation](https://dev.chesapeakebay.net/files/documents/idfpresentation-butcher_101921.pdf). The Maryland study found the largest changes for large, rare storms and concluded that culvert guidance may be inadequate over the design life — [ASCE JWRPM "Storm Intensification… Maryland"](https://ascelibrary.com/doi/10.1061/%28ASCE%29WR.1943-5452.0001448). No 2026 MDE regulatory adoption was found.
- **UK (England).** The Environment Agency's "peak rainfall by management catchment" dataset was last updated 12 September 2025. "Central" is the 50th percentile and "upper end" is the 95th percentile. The epochs are the 2050s (2040–2059) and 2070s (2060–2080), given for 3.3% and 1% AEP events — [data.gov.uk dataset](https://ckan.publishing.service.gov.uk/dataset/ed24d1c3-4d84-483d-a17e-7ac90180307c); [2026 practitioner guide](https://www.unda.co.uk/news/nppf-flood-risk-climate-change-allowances-for-planning/)
- **UK legacy national allowances (2016).** Peak rainfall uplift (upper end / central) was +10% / +5% for 2015–39, +20% / +10% for 2040–69 and +40% / +20% for 2070–2115 — [susdrain briefing](https://www.susdrain.org/files/resources/briefings/1610_briefing_climate_change_briefing_note.pdf) **[PK for exact numbers]**. These have been superseded by the catchment-specific values.
- **Scotland.** SEPA has climate change allowances guidance v6 — [SEPA](https://www.sepa.org.uk/media/jjwpxuso/climate-change-allowances-guidance_v6.pdf) (numbers not retrieved).
- **Australia, ARR Book 1 Ch.6 (August 2024).** The update:
  - replaces RCPs with four SSPs;
  - requires climate change to be considered in *current* as well as future assessments, i.e. no stationarity assumption;
  - is non-mandatory;
  - triples the short-duration rate compared with the previous figure (ARR 2019 used about 5% per °C **[PK]**).

  Sources: [ARR FAQ](https://arr.ga.gov.au/contact-us/Climate-Change-Considerations-FAQs.pdf); [Queensland TMR forum](https://eitforum.tmr.qld.gov.au/getting-a-grasp-on-future-climate-applications-of-the-updated-arr-climate-change-guidelines-in-queensland/); [ReinAsia](https://reinasia.com/updated-australian-rainfall-and-runoff-guidelines-forces-flood-risk-rethink/)
- Methods for quantifying uncertainty in precipitation frequency under climate change, for dam safety — [ASDSO reference](https://damsafety.org/reference/quantification-uncertainty-precipitation-frequency-estimates-considering-climate-change)

### Inferences
- A toolset should treat Atlas 14 as the default US baseline through at least 2027. It should be architected to swap in Atlas 15 Volume 1 grids, which may already be higher than Atlas 14 because they include recent trends. Volume 2 future factors would then be applied on top.
- Avoid double counting. If the baseline already includes trend (Atlas 15 Volume 1, or ARR's "current climate" adjustment), the future uplift should be the delta from the baseline's reference GWL, not from pre-industrial.
- Typical uplift factors seen in practice are:
  - about +10–20% for mid-century;
  - about +20–40% for late-century or upper-end;
  - for short durations, ARR's 15% per °C × 2–3°C ≈ 30–45%.

### Gaps
- NYC (Climate Resiliency Design Guidelines and NPCC4 2024 projections), Washington DC (DOEE / DC Water climate-adjusted IDF), Virginia (state climate-adjusted IDF for VDOT and stormwater), the Cornell NRCC Northeast climate-adjusted IDF tool, and Canada's IDF_CC tool (Western University) and CSA guidance: no current numbers were retrieved, because searches did not reach these sources. They should be verified separately.
- Exact current EA peak-rainfall percentages by catchment were not retrieved; they vary by catchment.
- Whether Atlas 15 preliminary data actually went to peer review in September 2026 is unconfirmed.

---

## 3. Sea-level rise (AR6, NOAA 2022 scenarios, 2025–26 updates)

### Takeaway
AR6 GMSL projections for 2100, relative to 1995–2014, run from 0.28–0.55 m (SSP1-1.9) to 0.63–1.01 m (SSP5-8.5). About 2 m by 2100 cannot be ruled out under the low-likelihood, high-impact (LLHI) storyline. NOAA's 2022 US scenarios target 0.3 / 0.5 / 1.0 / 1.5 / 2.0 m GMSL by 2100, and US coastal sea level rises about 0.25–0.30 m between 2020 and 2050 regardless of scenario. No new US interagency SLR report was found for 2025–26. New 2026 science on Antarctica is mixed: one study argues for decadal predictability and against the LLHI, while another finds a Thwaites contribution twice as large as earlier estimates.

### Cited Findings
- **AR6, 2050** (relative to 1995–2014): 0.15–0.23 m (SSP1-1.9) to 0.20–0.29 m (SSP5-8.5) — [IPCC Fig SPM.8](https://www.ipcc.ch/report/ar6/wg1/figures/summary-for-policymakers/figure-spm-8); [SYR Fig 3.4](https://www.ipcc.ch/report/ar6/syr/figures/figure-3-4)
- **AR6, 2100:** 0.28–0.55 m (SSP1-1.9) and 0.63–1.01 m (SSP5-8.5), medium confidence. The LLHI curve is the 83rd percentile of SSP5-8.5 including ice-sheet processes, and is not part of the likely range — [IPCC SPM.8](https://www.ipcc.ch/report/ar6/wg1/figures/summary-for-policymakers/figure-spm-8); [Columbia SEDAC SYR SPM.4c](https://sedac.ciesin.columbia.edu/ddc/ar6-syr-spm-4c-lr-fig3-3c-slr)
- **AR6 medians and likely ranges for 2100 [PK]** — [AR6 WG1 SPM B.5.3](https://www.ipcc.ch/report/ar6/wg1/chapter/summary-for-policymakers/):

  | Scenario | Median (m) | Likely range (m) |
  |---|---|---|
  | SSP1-1.9 | 0.38 | 0.28–0.55 |
  | SSP1-2.6 | 0.44 | 0.32–0.62 |
  | SSP2-4.5 | 0.56 | 0.44–0.76 |
  | SSP3-7.0 | 0.68 | 0.55–0.90 |
  | SSP5-8.5 | 0.77 | 0.63–1.01 |

  The SPM also states that GMSL rise "approaching 2 m by 2100 and 5 m by 2150" under SSP5-8.5 cannot be ruled out, given deep uncertainty in ice-sheet processes.
- **AR6 long term:** 2150 SSP5-8.5 0.98–1.88 m. 2300 likely ranges are 0.3–3.1 m (SSP1-2.6) and 1.7–6.8 m (SSP5-8.5) — [IPCC TS Box TS.4 Fig 1](https://www.ipcc.ch/report/ar6/wg1/figures/technical-summary/box-ts-4-figure-1/)
- AR6 regional projections are hosted by the NASA/IPCC AR6 Sea Level Projection Tool — see the [NASA FAQ](https://sealevel.nasa.gov/faq/16/what-are-the-scenarios-from-the-sea-level-rise-interagency-task-force-and-how-do-they-compare-to-the) and the [NASA Interagency Scenario Tool](https://sealevel.nasa.gov/data_tools/18)
- **NOAA/Interagency 2022 Technical Report (Sweet et al. 2022).** GMSL targets for 2100 are 0.3 m (Low), 0.5 m (Intermediate-Low), 1.0 m (Intermediate), 1.5 m (Intermediate-High) and 2.0 m (High). US contiguous coastline: +0.25–0.30 m (10–12 in) between 2020 and 2050 — [NASA FAQ](https://sealevel.nasa.gov/faq/16/what-are-the-scenarios-from-the-sea-level-rise-interagency-task-force-and-how-do-they-compare-to-the); [Stormwater.com](https://www.stormwater.com/stormwater-management/news/33045263/noaa-releases-sea-level-rise-technical-report); [ASDWA](https://asdwa.org/2022/02/17/noaa-report-projects-sea-level-to-rise-a-foot-by-2050); [NOAA Climate Toolkit](https://toolkit.climate.gov/topics/coastal/sea-level-rise). Primary report: [NOAA Ocean Service](https://oceanservice.noaa.gov/hazards/sealevelrise/sealevelrise-tech-report.html) **[PK URL]**.
- **Regional rates differ from global.** For St. Petersburg, FL (relative to 2000), 2050 values are 0.28 m (Low), 0.36 m (Intermediate) and 0.49 m (High). For 2100 they range from 0.48 m to 2.15 m — [Ocean Weather Services](https://oceanweatherservices.com/2022/02/25/new-noaa-sea-level-rise-estimate-st-petersburg-florida/) (secondary)
- **High-tide flooding in the 2022 report [PK]:**
  - moderate ("damaging") high-tide flooding is expected to be about 10× more frequent by 2050, from about 0.3 to about 4 events per year nationally;
  - major flooding goes from about 0.04 to about 0.2 events per year;
  - minor high-tide flooding exceeds 10 events per year.

  Vertical land motion is included in the relative SLR scenarios at tide gauges and on a 1-degree grid — [NOAA 2022 report](https://oceanservice.noaa.gov/hazards/sealevelrise/sealevelrise-tech-report.html)
- **2026 science on Antarctica:**
  - **McCormack et al. 2026, *Nature*.** In ice-sheet models, the 2025 rate of Antarctic SLR contribution strongly predicts the rate over the next several decades, giving about 30–50 years of predictability. The authors argue this rules out the IPCC LLHI projections over that horizon — [Nature s41586-026-10614-4](https://www.nature.com/articles/s41586-026-10614-4); [phys.org June 2026](https://phys.org/news/2026-06-antarctica-years-worth-sea.html); [ScienceDaily July 2026](https://www.sciencedaily.com/releases/2026/07/260722032123.htm); [ARC SAEF](https://arcsaef.com/news/antarctica-offers-30-years-of-predictability-in-sea-level-rise/)
  - **Thwaites (Nature Communications, October 2026, UC Irvine / NASA JPL).** About 30 mm of SLR by 2100 even without further warming, roughly double the earlier ~15 mm estimate — [Gizmodo](https://gizmodo.com/ocean-water-is-seeping-under-the-doomsday-glacier-and-its-sea-level-threat-just-doubled-2000825851); [SciTechDaily](https://scitechdaily.com/antarcticas-doomsday-glacier-could-raise-sea-levels-twice-as-much-as-scientists-feared/)
  - **Very high emissions.** A high-end analysis gives about 15 cm of Antarctic SLR by 2100 (middle estimate), with an upper estimate of about 25 cm — [phys.org Oct 2026](https://phys.org/news/2026-10-today-emissions-choices-limit-antarctic.html); [Nat Commun s41467-025-66178-w](https://www.nature.com/articles/s41467-025-66178-w)

### Inferences
- A toolset should offer SLR scenario curves keyed to both systems:
  - AR6 SSPs plus an LLHI option;
  - NOAA 2022 five scenarios, using the regional / VLM-inclusive values from the NOAA/NASA tool rather than global targets.
- Near-term (to about 2050) values are nearly scenario-independent (about 0.25–0.30 m US average). Design-life choices matter most after 2060.
- The 2026 Antarctic papers do not yet change official scenario sets. The *Nature* predictability result would, if it holds, weaken the case for using the 2 m High scenario as a *near-term* planning value. It does not rule out 2 m by 2100 for long-lived critical assets.

### Gaps
- No 2025–26 US interagency SLR technical report update was found. Its status is uncertain, possibly affected by federal program cuts, but that was not confirmed.
- The IPCC AR7 WG1 timeline (expected around 2028) was not checked.
- NOAA 2022 global 2050 values per scenario were not retrieved.

---

## 4. Compound flooding (surge + rain + river)

### Takeaway
Treating surge and rainfall as independent underestimates risk. Observed compound events have increased at many major US coastal cities, mainly because of SLR plus shifts in the surge–rain joint distribution. Projections show joint extreme-event probability rising about 36–49% averaged over Europe by 2080. Attribution suggests warming boosted Hurricane Harvey's rainfall by about 15–38%.

### Cited Findings
- The number of compound surge–precipitation events has increased significantly over the past century at many major US coastal cities. SLR is the main driver of accelerating flooding, and joint-distribution shifts add to it — [Wahl et al. 2015, *Nature Climate Change*](https://chs.erdc.dren.mil/Library/References/Other_Topics/Compound_Hazards/B_Bivariate/Wahl_et_al_2015_IncreasingRiskOfCompoundFlooding.pdf)
- A single tropical cyclone produces both rain and surge, so their risks are dependent. Warming and SLR raise the joint probability of these events — [Springer Nature Communities post](https://communities.springernature.com/posts/understanding-the-joint-risk-from-hurricane-rainfall-and-storm-surges-now-and-under-future-climate-warming)
- A CMIP6-based study found the European-average absolute change in joint probability of extreme surge and precipitation is +36% to +49% by 2080, depending on scenario. The sign varies regionally — (search summary; source among [NSF PAR 10548623](https://par.nsf.gov/servlets/purl/10548623) / related)
- Methods review: "Projecting compound flood hazard under climate change with physical models and joint probability methods" — [NSF PAR 10387916](https://par.nsf.gov/biblio/10387916-projecting-compound-flood-hazard-under-climate-change-physical-models-joint-probability-methods). It covers copulas and bivariate return periods vs coupled hydrodynamic models such as Delft3D/SFINCS and ADCIRC + HEC-RAS.
- **Harvey (2017).** At least five attribution studies found warming increased rainfall. One estimated +38%. In Galveston, surge was about 3 ft but water level reached about 9 ft because of compound flooding — [Climate Signals](https://climatesignals.org/events/hurricane-harvey-2017). The primary studies are Risser & Wehner 2017 (≥19%, best estimate 38%) and van Oldenborgh et al. 2017 (about 15%, range 8–19%) **[PK]**.

### Inferences
- A planning-grade toolset could, in order of increasing effort:
  1. Run a conservative "coincident design" scenario: the design rainfall plus a mean higher high water (MHHW) or 10%-AEP tailwater raised by SLR.
  2. Offer a bivariate copula option, fitting joint annual maxima of surge and rain at tide gauge and rain gauge pairs, to derive AND-type joint return periods.
  3. Flag areas where a coupled model is needed, i.e. low-gradient coastal drainage.
- Tailwater rise from SLR alone can strongly reduce the capacity of gravity outfalls. Including SLR in tailwater boundary conditions should be a default.

### Gaps
- Quantitative projected changes in TC rainfall rates (AR6 reports about +7% per °C or more, and Knutson et al. 2020 about +14% at 2°C **[PK, unverified this session]**) were not retrieved from primary sources.
- No standardized US planner guidance on compound flood return periods was found in this session.

---

## 5. Drought, streamflow, low flows, snowpack (water-supply relevance)

### Takeaway
Warming reduces snowpack and shifts runoff timing. Western US snowpack lost 10–20% between the 1980s and 2000s, and up to 60% further loss is projected within about 30 years. Colorado River flow sensitivity is about 5% to over 9% decline per °C depending on the model. Low flows depend heavily on precipitation trends, and 2026 saw record-low summer streamflows at many western gauges.

### Cited Findings
- Annual maximum western US snowpack declined 10–20% between the 1980s and 2000s. A further loss of up to 60% is projected within about 30 years, with uncertainty from emissions and decadal variability — [Fyfe et al. 2017, PMC5399290](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5399290/)
- April 1 SWE declined 15–30% since 1950 in the western mountains of North America, especially at low elevations and mainly because of warming — [IPCC AR4 WG2 14.2.1](https://archive.ipcc.ch/publications_and_data/ar4/wg2/en/ch14s14-2-1.html) (older assessment)
- **Colorado River.** Flows are likely to decline more than 9% per °C of warming according to the USGS-linked study in *Science* (Milly & Dunne 2020) — [Cronkite News](https://cronkitenews.azpbs.org/2020/03/12/climate-change-already-is-diminishing-the-colorado-river-u-s-researchers-find/). VIC-model estimates are about 5% per °C. About half of the long-term decline is attributed to temperature, and Hoerling et al. (2025) emphasize precipitation — [UT BEG podcast 2026](https://wrp.beg.utexas.edu/episode/hydroclimatic-trends-in-the-western-us)
- In northwestern US rivers, precipitation declines have so far outweighed earlier snowmelt in driving low flows. The expectation is "lower, less reliable, less predictable" summer streamflow — [USDA FS Luce 2023](https://www.usda.gov/sites/default/files/documents/2023aof-Luce.pdf)
- In the August 2026 NRCS update, many western stations set record or near-record low summer streamflows in 2026 — [NRCS NWCC Water & Climate Update 2026-08-13](https://nrcs-prod.azureedge.us/sites/default/files/2026-08/NWCC%20Water%20and%20Climate%20Update%202026-08-13.pdf)
- Chesapeake Bay watershed projections show about 2–3°F warming by mid-century, with streamflows generally projected to increase — [Chesapeake Stormwater Network report via MDE](https://mde.maryland.gov/programs/water/WetlandsandWaterways/Documents/August%201,%202023%20Supplemental%20Briefing%20from%20Waterkeepers%20Chesapeake%20and%20Lower%20Susquehanna%20Riverkeepers/2.e%20Chesapeake%20Stormwater%20Network%20Final%20Report.pdf)

### Inferences
- The direction of change is regionally divergent. Snow-dominated western basins show declining and earlier flow. The Eastern US often shows increasing annual flow with more variability. A toolset should not use a single national streamflow factor. Apply per-°C sensitivity factors (e.g. -5% to -10% per °C for snowmelt-dominated basins) only as screening values with explicit ranges.
- For water-supply yield in master planning, stress-test with: (a) the historical drought of record; (b) a temperature-only perturbation (for example +2°C, -5 to -10% yield); (c) paired precipitation changes.

### Gaps
- AR6 WG1 Ch.8/11/12 statements on agricultural and hydrological drought by GWL were not retrieved. Typical AR6 language is that drought increases in several regions at 2°C or more **[PK, unverified]**.
- No authoritative low-flow (7Q10) projection defaults were found.

---

## 6. Translating projections to design (FFRMS, freeboard, ASCE, design life)

### Takeaway
The US federal climate-informed flood standard (FFRMS) is no longer in force at FEMA, which stopped implementing it on 25 March 2025 after EO 14148. HUD has proposed rescinding its 2024 FFRMS rule; ASCE commented on 8 September 2026. Planning tools should therefore present FFRMS approaches as *best-practice options*, not federal requirements, unless a state or local code adopts them.

### Cited Findings
- FEMA stopped implementing FFRMS effective 25 March 2025, tying the change to EO 14148. Its FFRMS policies are no longer in effect — [FEMA alert](https://fema.gov/print/pdf/node/693668); [Columbia Sabin Center](https://climate.law.columbia.edu/content/fema-stops-implementing-flood-risk-management-rules); [UCS](https://www.ucs.org/about/news/trump-admin-rescinds-flood-rule); [NRDC](https://www.nrdc.org/press-releases/fema-halts-rule-protects-against-future-floods). Sources disagree on the policy number (206-24-005 vs 206-25-005). A July 2026 advocacy piece said FEMA had not yet proposed formal rulemaking to reverse it.
- HUD proposed a rule rescinding its 2024 FFRMS final rule, and ASCE filed opposing comments on 8 September 2026 — [ASCE comment letter](https://www.asce.org/-/media/asce-images-and-files/advocacy/documents/2026-09-08-asce-comment-hud-proposed-rule-rescinding-flood-risk-management-standard.pdf). Final status was unknown as of the search.
- **The FFRMS methods themselves [PK]** (from FEMA Policy 206-24-005, 2024, and EO 14030 / EO 13690 Guidelines):
  - **Climate-Informed Science Approach (CISA):** the preferred approach, using best-available actionable climate data.
  - **Freeboard Value Approach (FVA):** BFE + 2 ft for non-critical actions, BFE + 3 ft for critical actions.
  - **0.2%-annual-chance (500-year) flood approach.**
  - Elevation is the higher of these, where applicable.
- **ASCE [PK].** Manual of Practice 140, *Climate-Resilient Infrastructure: Adaptive Design and Risk Management* (2018), recommends the observational method and adaptive design under deep uncertainty. ASCE 24-24 (*Flood Resistant Design and Construction*) expands flood design to higher return periods and freeboard by Flood Design Class. Verify edition details.

### Inferences
- A risk-based design-life convention for the toolset is to pick the projection horizon as the asset's service life, then the scenario by criticality:
  - **Stormwater pipes** (25–50 yr): about the 2050–2075 horizon, Intermediate or SSP2-4.5 median.
  - **Culverts and bridges** (50–100 yr): 2075–2100, Intermediate-High / upper-end allowances.
  - **Critical facilities:** NOAA High / AR6 LLHI for sensitivity analysis, plus an FVA-style +3 ft.
- Encounter probability matters for return periods. A 1% AEP event has about a 26% chance of occurring at least once in 30 years and about a 63% chance in 100 years (1 − 0.99ⁿ; arithmetic, not a sourced claim). Under non-stationarity, the effective AEP rises over the design life.
- Because federal mandates have been withdrawn, a toolset should cite state and local adoptions where they exist, such as NYC CRDG, Maryland and Virginia rules, and UK and Australian guidance.

### Gaps
- Current list of state and local governments that adopted FFRMS-like freeboard or climate-adjusted IDF into code (2025–26): not retrieved.
- Whether HUD finalized its rescission after September 2026: unknown.
- The ASCE MOP 140 update and ASCE 24-24 specifics were not verified this session.
