"""Climate-model ensembles: per-model warming pathways -> per-member results."""

import csv

import pytest

from hydroplan import climate
from hydroplan.pipeline import AnalysisConfig, run_analysis
from hydroplan.synthetic import coastal_valley

# Crossing years in the style of tools/cmip6_warming_levels.py: a hot, a middle and a cool model.
ROWS = [
    ("HOT", "ssp245", 2000, 0.9), ("HOT", "ssp245", 2022, 1.5), ("HOT", "ssp245", 2035, 2.0), ("HOT", "ssp245", 2065, 3.0),
    ("MID", "ssp245", 2000, 0.8), ("MID", "ssp245", 2030, 1.5), ("MID", "ssp245", 2050, 2.0), ("MID", "ssp245", 2090, 2.7),
    ("COOL", "ssp245", 2000, 0.7), ("COOL", "ssp245", 2040, 1.5), ("COOL", "ssp245", 2075, 2.0),
    ("TWIN", "ssp245", 2000, 0.8), ("TWIN", "ssp245", 2030, 1.5), ("TWIN", "ssp245", 2050, 2.0), ("TWIN", "ssp245", 2090, 2.7),
    ("HOT", "ssp999", 2000, 1.0), ("HOT", "ssp999", 2050, 2.0),  # no sea-level curve for this scenario
]


@pytest.fixture()
def pathways(tmp_path):
    p = tmp_path / "gwl.csv"
    with open(p, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["model", "scenario", "year", "gwl_c"])
        w.writerows(ROWS)
    return climate.load_model_pathways(str(p))


def test_members_and_skips(pathways):
    members, skipped = climate.ensemble_members(pathways, [2050, 2100])
    got = {(m.model, m.year): m.gwl_c for m in members}
    assert got[("MID", 2050)] == 2.0 and got[("HOT", 2050)] == pytest.approx(2.5)
    assert ("COOL", 2100) not in got  # beyond 10 years past the model's last point
    assert any("COOL ssp245 2100" in s for s in skipped) and any("ssp999" in s for s in skipped)
    assert all(m.slr_m == round(climate.sealevel.CURVES["ar6:ssp245:p50"].at(m.year), 3) for m in members)


def test_ensemble_results(pathways):
    members, _ = climate.ensemble_members(pathways, [2050])
    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, coastal_level_m=1.5, stream_threshold_km2=0.05,
                         flood_stage_m=1.5, stage_ref_area_km2=1.0, ensemble=members)
    res = run_analysis(coastal_valley(n=60), cfg)
    rows = {r["model"]: r for r in res.ensemble}
    assert set(rows) == {"HOT", "MID", "COOL", "TWIN"}
    # Identical pathways share one simulation and get identical results.
    assert {k: v for k, v in rows["MID"].items() if k != "model"} == {k: v for k, v in rows["TWIN"].items() if k != "model"}
    assert res.summary["ensemble"]["simulations"] == 3
    # Hotter model -> more rain -> at least as much flooding and storage.
    assert rows["HOT"]["rain_uplift_pct"] > rows["MID"]["rain_uplift_pct"] > rows["COOL"]["rain_uplift_pct"]
    assert rows["HOT"]["flooded_land_ha"] >= rows["MID"]["flooded_land_ha"] >= rows["COOL"]["flooded_land_ha"]
    assert rows["HOT"]["detention_m3"] > rows["COOL"]["detention_m3"]
    spread = res.summary["ensemble"]["spread"][0]
    assert spread["models"] == 4 and spread["gwl_c"]["min"] < spread["gwl_c"]["max"]
    assert any(i["title"] == "Climate-model spread" for i in res.insights)


def test_screen_uses_mean_over_scenarios(pathways):
    # 2025 warming: MID/TWIN 1.38, COOL 1.20; HOT 1.62 under ssp245 and 1.50 under ssp999 (mean 1.56).
    _, dropped = climate.screen_models(pathways, 0.15, year=2025, observed_c=1.4)
    assert dropped == ["COOL", "HOT"]
    _, dropped = climate.screen_models(pathways, 0.17, year=2025, observed_c=1.4)
    assert dropped == ["COOL"]  # HOT's mean (1.56) is within 0.17, though its ssp245 pathway alone (1.62) is not
