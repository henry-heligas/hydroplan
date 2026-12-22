"""PostGIS results store: load run output directories and query across runs.

Start the database with ``docker compose up -d`` (see ``docker-compose.yml``),
then ``hydroplan db load out/site``. The connection URL comes from
``HYDROPLAN_DB_URL`` and defaults to the compose service. No password is built in: libpq reads it from
``PGPASSWORD`` or ``~/.pgpass``, and messages show a URL with any password hidden (``shown_url``).

A run is loaded from what it wrote to disk (``summary.json``, the GeoPackage,
``hotspots.json`` and the rasters), so runs made before the database existed
can be loaded too. Loading the same directory again replaces that run.
Geometries are reprojected to EPSG:4326; see ``sql/schema.sql``.
"""

from __future__ import annotations

import csv
import glob
import json
import os
import re
from importlib import resources

from . import spec
from .parts import need

# definition: the compose service, with no password: libpq supplies it from PGPASSWORD or ~/.pgpass
DEFAULT_URL = "postgresql://hydroplan@127.0.0.1:5433/hydroplan"
CASE_COLS, STRESS_COLS, HOTSPOT_COLS = spec.CASE_COLUMNS, spec.STRESS_COLUMNS, spec.HOTSPOT_COLUMNS
# GeoPackage layer -> columns copied into the table of the same name
GEO_LAYERS = {name: tuple(layer.fields) for name, layer in spec.GPKG_LAYERS.items()}


def url() -> str:
    return os.environ.get("HYDROPLAN_DB_URL", DEFAULT_URL)


def shown_url(dsn: str | None = None) -> str:
    """The connection URL for a message, with any password in it replaced by ***."""
    return re.sub(r"(://[^:/@]+:)[^@]*@", r"\1***@", dsn or url())


def errors() -> tuple[type[BaseException], ...]:
    """The errors the database driver raises, or none when it is not installed (connect then says so)."""
    try:
        import psycopg
    except ImportError:
        return ()
    return (psycopg.Error,)


def connect(dsn: str | None = None):
    try:
        import psycopg
    except ImportError:
        need("db")
    return psycopg.connect(dsn or url())


def schema_sql() -> str:
    return resources.files("hydroplan").joinpath("sql/schema.sql").read_text(encoding="utf-8")


def init(conn) -> None:
    """Create the schema and register QGIS default styles for the spatial tables."""
    from .gis import VECTOR_STYLES

    with conn.cursor() as cur:
        # Serialise concurrent inits (e.g. parallel loads) on a fixed advisory lock.
        cur.execute("SELECT pg_advisory_xact_lock(hashtext('hydroplan.init'))")
        cur.execute(schema_sql())
        cur.execute("INSERT INTO hydroplan.meta (key, value) VALUES ('format_version', %s) "
                    "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", (spec.FORMAT_VERSION,))
        cur.execute("DELETE FROM public.layer_styles WHERE f_table_schema = 'hydroplan' AND description = 'hydroplan default'")
        for table, qml in VECTOR_STYLES.items():
            cur.execute(
                "INSERT INTO public.layer_styles (f_table_catalog, f_table_schema, f_table_name, f_geometry_column, "
                "stylename, styleqml, stylesld, useasdefault, description, type) "
                "VALUES (current_database(), 'hydroplan', %s, 'geom', %s, XMLPARSE(DOCUMENT %s), NULL, true, "
                "'hydroplan default', %s)",
                (table, f"hydroplan {table}", qml, "Line" if table == "streams" else "Polygon"),
            )


def gpkg_layers(gpkg: str) -> dict[str, tuple[str, ...]]:
    """The ``GEO_LAYERS`` that ``gpkg`` holds. A run written before a layer was added (``flood_sources``, format
    1.7) lacks it, and its table gets no rows for that run."""
    import pyogrio

    present = {name for name, _ in pyogrio.list_layers(gpkg)}
    return {name: cols for name, cols in GEO_LAYERS.items() if name in present}


def _geojson_4326(wkbs, crs: str | None) -> list[str | None]:
    """WKB geometries in ``crs`` -> GeoJSON strings in EPSG:4326 (None when the run has no CRS)."""
    if not crs or len(wkbs) == 0:
        return [None] * len(wkbs)
    import shapely
    from rasterio.warp import transform_geom

    geoms = [shapely.geometry.mapping(g) for g in shapely.from_wkb(list(wkbs))]
    return [json.dumps(g) for g in transform_geom(crs, "EPSG:4326", geoms)]


def _py(v):
    """numpy scalar -> Python value for the driver."""
    return v.item() if hasattr(v, "item") else v


def load_run(out_dir: str, conn, label: str | None = None) -> int:
    """Load one run output directory (replacing any earlier load of it). Returns ``run_id``."""
    import pyogrio
    import pyogrio.raw

    out_dir = os.path.realpath(out_dir)
    with open(os.path.join(out_dir, "summary.json"), encoding="utf-8") as fh:
        doc = json.load(fh)
    s, ctx = doc["summary"], doc.get("context")
    major = str(doc.get("format_version", "1.0")).split(".")[0]
    if major != spec.FORMAT_VERSION.split(".")[0]:
        raise ValueError(f"{out_dir} has output format {doc['format_version']}; this hydroplan loads "
                         f"format {spec.FORMAT_VERSION}. Rerun it with this version.")
    gpkg = os.path.join(out_dir, spec.GPKG_NAME)
    if not os.path.exists(gpkg):
        raise FileNotFoundError(f"{gpkg} not found: rerun with the geo extra installed to write it")
    crs = pyogrio.read_info(gpkg, layer="planning_zones")["crs"]
    a = s["assumptions"]
    label = label or (ctx or {}).get("title") or os.path.basename(out_dir)
    role_of: dict[str, list[str]] = {}
    for role, key in s["roles"].items():
        role_of.setdefault(key, []).append(role)

    init(conn)
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("DELETE FROM hydroplan.runs WHERE run_key = %s", (out_dir,))
        cur.execute(
            "INSERT INTO hydroplan.runs (run_key, format_version, label, out_dir, crs, site_area_ha, cellsize_m, "
            "baseline_gwl_c, storm_mm, storm_duration_h, climate_emergent_flood_ha, highend_flood_ha, "
            "detention_central_m3, detention_upper_m3, summary, context) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING run_id",
            (out_dir, doc.get("format_version"), label, out_dir, crs, s["site_area_ha"], s["cellsize_m"], a["baseline_gwl_c"], a["storm_mm"],
             a["storm_duration_h"], s["climate_emergent_flood_ha"], s["highend_flood_ha"], s["detention_central_m3"],
             s["detention_upper_m3"], json.dumps(s), json.dumps(ctx) if ctx is not None else None),
        )
        run_id = cur.fetchone()[0]

        cur.executemany(
            f"INSERT INTO hydroplan.cases (run_id, case_name, landuse, {', '.join(CASE_COLS)}, roles) "
            f"VALUES (%s, %s, %s, {', '.join(['%s'] * len(CASE_COLS))}, %s)",
            [(run_id, c["case"], c["landuse"], *(c.get(k) for k in CASE_COLS),
              role_of.get(f"{c['case']}/{c['landuse']}", [])) for c in s["cases"]],
        )
        cur.executemany(
            "INSERT INTO hydroplan.insights (run_id, ord, level, title, detail) VALUES (%s, %s, %s, %s, %s)",
            [(run_id, i, x["level"], x["title"], x["detail"]) for i, x in enumerate(doc["insights"])],
        )
        cur.executemany(
            f"INSERT INTO hydroplan.stress_test (run_id, {', '.join(STRESS_COLS)}) "
            f"VALUES (%s, {', '.join(['%s'] * len(STRESS_COLS))})",
            [(run_id, *(r.get(k) for k in STRESS_COLS)) for r in s["stress_test"]],
        )

        for layer, cols in gpkg_layers(gpkg).items():
            meta, _, wkbs, field_data = pyogrio.raw.read(gpkg, layer=layer, columns=list(cols))
            idx = [list(meta["fields"]).index(c) for c in cols]
            geo = _geojson_4326(wkbs, crs)
            cur.executemany(
                f"INSERT INTO hydroplan.{layer} (run_id, {', '.join(cols)}, geom) "
                f"VALUES (%s, {', '.join(['%s'] * len(cols))}, ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326))",
                [(run_id, *(_py(field_data[j][n]) for j in idx), geo[n]) for n in range(len(geo))],
            )
        cur.execute(
            "UPDATE hydroplan.runs SET footprint = (SELECT ST_Multi(ST_Union(geom)) FROM hydroplan.planning_zones "
            "WHERE run_id = %s) WHERE run_id = %s", (run_id, run_id),
        )

        ens = os.path.join(out_dir, spec.ENSEMBLE_FILE)
        if os.path.exists(ens):
            with open(ens, newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            cols = spec.ENSEMBLE_COLUMNS
            cur.executemany(
                f"INSERT INTO hydroplan.ensemble (run_id, {', '.join(cols)}) VALUES (%s, {', '.join(['%s'] * len(cols))})",
                [(run_id, *(r.get(c) or None for c in cols)) for r in rows],  # older runs lack newer columns
            )

        hot = os.path.join(out_dir, "hotspots.json")
        if os.path.exists(hot):
            with open(hot, encoding="utf-8") as fh:
                rows = json.load(fh)
            cur.executemany(
                f"INSERT INTO hydroplan.hotspots (run_id, rank, {', '.join(HOTSPOT_COLS)}) "
                f"VALUES (%s, %s, {', '.join(['%s'] * len(HOTSPOT_COLS))})",
                [(run_id, rank, *(h[k] for k in HOTSPOT_COLS)) for rank, h in enumerate(rows, 1)],
            )
        rasters = sorted(glob.glob(os.path.join(out_dir, "rasters", "*.tif")) + glob.glob(os.path.join(out_dir, "rasters", "*.asc")))
        cur.executemany(
            "INSERT INTO hydroplan.rasters (run_id, name, path) VALUES (%s, %s, %s)",
            [(run_id, os.path.splitext(os.path.basename(p))[0], p) for p in rasters],
        )
    conn.commit()
    return run_id


def list_runs(conn) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM hydroplan.run_overview ORDER BY run_id")
        names = [d.name for d in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]
