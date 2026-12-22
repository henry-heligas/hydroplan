-- hydroplan results store (PostGIS). Idempotent: safe to run on every load.
-- One row in hydroplan.runs per run output directory; everything else hangs off run_id
-- and is removed with it. Geometries are stored in EPSG:4326 so runs from different
-- sites (each analysed in its own local metric CRS) can be queried together. Areas are
-- carried as attributes computed on the analysis grid, not recomputed from geometry.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS hydroplan;

-- Store-level metadata; format_version is the output format this schema implements
-- (hydroplan.spec.FORMAT_VERSION; see docs/output-format.md).
CREATE TABLE IF NOT EXISTS hydroplan.meta (
    key   text PRIMARY KEY,
    value text
);

CREATE TABLE IF NOT EXISTS hydroplan.runs (
    run_id                    serial PRIMARY KEY,
    run_key                   text NOT NULL UNIQUE,         -- absolute output directory
    format_version            text,                         -- from summary.json; NULL for runs written before 1.0
    label                     text,
    loaded_at                 timestamptz NOT NULL DEFAULT now(),
    out_dir                   text NOT NULL,
    crs                       text,                         -- analysis CRS (WKT); NULL for unreferenced grids
    site_area_ha              double precision,
    cellsize_m                double precision,
    baseline_gwl_c            double precision,
    storm_mm                  double precision,
    storm_duration_h          double precision,
    climate_emergent_flood_ha double precision,
    highend_flood_ha          double precision,
    detention_central_m3      bigint,
    detention_upper_m3        bigint,
    summary                   jsonb NOT NULL,
    context                   jsonb,
    footprint                 geometry(MultiPolygon, 4326)
);

-- Databases created before format 1.0 lack this column.
ALTER TABLE hydroplan.runs ADD COLUMN IF NOT EXISTS format_version text;

CREATE TABLE IF NOT EXISTS hydroplan.cases (
    run_id               integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    case_name            text NOT NULL,
    landuse              text NOT NULL,
    label                text,
    gwl_c                double precision,
    rain_tier            text,
    year                 integer,
    precip_mm            double precision,
    precip_change_pct    double precision,
    sea_level_rise_m     double precision,
    mean_runoff_mm       double precision,
    runoff_volume_m3     double precision,
    flooded_land_ha      double precision,
    riverine_flooded_ha  double precision,
    coastal_flooded_ha   double precision,
    coastal_and_riverine_ha double precision,  -- flooded by both sea and river (format 1.7)
    deep_flooded_ha      double precision,
    developed_flooded_ha double precision,
    developed_ha         double precision,
    people_total         double precision,  -- residents (format 1.4); NULL without population data
    people_flooded       double precision,
    people_flooded_low   double precision,
    people_flooded_high  double precision,
    people_riverine      double precision,
    people_coastal       double precision,
    people_coastal_and_riverine double precision,  -- format 1.7
    people_deep          double precision,
    people_dense_flooded double precision,
    pluvial_mm           double precision,  -- cloudburst ponding (format 1.5); NULL without a cloudburst storm
    pluvial_flooded_ha   double precision,
    pluvial_stored_m3    double precision,
    pluvial_spilled_m3   double precision,
    developed_pluvial_ha double precision,
    people_pluvial       double precision,
    roles                text[] NOT NULL DEFAULT '{}',  -- planning roles this result plays (stormwater, zoning, ...)
    PRIMARY KEY (run_id, case_name, landuse)
);

CREATE TABLE IF NOT EXISTS hydroplan.insights (
    run_id integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    ord    integer NOT NULL,
    level  text NOT NULL,
    title  text NOT NULL,
    detail text,
    PRIMARY KEY (run_id, ord)
);

CREATE TABLE IF NOT EXISTS hydroplan.stress_test (
    run_id               integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    rain_uplift_pct      double precision NOT NULL,
    runoff_volume_m3     double precision,
    detention_needed_m3  double precision,
    flooded_land_ha      double precision,
    developed_flooded_ha double precision,
    people_flooded       double precision,
    cases_near           text[],
    PRIMARY KEY (run_id, rain_uplift_pct)
);

CREATE TABLE IF NOT EXISTS hydroplan.basins (
    run_id                  integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    basin                   integer NOT NULL,
    area_ha                 double precision,
    impervious_existing_pct double precision,
    impervious_plan_pct     double precision,
    runoff_baseline_m3      double precision,
    runoff_central_m3       double precision,
    runoff_upper_m3         double precision,
    detention_central_m3    double precision,
    detention_upper_m3      double precision,
    gi_footprint_central_ha double precision,
    gi_footprint_upper_ha   double precision,
    gi_opportunity_ha       double precision,
    flooded_baseline_pct    double precision,
    flooded_zoning_pct      double precision,
    geom                    geometry(MultiPolygon, 4326),
    PRIMARY KEY (run_id, basin)
);

CREATE TABLE IF NOT EXISTS hydroplan.planning_zones (
    run_id   integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    code     smallint NOT NULL,
    zone     text NOT NULL,
    guidance text,
    area_ha  double precision,
    geom     geometry(MultiPolygon, 4326),
    PRIMARY KEY (run_id, code)
);

CREATE TABLE IF NOT EXISTS hydroplan.flood_extents (
    id       bigserial PRIMARY KEY,
    run_id   integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    extent   text NOT NULL,      -- baseline | stormwater | zoning | highend | climate_emergent
    case_key text,
    area_ha  double precision,
    geom     geometry(MultiPolygon, 4326)
);

CREATE TABLE IF NOT EXISTS hydroplan.flood_sources (      -- format 1.7
    id       bigserial PRIMARY KEY,
    run_id   integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    case_key text,
    source   text NOT NULL,      -- sea | river | both | rain
    area_ha  double precision,
    geom     geometry(MultiPolygon, 4326)
);

CREATE TABLE IF NOT EXISTS hydroplan.streams (
    id           bigserial PRIMARY KEY,
    run_id       integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    upstream_km2 double precision,
    strahler     integer,          -- Strahler order (format 1.1)
    geom         geometry(LineString, 4326)
);
ALTER TABLE hydroplan.streams ADD COLUMN IF NOT EXISTS strahler integer;

CREATE TABLE IF NOT EXISTS hydroplan.hotspots (           -- region runs only
    run_id               integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    rank                 integer NOT NULL,
    basin                integer NOT NULL,
    area_km2             double precision,
    flooded_zoning_ha    double precision,
    climate_emergent_ha  double precision,
    developed_flooded_ha double precision,
    detention_central_m3 double precision,
    PRIMARY KEY (run_id, rank)
);

CREATE TABLE IF NOT EXISTS hydroplan.rasters (
    run_id integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    name   text NOT NULL,
    path   text NOT NULL,       -- open in QGIS; sidecar .qml styles sit next to it
    PRIMARY KEY (run_id, name)
);

CREATE TABLE IF NOT EXISTS hydroplan.ensemble (         -- climate-model ensemble members (format 1.3)
    run_id               integer NOT NULL REFERENCES hydroplan.runs ON DELETE CASCADE,
    model                text NOT NULL,
    scenario             text NOT NULL,
    year                 integer NOT NULL,
    gwl_c                double precision,
    gwl_bin_c            double precision,
    slr_m                double precision,
    rain_uplift_pct      double precision,
    flooded_land_ha      double precision,
    riverine_flooded_ha  double precision,
    coastal_flooded_ha   double precision,
    developed_flooded_ha double precision,
    climate_emergent_ha  double precision,
    detention_m3         double precision,
    people_flooded       double precision,
    PRIMARY KEY (run_id, model, scenario, year)
);

-- Databases created before format 1.4: add the residents columns
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_total double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_flooded double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_flooded_low double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_flooded_high double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_riverine double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_coastal double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_deep double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_dense_flooded double precision;
ALTER TABLE hydroplan.stress_test ADD COLUMN IF NOT EXISTS people_flooded double precision;
ALTER TABLE hydroplan.ensemble ADD COLUMN IF NOT EXISTS people_flooded double precision;
-- Databases created before format 1.5: add the cloudburst columns
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS pluvial_mm double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS pluvial_flooded_ha double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS pluvial_stored_m3 double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS pluvial_spilled_m3 double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS developed_pluvial_ha double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_pluvial double precision;
-- Databases created before format 1.7: add where sea and river flooding overlap
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS coastal_and_riverine_ha double precision;
ALTER TABLE hydroplan.cases ADD COLUMN IF NOT EXISTS people_coastal_and_riverine double precision;

CREATE INDEX IF NOT EXISTS runs_footprint_gix   ON hydroplan.runs USING gist (footprint);
CREATE INDEX IF NOT EXISTS basins_gix           ON hydroplan.basins USING gist (geom);
CREATE INDEX IF NOT EXISTS planning_zones_gix   ON hydroplan.planning_zones USING gist (geom);
CREATE INDEX IF NOT EXISTS flood_extents_gix    ON hydroplan.flood_extents USING gist (geom);
CREATE INDEX IF NOT EXISTS flood_extents_run    ON hydroplan.flood_extents (run_id, extent);
CREATE INDEX IF NOT EXISTS flood_sources_gix    ON hydroplan.flood_sources USING gist (geom);
CREATE INDEX IF NOT EXISTS flood_sources_run    ON hydroplan.flood_sources (run_id, case_key, source);
CREATE INDEX IF NOT EXISTS streams_gix          ON hydroplan.streams USING gist (geom);
CREATE INDEX IF NOT EXISTS streams_run          ON hydroplan.streams (run_id);

-- Hotspot basins with their outlines, ready to add as a QGIS layer.
CREATE OR REPLACE VIEW hydroplan.hotspot_basins AS
SELECT h.*, r.label AS run_label, b.geom
FROM hydroplan.hotspots h
JOIN hydroplan.runs r USING (run_id)
JOIN hydroplan.basins b USING (run_id, basin);

-- One row per run with its zoning-case headline numbers.
CREATE OR REPLACE VIEW hydroplan.run_overview AS
SELECT r.run_id, r.label, r.loaded_at, r.site_area_ha, r.baseline_gwl_c, r.storm_mm,
       z.case_name AS zoning_case, z.landuse AS zoning_landuse,
       z.flooded_land_ha AS zoning_flooded_ha, z.developed_flooded_ha AS zoning_developed_flooded_ha,
       r.climate_emergent_flood_ha, r.highend_flood_ha, r.detention_central_m3, r.detention_upper_m3,
       (r.summary -> 'proposed_development' ->> 'new_developed_in_conserve_ha')::double precision
           AS new_development_in_conserve_ha
FROM hydroplan.runs r
LEFT JOIN hydroplan.cases z ON z.run_id = r.run_id AND 'zoning' = ANY (z.roles);

-- QGIS reads default layer styles from this table (same layout QGIS creates itself).
CREATE TABLE IF NOT EXISTS public.layer_styles (
    id                serial PRIMARY KEY,
    f_table_catalog   varchar,
    f_table_schema    varchar,
    f_table_name      varchar,
    f_geometry_column varchar,
    stylename         text,
    styleqml          xml,
    stylesld          xml,
    useasdefault      boolean,
    description       text,
    owner             varchar(63) DEFAULT CURRENT_USER,
    ui                xml,
    update_time       timestamp DEFAULT CURRENT_TIMESTAMP,
    type              varchar
);
