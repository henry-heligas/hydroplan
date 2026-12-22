import json
import os

import numpy as np
import pytest

from hydroplan.region import aoi as A
from hydroplan.region import defaults as D
from hydroplan.region.detail import PRESETS, plan_detail

PFDS_SAMPLE = """Point precipitation frequency estimates (millimeters)
NOAA Atlas 14 Volume 9 Version 2
Data type: Precipitation depth
Time series type: Partial duration


PRECIPITATION FREQUENCY ESTIMATES
by duration for ARI (years):, 1,2,5,10,25,50,100,200,500,1000
5-min:, 15.0,17.5,21.6,25.1,30.0,33.8,37.6,41.4,46.5,50.3
6-hr:, 70.1,82.0,104,124,155,181,209,238,279,312
24-hr:, 98.3,116,150,180,227,268,312,360,428,483
2-day:, 113,135,176,212,268,317,370,427,508,573
"""


# --- area selection ---------------------------------------------------------

def test_search_ranks_countries_states_and_cities():
    labels = [h["label"] for h in A.search("Jamaica")]
    assert labels[0] == "Jamaica"
    fl = A.resolve("Florida")
    assert fl.kind == "state" and fl.country.startswith("United States")
    assert -88 < fl.bbox[0] < -87 and 24 < fl.bbox[1] < 25
    assert A.resolve("Kingston").country == "Jamaica"  # most populous match first
    ph = A.resolve("philippines")
    assert ph.kind == "country" and ph.polygon is not None and ph.bbox_area_km2 > 1e6


def test_bbox_and_geojson_areas(tmp_path):
    a = A.resolve("-77.0, 18.0, -76.7, 18.2")
    assert a.kind == "bbox" and a.bbox == (-77.0, 18.0, -76.7, 18.2)
    gj = {"type": "Feature", "properties": {"name": "Site"},
          "geometry": {"type": "Polygon", "coordinates": [[[-77, 18], [-76.8, 18], [-76.8, 18.1], [-77, 18]]]}}
    p = tmp_path / "site.geojson"
    p.write_text(json.dumps(gj))
    b = A.resolve(str(p))
    assert b.kind == "polygon" and b.name == "Site" and b.bbox == (-77, 18, -76.8, 18.1)
    with pytest.raises(ValueError):
        A.AOI("bad", "bbox", (10, 0, 5, 1))
    with pytest.raises(LookupError):
        A.resolve("zzzz-no-such-place")


# --- level of detail ----------------------------------------------------------

def test_detail_tiers_follow_area():
    city = plan_detail(600, PRESETS["standard"])
    island = plan_detail(13_000, PRESETS["standard"])
    country = plan_detail(310_000, PRESETS["standard"])
    assert (city.tier, city.cell_m, city.dem_product) == ("site", 30.0, "glo30")
    assert (island.tier, island.cell_m, island.dem_product) == ("district", 100.0, "glo90")
    assert country.tier == "regional" and country.dem_product == "glo90"
    assert country.params["stream_threshold_km2"] > island.params["stream_threshold_km2"]
    assert any("drill" in c.lower() for c in country.caveats)


def test_detail_grid_cap_for_archipelagos():
    land_only = plan_detail(300_000, PRESETS["standard"])
    with_box = plan_detail(300_000, PRESETS["standard"], grid_km2=1_800_000)
    assert with_box.cell_m > land_only.cell_m
    assert with_box.est_memory_mb < 4000


# --- defaults ----------------------------------------------------------------

def test_parse_pfds():
    assert D.parse_pfds_csv(PFDS_SAMPLE, 24, 100) == 312
    assert D.parse_pfds_csv(PFDS_SAMPLE, 6, 10) == 124
    assert D.parse_pfds_csv(PFDS_SAMPLE, 48, 25) == 268
    with pytest.raises(ValueError):
        D.parse_pfds_csv(PFDS_SAMPLE, 3, 100)


def test_gumbel_quantile_recovers_parameters():
    rng = np.random.default_rng(0)
    mu, beta = 100.0, 30.0
    sample = mu - beta * np.log(-np.log(rng.uniform(size=4000)))
    q100 = mu - beta * np.log(-np.log(0.99))
    assert D.gumbel_quantile(sample, 100) == pytest.approx(q100, rel=0.03)
    am = D.annual_maxima(["2000-01-01", "2000-06-01", "2001-03-03"], [5.0, 40.0, None])
    assert sorted(am.tolist()) == [40.0]


def test_design_rainfall_fallback_chain(monkeypatch):
    pts = [(-80.2, 25.8), (-81.0, 27.0)]
    monkeypatch.setattr(D, "noaa_pfds", lambda lat, lon, d, rp: 300.0 + lat)
    samples, storm, rec, gwl = D.design_rainfall(pts, "USA", 24, 100)
    assert storm.status == "fetched" and len(samples) == 2
    assert rec.value == "noaa-atlas14" and gwl.value == 0.35  # Atlas 14 with no volume named

    def boom(*a):
        raise OSError("blocked")

    monkeypatch.setattr(D, "noaa_pfds", boom)
    monkeypatch.setattr(D, "era5_design_storm", lambda lat, lon, rp: 210.0)
    samples, storm, rec, gwl = D.design_rainfall(pts, "USA", 24, 100)
    assert storm.status == "estimated" and storm.value == 210.0 and "ERA5" in storm.source
    assert rec.value == "era5-1991-2020" and gwl.value == 0.87

    monkeypatch.setattr(D, "era5_design_storm", boom)
    samples, storm, _, _ = D.design_rainfall(pts, "JAM", 24, 100)
    assert storm.status == "placeholder" and storm.value is None and samples == []


def test_sampling_and_idw():
    land = np.zeros((20, 20), bool)
    land[5:15, 5:15] = True
    lon, lat = np.meshgrid(np.arange(20.0), np.arange(20.0))
    pts = D.sample_points(land, lon, lat, 2)
    assert 1 <= len(pts) <= 4 and all(land[int(y), int(x)] for x, y in pts)
    samples = [{"mm": 100.0}, {"mm": 200.0}]
    x, y = np.array([0.0, 10.0, 5.0]), np.zeros(3)
    z = D.idw(samples, x, y, np.array([0.0, 10.0]), np.array([0.0, 0.0]))
    assert z[0] == pytest.approx(100, abs=1) and z[1] == pytest.approx(200, abs=1) and z[2] == pytest.approx(150)


def test_profile_hints_merge():
    h = D.profile_hints("PRI")
    assert "Atlas 14" in h["rainfall"] and "3DEP" in h["dem"]
    assert "PAGASA" in D.profile_hints("PHL")["rainfall"]
    assert D.profile_hints(None)["rainfall"].startswith("National")


def test_hsg_from_texture():
    clay = np.array([5, 5, 15, 30, 45, np.nan])
    sand = np.array([95, 60, 50, 30, 20, 50])
    assert np.array_equal(D_hsg(clay, sand), [1, 2, 2, 3, 4, np.nan], equal_nan=True)


def D_hsg(clay, sand):
    from hydroplan.region.sources import hsg_from_texture
    return hsg_from_texture(clay.astype(float), sand.astype(float))


# --- settings resolution -------------------------------------------------------

def _plan(coastal=True):
    _, storm, rec, gwl = D.design_rainfall([], None, 24, 100)
    return {"settings": [s.to_dict() for s in [storm, rec, gwl, *D.static_settings(coastal)]]}


def test_resolve_settings_requires_local_values():
    from hydroplan.region.runner import resolve_settings

    with pytest.raises(ValueError, match="storm_mm"):
        resolve_settings(_plan(), {}, accept_placeholders=True)
    with pytest.raises(ValueError, match="coastal_level_m"):
        resolve_settings(_plan(), {"storm_mm": "250"}, accept_placeholders=False)
    st = resolve_settings(_plan(), {"storm_mm": "250"}, accept_placeholders=True)
    assert st["storm_mm"]["value"] == 250.0 and st["storm_mm"]["status"] == "user"
    assert st["coastal_level_m"]["value"] == D.COASTAL_PLACEHOLDER_M and "PLACEHOLDER" in st["coastal_level_m"]["note"]
    st = resolve_settings(_plan(), {"storm_mm": 250, "coastal_level_m": "2.1", "slr_upper": "ar6:ssp370:p83"}, False)
    assert st["coastal_level_m"]["value"] == 2.1 and st["slr_upper"]["value"] == "ar6:ssp370:p83"
    with pytest.raises(ValueError, match="sea-level curve"):
        resolve_settings(_plan(), {"storm_mm": 250, "slr_upper": "nope"}, True)
    with pytest.raises(KeyError):
        resolve_settings(_plan(), {"bogus": 1}, True)


# --- web server -------------------------------------------------------------------

@pytest.fixture()
def client(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from hydroplan import server as srv
    from hydroplan.region import runner

    monkeypatch.setattr(runner, "plan_region", lambda aoi, detail="standard": {"label": aoi.label, "detail": detail})
    (tmp_path / "abc").mkdir()
    (tmp_path / "abc" / "report.html").write_text("<p>ok</p>")
    with TestClient(srv.create_app(str(tmp_path))) as c:
        yield c


def test_server_routes(client):
    r = client.get("/")
    assert r.status_code == 200 and b"hydroplan" in r.content
    assert client.get("/static/app.js").status_code == 200
    assert len(client.get("/data/countries.geojson").json()["features"]) > 150
    assert client.get("/api/search", params={"q": "manila"}).json()[0]["label"] == "Manila, Philippines"
    assert client.post("/api/plan", json={"query": "Jamaica", "detail": "quick"}).json() == {"label": "Jamaica", "detail": "quick"}
    assert client.get("/runs/abc/report.html").content == b"<p>ok</p>"
    assert client.get("/runs/abc/%2e%2e/%2e%2e/etc/passwd").status_code == 404


def test_server_errors_use_error_key(client):
    r = client.post("/api/plan", json={"query": "no such place zzzz"})
    assert r.status_code == 400 and "error" in r.json()
    r = client.post("/api/run", json={})
    assert r.status_code == 422 and "error" in r.json()
    r = client.get("/api/jobs/nope")
    assert r.status_code == 404 and r.json() == {"error": "unknown job"}


# --- live (opt-in) -------------------------------------------------------------------

@pytest.mark.skipif(os.environ.get("HYDROPLAN_LIVE") != "1", reason="set HYDROPLAN_LIVE=1 to fetch real data")
def test_live_kingston_quick(tmp_path):
    from hydroplan.region import plan_region, run_region

    plan = plan_region("Kingston", "quick", fetch_rainfall=False)
    assert plan["probe"]["coastal"] and plan["detail"]["tier"] == "site"
    out = run_region(plan, str(tmp_path), {"storm_mm": 250}, accept_placeholders=True)
    assert os.path.exists(out["paths"]["report_html"]) and out["hotspots"]
    assert out["overlay"] and os.path.exists(tmp_path / "overlay_flood.png")


def test_dem_tile_failures_raise_instead_of_reading_as_sea(monkeypatch):
    rasterio = pytest.importorskip("rasterio")
    from hydroplan.region import sources as S

    calls = []

    def boom(*a, **k):
        calls.append(1)
        raise rasterio.errors.RasterioIOError("HTTP response code: 503")

    monkeypatch.setattr(S.rasterio, "open", boom)
    monkeypatch.setattr(S.time, "sleep", lambda s: None)
    grid = S.GeoGrid(-77.0, 18.0, -76.9, 18.1, 0.01)
    mosaic = np.zeros(grid.shape, np.float32)
    with pytest.raises(S.TileReadError):
        S._read_into(mosaic, grid, "https://x/tile.tif", (-78, 17, -76, 19), S.Resampling.bilinear, 0, required=True)
    assert len(calls) == 3  # retried
    calls.clear()

    def missing(*a, **k):
        raise rasterio.errors.RasterioIOError("HTTP response code: 404")

    monkeypatch.setattr(S.rasterio, "open", missing)
    assert S._read_into(mosaic, grid, "https://x/tile.tif", (-78, 17, -76, 19), S.Resampling.mode, 0) is False


def test_cli_accepts_western_hemisphere_box(monkeypatch, capsys):
    from hydroplan import cli
    from hydroplan.region.aoi import resolve

    seen = {}

    def fake_plan(area, detail="standard", budget=None, rain=True, progress=None):
        seen["area"] = area
        raise SystemExit(0)

    monkeypatch.setattr("hydroplan.region.plan_region", fake_plan)
    with pytest.raises(SystemExit):
        cli.main(["region", "plan", "-117.3,32.4,-116.8,32.9", "--detail", "quick"])
    assert seen["area"].strip() == "-117.3,32.4,-116.8,32.9"
    assert resolve(" -117.3,32.4,-116.8,32.9").bbox == (-117.3, 32.4, -116.8, 32.9)


def test_inflow_box_grows_until_catchments_close(monkeypatch):
    pytest.importorskip("rasterio")
    from hydroplan.region import sources as S
    from hydroplan.region.inflow import upstream_inflow

    def tilted(box, res_deg, product="glo90", progress=None):
        # Land rising steadily to the east, with a shallow valley along 60.5 N: everything east of the
        # site drains west into it, so its upstream catchment always reaches the box's east edge.
        grid = S.GeoGrid(*box, res_deg)
        rows, cols = np.indices(grid.shape)
        lon = grid.west + (cols + 0.5) * res_deg
        lat = grid.north - (rows + 0.5) * res_deg
        return (50 + 400 * (lon - box[0]) + 300 * np.abs(lat - 60.5)).astype(np.float32), grid

    monkeypatch.setattr(S, "fetch_dem", tilted)
    # At high latitude the lon/lat search box is strongly skewed on the metric grid, leaving no-data
    # margins along the grid's outer rows: the case the closure check used to miss.
    aoi = (-117.0, 60.4, -116.8, 60.6)
    mg = S.metric_grid(aoi, 500.0)
    valid = np.ones(mg.shape, bool)
    _, small = upstream_inflow(aoi, valid, mg, start_buffer_deg=0.1, max_buffer_deg=0.1, max_cells=200_000)
    _, large = upstream_inflow(aoi, valid, mg, start_buffer_deg=0.1, max_buffer_deg=0.4, max_cells=200_000)
    assert small["catchments_closed"] is False  # the catchment runs off the edge of a 0.1 degree box
    assert large["buffer_deg"] == 0.4 and large["total_inflow_km2"] > 2 * small["total_inflow_km2"]


def test_inflow_entry_ignores_sea_inside_the_site():
    import numpy as np

    from hydroplan.region.inflow import entry_links

    # A 1-D river: 0 -> 1 -> ... -> 5. Cells 2-5 are the site; cell 3 is its sea (a channel at sea
    # level), which coarse routing drains back onto land at cell 4.
    down = np.array([1, 2, 3, 4, 5, -1])
    inside = np.array([False, False, True, False, True, True])
    covered = np.array([False, False, True, True, True, True])
    assert entry_links(down, inside, covered).tolist() == [1]
    # Without the footprint the river would enter twice.
    assert entry_links(down, inside, inside).tolist() == [1, 3]


def test_read_population_keeps_the_people_on_the_grid(tmp_path):
    import numpy as np
    import pytest

    rasterio = pytest.importorskip("rasterio")
    from rasterio.transform import from_origin

    from hydroplan.region import sources as S

    # 100 m-ish lon/lat population pixels (3 arcsec), 7 people each, resampled onto a 30 m local grid
    res = 3 / 3600
    counts = np.full((60, 60), 7.0, dtype=np.float32)
    path = tmp_path / "pop.tif"
    with rasterio.open(path, "w", driver="GTiff", width=60, height=60, count=1, dtype="float32", crs="EPSG:4326",
                       transform=from_origin(120.95, 14.55, res, res), nodata=-200) as dst:
        dst.write(counts, 1)
    mg = S.metric_grid((120.96, 14.51, 120.98, 14.54), 30.0)
    people, check = S.read_population(str(path), mg)
    assert people.sum() == pytest.approx(check["source_total"], rel=1e-6)
    # about 7 people per (~92 m)^2 pixel -> ~0.75 per 30 m cell in the interior
    assert np.median(people[people > 0]) == pytest.approx(7 * 900 / (92.6 * 92.6 * np.cos(np.radians(14.53))) , rel=0.1)


def test_naming_a_rainfall_record_sets_its_baseline():
    from hydroplan.region.runner import resolve_settings

    old = _plan()
    old["settings"] = [s for s in old["settings"] if s["key"] != "rain_record"]  # a plan made before 0.7
    st = resolve_settings(old, {"storm_mm": 371, "rain_record": "noaa-atlas14-vol3"}, accept_placeholders=True)
    assert st["rain_record"]["value"] == "noaa-atlas14-vol3" and st["baseline_gwl_c"]["value"] == 0.47
    # the user's own baseline wins over the record's
    st = resolve_settings(old, {"storm_mm": 371, "rain_record": "noaa-atlas14-vol3", "baseline_gwl_c": 0.5},
                          accept_placeholders=True)
    assert st["baseline_gwl_c"]["value"] == 0.5 and st["baseline_gwl_c"]["status"] == "user"
    with pytest.raises(ValueError, match="unknown rainfall record"):
        resolve_settings(old, {"storm_mm": 371, "rain_record": "atlas-99"}, accept_placeholders=True)


def test_era5_is_requested_by_name():
    # Open-Meteo's default blends the IFS forecast model in from 2017
    assert "models=era5" in D.OPEN_METEO_URL


# --- terrain provenance -------------------------------------------------------------

def test_input_sources_name_local_terrain_and_its_licence():
    from hydroplan.region.runner import INPUT_SOURCES, input_sources

    assert input_sources() == INPUT_SOURCES  # Copernicus terrain: unchanged

    fab = input_sources(["/data/N18E072_FABDEM_V1-2.tif", "/data/N19E072_FABDEM_V1-2.tif"])
    terrain = [i for i in fab if i["layer"] == "Terrain"]
    assert len(terrain) == 1
    t = terrain[0]
    assert t["source"].startswith("FABDEM V1-2 (University of Bristol)")
    assert "N18E072_FABDEM_V1-2.tif" in t["source"] and "N19E072_FABDEM_V1-2.tif" in t["source"]
    assert "/data/" not in t["source"]  # file names, not the owner's paths
    assert t["licence"] == "CC BY-NC-SA 4.0 (non-commercial)"
    # Copernicus is still listed, as its own entry, for what it is still used for: the planning probe and inflow
    cop = [i for i in fab if "Copernicus" in i["source"]]
    assert len(cop) == 1 and cop[0]["layer"] != "Terrain"
    assert "GLO-90" in cop[0]["source"] and "GLO-30" not in cop[0]["source"]
    assert "planning" in cop[0]["source"] and "inflow" in cop[0]["layer"] + cop[0]["source"]
    assert cop[0]["licence"] == INPUT_SOURCES[0]["licence"]
    assert [i for i in fab if i["layer"] in ("Land cover", "Soils", "Boundaries")] == INPUT_SOURCES[1:]

    # A file whose name shows no known licence, and no upstream inflow: Copernicus only for the probe
    own = input_sources(["site_lidar.tif"], upstream_inflow=False)
    t = next(i for i in own if i["layer"] == "Terrain")
    assert "site_lidar.tif" in t["source"] and t["licence"] == "not recorded: check the file's licence"
    cop = next(i for i in own if "Copernicus" in i["source"])
    assert "inflow" not in cop["layer"] + cop["source"]

    # Mixed files are not merged under one licence
    mixed = [i for i in input_sources(["a_FABDEM_V1-2.tif", "lidar.tif"]) if i["layer"] == "Terrain"]
    assert sorted(i["licence"] for i in mixed) == ["CC BY-NC-SA 4.0 (non-commercial)",
                                                   "not recorded: check the file's licence"]


def test_prepared_context_records_local_terrain(tmp_path, monkeypatch):
    rasterio = pytest.importorskip("rasterio")
    from rasterio.transform import from_origin

    from hydroplan.region import inflow, runner
    from hydroplan.region import sources as S
    from hydroplan.region.detail import COMMON_CAVEATS

    def no_copernicus(*a, **k):
        raise AssertionError("a local-DEM test must not read Copernicus")

    monkeypatch.setattr(S, "fetch_dem", no_copernicus)
    monkeypatch.setattr(S, "fetch_landcover", lambda grid, progress=None: np.full(grid.shape, 30, np.uint8))
    monkeypatch.setattr(S, "fetch_soils_hsg", lambda grid, progress=None: None)
    monkeypatch.setattr(inflow, "upstream_inflow", lambda *a, **k: ([], {
        "buffer_deg": 0.25, "coarse_cell_m": 250.0, "entries": 0, "total_inflow_km2": 0.0,
        "catchments_closed": True, "largest_km2": []}))

    # A small land-only FABDEM-named tile: a slope rising to the east
    path = tmp_path / "N18E072_FABDEM_V1-2.tif"
    z = np.tile(np.linspace(5, 40, 200, dtype=np.float32), (200, 1))
    with rasterio.open(path, "w", driver="GTiff", width=200, height=200, count=1, dtype="float32", crs="EPSG:4326",
                       transform=from_origin(72.80, 19.00, 0.001, 0.001), nodata=-9999) as dst:
        dst.write(z, 1)
    aoi = A.AOI("test", "bbox", (72.83, 18.85, 72.87, 18.89))
    dp = plan_detail(20.0, budget_cells=2_000)
    plan = {**_plan(coastal=False), "aoi": aoi.to_dict(), "detail": dp.to_dict(), "probe": {"coastal": False},
            "rain_samples": []}

    prep = runner.prepare_region(plan, {"storm_mm": 150}, accept_placeholders=True, dem_paths=[str(path)])
    inputs = prep.context["inputs"]
    terrain = next(i for i in inputs if i["layer"] == "Terrain")
    assert "Copernicus" not in terrain["source"] and "N18E072_FABDEM_V1-2.tif" in terrain["source"]
    assert terrain["licence"] == "CC BY-NC-SA 4.0 (non-commercial)"
    assert sum("Copernicus" in i["source"] for i in inputs) == 1
    assert "(used: default group" in next(i for i in inputs if i["layer"] == "Soils")["source"]
    # The detail level's caveat that the terrain is Copernicus no longer applies
    assert COMMON_CAVEATS[0] in dp.caveats and COMMON_CAVEATS[0] not in prep.context["caveats"]
    assert any("N18E072_FABDEM_V1-2.tif" in c for c in prep.context["caveats"])
