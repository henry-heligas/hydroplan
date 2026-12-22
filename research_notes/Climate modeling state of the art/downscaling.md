# Climate Downscaling: State of the Art (as of 2026-10-26)

Scope: how coarse GCM/ESM projections (~100-250 km) are turned into local, planning-relevant data, using dynamical, statistical and machine-learning (ML) methods. Written for someone building a hydrology/geospatial toolset for climate-forward master planning.

Source-quality legend: items marked **[web, this session]** were checked against search or fetch results on 2026-10-26. Items marked **[bkg]** are well-known peer-reviewed papers cited from the researcher's background knowledge. Their DOIs are standard, but they were not re-fetched this session, so the report writer should treat their exact numbers with a little extra caution. Two primary sites could not be reached from the research sandbox (loca.ucsd.edu and developer.nvidia.com returned DNS errors), so LOCA2 and NVIDIA details come from secondary or official mirror sources.

---

## 1. Dynamical downscaling: CORDEX, convection-permitting models (CPMs) and example datasets

### Takeaway
Dynamical downscaling with regional climate models (RCMs) at 12-50 km (CORDEX) is mature, but the CMIP6 generation (CORDEX-CMIP6) is **still in production in late 2026**, and most regions do not yet have complete, released ensembles. Convection-permitting models (CPMs, about 2-4 km) are the only physically based route to credible **sub-daily (hourly) rainfall extremes**. They remain small ensembles: few driving GCMs, short time slices or pseudo-global-warming (PGW) designs. Released examples include UKCP Local 2.2 km, the EURO-CORDEX FPS-Convection ensemble and NCAR/USGS CONUS404 plus CONUS404-PGW.

### Cited Findings
**CORDEX-CMIP6 status (planned or in progress, not complete)**
- CORDEX keeps a "living" tracker of planned and ongoing CMIP6 downscaling runs by domain, scenario and experiment. There is no single consolidated completion count for 2026. — [cordex.org](https://cordex.org/?p=4423) [web, this session]
- CORDEX-CORE CMIP6 runs (the common ~25 km multi-domain "core" set) are underway on ECMWF HPC. A 2026 special-project report says about 30 simulated years were done, with more than 90% of the 20 million SBU allocation already used. The project was under-budgeted because of a unit-conversion error, and the target article deadline is 15 March 2027. — [ECMWF special project report 2026 (spdktorr)](https://www.ecmwf.int/sites/default/files/special_projects/2026/spdktorr-2026-report1.pdf) [web, this session; search-summary attribution, verify which ECMWF report holds which statement]
- A planned 12 km pan-African CMIP6 downscaling was behind schedule as of June 2026 because runtimes were much longer than expected. — [ECMWF special project 2026 reports](https://www.ecmwf.int/sites/default/files/special_projects/2026/spgrkara-2026-report1.pdf) [web, this session; attribution to a specific report not confirmed]
- Med-CORDEX Phase 3 was still in its ERA5-driven evaluation stage in May 2026, and its CMIP6 driving model had not yet been selected. — [ECMWF special project request 2026 (spesmilo)](https://www.ecmwf.int/sites/default/files/special_projects/2026/spesmilo-2026-request.pdf) [web, this session]
- In 2025 the EURO-CORDEX community agreed to hold the EURO-CORDEX6 (CMIP6-driven) data release until the end of 2025. Current release status could not be confirmed. — [ECMWF special project report 2024 (spdkchri)](https://www.ecmwf.int/sites/default/files/special_projects/2024/spdkchri-2024-report1.pdf) [web, this session]
- A CORDEX workshop at ICTP in May 2026 was meant to coordinate literature for IPCC AR7 WGI, including new CORDEX-CMIP6 simulations and **AI-based RCM emulators**. A new CORDEX Project Office is being set up. — [ICTP event timetable](https://indico.ictp.it/event/11298/timetable/); [WCRP JSC-47 CORDEX presentation](https://www.wcrp-climate.org/documents/JSC/JSC47/Presentations/WCRP-JSC-47-CORDEX.pdf) [web, this session]

**NA-CORDEX (released, CMIP5-driven)**
- NA-CORDEX holds RCM output for most of North America, driven by reanalysis and CMIP5 GCMs, at 0.22° (~25 km) and 0.44° (~50 km) for 1950-2100. — [McGinnis & Mearns 2021, Climate Services](https://impacts.ucar.edu/en/publications/building-a-climate-service-for-north-america-based-on-the-na-cord/) [web, this session]
- Five impacts-relevant variables are bias-corrected, and both raw and bias-corrected daily data are available. — [NA-CORDEX dataset listing](https://dagshub.com/datasets/na-cordex-north-american-component-of-the-coordinated-regional-downscaling-experiment/) [web, this session; secondary mirror, primary is na-cordex.org]
- A Des Moines River study using NA-CORDEX found bias correction improved precipitation totals, seasonality and spatial pattern, but improved correlation for only one RCM. It notes there is no accepted threshold for how much correction can be applied before projections are distorted. — [NSF PAR record](https://par.nsf.gov/biblio/10334243) [web, this session]

**Why CPMs matter for sub-daily extremes**
- At 2.2 km, convection is resolved explicitly rather than parameterised, giving "a much more realistic representation of hourly precipitation characteristics". — [Kendon, WCRP extremes workshop slides](https://wcrp-climate.org/GRANDCHALLENGES/ClimateExtremes/MCliX2015/documents/1530_kendonOslo_extremes_Oct15_3.pdf); [Met Office UKCP CPM projections report](https://www.metoffice.gov.uk/pub/data/weather/uk/ukcp18/science-reports/UKCP-Convection-permitting-model-projections-report.pdf) [web, this session]
- In a UK test of 4 km, 2.2 km and 1.5 km grids, the 2.2 km model performed as well as 1.5 km on most metrics at much lower cost. Added value decreases as grids get finer while compute cost rises steeply. Physics choices can matter as much as grid spacing. — [Newcastle eprint](https://eprints.ncl.ac.uk/267640) [web, this session]
- Landmark result: the 1.5 km UK CPM projected future increases in hourly rainfall intensity in summer that the 12 km parameterised RCM did not capture. — Kendon et al. 2014, Nature Climate Change, [doi:10.1038/nclimate2258](https://doi.org/10.1038/nclimate2258) [bkg]
- Review of convection-permitting climate modelling: CPMs improve the diurnal cycle, hourly extremes and orographic precipitation, but are costly and have small ensembles. — Prein et al. 2015, Rev. Geophys., [doi:10.1002/2014RG000475](https://doi.org/10.1002/2014RG000475); Lucas-Picher et al. 2021, WIREs Climate Change, [doi:10.1002/wcc.731](https://doi.org/10.1002/wcc.731) [bkg]

**UKCP Local 2.2 km (released)**
- UKCP18 was the first national scenario set to include climate information at about 2.2 km, on par with operational weather forecasting. It is a 12-member ensemble that downscales only Hadley Centre model variants, so it samples a **narrower uncertainty range** than the UKCP global or probabilistic projections. It is high-emissions only (RCP8.5). — [UKCP CPM report](https://www.metoffice.gov.uk/pub/data/weather/uk/ukcp18/science-reports/UKCP-Convection-permitting-model-projections-report.pdf); [UKCP18 Local 2021 update report](https://www.metoffice.gov.uk/pub/data/weather/uk/ukcp18/science-reports/ukcp18_local_update_report_2021.pdf) [web, this session]
- A pan-European CPM study found a relatively muted summer response in some high-impact metrics, with much larger increases in autumn and winter. These runs feed CORDEX-FPS and EUCP. — [EGU2020-2357](https://meetingorganizer.copernicus.org/EGU2020/EGU2020-2357.html?pdf) [web, this session]

**EURO-CORDEX Flagship Pilot Study (FPS) on Convection (released for research)**
- The FPS-Convection is a multi-model CPM ensemble (~2-3 km) over the Alps and Central Europe. Its first evaluation and scenario papers show improved hourly extremes relative to 12 km RCMs, with multi-model agreement on intensification of heavy hourly precipitation. — Coppola et al. 2020, Clim. Dyn., [doi:10.1007/s00382-018-4521-8](https://doi.org/10.1007/s00382-018-4521-8); Ban et al. 2021, Clim. Dyn., [doi:10.1007/s00382-021-05708-w](https://doi.org/10.1007/s00382-021-05708-w) [bkg]

**US WRF-based: CONUS404 and CONUS404-PGW (released); CONUS-Futures (in progress)**
- **CONUS404** is a 4 km WRF hydroclimate "reanalysis" (dynamical downscaling of ERA5) over CONUS. It was produced by NCAR with USGS. — [NCAR RAL dataset page](https://ral.ucar.edu/dataset/conus404-and-conus404-pgw); Rasmussen et al. 2023, BAMS, [doi:10.1175/BAMS-D-21-0326.1](https://doi.org/10.1175/BAMS-D-21-0326.1) [web this session for page, bkg for paper]
- **CONUS404-PGW** is a pseudo-global-warming counterpart: the same WRF set-up, forced with ERA5 plus CESM2/LENS2-derived climate-change perturbations. It replays the historical weather sequence in a warmer climate, so it supports event-based "what would this storm look like warmer" analysis. — [USGS data release](https://www.usgs.gov/data/conus404-pgw-four-kilometer-long-term-regional-hydroclimate-reanalysis-perturbed-pseudo-global); [NCAR impacts page](https://impacts.ucar.edu/en/datasets/conus404-pgw-four-kilometer-long-term-regional-hydroclimate-reana/); [CIRES Rendezvous 2025 poster](https://insidecires.colorado.edu/rendezvous/uploads/Rendezvous_2025_9326_1746557084.pdf) [web, this session]
- Sources disagree on the period: older records say 1980-2021, while newer USGS metadata says water years 1980-2024 (45 years). A **bias-adjusted 1 km** version exists in which air temperature and precipitation are downscaled and bias-adjusted, and the other variables are only downscaled. It is about 65 TB and cannot easily be downloaded through standard protocols. Access is via NCAR GDEX and USGS ScienceBase. — [ScienceBase item](https://sciencebase.gov/catalog/item/671650f9d34ebf903f48b607); [ScienceBase folder](https://sciencebase.gov/catalog/folder/65ff28d3d34e64ff1548df1b); [USGS water catalog](https://water.usgs.gov/catalog/datasets/b697c2e0-919d-40e8-a070-78618f5356d1) [web, this session]
- **CONUS-Futures (planned or in progress):** CESM2 Large Ensemble members are being downscaled onto the same 4 km WRF grid for 2025-2063 on NOAA's Gaea supercomputer. — [CIRES Rendezvous 2025 poster](https://insidecires.colorado.edu/rendezvous/uploads/Rendezvous_2025_9326_1746557084.pdf) [web, this session]

### Inferences
- For hourly or sub-daily design storms (urban drainage, small catchments, flash flood), only CPM output (UKCP Local, FPS-Convection, CONUS404-PGW) gives physically credible changes in intensity. These datasets have very few driving GCMs, so they should be used as storylines or scaling factors (for example, % change per °C), not as the full uncertainty envelope.
- CONUS404-PGW captures thermodynamic change (warmer, moister) applied to historical storms. By design it does not represent changes in storm tracks or frequency (dynamics).
- A toolset built in 2026-2027 should design ingestion for CORDEX-CMIP6 (CMIP6 data request, ESGF or cloud) but not assume complete coverage. CMIP5-driven CORDEX (including NA-CORDEX) remains the main complete RCM ensemble for many regions.

### Gaps
- No confirmed list of which CORDEX-CMIP6 domains have publicly released, ESGF-published data as of October 2026. Check cordex.org and ESGF directly.
- Whether EURO-CORDEX6 data were actually released after the end-2025 embargo is unconfirmed.
- The release status of CONUS-Futures outputs is unconfirmed (the poster describes planned runs).
- No 2026 source located for NA-CORDEX CMIP6 plans.

---

## 2. Statistical downscaling and bias correction: LOCA2, STAR-ESDM, NEX-GDDP-CMIP6, BCSD, QDM, CHELSA, ISIMIP3b

### Takeaway
For the US, **LOCA2** (~6 km, 27 CMIP6 GCMs) and **STAR-ESDM** (~4-6 km) are the reference daily products. They underpin NCA5, and a federal (DOE/LLNL) validation judged both scientifically sound. Both under-represent the most extreme daily precipitation by roughly 5-10% and should not be read at single grid cells. Globally, **NEX-GDDP-CMIP6** (0.25°, daily, 4 SSPs, now v2) and **ISIMIP3b** (0.5°, trend-preserving BASD), along with **CHELSA-CMIP6** (1 km, built on ISIMIP3b, mostly monthly or climatological), are the standard options. All of them assume a stationary bias or transfer function, and none adds physically new sub-daily information.

### Cited Findings
**LOCA2 (Scripps; released; US)**
- LOCA2 (Pierce et al. 2023) downscales daily Tmax, Tmin and precipitation from **27 CMIP6 GCMs** to a **1/16° (~6 km)** grid over CONUS (plus parts of Mexico and Canada). Training data are a modified Livneh2015 dataset ("Livneh-unsplit"). Coverage is 1950-2014 historical and 2015-2100 under **SSP2-4.5, SSP3-7.0 and SSP5-8.5**. — [USGS NCCV LOCA2 documentation](https://apps.usgs.gov/nccv/loca2/nccv2_documentation_v2.pdf); [USGS LOCA2 roadway-design data release](https://www.usgs.gov/data/cmip6-loca2-temperature-and-precipitation-variables-resilient-roadway-design-1950-2100) [web, this session]
- **Versioning matters:** release **v20240915** of CMIP6-LOCA2 includes methodological changes to improve precipitation extremes. USGS derived products adopt it. — [USGS ScienceBase item](https://sciencebase.gov/catalog/item/6553ac33d34ee4b6e05c3f19) [web, this session]
- LOCA2's developers built a new precipitation training set because Livneh2015 depicts weaker precipitation extremes than observed. — [Pierce et al. 2023, JHM, LOCA2 precip extremes](https://cirrus.ucsd.edu/~pierce/papers/Pierce_et_al_JHM_2023_LOCA2_precip_extremes_VoR.pdf); [LOCA v1 vs v2 page](https://loca.ucsd.edu/?p=294) (unreachable from sandbox) [web, this session]
- NCA5 used weighted LOCA2 ensembles, with the 18 models in the NRCC listing weighted roughly 0.03-0.08 each. — [NRCC webinar Jan 2024](https://www.nrcc.cornell.edu/workshops/webinars/2024/01/present_1.pdf) [web, this session]
- California's Fifth Assessment uses "hybrid" LOCA2 alongside WRF dynamical downscaling. — [California Energy Commission data justification memo (Pierce)](https://www.energy.ca.gov/sites/default/files/2024-03/04_HybridDownscaling_DataJustificationMemo_Pierce_Adopted_ada.pdf) [web, this session; title only checked]
- Original LOCA method: analog-based localized constructed analogs. — Pierce et al. 2014, JHM, [doi:10.1175/JHM-D-14-0082.1](https://doi.org/10.1175/JHM-D-14-0082.1) [bkg]

**STAR-ESDM (Texas Tech / ATMOS; released; used in NCA5)**
- STAR-ESDM uses signal processing (Fourier filtering and kernel density estimation) to decompose a time series into long-term trend, annual cycle and daily variability distribution. It bias-corrects each component and recombines them at the predictand's resolution. In perfect-model tests it closely matches a high-resolution version of the same GCM, **except for the most extreme temperature and precipitation values**. — Hayhoe et al. 2024, Earth's Future 12(7), [doi:10.1029/2023EF004107](https://doaj.org/article/ad24855971954618b681df6fed6a99ec); [Conservation Gateway summary](https://www.conservationgateway.org/collections/climate/star-esdm-a-generalizable-approach-to-generating-high-resolution-climate-projections-through-signal-decomposition/) [web, this session]
- STAR-ESDM is trained on **NClimGrid-Daily**, while LOCA2 is trained on Livneh-unsplit. — [DOE/LLNL validation report v2.0](https://eesm.science.energy.gov/sites/default/files/2024-12/ValidationDownscaledProducts%20v2_0.pdf) [web, this session]

**Joint LOCA2 and STAR-ESDM validation (DOE/LLNL, 2023; v2.0 Dec 2024)**
- Both products are judged "scientifically sound and of high quality" for the variables and observations examined. Extreme precipitation intensity (99.9th percentile of daily precipitation) is about **5-10% low** across the Midwest and Northeast in both. — [Validation report 2023](https://climatemodeling.science.energy.gov/sites/default/files/2023-10/Validation%20of%20LOCA2%20and%20STAR-ESDM%20Statistically%20Downscaled%20Products.pdf); [v2.0](https://eesm.science.energy.gov/sites/default/files/2024-12/ValidationDownscaledProducts%20v2_0.pdf) [web, this session]
- The report says "particular care should be taken when drawing conclusions at the scale of individual grid points (~5km). Use of area-integrated precipitation (at scales of at least 25km) is recommended whenever possible." Its findings apply only to the data versions it tested. — same sources [web, this session]
- A 2024 GMD study found both methods generally preserve expected covariance in convective events, but **dampen the future intensification of frontal precipitation** that GCMs and RCMs show. For LOCA2 this means a notable underestimate of future frontal-event intensity. — [GMD Dec 2024 (DOAJ record)](https://doaj.org/article/c6b9fc7552fb40919cbd74ced97c81e1); [LBL news](https://newscenter.lbl.gov/?p=53020) [web, this session]

**NASA NEX-GDDP-CMIP6 (released; global)**
- A global, daily, **0.25°** product derived from CMIP6 under the four Tier-1 SSPs (SSP1-2.6, SSP2-4.5, SSP3-7.0, SSP5-8.5). Versions 1.0, 1.1 and 1.2 were followed by **v2.0**, whose Tech Note was last updated 31 May 2025 and includes sections on trend adjustment and revision history. — [NASA NCCS dataset page](https://www.nccs.nasa.gov/services/data-collections/land-based-products/nex-gddp-cmip6); [v2 Tech Note](https://www.nccs.nasa.gov/sites/default/files/NEX-GDDP-CMIP6-v2-Tech_Note.pdf); [Purdue RCAC mirror](https://docs.rcac.purdue.edu/datasets/meteorological/NEXGDDP) [web, this session]
- Not every GCM has every variable and scenario combination. — [EPA EnviroAtlas derived dataset](https://catalog.data.gov/dataset/enviroatlas-projected-change-in-minimum-temperature-by-12-digit-huc-for-hawaii) [web, this session]
- Method: a BCSD-type approach (bias correction by quantile mapping, then spatial disaggregation) trained on GMFD observations. About 35 GCMs are included, with variables tas, tasmax, tasmin, pr, hurs, huss, rlds, rsds and sfcWind. — Thrasher et al. 2022, Scientific Data, [doi:10.1038/s41597-022-01393-4](https://doi.org/10.1038/s41597-022-01393-4) [bkg]

**ISIMIP3b and CHELSA-CMIP6 (released; global)**
- ISIMIP3b climate input uses **ISIMIP3BASD v2.5.0** against **W5E5 v2.0** (WFDE5 over land merged with ERA5 over ocean, 1979-2019, daily, global, **0.5°**). The workflow bias-adjusts at native GCM resolution against aggregated observations, then applies stochastic statistical downscaling to 0.5°. Older datasets use v2.4.1 with W5E5 v1.0, so check versions. — [ISIMIP3b bias adjustment page](https://www.isimip.org/gettingstarted/isimip3b-bias-adjustment/); [fact sheet](https://www.isimip.org/documents/413/ISIMIP3b_bias_adjustment_fact_sheet_Gnsz7CO.pdf); [ISIMIP data DOI](https://data.isimip.org/10.48364/ISIMIP.842396) [web, this session]
- ISIMIP3BASD is trend-preserving: it is a parametric quantile mapping that preserves GCM trends across quantiles. — Lange 2019, GMD, [gmd-12-3055-2019](https://gmd.copernicus.org/articles/12/3055/2019/gmd-12-3055-2019.pdf) [web, this session]
- **CHELSA-CMIP6 (1 km)** takes ISIMIP3b-adjusted models as input. Some models show **spatial interpolation artefacts inherited from ISIMIP3b's statistical downscaling**, which CHELSA states it cannot remove. A `chelsa_cmip6` Python package is available. — [CHELSA file specification](https://www.envidat.ch/dataset/21d662b7-9c59-41da-aa82-7d8a879b8db7/resource/aa676d1f-5f7f-479b-af20-26066b0537d1/download/chelsa_file_specification_bioclim_plus.pdf) [web, this session]
- A **daily** global 1 km CHELSA-based product (precipitation, radiation, Tmin, Tmean, Tmax) existed only as a test dataset per a DKRZ report. Treat it as **not a finished release**. — [DKRZ report 0820](https://luv.dkrz.de/media/2022/report_0820.pdf) [web, this session]

**Methods: BCSD, QDM and known pitfalls**
- **Quantile delta mapping (QDM)** preserves model-projected relative changes in quantiles, which matters for precipitation extremes, unlike standard quantile mapping, which can distort trends. — Cannon, Sobie & Murdock 2015, J. Climate, [doi:10.1175/JCLI-D-14-00754.1](https://doi.org/10.1175/JCLI-D-14-00754.1) [bkg]
- **Quantile mapping is not downscaling.** Applied from coarse to fine scales it inflates variance and misrepresents local extremes and spatial structure. This includes the "drizzle problem", where GCMs produce too many light-rain days and wet-day frequency must be corrected. — Maraun 2013, J. Climate, [doi:10.1175/JCLI-D-12-00821.1](https://doi.org/10.1175/JCLI-D-12-00821.1) [bkg]
- Pitfalls include the stationarity assumption (that the transfer function holds in the future), sensitivity to the training observations, and poor performance at high-temperature extremes and near coasts. — Lanzante et al. 2018, BAMS, "Some pitfalls in statistical downscaling of future climate", [doi:10.1175/BAMS-D-17-0046.1](https://doi.org/10.1175/BAMS-D-17-0046.1) [bkg; not found in this session's search]
- **BCCA underestimates annual precipitation by up to -250 mm** over CONUS, giving unreasonable hydrology. Excluding BCCA, the choice of downscaling method contributes 1.5-3 times less runoff spread than the choice of hydrologic model with default parameters. — [USGS publication 70189206](https://pubs.usgs.gov/publication/70189206) [web, this session]
- In the western US snow-dominated region, MACA and LOCA preserved GCM-simulated change magnitudes better than older methods. The authors urge careful evaluation of downscaled data before driving hydrologic models. — [USGS publication 70203193](https://pubs.usgs.gov/publication/70203193) [web, this session]
- NCAR maintains a downscaling methods comparison matrix (hydro-climate-eval). — [NCAR downscaling methods matrix](https://hydro.rap.ucar.edu/hydro-climate-eval/data/downscalingMethodsMatrix.html) [web, this session; contents not fetched]

### Inferences
- **US daily T and P for planning:** ingest both LOCA2 (v20240915 or later) and STAR-ESDM. They are the NCA5 pair, they use different training observations and algorithms, and comparing them gives a cheap method-uncertainty check. Aggregate precipitation to at least 25 km or to HUC or catchment scale before reading extremes.
- **Global baseline:** NEX-GDDP-CMIP6 v2 (0.25°) for multi-GCM daily fields. ISIMIP3b if the toolset will pair with ISIMIP impact-model outputs (for example, global hydrology runoff and discharge). CHELSA-CMIP6 for 1 km climatologies or bioclim variables, not for daily extremes.
- None of these products are sub-daily. Hourly design storms need CPM-based scaling or temperature-scaling approaches applied on top.
- Statistical products inherit the GCM's large-scale change. Their extremes reflect both the GCM and the transfer method, and the method can damp change (as the frontal-precipitation finding shows).

### Gaps
- The full v2.0 change list and known issues for NEX-GDDP-CMIP6 were not retrieved; read the Tech Note's revision history.
- Exact STAR-ESDM grid, GCM count and scenarios, and the official access point for the NCA5 STAR-ESDM release, were not confirmed this session.
- Whether loca.ucsd.edu lists a version newer than v20240915 could not be checked because the site was unreachable from the sandbox.
- No found 2026 source on hydrology products (VIC or other land-surface runs) driven by LOCA2 or STAR-ESDM.

---

## 3. ML and generative downscaling: CorrDiff, diffusion, GANs, super-resolution

### Takeaway
Generative ML downscaling (especially diffusion models such as NVIDIA's CorrDiff) is advancing quickly. It produces realistic km-scale fields far faster than numerical models and is **used operationally in weather settings (vendor-reported)**. For **climate-projection** downscaling it remains largely **research or pilot-stage** as of late 2026, because extrapolation to unseen climates, physical consistency and uncertainty calibration are unresolved. CORDEX is formally exploring AI-based RCM emulators for AR7, but I found no widely adopted, peer-reviewed, ML-downscaled multi-GCM projection dataset intended for planning.

### Cited Findings
- **CorrDiff** ("Residual Corrective Diffusion Modeling for Km-scale Atmospheric Downscaling", Mardani et al.) pairs a UNet regression of the mean with a diffusion model that corrects the residual. It maps 25 km input to 2 km output over Taiwan, does well on MAE and CRPS, and reproduces spectra and distributions. It runs at least 22 times faster on one GPU than the numerical model that generated its training data, using about 1,300 times less energy. — [arXiv:2309.15214v4](https://arxiv.org/abs/2309.15214v4) [web, this session]
- A 2026 GMD paper adapts CorrDiff to China at 3 km: a domain about 40 times larger, upper-air variables on six pressure levels and a global residual connection. It reports lower MAE than the CMA-MESO operational baseline for almost all variables. — [GMD 19, 9235, 2026](https://gmd.copernicus.org/articles/19/9235/2026/) [web, this session]
- **Operational use (weather, vendor-reported):** NVIDIA reports adoption by The Weather Company, G42 and Tomorrow.io. A secondary news summary says the Israel Meteorological Service uses Earth-2 CorrDiff in daily operations. A commercially usable CorrDiff-US model is trained on GEFS-to-HRRR, and the model card warns it may perform poorly on inputs that differ from its training data. — [NVIDIA NGC model card](https://catalog.ngc.nvidia.com/orgs/nim/nvidia/models/earth2-corrdiff-us-gefs-hrrr/-/model-card/explainability); [build.nvidia.com CorrDiff model card](https://build.nvidia.com/nvidia/corrdiff/modelcard); [hyper.ai summary](https://hyper.ai/en/stories/d28352ea31a2d49778a76c200450a536) [web, this session; vendor or secondary, no independent verification found]
- NVIDIA has published a developer blog on applying Earth-2 to unlock local detail in coarse climate projections. The page was not reachable for detail. — [NVIDIA blog](https://developer.nvidia.com/blog/how-to-unlock-local-detail-in-coarse-climate-projections-with-nvidia-earth-2) [web, this session; contents unverified]
- A critical review of ML downscaling from 2010 to 2025 identifies a "**performance paradox**": models with strong historical skill can degrade under non-stationary climate shift. CNNs capture spatial structure but **smooth extremes**, while generative models (GANs, diffusion) reproduce high-intensity events better at the cost of complexity. Physics-informed models and better uncertainty quantification are the main remedies. — [NSF PAR record 10703595](https://par.nsf.gov/biblio/10703595-machine-learning-climate-downscaling-critical-review-methodologies-physical-consistency-operational-applications) [web, this session; full text embargoed until 1 Jan 2027]
- Perfect-prognosis ML downscaling (trained on observations) has an open question over extrapolating to future emissions scenarios. RCM-emulation, trained on RCM output, is the alternative design. — González-Abad & Gutiérrez 2024 review, as summarised in [sotaverified listing](https://sotaverified.org/papers/are-deep-learning-methods-suitable-for) [web, this session; secondary]
- Models trained on perfect, coarsened reanalysis often **degrade when fed independent GCM or emulator output**, with weaker spatial consistency and underestimated extremes (Reddy et al. 2025, as cited). A 2026 preprint downscales LUCIE emulator output from about 300 km to about 25 km with diffusion, training on ERA5 for 2000-2009. — [arXiv:2602.13416](https://arxiv.org/html/2602.13416v1) [web, this session]
- CPMGEM, a diffusion emulator of a UK convection-permitting model, maps 60 km GCM inputs to 8.8 km precipitation. — [arXiv:2407.14158](https://arxiv.org/abs/2407.14158) [web, this session, via an AI-generated summary page; verify against the paper]

### Inferences
- For a 2026-2027 planning toolset, ML-downscaled projections are best treated as **experimental add-ons**, such as rapid ensemble enlargement or CPM-emulation storylines. They are not a primary source of record for design values, because there is no community-standard evaluation, archive or agency endorsement yet.
- RCM or CPM emulators, trained on CPM output and applied to many GCMs, are the most promising route to cheap, large ensembles of sub-daily extremes. Watch the CORDEX AI-emulator activity for AR7.

### Gaps
- No peer-reviewed, publicly released multi-GCM CMIP6 projection dataset made with CorrDiff or a similar diffusion model was confirmed.
- No independent verification of the vendor operational claims was found.
- No CORDEX protocol document for emulator evaluation was retrieved.

---

## 4. Guidance on choosing a downscaled product for local hydrology and flood studies

### Takeaway
Consistent guidance: use **multiple GCMs and more than one downscaling method**, choose the method by the variable and timescale that matter (daily totals versus sub-daily extremes versus snow), validate against local observations, and aggregate spatially rather than trusting single ~5 km pixels. In the US, NCA5 settled on LOCA2 plus STAR-ESDM. NOAA Atlas 15, the planned replacement for Atlas 14 IDF curves with a climate-change volume, is the expected future reference for design rainfall, but **its national release could not be confirmed as of October 2026**.

### Cited Findings
- The DOE/LLNL validation of the NCA5 downscaled products recommends area-integrated precipitation at 25 km or more and caution at the ~5 km grid point. — [Validation report v2.0](https://eesm.science.energy.gov/sites/default/files/2024-12/ValidationDownscaledProducts%20v2_0.pdf) [web, this session]
- Downscaling method choice changes hydrologic projections: BCCA is unreasonable, and hydrologic model choice can dominate method choice. Evaluate downscaled forcing over the area of interest before driving hydrology models. — [USGS 70189206](https://pubs.usgs.gov/publication/70189206); [USGS 70203193](https://pubs.usgs.gov/publication/70203193) [web, this session]
- Little attention is given to downscaling-method choice in hydrologic impact studies. — Fowler, Blenkinsop & Tebaldi 2007, [Newcastle abstract](https://www.staff.ncl.ac.uk/h.j.fowler/abstract23.htm) [web, this session]
- A cost-saving design runs CPM downscaling only on high-risk days flagged by a classifier, which flags well under 10% of days while capturing essentially all extreme days. — [Meredith, Rust & Ulbrich 2018, HESS](https://hess.copernicus.org/articles/22/4183/2018/hess-22-4183-2018.html) [web, this session]
- **NOAA Atlas 15:** Volume 1 covers present-day estimates from observed trends, and Volume 2 covers future estimates from climate models. CONUS data were scheduled for 2026, and Alaska, Hawaii and the territories for 2027. A Montana pilot was released in late 2024. Work paused in mid-2025 and then resumed, with reports of approval through FY2026. One NOAA spokesperson described the national volume as based exclusively on historical gauge data, which conflicts with the Volume 2 plan. — [NOAA Atlas 15 flyer](https://www.weather.gov/media/owp/hdsc_documents/NOAA_Atlas_15_Flyer.pdf); [ASFPM pilot note](https://www.floods.org/annual-legislative-activities/atlas-14/noaa-atlas15-extreme-precipitation-pilot-dataset-released-for-review/); [WaterISAC](https://www.waterisac.org/tlpclear-noaas-atlas-15-update-moving-ahead-to-update-us-precipitation-estimates); [NBC Palm Springs, Jul/Aug 2025](https://www.nbcpalmsprings.com/2025/08/03/trump-administration-resumes-work-on-atlas-15-flash-flood-risk-database) [web, this session]
- EPA's NCA5 tools webinar lists the NCA5 Atlas and StoryMaps as resources. — [EPA webinar PDF, Feb 2025](https://www.epa.gov/system/files/documents/2025-02/508-compliance-nca5-epa-tools-and-resources-webinar-pdf.pdf) [web, this session]

### Inferences
- A suggested ingestion stack for the toolset:
  - **US daily T and P:** LOCA2 and STAR-ESDM.
  - **US event-scale or hourly:** CONUS404 (historical) and CONUS404-PGW (warmer replay), plus Atlas 15 Volume 2 once released.
  - **Global:** NEX-GDDP-CMIP6 v2 and ISIMIP3b, with CHELSA for 1 km climatologies.
  - **Europe and UK sub-daily:** UKCP Local and FPS-Convection.
  - **Regional RCM:** CORDEX (CMIP5 now, CMIP6 as released).
- Store method, version and GCM metadata per layer, and display inter-method spread rather than a single number.

### Gaps
- Climate Toolbox (climatetoolbox.org) and regional guidance documents (for example the California Fifth Assessment guidance and NYC Panel on Climate Change) were not retrieved this session.
- The official NCA5 technical documentation on downscaling choice was not fetched.
- Atlas 15 national release status as of October 2026 is unconfirmed.

---

## 5. Critiques: added value, false precision and inter-method spread for extremes

### Takeaway
Higher resolution does not automatically mean more information. Added value from RCMs is clearest for orography, coastlines and sub-daily convective extremes (CPMs). Statistical methods add local detail but no new physics, can damp or distort change signals in extremes, and present ~1-6 km grids that imply **false precision** relative to their real skill. Spread between methods for precipitation extremes is material and should be carried as uncertainty.

### Cited Findings
- "Added value" of higher-resolution RCMs was a founding open question for NA-CORDEX: how to establish it and with which metrics. — [Mearns & Gutowski 2013 slides](https://www2.cesm.ucar.edu/events/wg-meetings/2013/presentations/joint/mearns.pdf) [web, this session]
- Comparing EURO-CORDEX 12 km and 50 km runs showed both need bias correction, and tested whether added value persists after correction. — [Clim. Dyn. doi:10.1007/s00382-015-2865-X](https://www.doi.org/10.1007/S00382-015-2865-X) [web, this session]
- CPM added value diminishes beyond about 2.2 km while cost rises steeply, and physics choices matter as much as resolution. — [Newcastle eprint](https://eprints.ncl.ac.uk/267640) [web, this session]
- Both NCA5 statistical products underestimate 99.9th-percentile daily precipitation by about 5-10% in parts of the US, and the authors warn against reading single ~5 km pixels. — [DOE validation](https://eesm.science.energy.gov/sites/default/files/2024-12/ValidationDownscaledProducts%20v2_0.pdf) [web, this session]
- Statistical methods (LOCA2 especially) damp future frontal-precipitation intensification compared with GCMs and RCMs. — [GMD 2024 (DOAJ)](https://doaj.org/article/c6b9fc7552fb40919cbd74ced97c81e1) [web, this session]
- STAR-ESDM matches high-resolution GCM targets except at the most extreme values. — [Hayhoe et al. 2024](https://doaj.org/article/ad24855971954618b681df6fed6a99ec) [web, this session]
- CHELSA's 1 km fields carry interpolation artefacts inherited from upstream ISIMIP3b. — [CHELSA spec](https://www.envidat.ch/dataset/21d662b7-9c59-41da-aa82-7d8a879b8db7/resource/aa676d1f-5f7f-479b-af20-26066b0537d1/download/chelsa_file_specification_bioclim_plus.pdf) [web, this session]
- UKCP Local samples only one GCM family, giving a narrower uncertainty range than the coarser UKCP products. Finer is not more complete. — [UKCP CPM report](https://www.metoffice.gov.uk/pub/data/weather/uk/ukcp18/science-reports/UKCP-Convection-permitting-model-projections-report.pdf) [web, this session]
- ML downscaling's "performance paradox": historical skill does not guarantee skill under non-stationary climate. — [NSF PAR 10703595](https://par.nsf.gov/biblio/10703595-machine-learning-climate-downscaling-critical-review-methodologies-physical-consistency-operational-applications) [web, this session]
- Quantile mapping used as downscaling inflates variance and misrepresents local extremes. — Maraun 2013, [doi:10.1175/JCLI-D-12-00821.1](https://doi.org/10.1175/JCLI-D-12-00821.1) [bkg]

### Inferences
- In the toolset UI, show results at aggregated scales (catchment, HUC-10/12, at least 25 km for precipitation extremes) by default. Show ensemble and method ranges, and label sub-daily values as derived from CPMs, scaling or storylines.
- GCM choice usually dominates downscaling-method spread for the mean. For extremes and hydrology, method and hydrologic-model choice can be comparable or larger, so a multi-method design is justified.

### Gaps
- No found quantitative cross-product comparison (LOCA2 vs STAR-ESDM vs NEX-GDDP vs CONUS404-PGW) of future changes in daily or sub-daily precipitation extremes over US cities.
- No explicit literature critique on "false precision" was retrieved this session, although the theme is implicit in the validation-report guidance.
