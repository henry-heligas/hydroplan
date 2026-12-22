# Data and Tool Ecosystem for Climate-Informed Hydrology and Flood Analysis (as of 2026-10-26)

Method note: this was a time-boxed web pass of about 17 searches. I verified 2025-2026 status claims through search results wherever I could. Some entries say "background (not re-verified this session)". Those describe long-standing product facts (resolution, format, license) from official pages I know of; I did not re-check them today, and the report writer should treat them as lower confidence. Some search-result snippets came from summarizing tools. I did not fetch those pages in full, so I note where details are thin.

## 1. Climate data portals (CDS/ADS, ESGF, NASA, NOAA, CMRA/CRT) and 2025-2026 changes to US federal climate data

### Takeaway
The European infrastructure is stable and has modernized. The new Copernicus CDS has run since September 2024 and needs a new API endpoint and key. The US federal climate-information layer was badly disrupted in 2025:
- climate.gov was archived and its staff were fired.
- The NCA/USGCRP sites were deleted.
- NCA6 was halted.

Raw data services still mostly work: NEX-GDDP-CMIP6 on AWS, NWM data, and NOAA PFDS / Atlas 14. NGOs and former staff now host much of the lost interpretive and screening layer (climate.us, PEDP). Atlas 15 has been promised for 2026, but I could not confirm that it has been published.

### Cited Findings
**Copernicus CDS / ADS (ECMWF)**
- The CDS-Beta became the official new CDS on 26 Sept 2024 and the legacy CDS was decommissioned. API requests to the old system fail, and users must point `.cdsapirc` at `https://cds.climate.copernicus.eu/api` with the key from their new account page. — [ECMWF forum: Goodbye legacy CDS](https://forum.ecmwf.int/t/goodbye-legacy-climate-data-store-hello-new-climate-data-store-cds/6380)
- Downstream tools had to migrate. era5cli v2.0 moved back to `cdsapi`, which is now built on "datapi", and users had to re-register and get new keys. A later patch fixed netCDF downloads that broke because cdsapi changed its request format. New-CDS netCDF output differs from the legacy format, and some variables may be missing. — [era5cli GitHub](https://github.com/ewatercycle/era5cli); [era5cli releases](https://ost.ecosyste.ms/projects/42337/releases)
- ECMWF warned of disruptions during the launch of the new CDS. — [ECMWF forum: new CDS disruptions](https://forum.ecmwf.int/t/a-new-cds-soon-to-be-launched-expect-some-disruptions/1607)
- The preliminary ERA5 1950-1978 back-extension is deprecated and no longer available. The final back-extension is integrated into ERA5 instead. — [ECMWF forum: ERA5 back extension](https://forum.ecmwf.int/t/era5-back-extension-complete-now-available-from-the-climate-data-store-cds/1565)
- Background (not re-verified this session):
  - ERA5 is hourly, about 0.25° (~31 km), 1940-present.
  - ERA5-Land is hourly, about 0.1° (~9 km), 1950-present.
  - Both are free under the Copernicus licence after registration, delivered as GRIB/netCDF through the CDS API.
  - The C3S Atlas (successor to the IPCC WGI Interactive Atlas) and the CMIP6 subsets are served from the same CDS.
  - The ADS (atmosphere data store) moved to the same new infrastructure.
  - — [CDS](https://cds.climate.copernicus.eu/)

**NASA**
- NEX-GDDP-CMIP6 (global daily bias-corrected/downscaled CMIP6, 0.25°) is on the AWS Open Data Registry. All outputs have been CC0 since Sept 2022, and the registry says "no future updates planned". — [AWS Registry: NEX-GDDP-CMIP6](https://registry.opendata.aws/nex-gddp-cmip6)
- Scenario coverage conflicts between sources. The NASA NCCS page says the dataset covers all four Tier-1 SSPs. An AWS Marketplace listing says it covers two of the four. — [NASA NCCS](https://www.nccs.nasa.gov/services/data-collections/land-based-products/nex-gddp-cmip6); contradicted by [AWS Marketplace listing](https://aws.amazon.com/marketplace/pp/prodview-k6adk576fiwmm)
- The dataset is also in the Google Earth Engine catalog as `NASA/GDDP-CMIP6`. — [GEE catalog](https://developers.google.com/earth-engine/datasets/catalog/NASA_GDDP-CMIP6)

**NOAA climate.gov, Climate Explorer, CMRA, NCA**
- Nearly all staff maintaining climate.gov were fired on 31 May 2025. — [Columbia Sabin Center](https://climate.law.columbia.edu/content/nearly-all-staff-overseeing-climategov-terminated)
- The climate.gov homepage is now labelled "an ARCHIVED version of NOAA Climate.gov as of June 25, 2025". Content is not being updated or maintained, and users are pointed to noaa.gov/climate. — [climate.gov archive notice](https://content-drupal.climate.gov/)
- Former NOAA staff relaunched the content as an independent nonprofit site, climate.us. NPR reported this in June 2026. — [NPR via Houston Public Media, 2026-06-26](https://www.houstonpublicmedia.org/npr/2026/06/26/nx-s1-5869615/ex-noaa-employees-re-create-a-valuable-climate-data-site-shut-down-by-trump/); [My Modern Met](https://mymodernmet.com/noaa-scientists-relaunch-climate-us/). I could not fetch the article. The URL failed DNS resolution in this session, so the details come from search snippets.
- The National Climate Assessment and USGCRP (globalchange.gov) websites were deleted on 30 June / 1 July 2025. NASA first said it would host the reports, then reversed on 14 July 2025, saying it had "no legal obligations" to do so. — [Columbia Sabin Center](https://climate.law.columbia.edu/content/national-climate-assessments-removed-nasa-website); [Wikipedia: NCA](https://en.wikipedia.org/wiki/National_Climate_Assessment)
- NCA6 authors were dismissed and the contract cancelled in 2025, which effectively halted the report. NCA5 is still reachable via NOAA's library, the Wayback Machine and climate.us. I found no 2026 reporting that NCA6 has resumed. — [UCS](https://www.ucs.org/about/news/authors-forthcoming-sixth-national-climate-assessment-disbanded-trump-administration); [KMXT/NPR](https://www.kmxt.org/2025-07-01/the-white-house-took-down-the-nations-top-climate-report-you-can-still-find-it-here)
- **US Climate Resilience Toolkit Climate Explorer:**
  - It provides county-level projections from 1950 to 2100 (LOCA-based) for every US county.
  - NEMAC hosts it, as v3.1, under NOAA's Climate Program Office.
  - noaa.gov/climate/tools-and-resources still lists it.
  - I found no report that it was shut down, but I could not confirm its 2026 operating status.
  - — [toolkit.climate.gov Climate Explorer](https://toolkit.climate.gov/tool/climate-explorer); [NEMAC About](https://crt-climate-explorer.nemac.org/about/); [NOAA tools page](https://www.noaa.gov/climate/tools-and-resources)
- **CMRA (Climate Mapping for Resilience and Adaptation):**
  - It screens five hazards (heat, drought, wildfire, flooding, coastal inundation) at county and census-tract level, for current and future conditions.
  - NOAA and DOI led it, with DOE, USGS and NASA. Esri built it, and NOAA hosts it on the Climate Resilience Information System (CRIS, cris.climate.gov).
  - Data are downloadable and available through API links. Content is public and reusable with credit.
  - I found no report of CMRA being taken down, but its 2026 status is unverified. It sits under the climate.gov domain, so it is at risk.
  - — [resilience.climate.gov About](https://resilience.climate.gov/pages/about); [CRIS](https://cris.climate.gov/); [NOAA Digital Coast CMRA](https://coast.noaa.gov/digitalcoast/tools/cmra.html)

**NOAA Atlas 14 / Atlas 15 (PFDS)**
- Atlas 15 has two volumes:
  - Vol. 1 is a present-day snapshot that accounts for observed trends.
  - Vol. 2 gives model-based projections to 2100.
- NOAA OWP still says Atlas 15 is "in development", and Atlas 14 remains the current standard. — [water.noaa.gov Atlas 15](https://water.noaa.gov/about/atlas15); [NOAA Atlas 15 flyer](https://www.weather.gov/media/owp/hdsc_documents/NOAA_Atlas_15_Flyer.pdf)
- The project was briefly delayed in 2025 and then moved ahead. A pilot dataset was released for review. CONUS data were expected in 2026, with AK/HI/territories in 2027. — [ASFPM: After brief delay, Atlas 15 moves ahead](https://www.floods.org/?p=307197); [ASFPM pilot dataset](https://www.floods.org/annual-legislative-activities/atlas-14/noaa-atlas15-extreme-precipitation-pilot-dataset-released-for-review/); [WaterISAC](https://www.waterisac.org/tlpclear-noaas-atlas-15-update-moving-ahead-to-update-us-precipitation-estimates)
- RTI, a contractor, gives a 2027 completion date. — [RTI](https://www.rti.org/water-resources-tools/NOAA-Atlas-15)
- A 2026 GulfCon session presented Atlas 15 as a resilience tool. — [GulfCon 2026](https://events.american-tradeshow.com/gulfcon2026/session/3981521/noaa-atlas-15-a-precipitation-frequency-tool-to-help-build-resilience)

**Data rescue**
- Public Environmental Data Partners (PEDP) is a coalition that formed in Nov 2024 and includes EDGI. It archived hundreds of datasets from EPA, NOAA, FEMA and CDC, and republished removed tools:
  - CDC SVI and EJI on 31 Jan 2025
  - EJScreen v2.3 on 7 Feb 2025
  - EJAM on 14 Feb 2025
  - FEMA Future Risk Index on 27 Feb 2025
  - CEJST, also republished
  - — [PEDP (screening-tools.com)](https://www.screening-tools.com); [PEDP: A year of resistance and resilience](https://screening-tools.com/blog/a-year-of-resistance-and-resilience-for-climate-and-environmental-data-and-tools)
- EDGI's 2025 annual report (published May 2026) describes building data hubs and searchable repositories of its archives. — [EDGI Annual Report 2025](https://envirodatagov.org/wp-content/uploads/2026/05/Annual-Report-2025.pdf)

**ESGF**
- Background (not re-verified this session): ESGF is the primary archive for CMIP6, distributed across data nodes (LLNL, DKRZ, CEDA, IPSL, etc.). ESGF2 is a US DOE modernization (Globus-based search and transfer, STAC metadata). The CMIP6 Pangeo/Google Cloud and AWS zarr mirrors are the practical cloud entry point. — [ESGF](https://esgf.llnl.gov/)

### Inferences
- A US-focused toolset should not depend on climate.gov/CRIS endpoints at runtime. It should cache or mirror CMRA and Climate Explorer layers, or source equivalent LOCA2 / NEX-GDDP data directly from cloud buckets, which still exist.
- For design storms, Atlas 14 through PFDS stays the practical default in late 2026. Any Atlas 15 integration should be feature-flagged until NOAA confirms publication.
- CDS clients need new-CDS keys, the new endpoint, and testing against the changed netCDF output.

### Gaps
- I could not confirm whether Atlas 15 Vol. 1 and Vol. 2 CONUS data were actually published by Oct 2026. NOAA pages still said "in development".
- I could not confirm the 2026 live status of CMRA, the Climate Explorer, or the NCEI Climate Data Online / CDO API. No shutdown reports were found.
- I could not confirm whether ECMWF's reduced ERA5 hourly request limits have been restored.
- I found no 2025-2026 sources on ESGF2 node changes.

## 2. Flood hazard data (FEMA, FFRMS, First Street, Fathom, JRC, Aqueduct, SLR, Climate Central, StreamStats, NWM/HAND-FIM)

### Takeaway
FEMA NFHL remains the regulatory baseline. The FFRMS (the federal climate-informed floodplain standard) was rescinded in Jan 2025, and FEMA stopped implementing it in March 2025. That removes the federal mandate for the "FFRMS floodplain" tools, though the methods (CISA, 0.2%-chance and freeboard approaches) are still useful voluntarily.

The open forecast-to-inundation stack is mature and cloud-hosted: NWM v3 retrospective plus OWP HAND-FIM on S3. Commercial global and US layers (Fathom 30 m, First Street 10 m US) are mostly licensed. Fathom offers free non-commercial access only in specific World Bank countries.

### Cited Findings
**FEMA / FFRMS / FFRD**
- Executive Order 14148 rescinded the FFRMS on 20 Jan 2025. FEMA announced on 25 Mar 2025 that FEMA-funded projects are no longer subject to it and that it had stopped implementation. FEMA said the change does not affect FIRMs or NFIP mapping. — [FEMA release](https://fema.gov/fr/node/693668); [Columbia Sabin Center](https://climate.law.columbia.edu/content/fema-stops-implementing-flood-risk-management-rules); [ASFPM](https://www.floods.org/?p=305268)
- HUD proposed rescinding most of its 2024 FFRMS implementation. I could not confirm whether the rule was finalized. — [Lument summary](https://www.lument.com/potential-relief-for-multifamily-developers-hud-proposes-floodplain-rule-changes/)
- **Future of Flood Risk Data (FFRD):** FEMA describes it as a program to produce probabilistic, 2D-model-based, depth-grid flood hazard data that will complement or replace the 1%-AEP zone maps.
  - The only 2026 evidence I found is a Feb 2026 Maryland state presentation saying that, to the presenter's understanding, FFRD "is still being funded". That is informal and unofficial.
  - — [FEMA FFRD fact sheet](https://www.fema.gov/print/pdf/node/578088); [MD DNR Coast Smart, Feb 2026](https://dnr.maryland.gov/climateresilience/Documents/Coast-Smart-Presentation-Feb-2026.pdf); [The Levee Was Dry blog](https://www.theleveewasdry.com/2024/05/the-future-of-flood-risk-data/)
- Background (not re-verified this session): the National Flood Hazard Layer is available through the FEMA Map Service Center (msc.fema.gov) as county/state file geodatabase or shapefile downloads, and through ArcGIS REST/WMS services at hazards.fema.gov. It is public domain. — [FEMA NFHL](https://www.fema.gov/flood-maps/national-flood-hazard-layer)

**First Street (Flood Factor)**
- First Street sells property-level API and data licences to for-profit companies. That revenue funds free consumer tools such as Flood Factor and its research. — [ENR](https://enr.com/articles/51047-matthew-eby-providing-vision-and-direction-for-a-comprehensive-flood-model)
- Its 2026 model generation has three key features:
  - The Global Flood Model now uses HEC-RAS 2D hydraulics.
  - It covers more than 90% of global land with projections through 2100.
  - A new 10 m US model replaces the previous national model.
  - The source is a third-party (PVcase) help article, not First Street's own documentation.
  - — [PVcase help: First Street 2026 Predictive Flood Model](https://help.pvcase.com/hc/en-us/articles/53003478054547-First-Street-2026-Predictive-Flood-Model)

**Fathom**
- The Fathom Global Flood Map is 30 m, built on FABDEM+. It covers fluvial, pluvial and coastal flooding for return periods from 1-in-5 to 1-in-1000 years, with climate scenarios.
- Fathom 3.0 country maps are free for non-commercial use in 16 countries via the World Bank Data Catalog.
- — [World Bank Data Catalog: Fathom 3.0](https://datacatalog.worldbank.org/search/dataset/0065654/fathom-3-0-free-of-charge-non-commercial-use-high-resolution-country-flood-maps-including-climate-scenarios)
- Commercial access is through a cloud API (point or area queries) and bulk licensing. — [Fathom: how to access](https://www.fathom.global/product/how-to-access/)
- Fathom made the UK region of its Global Flood Cat model freely accessible (reported 2026). — [Reinsurance News](https://www.reinsurancene.ws/fathom-makes-uk-region-of-flagship-global-catastrophe-model-freely-available/)
- Fathom announced a collaboration opening US flood data to the public. I saw only the title and did not verify the details. — [Fathom newsroom](https://www.fathom.global/newsroom/fathom-collaboration-opens-us-flood-data-to-the-public/)
- Fathom data are embedded in Jacobs' Flood Modeller. — [Fathom newsroom](https://www.fathom.global/newsroom/fathom-in-flood-modeller/)

**NOAA OWP HAND-FIM and the National Water Model**
- OWP's operational FIM converts NWM discharge to inundation with Height Above Nearest Drainage (HAND) and synthetic rating curves. It produces extent and depth rasters at HUC-8 scale. The code is open source (NOAA-OWP/inundation-mapping). — [NOAA IR](https://repository.library.noaa.gov/view/noaa/72769); [FIMserv paper](https://ciroh.ua.edu/abstracts/fimserv-v-1-0-a-tool-for-streamlining-flood-inundation-mapping-fim-using-the-united-states-operational-hydrological-forecasting-framework/)
- The pre-computed national HAND outputs sit in an ESIP-hosted S3 bucket, `noaa-nws-owp-fim` in us-east-1, accessed with the AWS CLI. This comes from a fork README, so verify it against the current docs. — [science.ecosyste.ms entry](https://science.ecosyste.ms/projects/38937)
- The NWM v3.0 retrospective is published as Zarr and netCDF in a public NOAA S3 bucket and can be processed with xarray/Dask. — [HydroShare tutorial](https://www.hydroshare.org/resource/0ef4366e7711478fa2637f5049b4881a/)
- FIMserv (published 2025 in Environmental Modelling & Software; pip package `fimserve`) generates FIM from retrospective and forecast NWM flows. It runs on Colab and on CIROH resources. — [GitHub sdmlua/fimserve](https://github.com/sdmlua/fimserve); [PyPI](https://pypi.org/project/fimserve/0.1.2/)

**Other open hazard layers (background, not re-verified this session)**
- JRC global river flood hazard maps: about 90 m (3 arcsec), return periods 10-500 yr, free under CC-BY 4.0, from the JRC Data Catalogue. — [JRC data catalogue](https://data.jrc.ec.europa.eu/collection/id-0054)
- WRI Aqueduct Floods: riverine and coastal, about 1 km, with RCP4.5/8.5 scenarios to 2080, free under CC-BY 4.0. — [WRI Aqueduct](https://www.wri.org/aqueduct)
- NOAA Sea Level Rise Viewer and Digital Coast SLR DEMs/inundation layers: 0-10 ft in 1-ft increments, downloadable and served via ArcGIS services, public domain. — [NOAA SLR Viewer](https://coast.noaa.gov/slr/)
- Climate Central Coastal Risk Screening Tool: global map using CoastalDEM and sea-level projections. It is free to view, and data licensing goes through Climate Central. — [Climate Central](https://coastal.climatecentral.org/)
- USGS StreamStats: web app plus REST services for basin delineation, basin characteristics and regional-regression flow statistics. — [USGS StreamStats](https://www.usgs.gov/streamstats)

### Inferences
- For a planning-grade US toolset, the open baseline is NFHL plus NWM/HAND-FIM plus NOAA SLR layers. Fathom or First Street adds pluvial and future-climate depth grids, but at licence cost and with redistribution limits.
- With FFRMS rescinded, "climate-informed floodplain" layers become optional or local-policy features rather than federal compliance features. Some states and localities may keep them.

### Gaps
- I found no current pricing for First Street or Fathom.
- I could not verify the 2025-2026 status of FEMA's FFRMS mapping tools, or of the "FFRMS Floodplain Determination" CISA tools, after the rescission.
- I could not confirm whether the NOAA SLR Viewer, JRC, Aqueduct or Climate Central had version changes in 2025-2026.

## 3. Terrain and land data (3DEP, Copernicus DEM, FABDEM, NLCD, WorldCover, Dynamic World, SSURGO, HydroSHEDS/MERIT)

### Takeaway
These sources are stable and mostly free. The main 2025 change I could verify is Annual NLCD Collection 1.1 (June 2025), which extends annual land cover and impervious surface to 1985-2024 under a public-domain licence.

### Cited Findings
- Annual NLCD Collection 1.1 (CONUS) was released on 25 June 2025. It covers 1985-2024 annually and includes six products:
  - land cover
  - land cover change
  - confidence
  - fractional impervious surface
  - impervious descriptor
  - spectral change day-of-year
- It is 30 m, DOI 10.5066/P94UXNTS, public domain. — [USGS Annual NLCD Collection 1 products](https://usgs.gov/data/annual-national-land-cover-database-nlcd-collection-1-products); [Annual NLCD User Guide](https://www.usgs.gov/centers/eros/science/annual-nlcd-science-product-user-guide); [EROS archive](https://www.usgs.gov/index.php/centers/eros/science/usgs-eros-archive-land-cover-annual-nlcd-collection-1-land-cover-change); [data.gov](https://catalog.data.gov/dataset/annual-national-land-cover-database-nlcd-conterminous-united-states-collection-1-1-land-co)
- Fathom's 30 m global map is built on FABDEM+, an improved version of FABDEM, which removes forests and buildings from Copernicus GLO-30. This is evidence that FABDEM-family DEMs are the de facto global flood-modelling terrain. — [World Bank Data Catalog](https://datacatalog.worldbank.org/search/dataset/0065654/fathom-3-0-free-of-charge-non-commercial-use-high-resolution-country-flood-maps-including-climate-scenarios)
- Background (not re-verified this session):
  - **USGS 3DEP:** 1 m / 1/3" / 1/9" DEMs as COGs on AWS (`prd-tnm` bucket) and via The National Map. Lidar point clouds are on the `usgs-lidar-public` Entwine/EPT bucket. Public domain. — [USGS 3DEP](https://www.usgs.gov/3d-elevation-program)
  - **Copernicus DEM GLO-30/GLO-90:** global, free, COGs on AWS. — [AWS Registry](https://registry.opendata.aws/copernicus-dem/)
  - **FABDEM:** 30 m, CC BY-NC-SA 4.0, so non-commercial only. Commercial use needs a Fathom licence. — [Univ. Bristol data.bris](https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn)
  - **ESA WorldCover:** 10 m, 2020/2021, CC-BY 4.0. — [ESA WorldCover](https://esa-worldcover.org/)
  - **Dynamic World:** near-real-time 10 m Sentinel-2 land cover, mainly via Google Earth Engine. — [Dynamic World](https://dynamicworld.app/)
  - **SSURGO/gSSURGO:** carries hydrologic soil group (A-D), distributed by USDA NRCS through Web Soil Survey, the Soil Data Access SQL/REST API and gSSURGO file geodatabases. — [NRCS](https://www.nrcs.usda.gov/resources/data-and-reports/soil-survey-geographic-database-ssurgo)
  - **HydroSHEDS** (WWF; v1 15 arcsec plus HydroRIVERS/HydroBASINS) and **MERIT Hydro** (3 arcsec flow direction and accumulation): HydroSHEDS has a free licence with attribution; MERIT Hydro is CC-BY-NC 4.0 or ODbL. — [HydroSHEDS](https://www.hydrosheds.org/); [MERIT Hydro](https://global-hydrodynamics.github.io/MERIT_Hydro/)

### Inferences
- Licensing is the main practical trap. FABDEM and MERIT Hydro are non-commercial, while Copernicus DEM, 3DEP and NLCD are free for commercial use. A toolset sold commercially should default to 3DEP (US) or Copernicus GLO-30 (global).

### Gaps
- I did not verify 2025-2026 updates to 3DEP coverage percentage, Copernicus DEM releases, WorldCover updates, HydroSHEDS v2, or SSURGO's annual refresh. These are background facts only.

## 4. Open-source software stack and cloud platforms (Pangeo stack, terrain/hydro tools, HEC-RAS, models, GEE, Planetary Computer, STAC)

### Takeaway
The Python geospatial and climate stack has these layers:
- Analysis: xarray, xclim, rioxarray, rasterio, GDAL, GeoPandas
- Catalog: intake-esm
- Storage: zarr, kerchunk/VirtualiZarr, Icechunk
- Discovery: STAC

Two changes stand out for 2025-2026:
- Icechunk reached a stable 1.0 in July 2025.
- USACE launched HEC-RAS 2025, the next-generation RAS, in alpha in late 2025 and officially in 2026. Classic HEC-RAS moved to 6.7.x/7.0.x in 2026 (third-party mirror data).

The Microsoft Planetary Computer Hub (JupyterHub) was retired on 6 June 2024. Its data and STAC APIs remain, and Planetary Computer Pro (GeoCatalog) is the new Azure product.

### Cited Findings
- **Planetary Computer:**
  - The Hub was retired on 6 June 2024 because it was incompatible with Microsoft's redesigned security architecture.
  - The Planetary Computer data and APIs (STAC API, SAS token signing) "remain available and unchanged".
  - Esri and others marketed alternatives.
  - — [GitHub Discussion #347](https://github.com/microsoft/PlanetaryComputer/discussions/347); [Esri blog](https://www.esri.com/arcgis-blog/products/arcgis-pro/imagery/looking-for-an-alternative-to-the-microsoft-planetary-computer-hub-2)
- **Microsoft Planetary Computer Pro GeoCatalog:**
  - A new Azure resource for ingesting, managing and serving your own geospatial data through a STAC API.
  - Each GeoCatalog is a STAC Catalog.
  - The API version is `2025-04-30-preview`.
  - Docs list regions in East US, North Central US, West Europe, Canada Central, UK South and US Gov Virginia, though one deployment page still says "Preview".
  - — [MS Learn overview](https://learn.microsoft.com/en-us/azure/planetary-computer/microsoft-planetary-computer-pro-overview); [STAC overview](https://learn.microsoft.com/en-us/azure/planetary-computer/stac-overview); [Create STAC collection](https://learn.microsoft.com/en-us/azure/planetary-computer/create-stac-collection)
- **Icechunk:** the stable 1.0 release (10 July 2025) provides transactional, versioned Zarr storage with virtual references to existing netCDF/HDF5 files. — [Icechunk blog posts](https://icechunk.io/en/latest/blog-posts/)
- **HEC-RAS:**
  - A Dec 2025 USACE story said "RAS 2025" will replace HEC-RAS. At that point it was in alpha, with faster processing, better meshing, and broader data compatibility. — [DVIDS: New software signals shift](https://www.dvidshub.net/news/555375/new-software-signals-shift-future-hydraulic-modeling)
  - A USACE video dated 15 Apr 2026 introduces HEC-RAS 2025. — [af.mil video](https://www.af.mil/News/Featured-Videos/dvpTag/USACE/dvpmoduleid/5832/videoid/1002680/)
  - Classic HEC-RAS versions, from an unofficial mirror: 6.7.0.5 (16 Apr 2026), 7.0 (18 Apr 2026), 7.0.1 (3 Jun 2026). — [turbo.net mirror](https://hub.turbo.net/run/usace/hec-ras/releases)
  - It is free (US government software). First Street's 2026 models use HEC-RAS 2D as their hydraulic engine. — [PVcase help](https://help.pvcase.com/hc/en-us/articles/53003478054547-First-Street-2026-Predictive-Flood-Model)
- **Hydro tooling:** FIMserv and OWP inundation-mapping show the open Python/AWS pattern: NWM Zarr, then HAND, then inundation rasters. — [FIMserv GitHub](https://github.com/sdmlua/fimserve)
- Background (not re-verified this session):
  - **Climate/array stack:** xarray; xclim (Ouranos; climate indices and bias-adjustment utilities; Apache-2.0); intake-esm (CMIP catalog search); kerchunk / VirtualiZarr (virtual Zarr over netCDF); rioxarray/rasterio/GDAL (raster I/O and COGs); GeoPandas (vector). — [xclim docs](https://xclim.readthedocs.io/); [intake-esm](https://intake-esm.readthedocs.io/); [Pangeo](https://pangeo.io/)
  - **Terrain and hydrology:**
    - WhiteboxTools: open core (MIT), with a paid extension.
    - pysheds: flow direction/accumulation and watershed delineation.
    - RichDEM: depression filling/breaching.
    - TauDEM: MPI-parallel D-infinity.
    - — [WhiteboxTools](https://www.whiteboxgeo.com/); [pysheds](https://github.com/mdbartos/pysheds); [RichDEM](https://github.com/r-barnes/richdem); [TauDEM](https://hydrology.usu.edu/taudem/)
  - **Models:**
    - LISFLOOD-FP: Univ. Bristol 2D inertial model, open source since v8 (GPL).
    - EPA SWMM 5.2 with PySWMM: urban stormwater.
    - Landlab: modular surface process modelling.
    - — [LISFLOOD-FP](https://www.seamlesswave.com/LISFLOOD8.0); [PySWMM](https://github.com/pyswmm/pyswmm); [Landlab](https://landlab.readthedocs.io/)
  - **Google Earth Engine:** free for non-commercial and research use; commercial use requires a paid Google Cloud project; noncommercial users must register a Cloud project. — [GEE](https://earthengine.google.com/)
  - **STAC:** the de facto catalog spec, used by Planetary Computer, Earth Search (Element 84), USGS and NASA CMR-STAC. — [stacspec.org](https://stacspec.org/)

### Inferences
- A practical architecture uses STAC discovery (Planetary Computer API, Earth Search, CMR-STAC), then lazy loading through xarray/rioxarray from COG/Zarr. Versioned derived products can live in Icechunk, with terrain processing done in WhiteboxTools or pysheds.
- Self-hosted compute (Coiled, a local Dask cluster or a 2i2c JupyterHub) replaces the retired Planetary Computer Hub.
- HEC-RAS 2025 versus 6.x/7.x naming is confusing. Toolsets that automate RAS through HDF5 outputs (for example via the ras-commander or rashdf libraries) should test against both lines.

### Gaps
- I could not reconcile the "HEC-RAS 2025" branding with the 7.x version numbers from an official HEC page.
- I did not verify 2025-2026 releases of xclim, GDAL, WhiteboxTools licensing, LISFLOOD-FP or SWMM 5.2.x.

## 5. Commercial climate-risk platforms and transparency critiques

### Takeaway
This section was not researched in this session because of the tool-call budget. The entries below are background only and need verification before the writer relies on them.

### Cited Findings
- First Street's business model is paid API and data licences for for-profit users, which fund free public tools. It is the only platform in this group I verified this session. — [ENR](https://enr.com/articles/51047-matthew-eby-providing-vision-and-direction-for-a-comprehensive-flood-model)
- Fathom has a commercial API and catastrophe model, and offers selective free access (World Bank countries; UK Global Flood Cat). — [Fathom access](https://www.fathom.global/product/how-to-access/); [Reinsurance News](https://www.reinsurancene.ws/fathom-makes-uk-region-of-flagship-global-catastrophe-model-freely-available/)
- Background (not re-verified this session): Fiedler et al. (2021, Nature Climate Change), "Business risk and the emergence of climate analytics", is the standard academic critique. It argues that commercial climate-analytics products often downscale GCMs beyond what their skill supports and are opaque about methods. — [Nature Climate Change](https://www.nature.com/articles/s41558-020-00984-6)

### Inferences
- Planners will often need commercial layers for pluvial and future-climate depth at parcel scale. A transparent toolset should record provenance and licence metadata for each layer and give open baselines (NFHL, HAND-FIM, NOAA SLR) alongside commercial layers.

### Gaps
- I did not research Jupiter Intelligence, XDI, Moody's RMS, ClimateCheck or other platforms, or their 2025-2026 status, pricing or method disclosures.
- I did not research the consolidation of US climate-risk firms in 2025-2026.
