# AI/ML Weather and Climate Models: State of the Art (as of 2026-10-26)

Scope: global ML prediction/emulation models (not downscaling). Readiness is judged against what a hydrology/geospatial toolset for climate-forward master planning would need: precipitation, extremes, local usability, and multi-decadal projections under unseen forcing.
Evidence labels: **[PR]** peer-reviewed, **[PP]** preprint or conference abstract, **[VENDOR]** developer, agency or press claim without independent verification here, **[2ND]** secondary or aggregator summary.

## Medium-range weather: model landscape, skill vs IFS, precipitation/extremes, and operational adoption by 2026

### Takeaway
For global medium-range (1–15 day) forecasting, ML models are mature and in operational use. ECMWF has run AIFS Single since Feb 2025 and AIFS ENS since Jul 2025, both upgraded to v2 in May 2026. NOAA has run AIGFS, AIGEFS and the hybrid HGEFS since Dec 2025. On average they match or beat physics-based models on most headline scores. They are weaker on record-breaking extremes, intense precipitation and tropical-cyclone intensity.

### Cited Findings
**ECMWF AIFS**
- AIFS Single (deterministic) became operational in February 2025. AIFS ENS (51-member ensemble) became operational on 1 July 2025 and runs alongside the physics-based IFS. [VENDOR, Jul 2025] — [ECMWF news: ensemble AI forecasts become operational](https://www.ecmwf.int/en/about/media-centre/news/2025/ecmwfs-ensemble-ai-forecasts-become-operational); [ECMWF: AI forecasts become operational](https://www.ecmwf.int/node/29308)
- At launch, ECMWF said AIFS ENS "outperforms state-of-the-art physics-based models for many measures, including surface temperature, with gains of up to 20%". It runs at about 31 km, against 9 km for the physics ensemble, and ECMWF is exploring hybrid systems. It is reported as more than 10x faster with about 1,000x lower energy use. [VENDOR, Jul 2025] — [ECMWF news](https://www.ecmwf.int/en/about/media-centre/news/2025/ecmwfs-ensemble-ai-forecasts-become-operational)
- AIFS Single and AIFS ENS were upgraded to v2 on 12 May 2026. Output is under CC-BY 4.0, which allows commercial reuse with attribution. Forecasts run 4x daily to 15 days on a ~0.25° grid. [VENDOR, 2026; from search summary of the ECMWF data page, not opened directly] — [ECMWF AIFS machine-learning data](https://www.ecmwf.int/en/forecasts/datasets/aifs-machine-learning-data)
- Independent 2026 work treats AIFS ENS as an operational baseline, for example in a comparison of AIFS and IFS ensemble 10 m wind forecasts. [PP, EGU26] — [EGU26-20244](https://meetingorganizer.copernicus.org/EGU26/EGU26-20244.html)

**NOAA**
- On 17 Dec 2025, NOAA/NCEP implemented three operational models: AIGFS (deterministic), AIGEFS (AI ensemble) and HGEFS. HGEFS is a hybrid "grand ensemble" that combines AIGEFS with the physics-based GEFS. [VENDOR, Dec 2025] — [HPCwire/NOAA release](https://www.hpcwire.com/aiwire/2025/12/17/noaa-deploys-new-generation-of-ai-driven-global-weather-models/); [insideHPC](https://insidehpc.com/2025/12/noaa-deploys-ai-driven-global-weather-models/)
- The lineage goes from GraphCastGFS v2.0 to the experimental "EAGLE" system to the operational AIGFS/AIGEFS v1.0. [VENDOR/2ND] — [HPCwire](https://www.hpcwire.com/aiwire/2025/12/17/noaa-deploys-new-generation-of-ai-driven-global-weather-models/); [NOAA repository](https://repository.library.noaa.gov/view/noaa/67485)
- NOAA reports these results [VENDOR, Dec 2025] — [HPCwire](https://www.hpcwire.com/aiwire/2025/12/17/noaa-deploys-new-generation-of-ai-driven-global-weather-models/):
  - AIGFS improves skill over GFS for many large-scale features and reduces tropical-cyclone track error at long leads.
  - v1.0 shows a degradation in TC intensity forecasts.
  - One 16-day forecast uses about 0.3% of the compute of GFS and takes about 40 minutes.
  - HGEFS "consistently outperforms" both the AI-only and physics-only ensembles in initial testing.

**Google DeepMind (GraphCast, GenCast, WeatherNext)**
- GraphCast is a deterministic graph neural network trained on ERA5 at 0.25°. Its code and weights are on GitHub. [PR, Science 2023; arXiv version] — [GraphCast arXiv 2212.12794](https://arxiv.org/pdf/2212.12794)
- GenCast (diffusion ensemble), Nature, DOI 10.1038/s41586-024-08252-9 [PR, Dec 2024] — [DeepMind blog](https://deepmind.google/discover/blog/gencast-predicts-weather-and-the-risks-of-extreme-conditions-with-sota-accuracy/); [Nature Asia press release](https://www.natureasia.com/ja-jp/nature/pr-highlights/15107):
  - It beat ECMWF ENS on 97.2% of 1,320 targets, and on 99.8% at lead times over 36 h.
  - Results come from a 2019 hindcast, with training data up to 2018.
  - It was better on extreme heat, cold and high wind, and on tropical-cyclone tracks.
  - One 15-day ensemble member takes about 8 minutes on one TPU v5.
  - Caveat: this is one test year, and ENS was then a lower-resolution configuration.
- WeatherNext 2 was announced in Nov 2025 and is based on a Functional Generative Network (FGN). Google says it is 8x faster than its predecessor and gives up to 1-hour resolution. It is available through Earth Engine, BigQuery and Vertex AI early access, and powers Search, Gemini, Pixel and the Maps Weather API. [VENDOR, Nov 2025] — [9to5Google](https://9to5google.com/2025/11/17/google-weathernext-2/); [TechRepublic](https://www.techrepublic.com/article/news-google-deepmind-weathernext/)
- The underlying paper is "Skilful joint probabilistic weather forecasting from marginals" (arXiv 2506.14285). A third-party reimplementation states that there is no official public implementation or weights for WeatherNext 2. [PP; 2ND] — [Hugging Face reimplementation note](https://huggingface.co/OneScience-Group/WeatherNext2)
- A claim that WeatherNext 2 beats its predecessor on "99.9% of variables" appears only in secondary coverage. **Unverified.** — [Decrypt (es)](https://decrypt.co/es/349071/google-revela-nuevo-modelo-de-ia-meteorologica-con-pronosticos-mas-rapidos-y-precisos/)

**Microsoft Aurora**
- Bodnar et al., "A foundation model for the Earth system", Nature 641:1180–1187, May 2025, DOI 10.1038/s41586-025-09005-y. It is a 1.3B-parameter 3D Swin Transformer with Perceiver encoder/decoder, pretrained on more than 1M hours of data. The paper says it beats operational forecasts on air quality, ocean waves, TC tracks and high-resolution weather at much lower cost. [PR, May 2025] — [RePEc record](https://ideas.repec.org/a/nat/nature/v641y2025i8065d10.1038_s41586-025-09005-y.html); [UvA news](https://www.uva.nl/en/content/news/news/2025/05/breakthrough-ai-model-could-transform-how-we-prepare-for-natural-disasters.html)
- Secondary claims, unverified against the paper: TC 5-day tracks beat 7 operational centres; about 5,000x faster than IFS; beats chemistry models 74% of the time. [2ND] — [Cambridge repository](https://www.repository.cam.ac.uk/items/f0e6bfa3-a070-49c4-8a96-15bd015bea17)

**NVIDIA FourCastNet 3**
- Released July 2025 under Apache 2.0, marked "ready for commercial/non-commercial use". It is served through the Earth-2 / Earth2Studio stack. [VENDOR, Jul 2025] — [Hugging Face model card](https://huggingface.co/nvidia/fourcastnet3/blob/main/README.md); [NGC catalog](https://catalog.ngc.nvidia.com/orgs/nvidia/teams/earth-2/models/fourcastnet3)

**Extremes: record-breaking events**
- A KIT and University of Geneva study [PP Aug 2025 → PR Science Advances 2026] — [arXiv 2508.15724](https://arxiv.org/html/2508.15724v1); [KIT press release 040/2026](https://www.kit.edu/kit/english/pi_2026_040_physics-based-weather-models-more-reliable-than-ai-for-extreme-events.php):
  - IFS-HRES "consistently outperforms" GraphCast, Pangu-Weather and FuXi on record-breaking heat, cold and wind events in 2018 and 2020.
  - The AI models underestimate the frequency and intensity of records: they underpredict hot records and overpredict cold records.
  - Errors grow with the margin by which a record is broken.
  - The AI models remain good on average.
  - The authors call for more verification before sole reliance in early-warning settings.
- Counterpoint: one case study found GraphCast predicted the unprecedented 2024 Dubai rainfall well. [2ND] — [Resilience.org summary (May 2026)](https://www.resilience.org/stories/2026-05-18/traditional-models-still-outperform-ai-for-extreme-weather-forecasts/)

**Precipitation**
- CONUS study (GraphCast vs GFS/IFS, day-ahead precipitation) [PR] — [NSF PAR record](https://par.nsf.gov/biblio/10596371-comparison-ai-weather-prediction-numerical-weather-prediction-models-day-precipitation-forecasts):
  - GraphCast scores better on error metrics but predicts intense precipitation less often.
  - The NWP models handle intensity better but struggle with location.
- Ecuador, 30 stations, 2023–24 [PP, EGU26] — [EGU26-7988](https://meetingorganizer.copernicus.org/EGU26/EGU26-7988.html?pdf):
  - AIFS had the best overall skill and GraphCast the lowest.
  - The physics-based DestinE was best at identifying extreme precipitation events.
- Luxembourg flash floods [PP; summary only, not opened] — [EGUsphere 2026-3655](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-3655/egusphere-2026-3655-ATC1.pdf):
  - At a 20 mm/6 h threshold, WRF had CSI 0.160, AIFS 0.141 and GraphCast 0.114.
  - The ranking reverses as the threshold rises.
- China, 334 stations, 2022–25: GraphCast's heavy-precipitation advantage weakens out of sample, and tail-skill intervals include zero beyond day 1. [PP; summary only, not opened] — [Research Square rs-11259821](https://www.researchsquare.com/article/rs-11259821)
- Extreme Weather Bench, a 2026 framework for evaluating high-impact events, shows the community moving beyond RMSE-type scores. [PP, May 2026] — [arXiv 2605.01126](https://arxiv.org/pdf/2605.01126)

**WMO**
- June 2025: the WMO Executive Council (EC-79) adopted an AI action plan and created a Joint Advisory Group on AI. The plan keeps national met services as the "single authoritative voice" on warnings. [Institutional, Jun 2025] — [WMO Meteoworld Jun 2025](https://wmo.int/resources/meteoworld/meteoworld-june-2025/wmo-executive-council-acts-artificial-intelligence)
- WMO Secretary-General Saulo, July 2025: "AI still faces limitations, especially for local high-impact events. These must be addressed before deployment." [Institutional] — [WMO action plan news](https://wmo.int/node/31112)
- Draft resolutions for the extraordinary Congress (Oct 2025) [Institutional draft; outcome not confirmed] — [WMO Cg-Ext(2025) document](https://extranet.wmo.int/edistrib_exped/grp_Semicircular/_en/1606266315-312367-LCF-CNF-Cg-Ext%282025%29_en.pdf):
  - A Congress statement calling all stakeholders to collaborate on AI/ML prediction.
  - Technical guidelines on "AI-based Earth System Prediction (AI-ESP)".
  - A new WIPPS strategy that accounts for AI.

### Inferences
- By late 2026, "AI global medium-range forecasting" is operational at ECMWF and NOAA. It is not experimental. The leading operational pattern is hybrid: AI runs alongside physics, and NOAA's grand ensemble mixes the two. AI is not replacing physics outright.
- For planning-relevant hazards such as flood-producing rainfall, record heat and TC intensity, the independent evidence (mostly 2025–26) consistently shows a gap between AI and physics models at the tail. Average-skill headline claims, such as GenCast's 97.2% and ECMWF's "up to 20%", are not evidence of skill on extremes.
- For a planning toolset, these models matter mainly for operational forecasting and early warning, and possibly for generating large ensembles of synthetic weather. They do not give future-climate design values.

### Gaps
- Pangu-Weather (Nature 2023), FuXi and the original FourCastNet: I did not fetch primary sources in this pass. They appear here only as baselines in the KIT extremes study.
- AIFS v2 (May 2026) skill changes, especially for precipitation: ECMWF pages could not be fetched (DNS failure) and I found no independent verification.
- Independent peer-reviewed verification of NOAA AIGFS/HGEFS claims: none found.
- Adoption by other agencies (CMA, UK Met Office, DWD, JMA, ECCC) in 2026 was not researched.
- ECMWF has been the de facto verification body (scorecards, AI Weather Quest). Its 2026 statements could not be retrieved directly.

## Climate timescales: NeuralGCM, ACE/ACE2, Samudra, coupled emulators, DLESyM, Spherical DYffusion. Stable multi-decadal runs? Out-of-distribution extrapolation?

### Takeaway
Stability is largely solved as of 2025–26. ACE2, SamudrACE, DLESyM and NeuralGCM at 2.8° all run stably for decades to millennia. Faithful response to unseen forcing is not solved. Several 2025–26 papers document unphysical responses when SST and CO2 are decoupled, ocean emulators that under-represent forced trends, and a "robustness gap" under distribution shift. None of these models is yet a substitute for CMIP-class GCMs for end-of-century projections.

### Cited Findings
**NeuralGCM (Google; hybrid dynamical core plus ML physics)**
- Released checkpoints (NeuralGCM docs) [VENDOR docs, current] — [NeuralGCM checkpoints](https://neuralgcm.readthedocs.io/en/stable/checkpoints.html):
  - The higher-resolution models are not stable at seasonal-to-climate timescales.
  - The 1.4° stochastic model is recommended for about 6 months.
  - The 2.8° stochastic models are recommended for multi-decadal runs.
  - Finer stochastic models are "in progress".
- A precipitation variant trained directly on IMERG satellite precipitation is described as the first hybrid model trained on precipitation observations. It runs at 2.8°, is stable for decadal simulations, and reportedly reduces precipitation bias and improves extremes and the diurnal cycle compared with GCMs and ERA5. [PP Dec 2024 (arXiv 2412.11973) → listed by Google as Science Advances 2026] — [Google Research pub page](https://research.google/pubs/neural-general-circulation-models-for-modeling-precipitation-2/); [arXiv 2412.11973](https://arxiv.org/html/2412.11973v1)

**ACE / ACE2 (Ai2 Climate Emulator)**
- ACE2 design [PR, npj Clim Atmos Sci, May 2025] — [arXiv 2411.11268](https://arxiv.org/html/2411.11268v1); [npj via DOAJ](https://doaj.org/article/95125273a05d4774a836db38118506b7):
  - 450M parameters, 6-hourly, 1°, 8 vertical layers.
  - It exactly conserves global dry air mass and moisture.
  - It can be stepped forward stably for arbitrarily many steps.
  - The authors themselves say its responses to separately changed SST and CO2 are "not entirely realistic".
- A 2025 study evaluated ACE's radiative response to SST patterns, a test of its physical sensitivity. [PP] — [arXiv 2502.10893](https://arxiv.org/pdf/2502.10893)
- A June 2026 ACE study (arXiv 2606.07928) [PP; aggregator summaries only] — [EmergentMind summary of 2606.07928](https://www.emergentmind.com/papers/2606.07928):
  - Earlier ACE versions were accurate only within narrow training support where SST and CO2 are correlated.
  - Abrupt 4xCO2 or SST perturbations gave unphysical results.
  - A variant trained on random-CO2 data fixes much of this.
  - One of four 1000-year runs showed an upper-stratospheric shift.
- SamudrACE (ACE2 coupled to the Samudra 3D ocean) gives stable centuries-long coupled runs with low bias. It was trained on a 200-year pre-industrial control, so it is not validated for large warming. [PP, Sep 2025] — [arXiv 2509.12490](https://arxiv.org/html/2509.12490v1)

**Samudra (ocean emulator)**
- Dheeshjith et al., GRL 52, e2024GL114318 (2025) [PR, May 2025] — [arXiv 2412.03795](https://arxiv.org/html/2412.03795v4); [GRL via DOAJ](https://doaj.org/article/2dac4fa24e404ab98e4e1dc5d8deb7e5):
  - A ConvNeXt UNet emulator of GFDL OM4, trained on 1958–2022.
  - It covers SSH, velocities, temperature and salinity at full depth.
  - It shows no drift, is stable for centuries and is about 150x faster than OM4.
  - Key caveat: it "struggles to capture the correct magnitude of the forcing trends and simultaneously remain stable".

**DLESyM (Univ. of Washington)**
- A fully data-driven coupled atmosphere-ocean model with asynchronous coupling [PP Sep 2024 → published 2025] — [arXiv 2409.16247](https://arxiv.org/pdf/2409.16247); [UW news, Aug 2025](https://www.washington.edu/news/2025/08/25/ai-simulates-1000-years-of-climate); [Eos spotlight](https://eos.org/research-spotlights/machine-learning-simulates-1000-years-of-climate):
  - It simulates the current climate for 1000 years with negligible drift.
  - A 1000-year run takes about 12 h on one A100.
  - It "generally equals or outperforms" CMIP6 models on the evaluated metrics.
  - Note: the published claim is about the *current climate*, not a forced warming.
- A 2026 EGU abstract tests whether DLESyM's variability is physical or memorized. It notes runs of up to 3 millennia. [PP] — [EGU26-11509](https://meetingorganizer.copernicus.org/EGU26/EGU26-11509.html)

**Spherical DYffusion (UCSD / Ai2)**
- A generative (diffusion) climate emulator. Its developers say it projects 100 years of climate in 25 hours on lab GPU clusters. [VENDOR/2ND, 2025] — [Lab Manager](https://www.labmanager.com/accelerating-climate-modeling-with-generative-ai-33236)

**Out-of-distribution evidence (2026 preprints)**
- "No Epoch Like the Present" uses the seasonal cycle as a proxy for climate change and finds a "robustness gap" in hybrid ML emulators. It argues that robust emulation requires OOD generalisation. [PP, May 2026] — [arXiv 2605.22248](https://arxiv.org/pdf/2605.22248)
- A study of U-Net, ConvLSTM and ClimaX trained on 1850–2014 tests extrapolation to 2015–2023 and to other forcing scenarios. It finds an accuracy-vs-stability trade-off and warns that training on runs that already include future scenarios masks true OOD performance. [PP, Mar 2026] — [arXiv 2603.23043](https://arxiv.org/html/2603.23043v1)
- A mid-Holocene paper argues that matching the mean state of the training climate does not guarantee a correct forced response. It proposes paleoclimate as a ground-truthed OOD test. [PP, Aug 2026] — [papers.cool: arXiv 2608.13494](https://papers.cool/arxiv/2608.13494)

### Inferences
- Stable century-to-millennium runs are now routine. Stability is no longer the main readiness criterion. The live question is whether the forced response, especially how precipitation changes with warming, is physically right outside the training range. As of late 2026, the evidence says "not yet reliably". Several papers find that models cannot separate the effects of correlated forcings, or that they damp trends.
- Most climate emulators (ACE2, Samudra, DLESyM) are trained on and evaluated against one GCM or reanalysis. They therefore inherit that model's biases and add emulation error. They are best viewed as fast surrogates for exploring large ensembles or internal variability, not as independent sources of projections.
- Resolution (1–2.8°, roughly 100–300 km) is far too coarse for local hydrology without downscaling and bias correction.

### Gaps
- I found no peer-reviewed demonstration of a fully ML or hybrid model producing SSP-forced 21st-century precipitation changes that match CMIP6 GCMs at regional scale.
- Details of NeuralGCM's original Nature 2024 paper (Kochkov et al.) and its AMIP-style warming tests were not retrieved here.
- NVIDIA cBottle and other generative climate models were not covered.
- ACE2 variants ACE2-SOM and ACE2-SHIELD: only aggregator mentions were found.

## Climate emulators for scenario exploration (ClimateBench, FaIR/MAGICC, pattern scaling, ML emulators of GCMs) and use by planners

### Takeaway
For scenario-to-regional-pattern emulation, simple linear pattern scaling remains a hard-to-beat baseline. In the corrected ClimateBench analysis it still beats deep learning on temperature, and deep learning wins only on precipitation, once the noise from internal variability is controlled.

### Cited Findings
- Lütjens et al. (JAMES 2025) [PR, 2025] — [arXiv 2408.05288](https://arxiv.org/abs/2408.05288v2); [MIT DSpace](https://dspace.mit.edu/handle/1721.1/163594):
  - On ClimateBench, linear pattern scaling beat the 100M-parameter ClimaX foundation model on 3 of 4 regional surface variables.
  - The authors attribute this to internal-variability noise in the benchmark targets, which had 3 ensemble members.
  - With 50-member MPI-ESM1.2-LR ensemble targets, pattern scaling still wins on temperature, but deep learning can win on precipitation.
  - Deep learning emulators can overfit low-frequency internal variability.
  - Code is at github.com/blutjens/climate-emulator.

### Inferences
- A planning toolset can credibly chain three steps: a simple climate model for scenario global warming (FaIR or MAGICC, as used in IPCC AR6 WG1/WG3), then pattern scaling or ML emulation for regional temperature and precipitation, then bias-corrected or downscaled local data. ML adds value mainly for precipitation patterns and nonlinear responses. Benchmarks need large ensembles to be meaningful.

### Gaps
- FaIR/MAGICC documentation and how consultants use emulators in practice: no sources retrieved in this pass. Primary sources (the FaIR GitHub/papers and IPCC AR6 Ch.7 / Cross-Chapter Box 7.1) should be cited by the report writer from other researchers' notes, or flagged as unverified.
- I found no surveys of how planners or consultants use ML climate emulators.

## Known limitations: ERA5 training, smoothing of extremes, conservation, tail risk, non-stationarity, explainability

### Takeaway
The documented limitations are:
- Underestimation of record extremes and intense rain, and TC intensity (all confirmed in 2025–26).
- Inheritance of reanalysis or GCM biases.
- Conservation is only partially enforced (ACE2 conserves mass and moisture).
- A lack of verified out-of-distribution behaviour under non-stationary climate.

### Cited Findings
- AI models underestimate record-breaking extremes, and errors grow with record magnitude. [PR 2026] — [arXiv 2508.15724](https://arxiv.org/html/2508.15724v1)
- AI precipitation forecasts produce intense events less often (smoothing), and physics models win at high thresholds. [PR/PP] — [NSF PAR](https://par.nsf.gov/biblio/10596371-comparison-ai-weather-prediction-numerical-weather-prediction-models-day-precipitation-forecasts); [EGUsphere 2026-3655](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-3655/egusphere-2026-3655-ATC1.pdf)
- NOAA AIGFS v1.0 degrades TC intensity forecasts. [VENDOR] — [HPCwire](https://www.hpcwire.com/aiwire/2025/12/17/noaa-deploys-new-generation-of-ai-driven-global-weather-models/)
- AIFS ENS runs at 31 km, against 9 km for IFS ENS, which limits local detail. [VENDOR] — [ECMWF](https://www.ecmwf.int/en/about/media-centre/news/2025/ecmwfs-ensemble-ai-forecasts-become-operational)
- ACE2 conserves dry air mass and moisture exactly. This is explicit design, not the norm. [PR] — [arXiv 2411.11268](https://arxiv.org/html/2411.11268v1)
- Non-stationarity and OOD failures are documented in the ACE, Samudra and 2026 OOD papers above. [PR/PP]
- The WMO flags limitations "especially for local high-impact events". [Institutional] — [WMO](https://wmo.int/node/31112)

### Inferences
- Deterministic models trained with MSE loss blur extremes. Ensemble and generative models (GenCast, AIFS ENS, FGN) mitigate this but have not closed the record-extreme gap in independent tests. For design storms and return-period work, AI weather models should not be used to estimate tail statistics without validation against observations.

### Gaps
- No systematic explainability or interpretability assessment was retrieved.
- No study was found that quantifies energy-conservation errors across the leading models.

## Practical tools, open code, datasets and licensing

### Takeaway
A usable open stack exists. Licences differ by asset, so they must be checked per model.

### Cited Findings
| Asset | Licence | Notes | Source |
|---|---|---|---|
| ECMWF AIFS output | CC-BY 4.0 | Commercial reuse allowed with attribution | [ECMWF](https://www.ecmwf.int/en/forecasts/datasets/aifs-machine-learning-data) |
| NVIDIA FourCastNet 3 | Apache 2.0 | Commercial use permitted | [HF card](https://huggingface.co/nvidia/fourcastnet3/blob/main/README.md) |
| Earth2Studio | Apache-2.0 (per older listing) | Python inference framework. Each wrapped model and dataset keeps its own licence. | [PyPI 0.17.0](https://pypi.org/project/earth2studio/0.17.0/); [libraries.io](https://libraries.io/pypi/earth2studio) |
| GraphCast weights | CC BY-NC-SA 4.0 (non-commercial; secondary report) | Code is on GitHub | [arXiv 2408.14587](https://arxiv.org/pdf/2408.14587) |
| WeatherBench 2 | Not found | Open evaluation framework plus public ground-truth and baseline data | [arXiv 2308.15560](https://arxiv.org/pdf/2308.15560) |
| WeatherNext 2 | Commercial access only | Earth Engine, BigQuery, Vertex AI. No open weights. | [9to5Google](https://9to5google.com/2025/11/17/google-weathernext-2/); [HF note](https://huggingface.co/OneScience-Group/WeatherNext2) |
| Aurora | Commercial use requires contacting Microsoft (per summary) | — | [summary](https://ideas.repec.org/a/nat/nature/v641y2025i8065d10.1038_s41586-025-09005-y.html) |
| NeuralGCM | Not confirmed here | Public checkpoints | [docs](https://neuralgcm.readthedocs.io/en/stable/checkpoints.html) |
| Lütjens emulator | Not confirmed here | Code at github.com/blutjens/climate-emulator | [arXiv 2408.05288](https://arxiv.org/abs/2408.05288v2) |

Notes on the table:
- **Earth2Studio:** the current release licence was not confirmed. Check its LICENSE file.
- **GraphCast:** verify the weights licence in the DeepMind repository.
- **Aurora:** the commercial-use condition comes from the search summary; the repository should be verified.
- **ERA5:** the archive products are CC BY 4.0. [2ND] — [arXiv 2408.14587](https://arxiv.org/pdf/2408.14587)

### Inferences
- For commercial consulting, the cleanest paths are AIFS output (CC-BY) and FourCastNet 3 (Apache). GraphCast's original weights are non-commercial. WeatherNext 2 is a paid Google Cloud product.

### Gaps
- I did not verify licences for ACE2, Samudra, DLESyM, GenCast weights or the NeuralGCM code.

## Expert/institutional readiness assessments

### Takeaway
Institutions treat ML as operational and complementary for medium-range weather (ECMWF, NOAA, WMO action plan), with explicit caveats about local high-impact events. For climate projection, the 2026 literature is cautionary: out-of-distribution generalisation is called a "blind spot", and no institution endorses ML-only projections.

### Cited Findings
- ECMWF runs AIFS operationally and is exploring hybrids. [VENDOR] — [ECMWF](https://www.ecmwf.int/en/about/media-centre/news/2025/ecmwfs-ensemble-ai-forecasts-become-operational)
- NOAA's operational design is hybrid: HGEFS. [VENDOR] — [HPCwire](https://www.hpcwire.com/aiwire/2025/12/17/noaa-deploys-new-generation-of-ai-driven-global-weather-models/)
- WMO: the action plan, the AI-ESP guidelines in development, and the caveat on local extremes. [Institutional] — [WMO](https://wmo.int/resources/meteoworld/meteoworld-june-2025/wmo-executive-council-acts-artificial-intelligence)
- The KIT/Geneva authors call for more verification before relying on AI alone for early warning. [PR] — [KIT](https://www.kit.edu/kit/english/pi_2026_040_physics-based-weather-models-more-reliable-than-ai-for-extreme-events.php)
- The 2026 OOD preprints describe emulator reliability under future shifts as a poorly understood blind spot. [PP] — [arXiv 2605.22248](https://arxiv.org/pdf/2605.22248)

### Inferences
- The readiness ladder as of Oct 2026:
  - **Mature and operational:** global medium-range ensemble weather.
  - **Research-grade but promising:** stable climate emulation of the current climate and large-ensemble generation.
  - **Not ready:** ML-only multi-decadal projection of regional precipitation and extremes under high-emission futures.

### Gaps
- I did not retrieve a 2024–2026 review in Nature, BAMS or Reviews of Geophysics that gives a consensus readiness assessment. The report writer should not cite one unless another researcher found it.
- The outcome of the WMO extraordinary Congress (Oct 2025) and the status of the AI-ESP guidelines were not confirmed.
