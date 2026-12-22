# Global Climate Models and Scenario Frameworks: State of the Art (as of 2026-10-26)

> Method note: Compiled 2026-10-26 from extended web searches. The egress proxy blocked direct fetches of copernicus.org (GMD/ESSD), carbonbrief.org and similar hosts. Facts therefore come from search-result excerpts of those primary pages and not from full-text reads. Figures marked "(snippet)" should be checked against the full paper before anything is built on them. Items are tagged **[RELEASED]**, **[PLANNED]** or **[UNVERIFIED]** where status matters.

## 1. CMIP6: current role and known issues

### Takeaway
CMIP6 (with downscaled products built on it) is still the main basis for climate projections in practical use in late 2026. Its archive is frozen: ESGF closed it to new publications in April 2025. Three known problems matter most for local hydrology work: a subset of "hot models" with high equilibrium climate sensitivity (ECS); grids of roughly 100 km that need parameterized convection; and sub-daily rainfall extremes that are far too weak.

### Cited Findings
- **[RELEASED/FROZEN]** CMIP6 closed to new publications on Monday 7 April 2025 so resources could move to next-generation infrastructure. "All current CMIP data will be retained", though users may need to reach it through other routes (e.g. CEDA and DKRZ archives). — [WCRP-CMIP ESGF announcement](https://wcrp-cmip.org/esgf-information/)
- CMIP6 usage was very large. A 2026 GMD/EGUsphere paper analyses "more than 200 million downloads". — [GMD 19, 8977 (2026)](https://gmd.copernicus.org/articles/19/8977/2026/gmd-19-8977-2026.pdf); [EGUsphere preprint](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-1246/)
- CMIP6 ECS spans 1.8 to 5.6 °C, the widest of any model generation since the 1990s. — [Meehl et al., Science Advances (2020)](https://www.science.org/doi/10.1126/sciadv.aba1981)
- About a fifth of CMIP6 models fall outside the AR6 "very likely" ECS range, and about 18% exceed 5 °C. Hausfather et al. proposed screening models by transient climate response (TCR), keeping those in the AR6 "likely" range. The screened ensemble gives warming broadly similar to the AR6 assessed projections. — [The Climate Brink, "Revisiting the hot model problem"](https://www.theclimatebrink.com/p/revisiting-the-hot-model-problem); original commentary [Hausfather et al., Nature 2022 "Climate simulations: recognize the 'hot model' problem"](https://www.researchgate.net/publication/360380360_Climate_simulations_recognize_the_'hot_model'_problem)
- Bayesian weighting by climate sensitivity is an alternative to dropping models outright and gives projections closer to AR6. — [Communications Earth & Environment (2023)](https://www.nature.com/articles/s43247-023-01009-8)
- Hydrology relevance: in a HESS study of 19 CMIP6 models, removing the 5 "hot" models changed streamflow-projection variability in some regions (Canada, Alaska, US Southwest, Pacific coast) but had little effect elsewhere. — [HESS 27, 4355 (2023)](https://hess.copernicus.org/articles/27/4355/2023/); [preprint](https://hess.copernicus.org/preprints/hess-2023-47/hess-2023-47.pdf)
- Canadian climate-service study on whether global constraints on hot models change regional projections in a service-provider CMIP6 ensemble. — [J. Climate 37(6), 2024](https://journals.ametsoc.org/view/journals/clim/37/6/JCLI-D-23-0459.1.xml)
- Precipitation extremes: CMIP6 daily extremes are of comparable magnitude to observations (TRMM, GPCP, CPC, PRISM). Models underestimate shorter-window extremes by about 2x at 6-hourly and about 4x at 3-hourly, especially in the tropics. Weak vertical velocities in extreme events are a large contributor. (Conference abstract, so preliminary.) — [DOE/AGU 2019 abstract](https://climatemodeling.science.energy.gov/presentations/evaluating-magnitude-extreme-daily-and-sub-daily-precipitation-cmip6-models); [ADS](https://ui.adsabs.harvard.edu/abs/2019AGUFM.A41E..06N/abstract)
- Parameterized convection gives daily rainfall that is "too low and spread out". A convection-permitting run shows a larger increase in extreme rainfall than its parameterized version, so raw CMIP metrics may understate how much extremes intensify. (West Africa study.) — [Environ. Res. Lett. (2021)](https://iopscience.iop.org/article/10.1088/1748-9326/ac26f1)
- Regional extreme-precipitation biases have mixed sign. About half of GCMs overestimate extremes over the Sahara, Arabian Peninsula and Central Asia, and underestimate them over northern North America and northern Asia. — [ResearchGate: CMIP6 extreme precipitation evaluation](https://www.researchgate.net/publication/383265772_Evaluation_of_the_performance_of_CMIP6_models_in_simulating_extreme_precipitation_and_its_projected_changes_in_global_climate_regions)
- US seasonal extreme-precipitation indices in CMIP6 present-day runs. — [ERL (2020)](https://iopscience.iop.org/article/10.1088/1748-9326/ab92c1); CONUS evaluation — [Weather & Climate Extremes](https://www.sciencedirect.com/science/article/pii/S2212094719302464)
- Downscaled decision-relevant products (e.g. US community datasets) are being hosted in ESGF2-US alongside the raw CMIP output. — [Environ. Res.: Climate (IOP)](https://iopscience.iop.org/article/10.1088/2752-5295/ae27ea)

### Inferences
- Through at least 2027–2028, most planning-grade local projections will still come from CMIP6 (and its downscaled derivatives). CMIP7 Fast Track coverage is too thin today (see section 2).
- For flood and rainfall design (IDF curves, design storms), raw CMIP6 sub-daily output should not be used directly. The toolset should apply bias adjustment or downscaling, ideally convection-permitting, plus scaling approaches (e.g. Clausius-Clapeyron-based uplift per °C of warming). It should also screen or weight hot models, or use the GWL framing (section 5), which makes the hot-model problem matter much less.

### Gaps
- I found no single source that isolates the effect of the ~100 km resolution itself. The resolution link is inferred from the convection-parameterization evidence. The typical ~100 km CMIP6 atmosphere resolution is widely stated but was not cited from a primary source here.
- I could not open full texts to confirm the sub-daily bias factors beyond the abstract.

## 2. CMIP7: structure, experiments, timeline, data infrastructure, and what is released

### Takeaway
CMIP7 has a small mandatory DECK plus an optional "Assessment Fast Track" (AFT) built from existing community-MIP experiments to serve IPCC AR7. As of early October 2026, the published output was still thin. A third-party tracker showed about 7 models on ESGF, with the DECK complete (10/10 experiments) but only 6 of 62 Fast Track experiments, all of them ScenarioMIP. WCRP says there is no definitive delivery timeline until the IPCC fixes the AR7 Working Group schedule, which is still deadlocked (section 3).

### Cited Findings
- **Design paper:** Dunne, Hewitt et al. (2025), "An evolving Coupled Model Intercomparison Project phase 7 (CMIP7) and Fast Track in support of future climate assessment", GMD 18, 6671–6700, doi:10.5194/gmd-18-6671-2025. It describes a mandatory DECK core plus optional Fast Track experiments aimed at AR7. — [GMD](https://gmd.copernicus.org/articles/18/6671/2025/); [OSTI](https://www.osti.gov/pages/biblio/3020879)
- CMIP7 does not endorse whole MIPs as CMIP6 did. It draws on existing community MIP experiments to assemble "compact, targeted ESGF collections of DECK and optional fast-track simulations." — [WCRP CMIP7 overview announcement](https://wcrp-cmip.org/cmip7-overview-announcement/); [Fast Track page](https://www.wcrp-cmip.org/cmip-phases/cmip7/fast-track/)
- **Timeline:** WCRP: "for the DECK and the Assessment Fast Track subset, there can be no definitive timeline until the IPCC approve the Working group schedule." — [WCRP Fast Track page](https://www.wcrp-cmip.org/cmip-phases/cmip7/fast-track/). An earlier (2024) consultation estimated that Fast Track delivery would be needed by the second half of 2026. That estimate is now dated. — [Community consultation v2](https://wcrp-cmip.org/wp-content/uploads/2024/02/v2_supporting-information_Open-community_FINAL.pdf)
- Experiment list (Fast Track) archived on Zenodo. — [Zenodo 19879647](https://zenodo.org/records/19879647); structure of future CMIP — [Zenodo 16602075](https://zenodo.org/records/16602075); long-term planning — [Beyond CMIP7](https://wcrp-cmip.org/cmip-phases/beyond-cmip7/)
- **[RELEASED, partial] Data on ESGF (third-party tracker, updated 9 Oct 2026):** 7 models; DECK 10/10 experiments with data; Fast Track 6/62. Within the Fast Track, ScenarioMIP has 6/28 experiments with data. AerChemMIP, C4MIP, CFMIP, DAMIP, DCPP, GeoMIP, LMIP, PMIP and RFMIP had none. 33,087 datasets (~191 TB, 510 variables), mirrored on the CEDA (UK) and ESGF2-US index nodes. This is not official WCRP data, so counts are approximate. — [Climate Resource CMIP7 availability tracker](https://www.climate-resource.com/tools/esm-model/cmip7-availability)
- **[RELEASED] Rapid Evaluation Framework (REF):** launched in a CMIP7-ready version at the CMIP 2026 Community Workshop (9 March 2026). It evaluates Fast Track models and publishes diagnostics next to the output on ESGF. Output that does not conform to the Controlled Vocabulary and metadata standards is not evaluated. Results carry a warning until at least 20 modelling centres and 20 models contribute. — [WCRP REF page](https://www.wcrp-cmip.org/cmip-phases/cmip7/rapid-evaluation-framework/); [GMD 19, 7415 (2026) REF paper](https://gmd.copernicus.org/articles/19/7415/2026/)
- CMIP7 Data Request guidance preprint (2026). — [EGUsphere 2026-1641](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-1641/egusphere-2026-1641.pdf). Land and land-ice data request paper. — [GMD 19, 3129 (2026)](https://gmd.copernicus.org/articles/19/3129/2026/)
- **ESGF infrastructure:** ESGF "Next Generation" (ESGF-NG) was **[PLANNED]** to launch in May 2026, replacing all existing CMIP services. The initial migration prioritises keeping CMIP6 data available, continuing CMIP6Plus publication, and starting CMIP7. — [WCRP-CMIP ESGF announcement](https://wcrp-cmip.org/esgf-information/). **[UNVERIFIED]**: I found no confirmation that the May 2026 cutover happened as planned. The tracker's finding of CEDA and ESGF2-US index nodes holding identical CMIP7 holdings is consistent with new infrastructure being live.
- **Cloud/Zarr access:** an ESGF working group (CarbonPlan) is building virtual-Zarr references for CMIP7. Its status says no catalog serves virtual-Zarr reference assets yet. — [carbonplan/cmip7-virtualization](https://github.com/carbonplan/cmip7-virtualization). The Pangeo community reportedly will not make full Zarr copies of CMIP7 as it did for CMIP6 and is moving toward virtualizarr/kerchunk. — [EGUsphere 2026-1246 discussion](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-1246/). intake-esgf is adding CMIP7 support. — [GitHub issue](https://github.com/esgf2-us/intake-esgf/issues/182)

### Inferences
- A toolset built in 2026–2027 should treat CMIP7 as a future data source. It should have a CMIP7-ready ingestion path (new controlled vocabulary/facets, ESGF-NG / intake-esgf, virtual-Zarr) but default to CMIP6-based products for now.
- Because no CMIP7 ScenarioMIP runs from a full multi-model ensemble exist yet, CMIP7-based regional/local projections and downscaled products are realistically a 2027–2029 prospect. This is my inference; it depends on the AR7 schedule.

### Gaps
- Could not read Dunne et al. Table 1 to confirm DECK specifics (e.g. emissions-driven vs concentration-driven historical, historical end-year ~2021/2022). Not stated here to avoid fabrication.
- No official WCRP count of CMIP7 models published to date. Only the third-party tracker.

## 3. IPCC AR7: cycle timeline, Cities special report, relevance to planners

### Takeaway
The Special Report on Climate Change and Cities (SR Cities) is the AR7 product with a firm date: approval and publication in March 2027. As of late October 2026, the dates of the three Working Group reports are still not agreed. IPCC-65 (Addis Ababa, 12–16 Oct 2026) was suspended without consensus on the WG timelines or the budget. The dispute is whether all reports should feed the 2028 Global Stocktake.

### Cited Findings
- **SR Cities:** outline approved in Sofia (2024). — [IPCC press release, Aug 2024](https://www.ipcc.ch/2024/08/02/ipcc-approves-outlines-of-the-first-two-reports-in-the-seventh-assessment-cycle/). The fourth and final Lead Author Meeting was held in India (August 2026) to finish the final draft. — [IPCC, 3 Aug 2026](https://www.ipcc.ch/2026/08/03/srcities-lam4/). Approval and publication are listed for March 2027 (per search summary of IPCC pages). — [IPCC 2025 page](https://www.ipcc.ch/2025/)
- WG outlines for AR7 agreed in early 2025. — [IPCC, 1 Mar 2025](https://www.ipcc.ch/2025/03/01/ipcc-agrees-outlines-of-three-key-contributions-to-ar7/). AR7 author selection concluded. — [IPCC, 18 Aug 2025](https://www.ipcc.ch/2025/08/18/pr-ar7-authors/). WGI LAM1 held in Paris in December 2025. — [IPCC, 1 Dec 2025](https://www.ipcc.ch/2025/12/01/ar7lam1pr/). WGII LAM2 held in Nassau in May 2026. — [IPCC, 18 May 2026](https://www.ipcc.ch/2026/05/18/pr-wgii-ar7-lamii-nassau/)
- IPCC-63 (Oct 2025) agreed the remaining methodology report and a 2026 work plan, so drafting continues without a final schedule. — [IPCC, 31 Oct 2025](https://www.ipcc.ch/2025/10/31/pr-ipcc63-final/). IPCC-64, Bangkok, 24–27 March 2026. — [IPCC](https://www.ipcc.ch/2026/03/27/ipcc-64th-plenary-session/); [ENB summary](https://enb.iisd.org/intergovernmental-panel-climate-change-ipcc-64-summary)
- **IPCC-65 (12–16 Oct 2026, Addis Ababa):** suspended. Chair Jim Skea: the bulk of the agenda concluded, but "the timelines for the three Working Group contributions … and the IPCC budget … remained without consensus." — [IPCC Chair statement, 19 Oct 2026](https://www.ipcc.ch/2026/10/19/statement-by-the-ipcc-chair-jim-skea-on-suspension-of-the-65th-plenary-session-of-the-ipcc/); [ENB summary](https://enb.iisd.org/intergovernmental-panel-climate-change-ipcc-65-summary)
- Down To Earth calls it the sixth consecutive failure since 2024. Options narrowed from seven to four, split between "all three WG reports in time for GST2 (2028)" and "at least WGIII in 2029". — [Down To Earth](https://www.downtoearth.org.in/climate-change/ipcc-fails-to-agree-on-climate-science-report-timeline-for-sixth-time-drawing-criticism-from-vulnerable-nations). Earlier Carbon Brief coverage called the deadlock "unprecedented". — [Carbon Brief](https://www.carbonbrief.org/ongoing-failure-to-agree-ar7-timeline-is-unprecedented-in-ipcc-history); [Carbon Brief, China meeting](https://www.carbonbrief.org/ipcc-report-timeline-still-undecided-after-most-difficult-meeting-in-china); [Carbon Brief, "frustrating and disappointing"](https://www.carbonbrief.org/ipcc-frustrating-and-disappointing-meeting-leaves-ar7-timeline-in-deadlock)
- **[PLANNED]** The Co-Chairs' work plan foresees all three WG reports in 2028, and the original proposal had approval sessions in May, June and July 2028. Synthesis report expected 2029. Methodology report on CDR/CCUS due 2027. Short-lived climate forcers methodology report due 2H 2027. — [Carbon Brief, accelerated reports](https://www.carbonbrief.org/ipcc-governments-split-on-accelerated-climate-reports-for-next-un-global-stocktake); [IPCC Mar 2025](https://www.ipcc.ch/2025/03/01/ipcc-agrees-outlines-of-three-key-contributions-to-ar7/)

### Inferences
- For urban/regional planners, SR Cities (March 2027) will be the first AR7-cycle assessment directly aimed at them. Because of timing it will mostly rest on CMIP6/AR6-era projections, not CMIP7.
- The deadlock ties directly to CMIP7: WCRP links Fast Track deadlines to the IPCC WG schedule. Further delay probably gives modelling centres more time but pushes back the "official" CMIP7-based numbers (inference).

### Gaps
- I could not confirm the exact SR Cities approval-session dates or location beyond "March 2027". I found no date or location for the resumed IPCC-65 or for IPCC-66.

## 4. New CMIP7 ScenarioMIP scenarios vs SSPs; plausibility debate

### Takeaway
ScenarioMIP-CMIP7 (van Vuuren et al., GMD 19, 2627, 2026) replaces the SSPx-y labels with seven "marker" pathways: High (H), High-to-Low (HL), Medium (M), Medium-to-Low (ML), Low (L), Low-to-Negative (LN) and Very Low (VL). The set drops an SSP5-8.5-type world. The new "High" is based on SSP3 with about half the cumulative CO2 of SSP5-8.5, and 2100 warming spans about 1.6–3.3 °C (emulator estimates) vs about 1.5–4.7 °C for the CMIP6 SSPs.

### Cited Findings
- Paper: "The Scenario Model Intercomparison Project for CMIP7 (ScenarioMIP-CMIP7)", GMD 19, 2627 (2026). Seven markers: H, HL, M, ML, L, LN, VL. — [GMD](https://gmd.copernicus.org/articles/19/2627/2026/); [PDF](https://gmd.copernicus.org/articles/19/2627/2026/gmd-19-2627-2026.pdf); [EGUsphere preprint](https://egusphere.copernicus.org/preprints/2025/egusphere-2024-3765/egusphere-2024-3765.pdf)
- Scenario meanings (IIASA ScenarioMIP Explorer and the paper):
  - **H:** rollback of current policies, emissions rising to 2100.
  - **M:** continuation of present-day policies.
  - **ML:** current policies, then after a delay a pathway toward net zero.
  - **HL:** high-emissions trajectory that later declines, an overshoot at high concentrations.
  - **L, LN, VL:** the Paris-relevant range. LN is about 1.5 °C at 2100 with high overshoot relative to VL.

  — [IIASA ScenarioMIP Explorer](https://scenariomip.apps.ece.iiasa.ac.at/); [WCRP ScenarioMIP page](https://wcrp-cmip.org/mips/scenariomip/)
- Renaming: VL was formerly "Very Low Low Overshoot (VLLO)" and LN was formerly "Very Low High Overshoot (VLHO)". The 2024 proposal used labels like "Medium Overshoot (MO)" and "Low Overshoot (LOS)", so older papers use different names. — [WCRP: CMIP7 scenarios endorsed](https://wcrp-cmip.org/cmip7-scenarios-endorsed-by-wcrp/); [2024 proposal PDF](https://wcrp-cmip.org/wp-content/uploads/2024/04/24-04-15_ScenarioMIP-CMIP7-proposal_final.pdf); [O'Neill ISIMIP slides, Apr 2024](https://www.isimip.org/documents/798/ONeill_scenariomip_ISIMIP_apr24.pdf)
- Warming in 2100 (emulator, preliminary; ESM runs pending): range 1.6–3.3 °C, vs 1.5–4.7 °C for the SSP set. H ≈ 3.3 °C with roughly half the cumulative CO2 of SSP5-8.5 (≈3,820 vs ≈7,600 GtCO2 over 2024–2100). M ≈ 2.9 °C. ML ≈ 2.3 °C. VL peaks ≈1.8 °C mid-century and falls back to near 1.5 °C by 2100. — [Carbon Brief explainer](https://www.carbonbrief.org/explainer-the-cmip7-emissions-scenarios-and-how-they-explore-future-climate-change); [WCRP CMIP7 scenarios explainer 2026](https://www.wcrp-climate.org/news/science-highlights/2413-cmip7-scenarios-explainer-2026); [IAMC explainer](https://www.iamconsortium.org/?p=23732)
- The WCRP summary notes that, with climate-system uncertainty (e.g. high sensitivity), warming could still exceed 4 °C by 2100 under H. — [WCRP explainer](https://www.wcrp-climate.org/news/science-highlights/2413-cmip7-scenarios-explainer-2026)
- Discrepancy: 2100 CO2 emissions in H are given as about 71 GtCO2/yr by AEI and others, but 53–55 Gt by Carbon Brief, vs about 126–128 Gt for SSP5-8.5. AEI says H runs about 0.9 °C cooler than SSP5-8.5 like-for-like. — [AEI, "RCP8.5 is officially dead"](https://www.aei.org/commentary/rcp8-5-is-officially-dead/); [Carbon Brief](https://www.carbonbrief.org/explainer-the-cmip7-emissions-scenarios-and-how-they-explore-future-climate-change)
- **Plausibility debate:** Hausfather & Peters (Nature, 2020) argued SSP5-8.5 is highly unlikely, SSP3-7.0 unlikely, and SSP2-4.5 closer to current policy. Hausfather's January 2025 update put current-policy warming at about 2.7 °C by 2100 (central-estimate range 2.3–3.0 °C). — [summary in arXiv 2401.08674](https://arxiv.org/pdf/2401.08674); [Wikipedia SSP article](https://en.wikipedia.org/wiki/Shared_Socioeconomic_Pathways) (secondary). Pielke Jr. judges the new H "highly unlikely, though plausible" (fossil fuels at 73% of 2100 primary energy). — [Pielke Jr., Substack](https://rogerpielkejr.substack.com/p/is-the-new-high-climate-scenario). A 10-million-member ensemble study on the relevance of high-forcing scenarios. — [Nature Communications (2024)](https://www.nature.com/articles/s41467-024-52437-9). Synthesis of the "8.5" debate. — [Open Climate](https://openclimate.org/the-8-5-scenarios-a-synthesis/)
- Note: partisan outlets (e.g. RedState, Sept 2026) present the scenario revision as an "IPCC about-face". This misframes it: ScenarioMIP is a WCRP/IAM-community activity, and the change is about emissions plausibility, not climate sensitivity. — [WCRP explainer](https://www.wcrp-climate.org/news/science-highlights/2413-cmip7-scenarios-explainer-2026) (for the actual framing)

### Inferences
- For planning, a rough mapping (my approximation, not official) is: M ≈ between SSP2-4.5 and SSP3-7.0; H ≈ SSP3-7.0-like with somewhat lower forcing; VL/L ≈ SSP1-1.9/SSP1-2.6. A toolset should store scenario-to-GWL mappings rather than hard-code SSP names.
- Dropping SSP5-8.5 does not remove high-end physical risk. High-sensitivity models running H, and long-term sea-level commitment, still produce severe outcomes. Planners doing stress tests (e.g. critical infrastructure) should keep a high-end storyline. GWL 3–4 °C is a natural way to express it.

### Gaps
- 2100 warming for L, LN and HL was not found in accessible excerpts. Exact CMIP7 experiment IDs (e.g. "scen7-..." names) and extension-to-2300/2500 details not confirmed.
- I did not locate a specific 2025–2026 Hausfather & Peters commentary on CMIP7 scenarios.

## 5. Current warming status and the Global Warming Level (GWL) approach

### Takeaway
Long-term (human-induced) warming was about 1.37–1.4 °C in 2025 and is rising at about 0.27 °C per decade. 2024 (1.60 °C, ERA5) was the first calendar year above 1.5 °C, and 2023–2025 was the first three-year period averaging above 1.5 °C. At current rates, long-term 1.5 °C is reached around 2030. GWLs (1.5/2/3/4 °C) separate the "what" from the "when", which makes them robust to scenario choice and to hot models. That makes them well suited to planning.

### Cited Findings
- C3S (ERA5): 2025 was the third-warmest year, 1.47 °C above pre-industrial (0.01 °C cooler than 2023, 0.13 °C cooler than 2024's 1.60 °C). 2023–2025 was the first three-year period averaging above 1.5 °C. Current long-term warming is about 1.4 °C by all three C3S methods. 1.5 °C long-term is expected around 2030 at current emission rates. — [Copernicus: 2025 third hottest year](https://climate.copernicus.eu/copernicus-2025-was-third-hottest-year-record); [C3S Global Climate Highlights 2025 report](https://climate.copernicus.eu/sites/default/files/custom-uploads/GCH-2025/GCH2025-full-report.pdf)
- Indicators of Global Climate Change 2025 (Forster et al., ESSD 18, 3889, 2026; published ~June 2026): human-induced warming about 1.37 °C in 2025, rate about 0.27 °C per decade (2016–2025). Remaining 1.5 °C carbon budget about 130 GtCO2 from the start of 2026 (≈3 years of current emissions). GHG emissions at an all-time high of about 54.6 GtCO2e/yr (2015–2024 average). — [Copernicus summary](https://climate.copernicus.eu/global-warming-reached-137degc-2025); [ESSD](https://essd.copernicus.org/articles/18/3889/2026/); [ESSD news](https://www.earth-system-science-data.net/about/news_and_press/2026-06-11_indicators-of-global-climate-change-2025-annual-update-of-key-indicators-of-the-state-of-the-climate-system-and-human-influence.html); [preprint](https://essd.copernicus.org/preprints/essd-2026-287/essd-2026-287-manuscript-version3.pdf). Conflict: one secondary review quotes 80 GtCO2 (67% probability) from 1 Jan 2026. The probability framing behind the difference is unresolved. — [Climate:Change review](https://www.climatechangebh.org.uk/perspectives/book-review-indicators-of-global-climate-change-2025)
- WMO State of the Global Climate Update (COP30, Nov 2025): Jan–Aug 2025 was 1.42 ± 0.12 °C above pre-industrial. 2015–2025 are the 11 warmest years in the 176-year record. SG Celeste Saulo: it will be "virtually impossible" to limit warming to 1.5 °C in the next few years without temporarily overshooting. — [WMO press release](https://wmo.int/news/media-centre/2025-set-be-second-or-third-warmest-year-record-continuing-exceptionally-high-warming-trend)
- WMO decadal update: about 70% chance that the 2025–2029 five-year mean exceeds 1.5 °C. — [WMO Global Annual to Decadal Update 2025–2029](https://wmo.int/resources/publication-series/wmo-global-annual-decadal-climate-update/wmo-global-annual-decadal-climate-update-2025-2029)
- The full WMO State of the Global Climate 2025 (WMO-No. 1342, ~March 2026) is cited in literature, but I did not read its text. **[UNVERIFIED details]**
- **GWLs:** AR6 links SSP/RCP narratives to GWLs "as a complement", because for many variables the geographic pattern of change at a given GWL is largely independent of scenario and timing. The AR6 WGI Interactive Atlas provides regional changes at GWLs of 1.5, 2, 3 and 4 °C. — [IPCC AR6 WGI Atlas](https://www.ipcc.ch/report/ar6/wg1/chapter/atlas/); [AR6 WGII Ch.1](https://www.ipcc.ch/report/ar6/wg2/downloads/report/IPCC_AR6_WGII_Chapter01.pdf)

### Inferences
- With ~1.4 °C long-term warming in 2025 and ~0.27 °C/decade, a GWL of 1.5 °C is around 2030, and 2 °C is plausibly around the 2040s–2050s under current-policy-like pathways. This is my extrapolation, not a cited projection, and depends on scenario and aerosols.
- For the toolset, GWL-indexed hazard layers (e.g. rainfall depth-duration-frequency uplift at +1.5/+2/+3 °C) plus a separate "when" lookup per scenario make the products robust to the SSP-to-CMIP7 transition and to hot-model screening. Two caveats: sea level is strongly time- and path-dependent (committed rise), so it should not be expressed purely by GWL, and aerosol-driven regional patterns can break the GWL pattern-scaling assumption.

### Gaps
- No authoritative source found mapping GWL crossing years to the new CMIP7 scenarios (needs ESM output not yet available).

## 6. Km-scale / storm-resolving global models

### Takeaway
Global km-scale models (about 2.5–10 km) have moved from 40-day DYAMOND experiments to multi-decadal coupled runs. Examples: nextGEMS 30-year runs at 5–10 km; DestinE Climate DT ICON/IFS-FESOM/IFS-NEMO at about 5 km covering 1990–2049, plus storylines; an 11-year X-SHiELD run. They resolve deep convection explicitly and improve extremes, diurnal cycles and mesoscale organization. Resolution alone does not fix some long-standing biases (double ITCZ, excess land precipitation). Ensembles are tiny and the runs are costly, so they complement rather than replace CMIP ensembles.

### Cited Findings
- **DestinE Climate Change Adaptation Digital Twin (Climate DT):** three models (ICON, IFS-NEMO, IFS-FESOM). Atmosphere/land about 5 km, ocean/sea ice 5–10 km, hourly output. It can also run standard CMIP-protocol simulations. New simulations give a consistent dataset for 1990–2049. — [GMD 19, 2821 (2026)](https://gmd.copernicus.org/articles/19/2821/2026/); [ECMWF Climate DT page](https://destine.ecmwf.int/climate-digital-twin/); [ACM/SC paper](https://dl.acm.org/doi/10.1145/3712285.3771790)
- **[RELEASED]** New Climate DT simulations announced 18 May 2026. Storyline simulations available on the DestinE platform with a viewer app (8 June 2026). AQUA quality-assessment framework paper (26 Aug 2026). — [ECMWF news: storyline app](https://destine.ecmwf.int/news/new-app-enables-users-to-explore-destines-kilometre-scale-climate-storylines/); [Climate DT news](https://destine.ecmwf.int/news/climate-change-adaptation-digital-twin-a-window-to-the-future-of-our-planet/)
- **[PLANNED]** DestinE phase 3 runs June 2026 to June 2028, with a stated aim of improving AI weather and climate prediction. — [phys.org, Feb 2026](https://phys.org/news/2026-02-destination-earth-digital-twin-ai.html)
- Early user evaluation of DestinE km-scale data for Alpine renewable energy. — [arXiv 2511.05584](https://arxiv.org/pdf/2511.05584)
- **nextGEMS** showed 30-year coupled simulations at 5–10 km are feasible. — [GEWEX abstract overview](https://www.gewexevents.org/wp-content/uploads/Abstract-Overview-Digital-Earth.pdf)
- **DYAMOND-Winter evaluation (JAMES 2026):** model grids include SCREAM 3.0 km, SHiELD 3.25 km, GEM 5.0 km. Higher resolution alone does not remove the double-ITCZ and excessive land precipitation biases. — [JAMES 2026, doi 10.1029/2025MS005258](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2025MS005258)
- GSRMs resolve deep convection explicitly and do better than coarser models on precipitation extremes, diurnal cycles and mesoscale organization. — [arXiv 2604.25447 (Köppen-Geiger evaluation of GSRMs)](https://arxiv.org/pdf/2604.25447)
- **X-SHiELD (GFDL):** global 3.25 km, 79 levels. An 11-year physics-based simulation, among the longest GSRM runs to date, was used to train the AI emulator/downscaler HiRO-ACE. — [GFDL SHiELD](https://www.gfdl.noaa.gov/shield/); [arXiv 2512.18224 (HiRO-ACE)](https://arxiv.org/pdf/2512.18224)
- **E3SM SCREAM:** km-scale configuration of the E3SM Atmosphere Model (EAMxx), built for GPU/heterogeneous exascale computing. — [JAMES 2026](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2025MS005258). CESM3 storm-resolving dycore effort (StormSPEED). — [NCAR slides](https://www.cesm.ucar.edu/sites/default/files/2024-06/jablonowskicesmhighresjune2024.pdf)
- AI emulation of storm-resolving atmosphere at global scale is emerging as a way to cut cost. — [arXiv 2606.31248](https://arxiv.org/html/2606.31248v1)

### Inferences
- For urban flood planning, km-scale output (hourly, ~5 km) is the first global source that resolves convective storm structure. But a 5 km cell is still coarser than urban catchments, and single-member runs cannot give return-period statistics on their own. Use them as storylines and to calibrate scaling relations, not as standalone design values.
- Expected trajectory: km-scale climate information will reach users mainly through DestinE platform access (European focus, but global data) and AI emulators trained on GSRMs. These are not part of the CMIP7 Fast Track.

### Gaps
- No published compute-cost figures (core-hours/energy per simulated year) were retrieved. DestinE data access terms (who can access which data) not confirmed. I did not verify whether HighResMIP2 is part of CMIP7.

## 7. Earth system model advances relevant to hydrology and sea level

### Takeaway
The CMIP7 cycle adds interactive ice sheets in some ESMs and an ice-sheet intercomparison (ISMIP7) designed to deliver AR7 sea-level contributions. Ice-sheet response remains the largest source of uncertainty in sea-level projections. The land and land-ice data requests expand hydrology-relevant output.

### Cited Findings
- ISMIP7 aims to produce consensus ice-sheet sea-level contributions under CMIP forcing, combining standalone ice-sheet models and coupled ESMs, and is designed to finish in time for AR7. — [ISMIP](https://www.ismip.org/); [UB 2024 workshop](https://arts-sciences.buffalo.edu/geological-and-climate-hazards/news-events/latest-news/ice-sheet-model-intercomparison-project-for-cmip7-2024-workshop.html)
- ESM–ice-sheet coupling focus group: members from every CMIP group developing ice-sheet coupling. It works on protocols to show where coupling changes sea-level interpretation. — [ISMIP coupling focus group](https://www.ismip.org/participants/focus-groups/coupling-ism-esm); [CESM 2025 slides](https://www.cesm.ucar.edu/sites/default/files/2025-06/2025cesmsmith.pdf)
- Some CMIP7 ESMs will run new simulations with interactive ice sheets. The ice-sheet variables in the data request build on ISMIP6 and mostly provide boundary conditions for standalone ice-sheet ensembles. — [GMD 19, 3129 (2026), CMIP7 land and land-ice data request](https://gmd.copernicus.org/articles/19/3129/2026/)
- ISMIP7 Antarctic basal-melt calibration protocol, 2026 preprint. — [EGUsphere 2026-5337](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-5337/)
- Ice-sheet response is the largest uncertainty in sea-level projections, and there is no dedicated funding for the sea-level projection work. — [ISMIP7 workshop page](https://www.tilmeld.dk/ismip7workshop)

### Inferences
- For coastal planning in 2026–2028, AR6-era sea-level projections (and national products derived from them) remain the operative basis. ISMIP7/AR7 updates will arrive with the AR7 WGI report (timing tied to the deadlock). The toolset should parameterize sea-level-rise inputs (scenario, quantile, year) so they can be swapped, and should carry a low-likelihood/high-impact ice-sheet storyline.
- The land/hydrology improvements in the CMIP7 data request (more land-ice and land variables) will help derive runoff and soil-moisture drivers, but local flood modelling will still need downscaling and hydrological models.

### Gaps
- No primary source retrieved for AR6 sea-level numbers or specific land-surface/hydrology model upgrades (e.g. river routing, groundwater, irrigation) in CMIP7 ESMs. These need a targeted follow-up.
