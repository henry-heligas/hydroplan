# Run output format

Format version: **1.8**

This is the contract for tools that read hydroplan results, such as a QGIS plugin, scripts or SQL. It covers a run's output directory, its GeoPackage, its rasters and the PostGIS results store. The names here are defined once in [`src/hydroplan/spec.py`](../src/hydroplan/spec.py), and `tests/test_output_format.py` checks real outputs and this page against that file.

## Versioning

The format version is `MAJOR.MINOR`, and it is separate from the package version.

| Change | Bump | Examples |
|---|---|---|
| Breaking | MAJOR | A layer, field, table, column or raster is renamed or removed; a type or unit changes; a coded value (`extent`, zone `code`) changes meaning |
| Additive | MINOR | A new layer, field, table, column, raster or `extent` value |

Readers should accept any version with the major they were written for and ignore names they don't know. Text meant for display, such as zone names, guidance, insight wording and case labels, can be reworded in any release. Key on codes and identifiers, not on display text.

To find a run's version:

| Where | How |
|---|---|
| `summary.json` | top-level `format_version` |
| GeoPackage | `hydroplan_meta` table, key `format_version` |
| PostGIS | `hydroplan.runs.format_version` per run; `hydroplan.meta` row `format_version` for the schema |

Runs written before format 1.0 (hydroplan 0.2) have no version stamp. Their layers and fields otherwise match 1.0.

### Format history

| Version | Package | Changes |
|---|---|---|
| 1.8 | unreleased | Added `summary["hazard_classes"]`: the sea's flooding of every result by depth-only hazard class (AIDR Guideline 7-3, H1 to H6), land and residents per class. Present when the run has a coastal level |
| 1.7 | 0.8.0 | Added where sea and river flooding overlap: `coastal_and_riverine_ha` and `people_coastal_and_riverine` on cases, the `flood_source_{case}_{landuse}` rasters (sea only, river only, both, rain ponding only), and the `flood_sources` GeoPackage layer and PostGIS table. In `cases.csv` and a newly created `cases` table the two fields sit next to `coastal_flooded_ha` and `people_coastal`; a database created before 1.7 gets them at the end of the table |
| 1.6 | 0.7.0 | Added `summary["rain_record"]` (the rainfall record, its baseline range and each case's uplift and flooded land at both ends, read off the stress test; `null` when no record is named) and `summary["assumptions"]["method"]` (the method parameters the run used). The stress test now extends past 60 % when a case's uplift needs it |
| 1.5 | 0.6.0 | Added cloudburst (bluespot) ponding: the `pluvial_*` fields on cases and `pluvial_depth_{case}_{landuse}` rasters, and `summary["cloudburst"]`, present as values only when the run has a cloudburst storm |
| 1.4 | 0.6.0 | Added residents: the `people_*` fields on cases, `people_flooded` on the stress test and ensemble, `summary["population"]`, and `population_{product}` rasters, all present only as values when the run has population data |
| 1.3 | 0.5.0 | Added `ensemble.csv`, the `ensemble` table and `summary["ensemble"]` for climate-model ensembles |
| 1.2 | 0.5.0 | Added the `riverine_depth_{case}_{landuse}` and `coastal_depth_{case}_{landuse}` rasters (the two components of `flood_depth_*`) |
| 1.1 | 0.4.0 | Added the `strahler` field on `streams` (GeoPackage, GeoJSON, PostGIS) and the `stream_order` raster |
| 1.0 | 0.3.0 | First versioned format |

## Output directory

```
<run>/
  summary.json        all metrics, insights and basin rows (below)
  hydroplan.gpkg      vector layers + metadata + QGIS default styles (needs the geo extra)
  rasters/            one GeoTIFF per grid, with .qml styles for key layers
  report.html, report.md
  cases.csv, basins.csv, stress_test.csv
  streams.geojson     same streams as the GeoPackage layer, in the run CRS
  ensemble.csv        runs with a climate-model ensemble only (below)
  hotspots.json       region runs only
  plan.json           region runs only: the plan with resolved settings
  overlay_flood.png   region runs only: Web-Mercator flood overlay for the web map
```

### Coordinate systems

All files use the analysis grid's CRS. That is a projected CRS in metres:

- **Your own rasters:** whatever CRS they were in.
- **Region runs:** a Lambert azimuthal equal-area projection centred on the area, so cell areas are exact.
- **Synthetic demo:** no CRS at all.

PostGIS stores everything in EPSG:4326 (see below).

### `summary.json`

| Key | Contents |
|---|---|
| `format_version` | This format's version string |
| `summary` | Site metrics: `site_area_ha`, `cellsize_m`, `roles` (role → result key), `assumptions` (baseline, rain tiers, cases with provenance), `cases` (per-case stats, same fields as `hydroplan.cases`), `zones_ha`, `zones_pct`, `climate_emergent_flood_ha`, `highend_flood_ha`, `detention_central_m3`, `detention_upper_m3`, `stress_test`, `proposed_development` when a plan was supplied, `population` when the run has population data (products, totals per product, residents flooded per result and product, climate-emergent residents, residents per zone, the density threshold and the dense share; see [population.md](population.md)), and `ensemble` when the run has a climate-model ensemble: `rain_tier`, `members`, `simulations` and `spread`, a list per scenario and year with min, p10, median, p90 and max of each ensemble metric; `rain_record` (the rainfall record's baseline range and its effect on each case, format 1.6); `hazard_classes` when the run has a coastal level (format 1.8, below) |
| `insights` | Ordered list of `{level, title, detail}`, where `level` is `critical`, `warning` or `info` |
| `basins` | Basin table rows (same fields as the `basins` layer) |
| `context` | Region runs: title, detail level, input sources, settings with status and source, caveats. `null` otherwise |

A **result key** is `<case>/<landuse>`, for example `2100-upper/proposed`. Land use is `existing`, or `proposed` when a master plan was supplied. The planning roles are:

| Role | Meaning |
|---|---|
| `baseline` | Present-day climate, existing land use |
| `stormwater` | Central case, used for sizing detention and green infrastructure |
| `zoning` | Upper case, used for the Conserve and Adapt zones |
| `highend` | High-end storyline, used for siting critical facilities. Optional |

#### `summary["hazard_classes"]`

The sea's flooding of every result sorted by depth alone into the six hazard classes of AIDR Guideline 7-3 (2017), Table 2 [ref S2186]. Present when the run has a coastal level (format 1.8).

| Key | Contents |
|---|---|
| `component` | `coastal`: the classes read the `coastal_depth_{case}_{landuse}` depths, the sea's still water over land |
| `caveat` | `a floor: speed of water is not modelled`. The guideline's classes also limit velocity and depth times velocity; this screen models neither, so water flowing fast could put a place in a higher class |
| `not_classed` | What is left out and why: river flooding, whose depth is a flood stage fitted to flood extent, not to depth, and has not matched reference depths |
| `classes` | One per class, `H1` to `H6`: `class`, `max_depth_m` (the limiting still-water depth: 0.3, 0.5, 1.2, 2.0 and 4.0 m; `null` for `H6`), `meaning` (the guideline's description, such as "unsafe for vehicles, children and the elderly") and `label` (class, meaning and caveat in one line, for display) |
| `results` | Result key → one row per class: `class`, `land_ha`, `people` (median across population products), `people_low` and `people_high` (smallest and largest product). A class runs from above the limit of the class below it (above 0.05 m for `H1`) up to and including its own limit. The classes add up to `coastal_flooded_ha` and, per product, to the residents in `people_coastal`; the lows and highs need not add up to the case's. People are `null` without population data |

### `ensemble.csv`

One row per climate-model member: a model, a scenario and a target year. Each member's warming level (GWL) at that year comes from its own pathway. Rainfall is uplifted from the baseline warming level with the run's ensemble rain tier, sea level follows the scenario's AR6 median curve, and the planned land use is used (existing if there is no plan). Members whose GWL falls in the same 0.05 °C bin and whose sea level matches to 0.01 m share one simulation.

| Column | Meaning |
|---|---|
| `model` | Climate model, e.g. `ACCESS-CM2` |
| `scenario` | Emissions scenario, e.g. `ssp245` |
| `year` | Target year |
| `gwl_c` | The model's warming level at that year, °C above 1850–1900 |
| `gwl_bin_c` | Warming level simulated (`gwl_c` rounded to the bin) |
| `slr_m` | Sea-level rise applied, m |
| `rain_uplift_pct` | Design-rainfall increase over the baseline, % |
| `flooded_land_ha` | Flooded land (riverine or coastal), ha |
| `riverine_flooded_ha` | Riverine flooded land, ha |
| `coastal_flooded_ha` | Coastal flooded land, ha |
| `developed_flooded_ha` | Developed land flooded, ha |
| `climate_emergent_ha` | Land dry today that floods in this member, ha |
| `detention_m3` | Storage that holds runoff to today's volume, m³ |
| `people_flooded` | Residents in the member's flood extent (median across population products); empty without population data. Since 1.4 |

The ensemble covers how fast each model warms. It does not cover each model's regional rainfall response; the rain tiers carry that.

## GeoPackage: `hydroplan.gpkg`

Polygons follow grid-cell edges. They aren't smoothed, because the results are a grid-scale screen. Polygon areas equal the grid areas reported in `area_ha`.

### `planning_zones` (MultiPolygon, one feature per zone present)

| Field | Type | Meaning |
|---|---|---|
| `code` | int | Zone code, below. Key on this |
| `zone` | str | Zone name (display) |
| `guidance` | str | Planning guidance (display) |
| `area_ha` | float | Zone area, ha |

| `code` | Zone | Rule (zoning case) |
|---|---|---|
| 1 | Blue network | Channels, waterbodies and sea |
| 2 | Conserve / floodable open space | Flood depth ≥ 0.5 m |
| 3 | Adapt | Flood depth 0.05–0.5 m |
| 4 | Limit disturbance | Slope ≥ 25% |
| 5 | Green infrastructure opportunity | Wettest 15% of land by TWI |
| 6 | Preferred development | Everything else |

Zones are assigned in priority order: a cell takes the lowest code whose rule it meets.

### `flood_extents` (MultiPolygon, one feature per connected flooded patch)

| Field | Type | Meaning |
|---|---|---|
| `extent` | str | Which extent the patch belongs to, below |
| `case_key` | str | Result key the extent comes from, e.g. `2100-upper/proposed` |
| `area_ha` | float | Patch area, ha |

| `extent` | Meaning |
|---|---|
| `baseline` | Floods today (present climate, existing land use) |
| `stormwater` | Floods in the stormwater-role case |
| `zoning` | Floods in the zoning-role case |
| `highend` | Floods in the high-end storyline. Absent when the run has no high-end case |
| `climate_emergent` | Dry in `baseline` but flooded in `zoning`. Its `case_key` is the zoning result |

The extents overlap: a cell flooded today is usually also in `stormwater`, `zoning` and `highend`. "Flooded" means a depth over 0.05 m from the river (HAND) or the coast (bathtub).

The layer's default style draws the extents opaque and nested, `highend` underneath and `baseline` on top, with every extent's outline above the fills, so an extent that adds no land to a smaller one still shows. `climate_emergent` is `zoning` minus `baseline`, so as a fill it and `baseline` would cover `zoning`; it is drawn as an orange line only, above the rest.

### `flood_sources` (MultiPolygon, one feature per connected patch of one source in one result). Since 1.7

The `flood_source_*` rasters as polygons, for tools that read vector layers only. Every result (case and land use) is included, not only the planning roles.

| Field | Type | Meaning |
|---|---|---|
| `case_key` | str | Result key, e.g. `2100-upper/proposed` |
| `source` | str | `sea`, `river`, `both` or `rain` (codes 1–4 above) |
| `area_ha` | float | Patch area, ha |

The sources of one result don't overlap. For one `case_key`, `sea` plus `both` is the coastal flooded land and `river` plus `both` the riverine.

### `basins` (MultiPolygon, one feature per basin)

| Field | Type | Meaning |
|---|---|---|
| `basin` | int | Basin id, matching the `basins` raster and `hotspots.json` |
| `area_ha` | float | Basin area, ha |
| `impervious_existing_pct` | float | Impervious share, existing land use, % |
| `impervious_plan_pct` | float | Impervious share, planned land use (existing if no plan), % |
| `runoff_baseline_m3` | float | Event runoff volume, baseline result, m³ |
| `runoff_central_m3` | float | Event runoff volume, stormwater-role result, m³ |
| `runoff_upper_m3` | float | Event runoff volume, zoning-role result, m³ |
| `detention_central_m3` | float | Storage that holds central-case runoff to today's volume, m³ |
| `detention_upper_m3` | float | Same for the upper case, m³ |
| `gi_footprint_central_ha` | float | Green-infrastructure area for the central storage at the run's storage depth (`assumptions.method.gi_storage_depth_m`, 0.457 m by default), ha |
| `gi_footprint_upper_ha` | float | Same for the upper storage, ha |
| `gi_opportunity_ha` | float | Zone-5 (natural wet) land in the basin, ha |
| `flooded_baseline_pct` | float | Share of basin flooded today, % |
| `flooded_zoning_pct` | float | Share of basin flooded in the zoning case, % |

### `streams` (LineString, one feature per cell-to-cell link)

| Field | Type | Meaning |
|---|---|---|
| `upstream_km2` | float | Drainage area upstream of the link's start cell, km² |
| `strahler` | int | Strahler order of the link's start cell (1 = headwater). Since 1.1 |

The default style scales line width and colour with `strahler`, from thin light-blue headwaters to bold dark trunk channels. Order depends on the stream threshold, which the region workflow scales with cell size: a finer grid or lower threshold adds low-order headwaters and raises every order downstream. Compare orders only between runs at the same detail.

Each feature is a two-point segment between cell centres. To get continuous lines, merge them by order (`ST_LineMerge(ST_Collect(geom)) … GROUP BY strahler` in PostGIS, or *Dissolve* on `strahler` in QGIS).

### `hydroplan_meta` (attributes table: `key`, `value`)

| `key` | `value` |
|---|---|
| `format_version` | Format version |
| `hydroplan_version` | Package version that wrote the run |
| `created_utc` | ISO 8601 timestamp |
| `label` | Area name for region runs, otherwise empty |
| `crs` | Run CRS as WKT, or empty |
| `roles` | JSON object, role → result key |

### `layer_styles`

QGIS default styles (QML) for the five vector layers. QGIS applies them automatically. A tool that does its own styling can ignore this table.

## Rasters: `rasters/<name>.tif`

These are single-band float32 GeoTIFFs with nodata −9999, on the analysis grid and compressed with DEFLATE. Without rasterio they are ESRI ASCII `.asc` files with no CRS.

| Name | Units |
|---|---|
| `dem_filled` | m (depression-filled DEM) |
| `slope_pct` | % |
| `twi` | dimensionless (topographic wetness index) |
| `hand_m` | m (height above nearest drainage) |
| `flow_accumulation_cells` | cells |
| `streams` | 0/1 |
| `stream_order` | Strahler order (0 = not a stream). Since 1.1 |
| `basins` | basin id (0 = no basin) |
| `planning_zones` | zone code (0 = outside the site) |
| `climate_emergent_flood` | 0/1 |
| `highend_flood` | 0/1 |
| `flood_depth_{case}_{landuse}` | m, one per result; 0 = dry. Depths ≤ 0.05 m count as dry in every metric |
| `riverine_depth_{case}_{landuse}` | m, the riverine (HAND) component of `flood_depth_*`. Since 1.2 |
| `coastal_depth_{case}_{landuse}` | m, the coastal (bathtub) component. `flood_depth_*` is the larger of the two in each cell. Since 1.2 |
| `runoff_mm_{case}_{landuse}` | mm event runoff, one per result |
| `pluvial_depth_{case}_{landuse}` | m, cloudburst ponding in the terrain's hollows (bluespots), only when the run has a cloudburst storm. Kept apart from `flood_depth_*`. Since 1.5 |
| `flood_source_{case}_{landuse}` | code, where the flooding comes from (below), one per result; nodata outside the site. Since 1.7 |
| `population_{product}` | residents per cell, one per population product, only when the run has population data. Since 1.4 |

`planning_zones`, `climate_emergent_flood`, `highend_flood`, `streams`, `stream_order` and every `flood_depth_*`, `riverine_depth_*`, `coastal_depth_*` and `flood_source_*` raster have a `.qml` sidecar with the same base name, which QGIS loads automatically.

`flood_source_*` codes (the same float32 GeoTIFF as every other raster, holding whole numbers):

| Code | `source` in `flood_sources` | Meaning |
|---|---|---|
| 0 | | Not flooded |
| 1 | `sea` | Coastal (bathtub) depth over 0.05 m, riverine not |
| 2 | `river` | Riverine (HAND) depth over 0.05 m, coastal not |
| 3 | `both` | Both over 0.05 m: where an estuary's sea and river floods meet |
| 4 | `rain` | Cloudburst ponding over 0.05 m where neither the sea nor a river floods; only with a cloudburst storm |

Codes 1 and 3 together cover `coastal_flooded_ha`, 2 and 3 `riverine_flooded_ha`, 3 alone `coastal_and_riverine_ha`, and 1–3 `flooded_land_ha`. Ponding where the sea or a river also floods keeps that cell's code 1–3, so code 4 can be smaller than `pluvial_flooded_ha`.

## PostGIS results store

All tables live in schema `hydroplan` and hold every loaded run. Filter on `run_id`. Geometries are EPSG:4326, reprojected from the run CRS when the run is loaded. Measure areas with `ST_Area(geom::geography)` or use the `area_ha` attributes. Runs without a CRS load with NULL geometries.

| Table | Key | Columns |
|---|---|---|
| `meta` | `key` | `key`, `value`. Row `format_version` is the schema's format |
| `runs` | `run_id` | `run_id`, `run_key` (absolute output directory, unique), `format_version`, `label`, `loaded_at`, `out_dir`, `crs`, `site_area_ha`, `cellsize_m`, `baseline_gwl_c`, `storm_mm`, `storm_duration_h`, `climate_emergent_flood_ha`, `highend_flood_ha`, `detention_central_m3`, `detention_upper_m3`, `summary` (jsonb), `context` (jsonb), `footprint` (MultiPolygon: union of the zones) |
| `cases` | `run_id`, `case_name`, `landuse` | per-result stats: `label`, `gwl_c`, `rain_tier`, `year`, `precip_mm`, `precip_change_pct`, `sea_level_rise_m`, `mean_runoff_mm`, `runoff_volume_m3`, `flooded_land_ha`, `riverine_flooded_ha`, `coastal_flooded_ha`, `coastal_and_riverine_ha` (land flooded by both the sea and a river, since 1.7; 0 without a coastal component; `riverine_flooded_ha` + `coastal_flooded_ha` − `coastal_and_riverine_ha` = `flooded_land_ha`, so don't add the two), `deep_flooded_ha`, `developed_flooded_ha`, `developed_ha`, the residents (since 1.4; NULL without population data) `people_total`, `people_flooded` (median across population products, as are the other people fields), `people_flooded_low` and `people_flooded_high` (smallest and largest product), `people_riverine`, `people_coastal`, `people_coastal_and_riverine` (residents flooded by both, since 1.7), `people_deep` (in water at least the deep-flood depth, 0.5 m), `people_dense_flooded` (flooded residents in cells denser than the threshold), the cloudburst fields (since 1.5; NULL without a cloudburst storm) `pluvial_mm` (storm depth for the case), `pluvial_flooded_ha` (land ponded over 0.05 m), `pluvial_stored_m3` (water held in bluespots), `pluvial_spilled_m3` (water that left the area), `developed_pluvial_ha` and `people_pluvial`, and `roles` (text[]: the roles this result plays) |
| `insights` | `run_id`, `ord` | `level`, `title`, `detail` |
| `stress_test` | `run_id`, `rain_uplift_pct` | `runoff_volume_m3`, `detention_needed_m3`, `flooded_land_ha`, `developed_flooded_ha`, `people_flooded` (since 1.4), `cases_near` (text[]) |
| `basins` | `run_id`, `basin` | the `basins` layer fields, plus `geom` |
| `planning_zones` | `run_id`, `code` | the `planning_zones` layer fields, plus `geom` |
| `flood_extents` | `id` | `run_id` and the `flood_extents` layer fields, plus `geom` |
| `flood_sources` | `id` | `run_id` and the `flood_sources` layer fields, plus `geom`. Since 1.7; runs written before 1.7 load with no rows here |
| `streams` | `id` | `run_id`, `upstream_km2`, `strahler`, `geom` (LineString) |
| `hotspots` | `run_id`, `rank` | region runs: `basin`, `area_km2`, `flooded_zoning_ha`, `climate_emergent_ha`, `developed_flooded_ha`, `detention_central_m3` |
| `rasters` | `run_id`, `name` | `path`: absolute path to the run's raster file |
| `ensemble` | `run_id`, `model`, `scenario`, `year` | the `ensemble.csv` columns. Since 1.3 |

All tables reference `runs` with `ON DELETE CASCADE`, so deleting a run removes everything belonging to it. Reloading a directory replaces its run and gives it a new `run_id`. Use `run_key` as the stable identifier.

| View | Contents |
|---|---|
| `run_overview` | One row per run with zoning-case headline numbers |
| `hotspot_basins` | `hotspots` joined to the basin outline and run label, ready to map |

QGIS default styles for the spatial tables are in `public.layer_styles`, the table QGIS itself uses.

## Reading it

**Python**, with any GDAL reader:

```python
import json, pyogrio, sqlite3
meta = dict(sqlite3.connect("out/kgn/hydroplan.gpkg").execute("SELECT key, value FROM hydroplan_meta"))
assert meta["format_version"].split(".")[0] == "1"
zones = pyogrio.read_dataframe("out/kgn/hydroplan.gpkg", layer="planning_zones")   # needs geopandas
roles = json.loads(meta["roles"])
```

**PyQGIS**:

```python
path = "/runs/kgn/hydroplan.gpkg"
meta = QgsVectorLayer(f"{path}|layername=hydroplan_meta", "meta", "ogr")
version = {f["key"]: f["value"] for f in meta.getFeatures()}["format_version"]
zones = QgsVectorLayer(f"{path}|layername=planning_zones", "Planning zones", "ogr")
emergent = QgsVectorLayer(f"{path}|layername=flood_extents", "Climate-emergent", "ogr")
emergent.setSubsetString("\"extent\" = 'climate_emergent'")
depth = QgsRasterLayer("/runs/kgn/rasters/flood_depth_2100-upper_existing.tif", "Zoning depth")
```

**PostGIS from PyQGIS**:

```python
uri = QgsDataSourceUri()
uri.setConnection("127.0.0.1", "5433", "hydroplan", "hydroplan", "hydroplan")
uri.setDataSource("hydroplan", "flood_extents", "geom", "run_id = 3 AND extent = 'zoning'", "id")
layer = QgsVectorLayer(uri.uri(False), "Zoning flood", "postgres")
```

See [`examples/queries.sql`](../examples/queries.sql) for SQL across runs.
