import json

import pytest

from hydroplan.cli import main
from hydroplan.pipeline import AnalysisConfig, run_analysis
from hydroplan.synthetic import coastal_valley


@pytest.fixture(scope="module")
def result():
    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, coastal_level_m=1.5,
                         stream_threshold_km2=0.05, flood_stage_m=1.5, stage_ref_area_km2=1.0)
    return run_analysis(coastal_valley(n=80, cellsize=20.0), cfg)


def test_baseline_gwl_required():
    with pytest.raises(ValueError, match="baseline_gwl_c"):
        run_analysis(coastal_valley(n=30), AnalysisConfig())


def test_roles_use_proposed_plan(result):
    assert result.roles["baseline"] == "present/existing"
    assert result.roles["stormwater"] == "2050-central/proposed"
    assert result.roles["zoning"] == "2100-upper/proposed"


def test_hazard_grows_across_tiers(result):
    base, sw, zo, he = (result.role(r) for r in ("baseline", "stormwater", "zoning", "highend"))
    assert base.precip_mm < sw.precip_mm < zo.precip_mm <= he.precip_mm
    assert base.stats["flooded_land_ha"] <= sw.stats["flooded_land_ha"] <= zo.stats["flooded_land_ha"]
    assert zo.stats["flooded_land_ha"] <= he.stats["flooded_land_ha"]
    assert result.summary["detention_upper_m3"] >= result.summary["detention_central_m3"] > 0


def test_climate_emergent_is_new_flooding_only(result):
    base = result.role("baseline")
    assert not (result.climate_emergent & base.flooded).any()


def test_zones_cover_valid_cells(result):
    valid = result.inputs.dem.valid
    assert (result.zones[valid] > 0).all()
    total = sum(result.summary["zones_ha"].values())
    assert total == pytest.approx(result.summary["site_area_ha"], rel=1e-3)


def test_stress_test_monotonic(result):
    vols = [s["runoff_volume_m3"] for s in result.stress_test]
    assert vols == sorted(vols)
    assert any(s["cases_near"] for s in result.stress_test)


def test_insights_present(result):
    titles = {i["title"] for i in result.insights}
    assert {"Design rainfall range", "Climate-emergent flood zone", "Master-plan conflicts"} <= titles


def test_cli_demo_writes_outputs(tmp_path, capsys):
    out = tmp_path / "demo"
    assert main(["demo", "--baseline-gwl", "1.0", "--out", str(out), "--cases",
                 "present,2050-central,2100-upper,high-end,custom:2.5:lower:0.3"]) == 0
    summary = json.loads((out / "summary.json").read_text())
    assert any(c["case"] == "custom" for c in summary["summary"]["cases"])
    html = (out / "report.html").read_text()
    assert "Climate-forward hydrology screening" in html and "data:image/png" in html
    assert (out / "streams.geojson").exists() and (out / "basins.csv").exists()
    assert "Report:" in capsys.readouterr().out


def test_cli_regional_sea_level_curves(tmp_path):
    csv = tmp_path / "slr.csv"
    csv.write_text("scenario,year,slr_m\nint,2005,0\nint,2100,0.9\nhigh,2005,0\nhigh,2100,2.2\n")
    out = tmp_path / "o"
    assert main(["demo", "--baseline-gwl", "1.0", "--out", str(out), "--slr-csv", str(csv),
                 "--slr-central", "user:int", "--slr-upper", "user:int", "--slr-highend", "user:high"]) == 0
    cases = {c["case"]: c for c in json.loads((out / "summary.json").read_text())["summary"]["cases"]}
    assert cases["high-end"]["sea_level_rise_m"] == pytest.approx(2.2)
    assert cases["2050-central"]["sea_level_rise_m"] == pytest.approx(0.9 * 45 / 95, abs=1e-3)


def test_upstream_inflow_adds_area_and_raises_flooding():
    import numpy as np

    from hydroplan.pipeline import AnalysisConfig, Inputs, run_analysis
    from hydroplan.synthetic import coastal_valley

    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, stream_threshold_km2=0.05, flood_stage_m=1.5,
                         stage_ref_area_km2=1.0)
    base_in = coastal_valley(n=60)
    base = run_analysis(base_in, cfg)
    dem = base_in.dem
    # A river entering at the top-centre of the grid from a 50 km² catchment outside it.
    r, c = np.unravel_index(np.nanargmax(np.where(np.arange(dem.shape[0])[:, None] < 3, base.acc_cells, -1)), dem.shape)
    x, y = dem.cell_center(int(r), int(c))
    inflow = Inputs(dem=dem, landcover=base_in.landcover, soils=base_in.soils,
                    proposed_landcover=base_in.proposed_landcover, sea_mask=base_in.sea_mask,
                    inflow=[{"x": x, "y": y, "area_km2": 50.0, "radius_m": 3 * dem.cellsize}])
    res = run_analysis(inflow, cfg)
    added_cells = 50e6 / dem.cell_area
    assert np.nanmax(res.acc_cells) == pytest.approx(np.nanmax(base.acc_cells) + added_cells, rel=1e-6)
    assert res.summary["assumptions"]["upstream_inflow"][0]["area_km2"] == 50.0
    flooded = lambda rr: rr.role("baseline").stats["riverine_flooded_ha"]  # noqa: E731
    assert flooded(res) > flooded(base)


def test_people_counts_follow_the_flood_extent_and_range_across_products():
    import numpy as np

    from hydroplan.pipeline import FLOOD_MIN_DEPTH_M, AnalysisConfig, Inputs, run_analysis
    from hydroplan.synthetic import coastal_valley

    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, coastal_level_m=1.5, stream_threshold_km2=0.05,
                         flood_stage_m=1.5, stage_ref_area_km2=1.0)
    base = coastal_valley(n=60)
    valid = base.dem.valid
    layer = lambda v: base.dem.like(np.where(valid, v, np.nan))  # noqa: E731
    # an informal settlement over the left third of the grid, mapped with 1,000 residents
    left = np.zeros(valid.shape, bool)
    left[:, :20] = True
    left &= valid
    inp = Inputs(dem=base.dem, landcover=base.landcover, soils=base.soils, sea_mask=base.sea_mask,
                 population={"a": layer(10.0), "b": layer(20.0), "c": layer(40.0)},
                 informal=layer(left.astype(float)), informal_people=layer(np.where(left, 1000 / left.sum(), 0.0)))
    res = run_analysis(inp, cfg)
    s = res.role("baseline").stats
    flooded = res.role("baseline").flood_depth > FLOOD_MIN_DEPTH_M
    n = int(flooded.sum())
    assert s["people_flooded"] == 20 * n  # the median of the three products
    assert (s["people_flooded_low"], s["people_flooded_high"]) == (10 * n, 40 * n)
    assert s["people_total"] == 20 * int(valid.sum())
    assert res.role("zoning").stats["people_flooded"] >= s["people_flooded"]
    pop = res.summary["population"]
    assert pop["flooded"][res.roles["baseline"]]["c"] == 40 * n
    lo, hi = pop["sensitivity"]["baseline"]
    assert lo == s["people_flooded"] + s["people_dense_flooded"] and hi == s["people_flooded"] + 2 * s["people_dense_flooded"]
    inf = pop["informal"]["by_role"]["baseline"]
    assert inf["people_flooded_community"] == round(1000 * (flooded & left).sum() / left.sum())
    assert all(r["people_flooded"] is not None for r in res.stress_test)
    assert any(i["title"] == "People in the flood extent" for i in res.insights)


def test_very_dense_cells_are_judged_on_blocks():
    import numpy as np

    from hydroplan.pipeline import _block_mean

    a = np.zeros((5, 5))
    a[2, 2] = 9.0
    assert _block_mean(a, 3)[2, 2] == 1.0 and _block_mean(a, 3)[0, 0] == 0.0
    assert _block_mean(np.ones((4, 4)), 3).tolist() == np.ones((4, 4)).tolist()


def test_people_fields_are_empty_without_population():
    from hydroplan.pipeline import AnalysisConfig, run_analysis
    from hydroplan.synthetic import coastal_valley

    res = run_analysis(coastal_valley(n=40), AnalysisConfig(baseline_gwl_c=1.0, stream_threshold_km2=0.05))
    assert res.role("baseline").stats["people_flooded"] is None
    assert "population" not in res.summary


# --- where sea and river flooding overlap ---------------------------------------------

@pytest.fixture(scope="module")
def estuary():
    import numpy as np

    from hydroplan.pipeline import Inputs

    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, coastal_level_m=1.5, stream_threshold_km2=0.05,
                         flood_stage_m=1.5, stage_ref_area_km2=1.0)
    base = coastal_valley(n=60)
    valid = base.dem.valid
    inp = Inputs(dem=base.dem, landcover=base.landcover, soils=base.soils, sea_mask=base.sea_mask,
                 population={"a": base.dem.like(np.where(valid, 10.0, np.nan))})
    return inp, cfg, run_analysis(inp, cfg)


def test_sea_and_river_overlap_is_recorded(estuary):
    import dataclasses

    from hydroplan.pipeline import FLOOD_MIN_DEPTH_M

    inp, cfg, res = estuary
    ha = res.inputs.dem.cell_area / 1e4
    overlapping = 0
    for r in res.results:
        s = r.stats
        both = int(((r.coastal_depth > FLOOD_MIN_DEPTH_M) & (r.riverine_depth > FLOOD_MIN_DEPTH_M)).sum())
        assert s["coastal_and_riverine_ha"] == round(both * ha, 2)
        assert s["people_coastal_and_riverine"] == 10 * both  # one product of 10 residents a cell: its own median
        # the union is the two components less their overlap; adding them counts the overlap twice
        assert s["flooded_land_ha"] == pytest.approx(
            s["riverine_flooded_ha"] + s["coastal_flooded_ha"] - s["coastal_and_riverine_ha"], abs=0.02)
        assert s["people_flooded"] == s["people_riverine"] + s["people_coastal"] - s["people_coastal_and_riverine"]
        overlapping += both > 0
    assert overlapping  # the synthetic estuary floods from both somewhere

    # No coastal component: zero, as coastal_flooded_ha is
    inland = run_analysis(inp, dataclasses.replace(cfg, coastal_level_m=None))
    for r in inland.results:
        assert r.stats["coastal_flooded_ha"] == 0 and r.stats["coastal_and_riverine_ha"] == 0
        assert r.stats["people_coastal"] == 0 and r.stats["people_coastal_and_riverine"] == 0
    # No population: empty, as the other people fields are
    nopop = run_analysis(coastal_valley(n=40), AnalysisConfig(baseline_gwl_c=1.0, stream_threshold_km2=0.05))
    assert nopop.role("baseline").stats["people_coastal_and_riverine"] is None


def test_flood_source_codes():
    import numpy as np

    from hydroplan import spec
    from hydroplan.pipeline import flood_source

    riv = np.array([0.0, 0.2, 0.0, 0.3, 0.0, 0.04, 0.0])
    coast = np.array([0.0, 0.0, 0.5, 0.6, 0.0, 0.0, 0.2])
    ponded = np.array([False, True, False, True, True, True, True])
    assert flood_source(riv, coast).tolist() == [0, 2, 1, 3, 0, 0, 1]
    # rain ponding is coded only where neither the sea nor the river floods (and 0.04 m is not flooding)
    assert flood_source(riv, coast, ponded).tolist() == [0, 2, 1, 3, 4, 4, 1]
    assert spec.FLOOD_SOURCE_CODES == {1: "sea", 2: "river", 3: "both", 4: "rain"}


def test_report_says_how_much_coastal_flooding_is_also_riverine(estuary):
    from hydroplan.pipeline import _q
    from hydroplan.report import markdown_report

    _, _, res = estuary
    zs, bs = res.role("zoning").stats, res.role("baseline").stats
    assert zs["coastal_and_riverine_ha"] > 0
    sea = next(i for i in res.insights if i["title"] == "Sea-level rise exposure")["detail"]
    assert f"{_q(zs['coastal_and_riverine_ha'])} ha of it also floods from the rivers" in sea
    assert f"{_q(bs['coastal_and_riverine_ha'])} ha" in sea
    md = markdown_report(res)
    head = next(line for line in md.splitlines() if line.startswith("| Case | Land use | Residents flooded"))
    assert "Coastal, also riverine" in head
    col = head.split(" | ").index("Coastal, also riverine")
    rows = [line for line in md.splitlines() if line.startswith(f"| {res.role('zoning').case.label} | ")]
    assert any(r.split(" | ")[col] == f"{zs['people_coastal_and_riverine']:,}" for r in rows)


# --- hazard classes by depth alone, for the sea's flooding --------------------------------------

AIDR_CLASSES = ["H1", "H2", "H3", "H4", "H5", "H6"]


def test_hazard_classes_follow_the_aidr_still_water_depth_limits():
    import numpy as np

    from hydroplan.pipeline import HAZARD_CLASSES, hazard_classes

    # AIDR Guideline 7-3 (2017) Table 2, limiting still-water depth of H1 to H5; H6 has none [ref S2186]
    assert [(name, limit) for name, limit, _ in HAZARD_CLASSES] == [
        ("H1", 0.3), ("H2", 0.5), ("H3", 1.2), ("H4", 2.0), ("H5", 4.0), ("H6", None)]
    # a cell at each limit and one just past it; 0.05 m or less is not flooding
    depth = np.array([0.0, 0.05, 0.06, 0.3, 0.31, 0.5, 0.51, 1.2, 1.21, 2.0, 2.01, 4.0, 4.01, 9.0])
    want = [None, None, "H1", "H1", "H2", "H2", "H3", "H3", "H4", "H4", "H5", "H5", "H6", "H6"]
    pop = {"a": np.full(depth.shape, 1.0), "b": np.full(depth.shape, 2.0), "c": np.full(depth.shape, 4.0)}
    rows = hazard_classes(depth, pop, cell_area=10_000.0)  # 1 ha cells
    assert [r["class"] for r in rows] == AIDR_CLASSES
    for r in rows:
        n = want.count(r["class"])
        assert r["land_ha"] == n, r["class"]
        # central is the median of the products, low and high the smallest and largest
        assert (r["people_low"], r["people"], r["people_high"]) == (n, 2 * n, 4 * n), r["class"]
    # without population the land is still classed and the people are empty
    rows = hazard_classes(depth, {}, cell_area=10_000.0)
    assert [r["land_ha"] for r in rows] == [want.count(c) for c in AIDR_CLASSES]
    assert all(r["people"] is None and r["people_low"] is None and r["people_high"] is None for r in rows)


def test_hazard_classes_sort_the_seas_flooding_and_say_they_are_a_floor(estuary):
    import dataclasses

    from hydroplan.pipeline import FLOOD_MIN_DEPTH_M, hazard_classes

    inp, cfg, res = estuary
    hc = res.summary["hazard_classes"]
    assert hc["component"] == "coastal"
    assert hc["caveat"] == "a floor: speed of water is not modelled"
    assert [c["class"] for c in hc["classes"]] == AIDR_CLASSES
    assert all(c["label"].startswith(c["class"]) and c["label"].endswith("(a floor: speed of water is not modelled)")
               for c in hc["classes"])
    assert "river" in hc["not_classed"]
    ha = inp.dem.cell_area / 1e4
    for r in res.results:
        rows = hc["results"][r.key]
        assert [x["class"] for x in rows] == AIDR_CLASSES
        assert rows == hazard_classes(r.coastal_depth, {"a": inp.population["a"].data}, inp.dem.cell_area)
        # the classes split the sea's flooding: land and people add up to the coastal figures
        assert sum(x["land_ha"] for x in rows) == pytest.approx(r.stats["coastal_flooded_ha"], abs=0.05)
        assert sum(x["people"] for x in rows) == r.stats["people_coastal"]  # one product: its own median
        # river flooding is not classed: a river-only cell adds nothing
        river_only = (r.riverine_depth > FLOOD_MIN_DEPTH_M) & ~(r.coastal_depth > FLOOD_MIN_DEPTH_M)
        assert sum(x["land_ha"] for x in rows) == pytest.approx(
            r.stats["flooded_land_ha"] - river_only.sum() * ha, abs=0.05)
    assert sum(1 for x in hc["results"][res.roles["zoning"]] if x["land_ha"] > 0) >= 3  # the fixture spans classes

    # No coastal component: nothing to class
    inland = run_analysis(inp, dataclasses.replace(cfg, coastal_level_m=None))
    assert "hazard_classes" not in inland.summary
