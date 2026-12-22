"""Method parameters resting on published values (docs/method-sensitivity.md), and the low / high sensitivity table.

Expected numbers come from the evidence notes the values were taken from (reference library, "Flood screening
scenario evidence", runoff_method.md): Hawkins et al. (2002) Table 4 and the notes' own arithmetic.
"""

import dataclasses

import numpy as np
import pytest

from hydroplan import flood, runoff
from hydroplan.pipeline import (
    DEEP_FLOOD_HIGH_M,
    DEFAULT_GI_STORAGE_DEPTH_M,
    METHOD_SCENARIOS,
    AnalysisConfig,
    run_analysis,
    with_method,
)
from hydroplan.synthetic import coastal_valley


def q_formula(p, cn, ratio):
    s = 25400 / cn - 254
    ia = ratio * s
    return (p - ia) ** 2 / (p - ia + s) if p > ia else 0.0


# --- initial abstraction: Hawkins et al. (2002) conversion ------------------

@pytest.mark.parametrize("cn20, cn05", [(90, 86.95), (80, 72.39), (70, 58.51)])
def test_hawkins_conversion_matches_their_table_4(cn20, cn05):
    # Equation 9 as printed gives 86.944, 72.382 and 58.508; the paper's Table 4 rounds to the values above.
    assert runoff.convert_cn_to_ia_005(np.array([cn20]))[0] == pytest.approx(cn05, abs=0.01)


def test_hawkins_conversion_keeps_cn_100_and_nan():
    out = runoff.convert_cn_to_ia_005(np.array([100.0, np.nan]))
    assert out[0] == pytest.approx(100.0) and np.isnan(out[1])


def test_runoff_at_005_uses_converted_curve_numbers():
    cn = np.array([90.0, 80.0, 70.0])
    q = runoff.scs_runoff_depth(100.0, cn, ia_ratio=0.05)
    converted = [q_formula(100.0, c, 0.05) for c in runoff.convert_cn_to_ia_005(cn)]
    raw = [q_formula(100.0, c, 0.05) for c in cn]
    assert q == pytest.approx(converted)
    assert not np.allclose(q, raw)
    # The notes' arithmetic, forest on HSG C (CN 70) at 100 mm: 32.7 mm at 0.2, 30.5 converted, 44.0 unconverted
    forest = runoff.scs_runoff_depth(100.0, np.array([70.0]), ia_ratio=0.05)[0]
    assert forest == pytest.approx(30.5, abs=0.05)
    assert runoff.scs_runoff_depth(100.0, np.array([70.0]))[0] == pytest.approx(32.7, abs=0.05)


def test_runoff_at_02_leaves_curve_numbers_alone():
    cn = np.array([90.0, 70.0])
    assert runoff.scs_runoff_depth(100.0, cn, ia_ratio=0.2) == pytest.approx([q_formula(100.0, c, 0.2) for c in cn])


@pytest.mark.parametrize("ratio", [0.1, 0.3, 0.0])
def test_other_ratios_have_no_published_conversion(ratio):
    with pytest.raises(ValueError, match="no published curve-number conversion"):
        runoff.scs_runoff_depth(100.0, np.array([80.0]), ia_ratio=ratio)


def test_analysis_refuses_an_unconverted_ratio():
    cfg = AnalysisConfig(baseline_gwl_c=1.0, ia_ratio=0.1)
    with pytest.raises(ValueError, match="ia_ratio"):
        run_analysis(coastal_valley(n=30), cfg)


# --- stage-area exponent -----------------------------------------------------

def test_stage_scales_with_area_to_026():
    # Stage relative to the 10 km² reference at 1 and 100 km² (notes: 0.55 / 1.82 at 0.26)
    acc = np.array([[1.0, 100.0]])  # cells of 1 km² each
    drain = np.array([[0, 1]])
    stage = flood.drainage_stage(drain, acc, 1000.0, stage_m=1.0)
    assert flood.STAGE_AREA_EXPONENT == 0.26
    assert stage.ravel() == pytest.approx([0.55, 1.82], abs=0.005)


# --- default soil group -------------------------------------------------------

def test_default_soil_group_fills_missing_and_invalid_cells():
    lc = np.array([[6.0, 6.0]])  # forest: 30 / 55 / 70 / 77 for A-D
    assert runoff.curve_number(lc).tolist() == [[70, 70]]
    assert runoff.curve_number(lc, None, default_hsg=4).tolist() == [[77, 77]]
    assert runoff.curve_number(lc, np.array([[np.nan, 1.0]]), default_hsg=2).tolist() == [[55, 30]]
    with pytest.raises(ValueError, match="default_hsg"):
        runoff.curve_number(lc, None, default_hsg=5)


# --- the scenario table -------------------------------------------------------

def test_scenarios_are_config_fields_with_central_as_default():
    defaults = AnalysisConfig()
    names = {f.name for f in dataclasses.fields(AnalysisConfig)}
    for name, s in METHOD_SCENARIOS.items():
        assert s.config_field == name and name in names
        assert getattr(defaults, name) == s.central
        assert s.units and s.source
        if s.low is not None:
            assert s.low < s.central < s.high
    assert set(METHOD_SCENARIOS) == {"stage_area_exponent", "gi_storage_depth_m", "deep_flood_m", "ia_ratio",
                                     "default_hsg"}


def test_decided_values():
    got = {k: (s.low, s.central, s.high, s.alternative) for k, s in METHOD_SCENARIOS.items()}
    assert got == {
        "stage_area_exponent": (0.16, 0.26, 0.36, None),
        "gi_storage_depth_m": (0.30, 0.457, 2.0, None),
        "deep_flood_m": (0.3, 0.5, 1.2, None),
        "ia_ratio": (None, 0.2, None, 0.05),
        "default_hsg": (2, 3, 4, None),
    }


def test_with_method_sets_one_parameter():
    cfg = AnalysisConfig(baseline_gwl_c=1.5, storm_mm=120.0)
    low = with_method(cfg, "stage_area_exponent", "low")
    assert low.stage_area_exponent == 0.16 and cfg.stage_area_exponent == 0.26
    assert dataclasses.replace(low, stage_area_exponent=cfg.stage_area_exponent) == cfg
    assert with_method(cfg, "deep_flood_m", "high").deep_flood_m == DEEP_FLOOD_HIGH_M
    assert with_method(cfg, "ia_ratio", "alternative").ia_ratio == 0.05
    assert with_method(cfg, "default_hsg", "high").default_hsg == 4


def test_with_method_refuses_unknown_names_and_missing_levels():
    cfg = AnalysisConfig()
    with pytest.raises(ValueError, match="unknown method parameter"):
        with_method(cfg, "storm_mm", "low")
    with pytest.raises(ValueError, match="unknown level"):
        with_method(cfg, "deep_flood_m", "extreme")
    with pytest.raises(ValueError, match="no low value"):
        with_method(cfg, "ia_ratio", "low")


# --- the parameters reach the outputs ------------------------------------------

@pytest.fixture(scope="module")
def runs():
    inputs = coastal_valley(n=40, cellsize=20.0)
    cfg = AnalysisConfig(baseline_gwl_c=1.0, storm_mm=150, cases=["present", "2050-central", "2100-upper"],
                         highend_case=None, stream_threshold_km2=0.05, flood_stage_m=1.5, stage_ref_area_km2=1.0,
                         stress_uplifts_pct=[0])
    no_soils = dataclasses.replace(inputs, soils=None)
    out = {"central": run_analysis(inputs, cfg)}
    for name, level in (("stage_area_exponent", "low"), ("stage_area_exponent", "high"), ("deep_flood_m", "low"),
                        ("deep_flood_m", "high"), ("gi_storage_depth_m", "high")):
        out[f"{name}:{level}"] = run_analysis(inputs, with_method(cfg, name, level))
    for level in ("low", "high"):
        out[f"default_hsg:{level}"] = run_analysis(no_soils, with_method(cfg, "default_hsg", level))
    return out


def _stat(res, role, key):
    return res.role(role).stats[key]


def test_stage_exponent_moves_riverine_flooding(runs):
    lo, mid, hi = (_stat(runs[k], "zoning", "riverine_flooded_ha")
                   for k in ("stage_area_exponent:low", "central", "stage_area_exponent:high"))
    assert lo != hi
    assert min(lo, hi) <= mid <= max(lo, hi)


def test_deep_flood_threshold_moves_deep_area(runs):
    lo, mid, hi = (_stat(runs[k], "zoning", "deep_flooded_ha") for k in ("deep_flood_m:low", "central", "deep_flood_m:high"))
    assert lo >= mid >= hi and lo > hi


def test_gi_footprint_is_detention_over_storage_depth(runs):
    for row in runs["central"].basin_table:
        assert row["gi_footprint_central_ha"] == pytest.approx(
            row["detention_central_m3"] / DEFAULT_GI_STORAGE_DEPTH_M / 1e4, abs=1e-3)
    deep = {r["basin"]: r["gi_footprint_central_ha"] for r in runs["gi_storage_depth_m:high"].basin_table}
    for row in runs["central"].basin_table:
        assert deep[row["basin"]] == pytest.approx(row["gi_footprint_central_ha"] * 0.457 / 2.0, abs=2e-3)


def test_default_soil_group_reaches_runoff(runs):
    b, d = (_stat(runs[f"default_hsg:{lv}"], "baseline", "mean_runoff_mm") for lv in ("low", "high"))
    assert d > b


def test_missing_soils_take_the_configured_group():
    # region runs leave cells with no soil data empty, so --method default_hsg=low|high reaches them
    import numpy as np

    from hydroplan import runoff

    lc = np.full((1, 2), 3.0)
    hsg = np.array([[np.nan, 4.0]])
    b, d = runoff.curve_number(lc, hsg, 2), runoff.curve_number(lc, hsg, 4)
    assert b[0, 0] < d[0, 0] and b[0, 1] == d[0, 1]
