# Architecture

How hydroplan is put together, for people changing it. For what it computes and why, see the [README](../README.md) and the [research report](../reports/Climate%20modeling%20state%20of%20the%20art.md). For what it writes, see [output-format.md](output-format.md).

## Data flow

```
             inputs                          analysis                      outputs
 ┌──────────────────────────┐      ┌───────────────────────────┐      ┌──────────────────────────┐
 │ your rasters (analyze)   │      │ pipeline.run_analysis     │      │ report.write_outputs     │
 │ synthetic (demo)         │─────▶│  terrain → runoff → flood │─────▶│  rasters/ + .qml styles  │
 │ region.run_region:       │      │  per case × land use      │      │  hydroplan.gpkg (gis)    │
 │  sources (DEM, cover,    │      │  zones, basins, stress    │      │  summary.json, CSVs      │
 │  soils) + defaults       │      │  test, insights           │      │  report.html / .md       │
 └──────────────────────────┘      └───────────────────────────┘      └────────────┬─────────────┘
                                                                                   │ db.load_run
                                                                                   ▼
                                                                      ┌──────────────────────────┐
                                                                      │ PostGIS (hydroplan.*)    │
                                                                      └──────────────────────────┘
```

The analysis core needs only numpy. Everything that touches files, the network or a database sits at the edges and imports its optional dependency lazily. A missing extra disables that feature without breaking the core.

## Modules

| Module | Role | Optional deps |
|---|---|---|
| `raster.py` | `Raster` container (float64, missing cells stored as not-a-number, row 0 = north) and I/O: ESRI ASCII always, GeoTIFF with rasterio | rasterio |
| `terrain.py` | Priority-flood fill, D8 directions, `FlowGraph` (downstream index + topological order), accumulation, HAND, basins, slope, TWI, stream segments | — |
| `runoff.py` | NRCS curve numbers and event runoff; land-cover classes; NLCD reclassification | — |
| `flood.py` | HAND riverine depth with an area- and runoff-scaled stage; 4-connected coastal bathtub fill | — |
| `climate.py` | Rainfall scaling tiers by duration, warming pathways (GWL by year), `ClimateCase`, default cases, custom case specs; climate-model ensembles (per-model pathways, members, timing, screening) | — |
| `sealevel.py` | Sea-level curves by year and scenario; CSV loading of regional curves | — |
| `pipeline.py` | `AnalysisConfig`, `Inputs`, `run_analysis`: runs every case for each land use, assigns planning roles, zones, basin table, stress test, summary and insights | — |
| `report.py` | `write_outputs`: rasters, GeoJSON, CSVs, `summary.json`, Markdown and HTML reports with figures | matplotlib (figures) |
| `spec.py` | **The output-format contract**: layer, field, raster and table names, `FORMAT_VERSION`, fingerprint | — |
| `gis.py` | Polygonises result grids into the GeoPackage layers; writes `hydroplan_meta` and QGIS styles (QML) for the GeoPackage, raster sidecars and PostGIS | rasterio, pyogrio, shapely |
| `db.py` + `sql/schema.sql` | PostGIS results store: idempotent schema, `load_run` from a run directory, `list_runs` | psycopg, + `gis` deps |
| `region/aoi.py` | Offline gazetteer search, bounding boxes, GeoJSON areas | — |
| `region/detail.py` | Chooses cell size from land area and a cell budget; scales resolution-dependent parameters | — |
| `region/defaults.py` | Local defaults with source and status: design rainfall (NOAA Atlas 14, or ERA5 via Open-Meteo), baseline GWL, coastal level | network |
| `region/sources.py` | Streams Copernicus DEM, ESA WorldCover and SoilGrids from cloud COGs; reprojects to a local equal-area grid | rasterio |
| `region/inflow.py` | Upstream inflow: routes a coarse DEM over a growing box, returns the catchment area entering the site at each boundary crossing | rasterio |
| `calibrate.py` | `hydroplan region calibrate`: sweeps `flood_stage_m` over prepared inputs, scores against reference floodplains, leave-one-out check | rasterio |
| `compare.py` | `hydroplan compare` (reference flood maps), `compare-points` (recorded flood locations against chance) and `compare-network` (mapped gullies and drains) | rasterio, pyogrio, shapely |
| `region/runner.py` | `plan_region` (cheap probe and settings) and `run_region` (fetch, analyse, write, hotspots, web overlay) | rasterio |
| `cli.py` | `hydroplan demo / analyze / region / serve / db` | — |
| `parts.py` | The optional parts (the extras in `pyproject.toml`). A missing one is reported by name, with what it provides and the line that adds it: ontology-core's `install REPO --version V --extra NAME` from an installed release, `uv sync --extra NAME` in a checkout. An agent asks for it rather than installing packages | — |
| `server.py` + `web/` | FastAPI app and a dependency-free single-page UI. Runs execute on background threads; jobs live in memory | fastapi, uvicorn |
| `synthetic.py` | Synthetic coastal valley for the demo and tests | — |

## Key design choices

- **Results are reported by basin and zone, not by cell.** A fine grid doesn't make the climate inputs precise. Polygons keep the cell edges for the same reason.
- **Every built-in number carries provenance.** Rain tiers, pathways, sea-level curves and region defaults all carry a source string. Values marked "prior knowledge" still need checking against their primary source.
- **The baseline warming level is required.** Rainfall uplift is applied from the record's own warming level, so trends already in the record aren't counted twice. `run_analysis` refuses to run without it.
- **Planning roles are separate from cases.** A case is a climate condition. A role (`stormwater`, `zoning`, `highend`) is what a case is used for. Roles can be reassigned without changing cases.
- **One `_Model` is shared by all cases.** Terrain routing is computed once, and each case reruns only runoff and flood (`_Model.simulate`). The first simulation (present climate, existing land use) sets the baseline that river-stage scaling is measured against, so case order matters there.
- **The output format is a contract.** `spec.py` is the source of truth. `tests/test_output_format.py` fails if the format changes without a `FORMAT_VERSION` bump, if real outputs drift from the spec, or if `docs/output-format.md` is missing a name.
- **Burned channels steer routing only.** `Inputs.burn` lowers mapped channels in the routing surface. HAND is measured on the true filled terrain, and outputs keep that terrain, so burning moves water without deepening floods.
- **Upstream inflow enters at entry cells.** A region run routes water only inside its grid, so catchment outside it is added as extra contributing area where each river enters (`Inputs.inflow`). Its runoff depth is assumed equal to the entry cell's.
- **The database is loaded from files.** `db.load_run` reads only what a run wrote to disk, so any run directory can be loaded at any time and the analysis never depends on the database.

## Changing the output format

1. Edit `spec.py`, then the writer (`gis.py`, `report.py`) and, for database changes, `sql/schema.sql` and `db.py`. Existing databases only get `CREATE … IF NOT EXISTS`, so add an `ALTER TABLE … ADD COLUMN IF NOT EXISTS` for new columns on existing tables.
2. Bump `FORMAT_VERSION`: major for breaking changes, minor for additions. Add the new fingerprint, printed by the failing test, to `FINGERPRINTS` in `tests/test_output_format.py`.
3. Update `docs/output-format.md` and `CHANGELOG.md`.

## Tests

| File | Covers | Needs |
|---|---|---|
| `test_core.py` | Terrain routing, runoff, flood, rain scaling, pathways, CSV loaders, ASCII I/O | — |
| `test_pipeline.py` | End-to-end analysis on the synthetic valley: roles, tiers, zones, stress test, insights, CLI | — |
| `test_region.py` | Gazetteer, detail tiers, design-rainfall parsing and fallbacks, soils, settings resolution, web server (network mocked); one live test | `HYDROPLAN_LIVE=1` for the live test |
| `test_gis.py` | GeoPackage layers and areas, QGIS style XML and the flood-source colours, PostGIS round-trip | `HYDROPLAN_DB_URL` for the database test |
| `test_parts.py` | What each missing optional part says, from a checkout and from an installed release | — |
| `test_output_format.py` | The output contract (above) | `HYDROPLAN_DB_URL` for the live-schema test |
| `test_compare.py` | Contingency scores, reprojected and vector references, coarsening, extents, point and network checks | — |
| `test_calibrate_burn.py` | Stream burning (flow follows burned lines, heights unchanged), local DEM mosaics, calibration recovers a known stage | — |
| `test_ensemble.py` | Model pathways, skipped years, shared simulations, spread, screening | — |

CI runs everything except the live test, with a PostGIS service container.
