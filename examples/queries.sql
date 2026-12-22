-- Example queries against the hydroplan results store.
-- Run with: docker compose exec postgis psql -U hydroplan -d hydroplan -f - < examples/queries.sql
-- or paste into QGIS's DB Manager (Database > DB Manager > PostGIS > hydroplan > SQL Window).

-- 1. Every run at a glance, zoning-case headline numbers.
SELECT run_id, label, site_area_ha, zoning_flooded_ha, zoning_developed_flooded_ha,
       climate_emergent_flood_ha, new_development_in_conserve_ha
FROM hydroplan.run_overview
ORDER BY run_id;

-- 2. How much does each case add over present day, per run? (planned land use where there is one)
SELECT r.label, c.case_name, c.landuse, c.precip_change_pct,
       round((c.flooded_land_ha - p.flooded_land_ha)::numeric, 2)           AS added_flooded_ha,
       round((c.developed_flooded_ha - p.developed_flooded_ha)::numeric, 2) AS added_developed_flooded_ha
FROM hydroplan.cases c
JOIN hydroplan.cases p ON p.run_id = c.run_id AND p.case_name = 'present' AND p.landuse = 'existing'
JOIN hydroplan.runs r ON r.run_id = c.run_id
WHERE c.case_name <> 'present'
ORDER BY r.label, c.landuse, c.precip_change_pct;

-- 3. Top hotspot basins across all region runs, with outlines (add as a QGIS layer).
SELECT run_label, rank, basin, developed_flooded_ha, climate_emergent_ha, geom
FROM hydroplan.hotspot_basins
ORDER BY developed_flooded_ha DESC
LIMIT 20;

-- 4. Where runs overlap (e.g. a drill-down inside a wider run): compare the zoning flood
--    footprint of each pair inside their common area.
SELECT a.run_id AS run_a, b.run_id AS run_b,
       ST_Area(ST_Intersection(a.footprint, b.footprint)::geography) / 1e4 AS overlap_ha
FROM hydroplan.runs a
JOIN hydroplan.runs b ON a.run_id < b.run_id AND ST_Intersects(a.footprint, b.footprint);

-- 5. Climate-emergent flood land (dry today, floods in the zoning case) per run, largest patches.
SELECT r.label, f.area_ha, f.geom
FROM hydroplan.flood_extents f
JOIN hydroplan.runs r USING (run_id)
WHERE f.extent = 'climate_emergent'
ORDER BY f.area_ha DESC
LIMIT 25;

-- 6. Basins whose central-case detention need exceeds what their natural GI opportunity
--    area could hold at 0.6 m storage depth.
SELECT r.label, b.basin, b.detention_central_m3, b.gi_opportunity_ha,
       round((b.gi_footprint_central_ha - b.gi_opportunity_ha)::numeric, 2) AS shortfall_ha
FROM hydroplan.basins b
JOIN hydroplan.runs r USING (run_id)
WHERE b.gi_footprint_central_ha > b.gi_opportunity_ha
ORDER BY shortfall_ha DESC;

-- 7. Stress test: at what rainfall uplift does developed-land flooding first rise >10% over 0%?
SELECT DISTINCT ON (s.run_id) r.label, s.rain_uplift_pct, s.developed_flooded_ha, s.cases_near
FROM hydroplan.stress_test s
JOIN hydroplan.stress_test z ON z.run_id = s.run_id AND z.rain_uplift_pct = 0
JOIN hydroplan.runs r ON r.run_id = s.run_id
WHERE s.developed_flooded_ha - z.developed_flooded_ha >= greatest(0.1, 0.1 * z.developed_flooded_ha)
ORDER BY s.run_id, s.rain_uplift_pct;
