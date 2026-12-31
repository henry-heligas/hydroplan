# hydroplan

Climate-forward hydrology screening for master planning. From a DEM, land cover, soils and an optional proposed land-use plan, `hydroplan` derives drainage networks, runoff, riverine and coastal flood hazard, and planning zones under several climate cases. It then reports what changes, where, and by how much.

> **A screening, not a flood study.** hydroplan is made for teaching and early planning, with free global data. It hasn't been reviewed by a professional hydrologist or engineer. Its results don't replace an engineering flood study or an official flood map, and they shouldn't be used to decide about a single property, insurance or what to do in a flood. River flood depths are its weakest result: at Mumbai they showed no skill against JRC's global 100-year depths ([docs/mumbai.md](docs/mumbai.md), "Depth check").

The climate framing follows the research in [`reports/Climate modeling state of the art.md`](reports/Climate%20modeling%20state%20of%20the%20art.md) (October 2026):

- **Rainfall is indexed by global warming level (GWL).** The year each GWL is reached comes from a separate, swappable pathway table. CMIP7 scenarios (H, M, ML, L, VL) can replace the SSPs by loading a CSV, with no code changes.
- **Rainfall uplift depends on storm duration.** It follows Australian Rainfall and Runoff 2024: about 15%/°C for 1-hour bursts, falling to 8%/°C at 24 hours. Uplift is applied **from the baseline record's own warming level**, which you must state, so trends already in the record aren't counted twice.
- **Results come in three tiers, each with a planning role:**

  | Case | Rainfall | Sea level | Meant to inform |
  |---|---|---|---|
  | `2050-central` | SSP2-4.5 in 2050 (~2.0 °C), central rates | AR6 SSP2-4.5 median | Sizing stormwater detention and green infrastructure |
  | `2100-upper` | SSP2-4.5 in 2100 (~2.9 °C, close to CMIP7 "Medium"), upper rates | AR6 SSP5-8.5 likely-high (1.01 m) | Drawing the Conserve and Adapt flood zones |
  | `high-end` | SSP5-8.5 end-of-century warming (4.4 °C), upper rates | AR6 low-confidence 83rd percentile (1.60 m by 2100) | Keeping critical facilities out of the footprint |

- **Sea level is indexed by year and scenario, not GWL.** Built-in AR6 global curves are placeholders. Load regional curves that include vertical land motion (e.g. NOAA 2022 via the NASA Sea Level Projection Tool) for real sites.
- **A stress test runs on every analysis.** It sweeps rainfall uplift from 0–60% independently of any scenario, finds where the plan starts to fail, and shows where each case falls on that curve.
- **Every built-in number carries a provenance string.** Values marked "prior knowledge" were not re-verified during the research and must be checked before design use.

Documentation:

- [`docs/output-format.md`](docs/output-format.md): every file, layer, field, raster and table a run produces, with units, coded values and versioning. Start here if you are building a tool that reads results.
- [`docs/architecture.md`](docs/architecture.md): modules, data flow, design choices and how to change the output format.
- [`CHANGELOG.md`](CHANGELOG.md)

## The Mumbai demo

One study is published with the code: Mumbai ([docs/mumbai.md](docs/mumbai.md), and [in plain language](docs/pages/mumbai.md)). Its results come as a map for QGIS. Download `mumbai-demo.zip` from this repository's Releases page, unzip it and open `mumbai.qgz` in QGIS 3.34 or later. The map shows where a 100-year flood comes from today, in 2050, in 2100 and in a high-end case, over the city's streets, railways and rivers. Its README lists every layer with its source, licence and credit. The study's own results are CC BY 4.0; the OpenStreetMap layers are under the ODbL.

> A screening for teaching and early planning, made with free global data and an open tool. It hasn't been reviewed by a professional hydrologist or engineer. It doesn't replace an engineering flood study or an official flood map, and it shouldn't be used to decide about a single property, insurance or what to do in a flood. In a flood, follow the warnings of the India Meteorological Department and the Brihanmumbai Municipal Corporation.

The same release holds the study's frozen data, `mumbai-flood-case-page-M52-data.zip`: the three files its drawings and this map were made from. Its README gives the source, licence and credit of each file. Each file also has a recipe for making it again. To build the demo again, put the download in this repository's folder, check it, copy its three files into `docs/mumbai/data/` and build the map:

```bash
unzip mumbai-flood-case-page-M52-data.zip
(cd mumbai-flood-case-page-M52-data && sha256sum -c SHA256SUMS)
mkdir -p docs/mumbai/data
cp mumbai-flood-case-page-M52-data/project/data/* docs/mumbai/data/
uv run hydroplan package handoff/configs/mumbai-demo.json --out handoff/mumbai-demo
```

## Install and run

```bash
pip install -e ".[maps]"          # numpy core; matplotlib for report maps
pip install -e ".[geo]"           # optional: GeoTIFF I/O and a styled GeoPackage for QGIS (else ESRI ASCII only)

hydroplan demo --baseline-gwl 1.0 --out out/demo
open out/demo/report.html
```

The demo uses a synthetic coastal valley. Its proposed plan deliberately puts development on the valley floor and the waterfront, so the analysis has conflicts to find.

### Any region: pick it, fill local defaults, run

```bash
pip install -e ".[region,web]"    # rasterio for streaming global data; FastAPI + uvicorn for the UI
hydroplan serve                   # opens the web UI at http://127.0.0.1:8765 (API docs at /docs)
```

In the UI you:

1. **Choose an area.** Search a country, US state or city (e.g. Jamaica, Florida, Manila), click a country on the map, draw a box, or upload a GeoJSON boundary.
2. **Pick a level of detail.** Quick, Standard or Detailed sets a cell budget. The cell size then follows from the land area, so each selection gets the detail it warrants:

   | Selection | Land area | Standard detail |
   |---|---|---|
   | Kingston or Manila (city) | ~500–600 km² | Site detail, 30 m, Copernicus GLO-30 |
   | Jamaica (island) | ~11,000 km² | District detail, 100 m |
   | Florida (US state) | ~176,000 km² | Regional screening, 400 m, GLO-90 |
   | Philippines (archipelago) | ~272,000 km² | Regional screening, 500 m (capped by the mostly-sea bounding box) |

   Parameters that depend on resolution scale with it, such as the stream threshold, minimum basin size and a cap on river stage. Each level carries its own caveats.
3. **Review local defaults.** Every setting shows its value, source and status:

   | Status | Meaning |
   |---|---|
   | fetched | From an authoritative local service |
   | estimated | From a global dataset; screening quality |
   | assumption, default | A documented convention or generic toolset value |
   | placeholder | No local value found; must be filled in or explicitly accepted |
   | user | Entered by you |

   Region-specific hints say where better data lives (PAGASA RIDF tables, USGS 3DEP lidar, NLCD, SSURGO, NOAA tide gauges, and so on).
4. **Run.** The tool streams terrain, land cover and soils at the planned resolution and projects them to a local equal-area grid. It adds the catchment that drains in from outside the area, by routing a coarse DEM over a wider box, so rivers rising upstream get their full flood stage. It masks to the area, separates open sea and runs the full analysis. Results show insights, a flood-depth overlay on the map, and ranked **hotspots**: basins with the most developed land in the future flood zone. **Drill down** on a hotspot to re-plan and re-run just that basin at finer detail.

The same workflow runs from the command line:

```bash
hydroplan region search "san juan"
hydroplan region plan Philippines --detail standard --save phl.json
hydroplan region run Jamaica --out out/jam --set storm_mm=310 --set coastal_level_m=2.0
hydroplan region run "-77.0,17.9,-76.7,18.1" --out out/kgn --set storm_mm=310 --accept-placeholders
hydroplan region run Manila --out out/mnl --burn drains.geojson --burn-where "waterway IN ('drain','stream')" --flood-stage-m 5
hydroplan region calibrate Manila --out out/cal --reference river_a=floodplain_a.geojson --reference river_b=floodplain_b.geojson
```

Where the local defaults come from:

| Input | Source | Notes |
|---|---|---|
| Terrain | Copernicus DEM GLO-30 / GLO-90 (AWS Open Data) | Surface model, so buildings and canopy are included; swap in lidar where available |
| Land cover | ESA WorldCover 10 m 2021 (AWS Open Data, CC-BY 4.0) | One built-up class, treated as medium-density development |
| Soils | ISRIC SoilGrids clay and sand, converted with the NRCS texture rule to hydrologic soil groups | Falls back to group C if unreachable |
| Design rainfall | NOAA Atlas 14 PFDS for the US and territories; elsewhere ERA5 daily maxima for 1991–2020 via Open-Meteo, Gumbel-fitted | Sampled at 1, 4 or 9 points by level of detail and spread across the area by inverse-distance weighting. ERA5 understates point extremes, so it is flagged as an estimate. With no service reachable, rainfall is a placeholder the user must fill. |
| Baseline warming level | Each rainfall record carries the warming of its own years, with a low–high range: 0.35 °C (0.24–0.50) for NOAA Atlas 14 when no volume is named, 0.87 °C (0.79–0.97) for ERA5 1991–2020. See [docs/rainfall-records.md](docs/rainfall-records.md) | Name your record with `--set rain_record=KEY`; the run reports what the range does to each case |
| Coastal water level | No reliable global service, so it is a placeholder | Enter the local 1%-AEP still-water level, or explicitly accept the flagged 1.5 m placeholder |
| Boundaries | Natural Earth countries (public domain); GeoNames cities and US-state extents (CC-BY 4.0) | Bundled offline; see `tools/build_gazetteer.py` |

Planning only reads coarse terrain overviews, so it takes seconds. Measured run times on one core:

| Run | Time | Peak memory |
|---|---|---|
| Jamaica, Quick (200 m) | ~15 s | — |
| Kingston, 30 m | ~20 s | — |
| Florida, 400 m | ~40 s | — |
| Philippines, 500 m | ~75 s | ~2.9 GB |

Options for using local data:

- `--dem` replaces Copernicus with local DEM files (e.g. FABDEM or lidar). The run's sources then name the files as its terrain, with the licence where the file name shows it (FABDEM: CC BY-NC-SA 4.0, non-commercial); other files are marked "not recorded: check the file's licence". Copernicus GLO-90 is still read, and listed, for the planning probe and for upstream inflow.
- `--burn` lowers mapped drains and gullies in the surface used for flow routing, so water follows them on flat ground. Depths are still measured on the true terrain. Use `--burn-where` to leave out lines that cross catchment divides, such as irrigation canals.
- `region calibrate` fits the flood stage to reference floodplains. It prepares the inputs once, sweeps the stage, and reports CSI per reference with a leave-one-out check.

The plan shows an estimate of run time and memory before you start. Downloads are cached in `~/.cache/hydroplan`; set `HYDROPLAN_CACHE` to move the cache.

### Your own site

```bash
hydroplan analyze \
  --dem dem.tif --landcover nlcd_2024.tif --landcover-scheme nlcd \
  --proposed-landcover masterplan.tif --soils hsg.tif \
  --baseline-gwl 0.9 --storm-mm 180 --storm-hours 24 \
  --flood-stage-m 2.5 --stage-ref-area-km2 25 \
  --coastal-level-m 1.8 --slr-csv noaa2022_regional.csv \
  --slr-central user:intermediate --slr-upper user:intermediate-high --slr-highend user:high \
  --out out/site
```

- **Rasters** must share the DEM grid: a projected CRS in metres with square cells. Land cover uses the internal classes in `runoff.LANDCOVER`, or NLCD codes with `--landcover-scheme nlcd`. Soils are hydrologic soil groups coded 1–4 for A–D.
- **`--baseline-gwl`** is required. It is the warming level of your baseline rainfall record's years, in °C above 1850–1900. NOAA Atlas 14 records hold about 0.3–0.5 °C, ERA5 1991–2020 about 0.87 °C; [docs/rainfall-records.md](docs/rainfall-records.md) gives the values and how to work out your own.
- **`--flood-stage-m`** should be calibrated against a known flood, such as the effective FEMA 1%-annual-chance stage, at the reference drainage area.
- **`--cases`** accepts built-in names or custom `name:gwl_c:tier:slr_m` specs. Use `--stormwater-case`, `--zoning-case` and `--highend-case` to reassign roles.
- **`--pathways-csv`** (`pathway,year,gwl_c`) swaps in new warming pathways. **`--slr-csv`** (`scenario,year,slr_m`) loads regional sea-level curves named `user:<scenario>`; assign them to the cases with `--slr-central`, `--slr-upper` and `--slr-highend` (e.g. `--slr-upper user:intermediate-high`).

### Python API

```python
from hydroplan import AnalysisConfig, Inputs, read_raster, run_analysis
from hydroplan.report import write_outputs

res = run_analysis(Inputs(dem=read_raster("dem.tif")), AnalysisConfig(baseline_gwl_c=0.9, storm_mm=180))
write_outputs(res, "out/site")
print(res.insights)
```

## Outputs

Output format **1.0**. The full reference, including field types, units, coded values and the versioning rules, is in [`docs/output-format.md`](docs/output-format.md).

| File | Contents |
|---|---|
| `report.html`, `report.md` | Insights, flood maps by planning role, planning zones, stress test, basin table, assumptions and provenance |
| `summary.json` | All metrics, insights and basin rows |
| `cases.csv`, `basins.csv`, `stress_test.csv` | Tabular results |
| `hydroplan.gpkg` | Styled GeoPackage for QGIS: planning zones, flood extents (per planning role plus climate-emergent), flood sources (sea only, river only, both, rain ponding only, per case), basins with the basin table as attributes, streams. Needs the `geo` extra |
| `streams.geojson` | Drainage network with upstream area |
| `rasters/` | Filled DEM, slope, TWI, HAND, accumulation, streams, basins, planning zones, climate-emergent flood, high-end flood, and flood depth, flood source and runoff per case and land use. Key layers have `.qml` sidecar styles |
| `hotspots.json`, `plan.json` | Region runs only: ranked hotspot basins and the resolved plan |

The planning zones, in priority order, are:

1. **Blue network:** channels, waterbodies and sea.
2. **Conserve:** zoning-case flood depth of 0.5 m or more.
3. **Adapt:** shallower zoning-case flooding.
4. **Limit disturbance:** slopes of 25% or more.
5. **Green infrastructure opportunity:** the wettest 15% of land by TWI.
6. **Preferred development:** everything else.

## QGIS

Drag `hydroplan.gpkg` into QGIS. Its layers open with the report's styling, because the styles are stored in the GeoPackage's `layer_styles` table. The flood extents are drawn opaque and nested, today's on top, with climate-emergent land as an orange line. Rasters in `rasters/` pick up their `.qml` sidecars the same way: flood depth in four depth classes with dry cells transparent, flood sources opaque in colours that colour-blind readers can tell apart, and planning zones in the report's colours. Polygons follow cell edges on purpose, so they don't suggest more precision than the grid has.

The synthetic demo has no coordinate system, so QGIS shows it on a blank canvas. Region runs and your own georeferenced rasters line up with basemaps.

## Results database (PostGIS)

To query across runs and sites, load them into a local PostGIS database:

```bash
pip install -e ".[db]"                     # psycopg + the geo extra
cp .env.example .env                       # then choose a password for HYDROPLAN_DB_PASSWORD in it
docker compose up -d                       # PostGIS 17 on 127.0.0.1:5433 (data in the hydroplan-pgdata volume)
export PGPASSWORD=...                      # the same password for hydroplan, or a line in ~/.pgpass
hydroplan db load out/jam out/kgn          # load existing run directories; reloading one replaces it
hydroplan region run Jamaica --out out/jam --db ...   # or load as part of a run (demo, analyze, region run)
hydroplan db runs                          # list runs with zoning-case headline numbers
```

`HYDROPLAN_DB_URL` overrides the connection; when it is set, `hydroplan serve` also loads every finished run. The default, `postgresql://hydroplan@127.0.0.1:5433/hydroplan`, holds no password: libpq reads it from `PGPASSWORD` or `~/.pgpass` (`127.0.0.1:5433:hydroplan:hydroplan:<password>`). Keep passwords out of URLs, scripts and the repository; `.env` is git-ignored, and messages print the URL with any password hidden.

The `hydroplan` schema holds one row per run in `runs`, with `cases`, `insights`, `stress_test`, `basins`, `planning_zones`, `flood_extents`, `streams`, `hotspots` and `rasters` (file paths) hanging off `run_id`. Geometries are stored in EPSG:4326 so different sites can be queried together; areas come from the analysis grid. The views `run_overview` and `hotspot_basins` cover common questions, and [`examples/queries.sql`](examples/queries.sql) has more: case-versus-present deltas, hotspots across runs, overlapping runs, and gaps in green-infrastructure capacity.

In QGIS, add a PostGIS connection (host `127.0.0.1`, port `5433`, database and user `hydroplan`, and the password from your `.env`). The spatial tables open with the same styles as the GeoPackage, read from `public.layer_styles`. Each table holds every run, so filter a layer by `run_id` to see one. Runs without a coordinate system, such as the demo, load their tables but not their geometry.

## Handing results to GIS users

`hydroplan package handoff/configs/<site>.json --out handoff/<site>` builds one folder per study:

- **`<site>.gpkg`**, reprojected to a standard CRS (the site's UTM zone). It holds:
  - the result layers, with QGIS styles
  - the key rasters (flood depth for each planning role, zones, stream order, HAND)
  - the validation layers (agreement maps, scored observations and waterways)
  - the reference layers, with their licences
  - the run's tables
  - a `layer_catalog` (description, source, licence and caveat for every layer)
  - `validation_scores` and `handoff_meta`
- **`rasters/`:** every run raster as a GeoTIFF.
- **`<site>.qgz`:** the map, a QGIS project of the package with its layers styled and grouped over a light basemap. The same project is stored in the GeoPackage.
- **A `README.md`** with how to open the map, set-up, validation, caveats and credits.

Configs for the public study are in `handoff/configs/`. A client project's config stays in the project's own folder and is passed by path. See [docs/handoff.md](docs/handoff.md).

## Comparing with other flood maps

`hydroplan compare` scores a run against any reference flood map. The reference can be a depth or 0/1 raster in any CRS (only the part around the site is read), or flood polygons.

```bash
hydroplan compare out/<site> data/reference/jrc_rp100.tif --name jrc-rp100 --component riverine --focus-km 1
hydroplan compare out/<site> data/reference/muis_rp0100.tif --name muis-rp100 --component coastal
hydroplan compare out/<site> observed_water.shp --name observed-flood --cases baseline
```

How it works:

- **Common grid.** Both maps go onto the run grid, coarsened to roughly the reference's resolution. A cell counts as flooded when at least half of it is.
- **Land only.** The sea, waterbodies and channels are masked out.
- **Scores.** For each planning role it reports:
  - hit rate: share of the reference flood the run also floods
  - false-alarm ratio: share of the run's flood the reference doesn't flood
  - critical success index (CSI): overlap divided by everything either map floods
  - bias: run-only area divided by reference-only area
- **Like with like.** Use `--component riverine` or `coastal` to compare with a river-only or surge-only map.
- **Partial references.** `--focus-km` limits scoring to the neighbourhood of the reference's flooding. Use it for references that model only some rivers.

Two related checks use other kinds of local evidence:

- `hydroplan compare-points` tests recorded flood locations. It reports the share with modelled flooding nearby against the share expected by chance.
- `hydroplan compare-network` tests mapped gullies and drains. It reports the share of their length with a model channel and flooding nearby, by name.

Outputs go to `<run>/compare/<name>/`: `metrics.json`, and an agreement raster per case (both, run only, reference only) with a QGIS style. See the study site, [docs/mumbai.md](docs/mumbai.md). For non-specialists: [docs/pages/mumbai.md](docs/pages/mumbai.md) (the study in plain language), [docs/glossary.md](docs/glossary.md), [docs/climate-models.md](docs/climate-models.md) (where climate modelling stands) [docs/context/](docs/context/) (existing local climate initiatives and the global picture) and [docs/displacement/](docs/displacement/) (IDMC displacement records). [docs/cloudburst.md](docs/cloudburst.md) describes the cloudburst (bluespot) screening and its first test; [docs/population.md](docs/population.md) explains the count of residents in the flood extent (`region run --population NAME=PATH`, `--informal PATH[:FIELD]`, `tools/fetch_population.py`) and its caveats for informal and very dense settlements. `tools/fetch_reference_data.py` fetches open reference maps for any area: JRC GloFAS river hazard, WRI Aqueduct, and the UNOSAT Beryl extent.

## Climate-model ensembles

The built-in cases use one warming pathway per scenario. To see how the answer changes across climate models, give each model its own pathway:

```bash
uv run python tools/cmip6_warming_levels.py data/reference/<site>/cmip6_warming_levels_one_ens_1850_1900.csv -o cmip6.csv
hydroplan region run Manila --out out/mnl --ensemble cmip6.csv --ensemble-years 2050 \
    --ensemble-scenarios ssp126,ssp245,ssp370,ssp585 --ensemble-screen 0.25
```

**Per target year:** each model reaches each warming level in a different year, so each model, scenario and year gives its own rainfall uplift and flood result. Members with nearly the same warming level share one simulation.

**Timing:** the report also shows when each case's warming level arrives across models. Models that never reach a level within the data count as "later" instead of being dropped, so the spread isn't biased warm.

**Screening:** `--ensemble-screen 0.25` drops models whose 2025 warming is more than 0.25 °C from today's long-term warming of 1.38 °C (IGCC and Copernicus), a simple check against hot models.

**Limitation:** the spread covers warming timing only. Each model's regional rainfall response isn't included; the rain tiers carry that.

## Methods

| Step | Method |
|---|---|
| Depression filling | Priority-flood with epsilon (Barnes et al. 2014) |
| Routing | D8 steepest descent; one linear pass over a topological order for accumulation, HAND, basins and watersheds |
| Wetness | TWI = ln(a / tan β) |
| Runoff | NRCS Curve Number (TR-55 CNs by land cover and soil group) |
| Riverine flood | HAND inundation (Nobre et al. 2016). Stage scales with drainage area^0.26 (published hydraulic geometry and flood-regression exponents; low 0.16, high 0.36, see docs/method-sensitivity.md) and with the upstream runoff ratio^0.4 |
| Coastal flood | 4-connected "bathtub" fill from the sea at the extreme still-water level plus sea-level rise, so it doesn't leak through one-cell berms |

The core needs only numpy. A 250,000-cell grid runs in about 4 seconds.

## Limitations

This is a **planning screen**, not a design model:

- **Riverine flooding** uses HAND plus a stage relation. It has no hydrodynamics, so the stage needs calibration.
- **Coastal flooding** ignores waves, defences and dynamic surge.
- **Runoff** is event volume only, with no timing or routing.
- **Climate inputs** are global AR6 values. Replace them with regional data as the research report recommends: LOCA2 or STAR-ESDM, CONUS404-PGW for sub-daily rainfall, NOAA 2022 regional sea level, and Atlas 15 once it is published.
- **Single-pixel values** are not meaningful. Results are reported by basin because a fine grid doesn't mean precise climate information.

Use the outputs to decide where to look closer, then confirm with HEC-RAS, SWMM or a similar model.

## Development

The project is managed with [uv](https://docs.astral.sh/uv/). `uv sync` creates `.venv` with every extra plus the dev tools, pinned by `uv.lock`.

```bash
uv sync                                    # Python 3.13 (see .python-version)
uv run pytest                              # offline; network services are mocked
HYDROPLAN_LIVE=1 uv run pytest -k live     # also fetches real Copernicus and WorldCover data for Kingston
HYDROPLAN_DB_URL=postgresql://hydroplan@127.0.0.1:5433/hydroplan uv run pytest   # adds the PostGIS tests (password from PGPASSWORD)
uv run ruff check                          # lint
uv run hydroplan serve                     # web UI with auto API docs at /docs
docker compose up -d                       # PostGIS for `hydroplan db` and the database tests
uv add <pkg>  /  uv add --group dev <pkg>  # adds a dependency and updates pyproject.toml + uv.lock
```

CI (`.github/workflows/ci.yml`) runs lint and tests, including the PostGIS tests against a service container, on Python 3.10 and 3.13 for every push and pull request. Dependabot opens weekly pull requests that bump `pyproject.toml`, `uv.lock` and the CI actions.

The bundled gazetteer is rebuilt with `tools/build_gazetteer.py` (instructions in its docstring).

## Licence

The code is MIT-licensed ([LICENSE](LICENSE)). The Mumbai study's own results are CC BY 4.0. Maps and results drawn from third-party data also carry their sources' terms, credited in [docs/mumbai.md](docs/mumbai.md), in the demo's README and in [docs/handoff.md](docs/handoff.md#licences).
