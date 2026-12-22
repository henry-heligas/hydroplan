"""The run output format: what downstream tools (a QGIS plugin, scripts, SQL) may rely on.

This module is the single source of truth for layer, field, raster and table
names. The GeoPackage writer and the PostGIS loader read it, the tests check
real outputs against it, and ``docs/output-format.md`` documents it.

Versioning (``FORMAT_VERSION``, "MAJOR.MINOR"):

* **MAJOR** changes break readers: a layer, field, table, column or raster is
  renamed or removed, its type or units change, or a coded value changes meaning.
* **MINOR** changes are additive: new layers, fields, tables, rasters or values
  that readers can ignore.

Changing anything below without bumping ``FORMAT_VERSION`` fails
``tests/test_output_format.py``, which also tells you the new fingerprint to record.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

FORMAT_VERSION = "1.8"

# Field types as written to the GeoPackage: "int" (INTEGER), "float" (REAL), "str" (TEXT).
INT, FLOAT, STR = "int", "float", "str"


@dataclass(frozen=True)
class Layer:
    geometry_type: str
    fields: dict[str, str]  # name -> INT | FLOAT | STR, in column order


BASIN_FIELDS: dict[str, str] = {
    "basin": INT,
    "area_ha": FLOAT,
    "impervious_existing_pct": FLOAT,
    "impervious_plan_pct": FLOAT,
    "runoff_baseline_m3": FLOAT,
    "runoff_central_m3": FLOAT,
    "runoff_upper_m3": FLOAT,
    "detention_central_m3": FLOAT,
    "detention_upper_m3": FLOAT,
    "gi_footprint_central_ha": FLOAT,
    "gi_footprint_upper_ha": FLOAT,
    "gi_opportunity_ha": FLOAT,
    "flooded_baseline_pct": FLOAT,
    "flooded_zoning_pct": FLOAT,
}

GPKG_NAME = "hydroplan.gpkg"
GPKG_META_TABLE = "hydroplan_meta"  # attributes table: key TEXT, value TEXT
GPKG_LAYERS: dict[str, Layer] = {
    "planning_zones": Layer("MultiPolygon", {"code": INT, "zone": STR, "guidance": STR, "area_ha": FLOAT}),
    "flood_extents": Layer("MultiPolygon", {"extent": STR, "case_key": STR, "area_ha": FLOAT}),
    "flood_sources": Layer("MultiPolygon", {"case_key": STR, "source": STR, "area_ha": FLOAT}),
    "basins": Layer("MultiPolygon", BASIN_FIELDS),
    "streams": Layer("LineString", {"upstream_km2": FLOAT, "strahler": INT}),
}
GPKG_META_KEYS = ("format_version", "hydroplan_version", "created_utc", "label", "crs", "roles")

# flood_extents.extent values. The first four are planning roles (see summary["roles"]);
# "highend" is absent when a run has no high-end case.
EXTENTS = ("baseline", "stormwater", "zoning", "highend", "climate_emergent")

# definition: planning_zones.code values, this program's output format (names and guidance are display text and may
# be reworded).
ZONE_CODES = {1: "Blue network", 2: "Conserve / floodable open space", 3: "Adapt", 4: "Limit disturbance",
              5: "Green infrastructure opportunity", 6: "Preferred development"}

# definition: where a cell's flooding comes from, this program's output format: flood_source_* raster code ->
# flood_sources.source. 0 = not flooded. "rain" is cloudburst ponding where neither the sea nor a river floods.
FLOOD_SOURCE_CODES = {1: "sea", 2: "river", 3: "both", 4: "rain"}

# rasters/<name>.tif: float32 GeoTIFF, nodata -9999, on the analysis grid (ESRI ASCII .asc without rasterio).
RASTERS: dict[str, str] = {  # name -> units
    "dem_filled": "m",
    "slope_pct": "percent",
    "twi": "dimensionless",
    "hand_m": "m",
    "flow_accumulation_cells": "cells",
    "streams": "0/1",
    "stream_order": "Strahler order (0 = not a stream)",
    "basins": "basin id (0 = none)",
    "planning_zones": "zone code (0 = outside site)",
    "climate_emergent_flood": "0/1",
    "highend_flood": "0/1",
}
# One per case and land use, e.g. flood_depth_2100-upper_proposed. Land use is "existing" or "proposed".
RASTER_PATTERNS: dict[str, str] = {
    "flood_depth_{case}_{landuse}": "m (0 = dry)",
    "riverine_depth_{case}_{landuse}": "m (0 = dry), riverine (HAND) component",
    "coastal_depth_{case}_{landuse}": "m (0 = dry), coastal (bathtub) component",
    "runoff_mm_{case}_{landuse}": "mm",
    "pluvial_depth_{case}_{landuse}": "m (0 = dry), cloudburst ponding in bluespots; only with a cloudburst storm",
    "flood_source_{case}_{landuse}": "code (FLOOD_SOURCE_CODES; 0 = not flooded), where the flooding comes from",
}
# One per population product, only when the run has population data, e.g. population_ghs_pop_2025
POPULATION_RASTER_PATTERN = "population_{product}"  # residents per cell
RASTER_STYLES = ("planning_zones", "climate_emergent_flood", "highend_flood", "streams", "stream_order", "flood_depth_*",
                 "riverine_depth_*", "coastal_depth_*", "flood_source_*")

RUN_FILES = ("summary.json", "report.html", "report.md", "cases.csv", "basins.csv", "stress_test.csv",
             "streams.geojson", GPKG_NAME, "rasters/")
REGION_RUN_FILES = ("hotspots.json", "plan.json", "overlay_flood.png")
ENSEMBLE_FILE = "ensemble.csv"  # only when the run has a climate-model ensemble; columns ENSEMBLE_COLUMNS
ENSEMBLE_COLUMNS = ("model", "scenario", "year", "gwl_c", "gwl_bin_c", "slr_m", "rain_uplift_pct", "flooded_land_ha",
                    "riverine_flooded_ha", "coastal_flooded_ha", "developed_flooded_ha", "climate_emergent_ha",
                    "detention_m3", "people_flooded")
SUMMARY_KEYS = ("format_version", "summary", "insights", "basins", "context")

# PostGIS: hydroplan.<table> -> columns other than geometry and generated ids.
DB_SCHEMA = "hydroplan"
# Residents per case (empty/NULL when the run has no population data); see docs/population.md
# Cloudburst (bluespot) ponding per case (empty/NULL unless the run has a cloudburst storm); see cloudburst.py
PLUVIAL_FIELDS = ("pluvial_mm", "pluvial_flooded_ha", "pluvial_stored_m3", "pluvial_spilled_m3", "developed_pluvial_ha",
                  "people_pluvial")
# coastal_and_riverine_ha and people_coastal_and_riverine (format 1.7): flooded by both the sea and a river. Areas
# obey riverine + coastal - coastal_and_riverine = flooded_land; residents do so for each population product (the
# medians across products need not)
PEOPLE_FIELDS = ("people_total", "people_flooded", "people_flooded_low", "people_flooded_high", "people_riverine",
                 "people_coastal", "people_coastal_and_riverine", "people_deep", "people_dense_flooded")
CASE_COLUMNS = ("label", "gwl_c", "rain_tier", "year", "precip_mm", "precip_change_pct", "sea_level_rise_m",
                "mean_runoff_mm", "runoff_volume_m3", "flooded_land_ha", "riverine_flooded_ha", "coastal_flooded_ha",
                "coastal_and_riverine_ha", "deep_flooded_ha", "developed_flooded_ha", "developed_ha", *PEOPLE_FIELDS,
                *PLUVIAL_FIELDS)
STRESS_COLUMNS = ("rain_uplift_pct", "runoff_volume_m3", "detention_needed_m3", "flooded_land_ha",
                  "developed_flooded_ha", "people_flooded", "cases_near")
HOTSPOT_COLUMNS = ("basin", "area_km2", "flooded_zoning_ha", "climate_emergent_ha", "developed_flooded_ha",
                   "detention_central_m3")
DB_TABLES: dict[str, tuple[str, ...]] = {
    "meta": ("key", "value"),
    "runs": ("run_id", "run_key", "format_version", "label", "loaded_at", "out_dir", "crs", "site_area_ha",
             "cellsize_m", "baseline_gwl_c", "storm_mm", "storm_duration_h", "climate_emergent_flood_ha",
             "highend_flood_ha", "detention_central_m3", "detention_upper_m3", "summary", "context", "footprint"),
    "cases": ("run_id", "case_name", "landuse", *CASE_COLUMNS, "roles"),
    "insights": ("run_id", "ord", "level", "title", "detail"),
    "stress_test": ("run_id", *STRESS_COLUMNS),
    "basins": ("run_id", *BASIN_FIELDS, "geom"),
    "planning_zones": ("run_id", *GPKG_LAYERS["planning_zones"].fields, "geom"),
    "flood_extents": ("id", "run_id", *GPKG_LAYERS["flood_extents"].fields, "geom"),
    "flood_sources": ("id", "run_id", *GPKG_LAYERS["flood_sources"].fields, "geom"),
    "streams": ("id", "run_id", *GPKG_LAYERS["streams"].fields, "geom"),
    "hotspots": ("run_id", "rank", *HOTSPOT_COLUMNS),
    "rasters": ("run_id", "name", "path"),
    "ensemble": ("run_id", *ENSEMBLE_COLUMNS),
}
DB_VIEWS = ("run_overview", "hotspot_basins")


def fingerprint() -> str:
    """Hash of everything above, so format changes can't slip in without a version bump."""
    doc = {
        "gpkg": {k: asdict(v) for k, v in GPKG_LAYERS.items()}, "meta": [GPKG_META_TABLE, *GPKG_META_KEYS],
        "extents": EXTENTS, "zones": ZONE_CODES, "sources": FLOOD_SOURCE_CODES, "rasters": RASTERS,
        "patterns": RASTER_PATTERNS,
        "files": [RUN_FILES, REGION_RUN_FILES, ENSEMBLE_FILE, ENSEMBLE_COLUMNS], "population": POPULATION_RASTER_PATTERN, "summary": SUMMARY_KEYS,
        "db": DB_TABLES, "views": DB_VIEWS,
    }
    return hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()[:16]
