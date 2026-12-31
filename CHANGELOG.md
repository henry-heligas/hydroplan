# Changelog

The package version and the output format version are separate. See [docs/output-format.md](docs/output-format.md#versioning) for the format's rules.

## Unreleased

### Fixed
- **The Mumbai records' manifest matches its files.** In this public copy, six comparisons and two hazard-class files
  in `docs/mumbai/records/` give their paths relative to the repository, but `manifest.json` still listed the hashes
  of the files as first copied. It now lists the hashes of the files as they stand. No figure changed.

## 0.9.0 (2026-12-25): output format 1.8

### Changed (the public copy)
- **No password is built in.** The results database's default URL, `postgresql://hydroplan@127.0.0.1:5433/hydroplan`,
  holds none: libpq reads it from `PGPASSWORD` or `~/.pgpass`. `docker compose` takes it from `HYDROPLAN_DB_PASSWORD`
  in a git-ignored `.env` (see `.env.example`) and refuses to start without one. Messages print the URL with any
  password hidden (`db.shown_url`). CI's throwaway database takes no password.
- **One study, Mumbai, is published here,** with its demo map (README, "The Mumbai demo"). The other studies are
  left out. Two have local data that can't be published. The write-ups, package configs, run scripts and study pages
  of six more stay in the toolset's own repository. So are the tools that only served them: the interactive study
  pages and their local-knowledge form (`tools/site_pages/`, `tools/local_knowledge.py`), and the Project NOAH and
  Chicago 311 fetchers. The entries below still name them as they were.

### Added (packages)
- **A package opens as a map.** `hydroplan package` writes `<site>.qgz`, a QGIS project of the package, and stores the
  same project in `<site>.gpkg`. Its layers are grouped (streets over the flooding; the model's drainage; where the
  flooding comes from, one case at a time; flood extents; planning zones; the ground), on the City Connectivity
  paper's quiet ground, with street and railway widths and street names in metres on the ground as
  urban-morpho-engine's style library draws them. The model's channels are weighted and toned by Strahler order, as
  the owner's own drawings of channels are. Every layer carries its CRS, and QGIS measures on its ellipsoid. It carries the print portfolio's north mark and a scale bar as QGIS decorations. See docs/handoff.md,
  "The map".
- **Credits in the data.** A config gives the credit lines of the run (`"attribution"`) and of each reference. They go
  into every layer's metadata, the map, `layer_catalog`, each table's GeoPackage description and the README's
  "Credits". A `"disclaimer"` goes the same way: at the top of the README's "Read first", in the map's description,
  in each of the run's own layers as QGIS's usage constraint and in `handoff_meta`; `"map": {"notice"}` draws a
  short line above the credit on the map.
- **A package from a run's GeoPackage alone**, a study's frozen copy, with the run's `"summary"` and a `"bbox"`; and
  `"recipes"`, copied into the package; and `"results_licence"`, the run's own layers' licence in the catalogue and in
  each layer's properties. `handoff/configs/mumbai-demo.json` builds the Mumbai demo this way.
- **`flood_sources` is packaged** with the other result layers.

### Changed (packages)
- **A package config states `"attribution"`, `"disclaimer"` and `"use_note"`.** The code no longer supplies them
  when they are missing (the minimum bar: no inline default for a configured value), so a config without one
  stops with the key's name. `[]`, `""` and `true` give what a missing key gave before; every config in
  `handoff/configs/` now says so.

### Fixed (packages)
- `layer_styles.update_time` is written in ISO 8601, as GeoPackage wants; GDAL warned on every read.

### Added (output format 1.8)
- **How deep the sea stands, by hazard class.** `summary["hazard_classes"]` sorts the sea's flooding of every result
  into the six hazard classes of AIDR Guideline 7-3 (2017), Table 2, by depth alone [ref S2186]. H1 (generally safe)
  reaches 0.3 m and H2 (unsafe for small vehicles) 0.5 m. H3 (unsafe for vehicles, children and the elderly) reaches
  1.2 m and H4 (unsafe for vehicles and people) 2.0 m. H5 (buildings vulnerable to structural damage) reaches 4.0 m;
  H6 (buildings vulnerable to failure) is deeper. Each class has its land and its residents: the median across population
  products, with the smallest and largest as the range. Every class says it is a floor, because the guideline's
  classes also limit velocity, which is not modelled. Present when the run has a coastal level; the classes add up
  to `coastal_flooded_ha` and `people_coastal`.
- **River flooding is not classed.** Its depth is a flood stage fitted to flood extent, not to depth, less the height
  above the nearest channel. Against JRC's 100-year depths at Mumbai it shows no skill on either terrain: rank
  correlation 0.10 to 0.16 where both flood. At four Philippine sites it ran too deep in NOAH's shallow areas.
  See docs/mumbai.md, "Depth check".

## 0.8.1 (2026-12-11)

Output format 1.7, unchanged: only styles and messages change. The demo gives the same results as 0.8.0 (96 files
compared): only the eight `flood_source_*.qml` sidecars and `highend_flood.qml`, the `flood_extents` and
`flood_sources` styles in the GeoPackage and its version and time stamps differ.

### Changed
- **Flood sources that colour-blind readers can tell apart.** Where sea and river flooding overlap was purple
  (#7b2cbf), drawn at 0.85 opacity on the rasters and at fill alpha 160 (0.63) in the GeoPackage layer. A palette
  check (OKLab ×100, all pairs, simulated colour blindness; below 6 fails, 6 to 8 needs a second cue) put it 7.1 from
  the sea's blue (#184f95) for protanopia when opaque, 5.6 at 0.85 and 3.8 at 0.63. The overlap is now #c2407a, and
  the flood sources are drawn opaque, raster and layer alike (`gis.SOURCE_OPACITY`): the closest pair is then 8.6 for
  protanopia and 26.3 for normal vision. At 0.85 it would be 6.4. The depth rasters keep their 0.85.
- **Flood extents that colour-blind readers can tell apart, drawn nested.** At the layer's fill alpha 140 the same
  check put high-end purple (#7b2cbf) 3.1 from zoning (#184f95) for deuteranopia, and the two lightest blues 9.8 apart
  for full colour vision (below 15 fails). High-end is now dark red (#7a1f2b) and the extents are drawn opaque: the
  worst colour-blind pair is 18.2 (deuteranopia) and the normal-vision minimum 19.2. QGIS symbol levels draw the fills
  from the largest up, high-end underneath and today's on top, so each ring shows at full strength
  (`gis.EXTENT_ORDER`), and every extent's outline above the fills, the largest on top, so an extent that adds no land
  to a smaller one still shows as a line. Climate-emergent land is zoning minus baseline: as a fill, it and baseline
  would cover zoning whatever the order, so it is now an orange line only (0.6 mm), above the rest. The
  `highend_flood` raster takes the new colour and is drawn opaque too (was 0.7).
- **Comparison maps that colour-blind readers can tell apart.** The agreement rasters (`hydroplan compare`, drawn at
  0.85) put "Flooded in both" green (#2f9e44) 5.8 from "Run only" orange (#f08c00) for protanopia. "Flooded in both"
  is now a darker green (#1b7837): the worst colour-blind pair is 13.7 (protanopia) and the normal-vision minimum 26.2.
  "Reference only" keeps its purple, which passes.
- The new styles reach the `.qml` sidecars, the GeoPackage's `layer_styles`, PostGIS (at the next `hydroplan db load`
  or `db init`) and handoff packages (when built again); runs and comparisons already written keep the old ones until
  they are run again.
- **A missing optional part names itself and the line that adds it.** Installed releases are built without extras
  (ontology-core 0.7.1), and an agent should ask for more rather than take it. Five messages said `pip install` or
  `uv sync`: reading and writing GeoTIFF (`geo`), the results database (`db`), region runs (`region`) and
  `hydroplan serve` (`web`). Each now says which part is missing and what it provides, that an agent should ask for
  it rather than install packages itself, and the exact line that adds it (`hydroplan.parts`). From an installed
  release that is `cd <ontology-core> && uv run ontology-core install <repo> --version <V> --extra NAME`, with the
  repo and version from the release's `INSTALLED.json` and ontology-core beside the repo; from a development checkout,
  `uv sync --extra NAME` in that checkout.

### Fixed
- `docs/output-format.md` listed format 1.7 as unreleased and four vector layers with styles; 1.7 came with 0.8.0,
  and there are five.

## 0.8.0 (2026-12-11): output format 1.7

### Added (output format 1.7)
- **Where sea and river flooding overlap.** In an estuary city most land flooded from the sea is also flooded by the
  river (HAND) model: in the Mumbai study run (0.7), 66 % of today's coastal flooding (3,100 of 4,698 ha) and 79 %
  in the 2100 upper case (8,436 of 10,737 ha), measured from its depth rasters. Nothing recorded the overlap, so a
  reader could add the coastal and riverine figures. Each case now carries `coastal_and_riverine_ha` and `people_coastal_and_riverine`
  (median across population products), at the same 0.05 m threshold, in `cases.csv`, `summary.json` and the
  PostGIS `cases` table (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS` for existing databases). Without a coastal
  component they are 0, as `coastal_flooded_ha` is. The report's sea-level insight says how much of the coastal
  area also floods from the rivers, and the people table has a "Coastal, also riverine" column. Ensemble columns
  are unchanged.
- **Flood-source maps:** a `flood_source_{case}_{landuse}` raster per result (0 not flooded, 1 sea only, 2 river
  only, 3 both, 4 rain ponding only; `spec.FLOOD_SOURCE_CODES`) with a QGIS style, and the same classes as a
  `flood_sources` layer in `hydroplan.gpkg` (`case_key`, `source`, `area_ha`) and PostGIS table, for tools that
  read vectors only. Their areas match the case fields. The database loader skips layers a GeoPackage lacks, so
  runs written before 1.7 still load. Handoff packages reproject the rasters by nearest neighbour, keeping the codes
  whole; they don't carry the `flood_sources` layer.

### Fixed
- **Local terrain is recorded as the run's terrain.** A region run with `--dem` listed "Copernicus DEM GLO-30/GLO-90"
  as its terrain in `summary.json` (`context["inputs"]`) and the report, and kept the caveat that the terrain is the
  Copernicus surface model; the local files appeared only in a later caveat. Mumbai, built on FABDEM
  (CC BY-NC-SA 4.0, non-commercial), recorded Copernicus (free for commercial use). The Terrain entry now names the
  files, with the product and licence where the file name shows it (`*FABDEM*`: FABDEM V1-2, CC BY-NC-SA 4.0
  (non-commercial); `region.runner.LOCAL_DEM_PRODUCTS`) and "not recorded: check the file's licence" otherwise.
  Copernicus GLO-90 is listed separately for what it is still read for: the planning probe and upstream inflow. The
  Copernicus caveat is dropped for such runs. Runs on Copernicus are unchanged. Existing runs keep their old record
  until they are rerun.

## 0.7.0 (2026-12-10): output format 1.6

Every climate and method number now rests on a published value, and where the evidence gives a range the run carries
it as a low and high. **Results change**; the nine studies are rerun on this release. The evidence and its checked
citations are in the owner's reference library (`research_notes/Flood screening scenario evidence/`); the docs cite
the primary documents.

### Changed
- **Rain rates per °C** are Australian Rainfall and Runoff 2024 (Book 1 Ch. 6) exactly: Table 1.6.1 at 1 h and
  24 h (lower 7/2, central 15/8, upper 28/15 %/°C, the *likely* range) and Table 1.6.5 between. The upper tier's
  14 %/°C at 24 h was published nowhere, and the lower tier's 7 % at 24 h was IPCC's central daily figure, not ARR's
  lower bound.
- **High-end case:** SSP5-8.5's end-of-century warming, 4.4 °C (AR6 Table SPM.1), with AR6's low-confidence
  83rd-percentile sea level, 1.60 m by 2100 (Table 9.9; the dashed curve of Figure SPM.8). It was +4 °C with about
  2 m, a pairing IPCC never makes. The curve key stays `ar6:llhi`.
- **Sea level:** the full AR6 Table 9.9 (17th, 50th and 83rd percentiles, 2030, 2050, 2090 and 2100, all five SSPs);
  curves pass exactly through the published years. SSP1-2.6's 2050 upper value is 0.25 m (was 0.24).
- **Today's warming** is the long-term (human-induced) 1.38 °C in 2025 (IGCC; Copernicus), not "observed".
- **Each rainfall record carries its own baseline warming** (`records.RECORDS`, `--set rain_record=KEY`), the mean
  of the record's own years with a low-high range across four temperature datasets. It replaces the fixed 0.6 °C
  for Atlas 14 (the evidence gives 0.24-0.50) and the 0.8 °C generic default, and the 0.83 °C ERA5 estimate (now
  0.87). Three studies had kept the ERA5 default although their storms came from Atlas 14 or PAGASA; their rainfall
  uplifts were understated. Each run reports, per case, the uplift and developed land flooded at both ends of the
  range, read off the stress test (`summary["rain_record"]`).
- **ERA5 is requested by name** from Open-Meteo; its default blends in the IFS forecast model from 2017.
- **Method parameters from published values** (`pipeline.METHOD_SCENARIOS`, `--method NAME=low|high`,
  docs/method-sensitivity.md): stage-area exponent 0.26 (was 0.30; low 0.16, high 0.36), green-infrastructure
  storage depth 0.457 m (Minnesota's 18 in cap; was 0.6 m, so footprints grow 1.31x), deep flood 0.5 m (Australian
  hazard class H2), soil group C where none is known (most common globally; B and D as low and high). Ia = 0.05 S
  converts the curve numbers first (Hawkins et al. 2002); other ratios are refused.
- **The stress test reaches every case:** it extends past 60 % in 10 % steps when a case's uplift at the record's
  low baseline needs it.

### Added
- **Handoff packages can cite a reference without passing it on.** A reference marked `"redistribute": false` with a
  `"url"` is left out of the package and listed in the README under "Referenced, not included". Comparisons named in
  `"scores_only"` keep their scores in `validation_scores` but lose their agreement maps, scored points and scored
  lines, which would reproduce the reference ([docs/handoff.md](docs/handoff.md#licences)).

### Fixed
- **Bluespot capacity on long flats.** Hollows were measured on the fill used for flow routing, which rises 1e-5 m a
  cell across flat ground. A flat some thousands of cells long rose centimetres, joined any real hollow beside it and
  multiplied its capacity: a 0.5 m pit at the end of a 2,000-cell flat was credited with 13,954 m3 instead of 450. Hollows
  are now measured on a level fill (`cloudburst.hollow_level`). On the two studies that run the screen the change is
  small: Chicago 7,831 -> 7,833 bluespots and total capacity -0.04 %; Mumbai 1,154 -> 1,153 and -0.05 %. The demo
  doesn't run it and is unchanged. A second fill adds about 5 s per million cells.

## 0.6.1 (2026-12-10): output format 1.5, unchanged

A hardening release: no result changes. The demo and a study's handoff package give the same
outputs as 0.6.0 (190 files compared, time stamps aside).

### Changed
- **Every number in the analysis is named and labelled.** A number that shapes a result is a named constant whose
  comment says where it comes from: `source:` (a cited paper, dataset or standard already in the repository),
  `assumption:` (a choice to review), `definition:` (a unit, a code, a format) or `limit:` (a bound on the
  program's work). Checked by ontology-core's repository checks: unlabelled constants 34 → 0, numbers written into
  code 541 → 161. The rest are in `report.py`, `gis.py` and `tools/`, display and script code left for a later
  release.
- **Errors:** the seven handlers that caught every exception now catch only what each expects: a rainfall service
  that is down or answers badly, SoilGrids over GDAL, a database that cannot load, a bad web request. Anything else
  keeps its traceback; a background run tells the UI it failed and then re-raises.
- **Study configs:** `intro`, `doc`, `depth_caveat` and `study_licence` are required, with no defaults in code.
  Every config in `handoff/configs/` states its licence in the words the packages printed before.
  `docs/pages/sites.json` states `coastal_placeholder` for every site.

## 0.6.0 (2026-12-09): output format 1.5

### Added
- `hydroplan compare-points`: recorded flood locations against modelled flooding, with the hit rate expected by chance and a skill score.
- `hydroplan compare-network`: mapped gullies, drains and rivers against model channels and flooding, by kind and name.
- Data fetchers:
  - `tools/fetch_osm_waterways.py`: OpenStreetMap waterways.
  - `fetch_reference_data.py` additions: EOS-RS Hurricane Melissa flood proxy and the UHSLC Port Royal gauge.
- **Stream burning:** `Inputs.burn` and `--burn`/`--burn-where` lower mapped drains and gullies in the routing surface only.
- **Local DEMs** (`--dem`), e.g. FABDEM bare-earth tiles.
- **`hydroplan region calibrate`:** sweeps the flood stage against reference floodplains over inputs prepared once, with a leave-one-out check. `prepare_region` and `run_region(prepared=...)` make prepared inputs reusable.
- **`hydroplan package`** builds a GIS handoff folder per study: one GeoPackage in the site's UTM zone with results, key rasters, validation and reference layers, tables, a layer catalogue with licences and caveats, plus GeoTIFFs and a generated README. Configs: `handoff/configs/`.
- **Interactive study pages** (`tools/site_pages/build.py`, config `docs/pages/sites.json`): per site, a plain-language overview, interactive charts from the run's outputs (climate cases, a rainfall slider over the stress test, the climate-model ensemble, calibration sweeps, validation scores, planning zones), the run's maps and tables, and local climate initiatives; shared tabs for the global picture, a climate-science primer and a glossary whose terms are linked in the text. A hub page compares the sites.
- **Docs for non-specialists:** `docs/overview.md`, `docs/glossary.md`, `docs/climate-models.md`, `docs/context/<site>.md` and `docs/context/global.md`.
- **People in the flood extent** (`docs/population.md`): `region run --population NAME=PATH` (repeatable) counts residents in each case's flood extent, stress-test step and climate-model member: the median across gridded population maps with the low–high range, river and sea components, residents in ≥ 0.5 m (indicative), and residents in very dense areas (≥ 30,000/km² on ~90 m blocks), plus a labelled 2–3× sensitivity band for those dense areas from field counts in informal settlements. `--informal PATH[:FIELD]` adds a settlement map, with community counts where the map has them. `tools/fetch_population.py` fetches GHS-POP 2020, HRSL and WorldPop 2025. Output format 1.4: `people_*` fields on cases, `people_flooded` on the stress test and ensemble, `summary["population"]` and `population_<product>` rasters.
- **Cloudburst (bluespot) screening** (`docs/cloudburst.md`, `hydroplan.cloudburst`): `region run --cloudburst-mm/--cloudburst-hours/--drainage-mm` fills the terrain's hollows with a short storm's runoff after a drainage allowance, spilling downhill; output format 1.5 adds `pluvial_*` case fields, `pluvial_depth_*` rasters and `summary["cloudburst"]`, and `compare`/`compare-points` take `--component pluvial|any`. Run on Chicago and Mumbai; in neither does ponding on a 30 m grid locate recorded flooding better than chance.
- **Ninth study site, Chicago** (`docs/chicago.md`): USGS 3DEP lidar, Illinois Bulletin 75 rainfall, FEMA NFHL calibration with a 15 km² stream threshold for a sewered lake plain, and a check against City of Chicago 311 "water in basement" reports for July 2023 (`tools/fetch_chicago_311.py`). Local preview of the pages: `tools/site_pages/preview.py`.
- **Local knowledge** (`docs/local-knowledge.md`): the hub page's "Add local knowledge" tab lets students and residents add missing settlements, past floods, defences and map corrections; each study page links to it. Entries are private to the contributor and the editors (database rules), editors review them, and `tools/local_knowledge.py` turns accepted entries into per-site `data/local/<site>/community/` layers (flood marks ready for `compare-points`).
- **Displacement tab** on the study pages (`docs/displacement/`): IDMC's disaster displacement records for each site's country and the events that hit each city, with the worldwide picture; data in `data/reference/idmc/` (CC BY 3.0 IGO, via HDX).
- **Philippine urban suite: Metro Manila, Cebu City and Davao City** (`docs/metro-manila.md`, `docs/cebu-city.md`, `docs/davao-city.md`): FABDEM terrain, PAGASA design rainfall, calibration to Project NOAH 100-year maps (merged across provinces for Manila), observed checks against the EOS-RS August 2026 Luzon flood map and PhilSA's post-Tino Sentinel-2 flooding, handoff configs and study pages.
- **Fifth study site, Mumbai** (`docs/mumbai.md`): FABDEM terrain, IMD-based design rainfall, coastal level from the Apollo Bandar record, checked against JRC, Aqueduct, OpenStreetMap rivers and a public flooding-spot list. `tools/fetch_osm_waterways.py` now falls back to other Overpass instances when the main one fails.
- Packages can now clip reference rasters and keep class rasters with nearest-neighbour resampling (`"resampling": "nearest"`).
- **Third study site, San Diego–Tijuana** (`docs/san-diego-tijuana.md`):
  - `tools/fetch_arcgis_layer.py` fetches any ArcGIS layer by bbox (e.g. FEMA NFHL).
  - `tools/fetch_usgs_hwm.py` fetches USGS STN high-water marks.
  - `tools/report_page.py` turns a run report into a shareable page with a validation note.
  - `region calibrate` gained `--component` and `--extent`.
- **Second study site, Cagayan de Oro** (`docs/cagayan-de-oro.md`): `tools/fetch_noah_hazard.py` (Project NOAH flood and storm-surge maps), `tools/depth_class_check.py` (depths against a reference's depth classes), and `region calibrate --parameter stage_max_m|coastal_level_m` with `--cell-m`. `region run --stage-max-m` overrides the cap on river stage.

### Changed
- Report maps use a dark hillshade basemap over a dark sea, with flood depths, channels and planning zones in lighter blues so they stand out (deeper water and larger channels are lighter).

### Fixed
- `tools/fetch_reference_data.py` `clip()` read windows that ran past the edge of the source tile without bounds, which shifted the data. It now reads boundless and fills with no-data. It was found on a site that straddles two USGS tiles; the earlier JRC clips lay inside their tiles and were unaffected.
- The upstream-inflow box could stop growing too early: the closure check looked at the grid's outer rows, which lie outside the projected lon/lat box and hold no data. For San Diego–Tijuana the largest inflow went from 765 to 2,434 km². Cagayan de Oro was unaffected.
- Upstream inflow counted a river twice when its lower channel sat at sea level (flagged as sea) inside the site: coarse routing drained the river from the "sea" back onto land, adding its whole catchment again. Cells on the site's own footprint, sea included, are no longer entry points (`region.inflow.entry_links`). Found on Davao (3,418 km² at the mouth, now 1,593 km²); Metro Manila lost two duplicate entries; Cagayan de Oro and San Diego–Tijuana are unchanged.
- `tools/fetch_noah_hazard.py` didn't URL-encode province names with spaces ("Metro Manila").
- A `west,south,east,north` box starting with "-" (any western-hemisphere box) was rejected by the CLI as an unknown option.
- A Copernicus DEM tile that failed to download was silently read as 0 m (sea), so inland ground flooded from the coast. Tile reads now retry and raise `TileReadError`.
- `compare-network` writes multi-part lines, so its GeoPackage conforms to the standard.

## 0.5.0 (2026-10-27): output format 1.3

### Fixed
- **Region runs now include catchment that drains in from outside the area** (`region/inflow.py`). Previously a river rising outside the selected area entered as a tiny stream, so its flood stage and extent were badly understated. The run routes a coarse DEM over a box that grows until the inflowing catchments close, then adds the area at the matching channel cell. `--no-inflow` turns this off for comparison. Found by validating against JRC flood maps.

### Added
- `hydroplan compare`: scores a run against a reference flood map (raster in any CRS, or polygons). Reports hit rate, false-alarm ratio, critical success index and bias per planning role, with agreement rasters for QGIS. `--component riverine|coastal`, `--focus-km`, `--extent` and `--cell-m` set what gets compared.
- **Climate-model ensembles:**
  - Inputs: `--ensemble` per-model warming pathways, built from CMIP6 crossing years with `tools/cmip6_warming_levels.py`.
  - Each model, scenario and year combination gets its own warming level, rainfall uplift and sea level. Members are binned by warming level so each bin is simulated once.
  - `--ensemble-screen` drops models far from observed warming.
  - Outputs: `ensemble.csv`, an `ensemble` summary with spread and coverage, a timing table showing when each case's warming level arrives across models (unbiased for models that don't reach it), a report chart and tables, and a `hydroplan.ensemble` table.
- `riverine_depth_*` and `coastal_depth_*` rasters (format 1.2).
- `tools/fetch_reference_data.py` fetches windows of JRC GloFAS, WRI Aqueduct, the UNOSAT Beryl extent and CMIP6 warming levels, with provenance records.

## 0.4.0 (2026-10-27): output format 1.1

### Added
- Strahler stream order (`terrain.strahler_order`): a `strahler` field on the streams layer (GeoPackage, `streams.geojson`, PostGIS `hydroplan.streams`) and a new `stream_order` raster. QGIS styles scale channel width and colour with the order. Existing databases gain the column automatically.

## 0.3.0 (2026-10-27): output format 1.0

### Added
- **Output format 1.0.** The format is defined in `hydroplan.spec` and documented in `docs/output-format.md`. `summary.json`, the GeoPackage (`hydroplan_meta` table) and the database (`runs.format_version`, `hydroplan.meta`) now carry the version. Tests fail if the format changes without a version bump or drifts from the docs.
- **GeoPackage export** (`hydroplan.gpkg`) with the layers `planning_zones`, `flood_extents`, `basins` and `streams`. It includes QGIS default styles, and `.qml` sidecars for key rasters.
- **PostGIS results store:**
  - `docker-compose.yml` runs PostGIS locally.
  - `hydroplan db init|load|runs` manage the store, and `--db` on `demo`, `analyze` and `region run` loads a run as it finishes.
  - `hydroplan serve` loads every run when `HYDROPLAN_DB_URL` is set.
  - The views `run_overview` and `hotspot_basins` cover common questions, and `examples/queries.sql` has more.
- New extras: `web` (FastAPI, uvicorn) and `db` (psycopg). `geo` now includes pyogrio and shapely.
- `docs/architecture.md`.

### Changed
- The web server is now FastAPI, with the same routes and error format plus API docs at `/docs`. `serve` needs the `web` extra.
- The project is managed with uv (`uv.lock`, `.python-version`, dev dependency group) and linted with ruff. CI runs on Python 3.10 and 3.13 with a PostGIS service, and Dependabot updates dependencies weekly.

## 0.2.0

The initial version in this repository: terrain, runoff and flood screening by global warming level; planning zones, stress test and insights; region workflow with global open data; web UI.
