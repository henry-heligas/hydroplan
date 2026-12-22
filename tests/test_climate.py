"""Published climate values: ARR v4.2 rainfall rates, today's warming, AR6 pathways and the high-end case."""

import math

import pytest

from hydroplan import climate, sealevel

# ARR v4.2 (2024) Book 1 Ch. 6, %/degC of global warming: Table 1.6.1 for <= 1 h and >= 24 h, Table 1.6.5 between
# [ref S2144]. (duration h, lower, central, upper); lower and upper are the edges of ARR's ~66 % likely range.
ARR_TABLE = [
    (1, 7, 15, 28),
    (1.5, 6.1, 13.7, 25.6),
    (2, 5.5, 12.8, 24.0),
    (3, 4.7, 11.8, 22.0),
    (4.5, 4.0, 10.8, 20.3),
    (6, 3.6, 10.2, 19.2),
    (9, 3.1, 9.5, 17.8),
    (12, 2.7, 9.0, 16.9),
    (18, 2.3, 8.4, 15.7),
    (24, 2, 8, 15),
]
TIERS = ("lower", "central", "upper")


@pytest.mark.parametrize("row", ARR_TABLE, ids=lambda r: f"{r[0]}h")
def test_rates_are_arr_table_values(row):
    duration, *pcts = row
    for tier, pct in zip(TIERS, pcts):
        # %/degC as printed; approx only absorbs float division (13.7 / 100 != 0.137 in binary)
        assert climate.RAIN_TIERS[tier].rate(duration) * 100 == pytest.approx(pct, abs=1e-9), (tier, duration)


def test_rates_pinned_examples():
    assert climate.RAIN_TIERS["upper"].rate(24) == 0.15  # ARR's likely upper bound at 24 h is 15, not 14
    assert climate.RAIN_TIERS["lower"].rate(24) == 0.02  # ARR's likely lower bound at 24 h is 2, not CC's 7
    assert climate.RAIN_TIERS["central"].rate(6) == 0.102
    assert climate.RAIN_TIERS["central"].rate(1) == 0.15


def test_short_and_long_rates_hold_beyond_the_table():
    for tier in TIERS:
        t = climate.RAIN_TIERS[tier]
        assert t.rate(0.25) == t.rate(1)
        assert t.rate(72) == t.rate(24)
    with pytest.raises(ValueError):
        climate.RAIN_TIERS["central"].rate(0)


def test_rate_between_rows_is_linear_in_log_duration():
    t = climate.RAIN_TIERS["central"]
    f = (math.log(2.5) - math.log(2)) / (math.log(3) - math.log(2))
    assert t.rate(2.5) == pytest.approx(0.128 + f * (0.118 - 0.128))
    assert 0.118 < t.rate(2.5) < 0.128


def test_rates_fall_with_duration_and_tiers_stay_ordered():
    durations = [0.1 * 1.05 ** k for k in range(120)]  # 0.1 h to about 33 h, crossing every row
    for tier in TIERS:
        rates = [climate.RAIN_TIERS[tier].rate(d) for d in durations]
        assert all(a >= b for a, b in zip(rates, rates[1:])), tier
    for d in durations:
        lo, mid, hi = (climate.RAIN_TIERS[k].rate(d) for k in TIERS)
        assert lo <= mid <= hi


def test_uplift_compounds_like_arr_worked_examples():
    central = climate.RAIN_TIERS["central"]
    # ARR Example 1a: 300 mm, 24 h, SSP2-4.5 adds 2.4 degC -> 361 mm; Example 1b: 2.7 degC -> 369 mm.
    assert round(300 * central.multiplier(24, 2.4)) == 361
    assert round(300 * central.multiplier(24, 2.7)) == 369


def test_provenance_names_arr_and_drops_the_old_assumption():
    for tier in TIERS:
        p = climate.RAIN_TIERS[tier].provenance
        assert "Australian Rainfall and Runoff v4.2" in p and "S2144" in p
        assert "14 %" not in p and "2x CC" not in p and "Clausius" not in p


def test_current_warming_is_long_term_2025_central():
    assert climate.CURRENT_GWL == (2025, 1.38)
    assert all(p.points[0] == climate.CURRENT_GWL for p in climate.PATHWAYS.values())


@pytest.mark.parametrize("name, near, mid, end", [
    # IPCC AR6 WG1 Table SPM.1 best estimates for 2021-2040, 2041-2060, 2081-2100 [ref S2120]
    ("ssp119", 1.5, 1.6, 1.4),
    ("ssp126", 1.5, 1.7, 1.8),
    ("ssp245", 1.5, 2.0, 2.7),
    ("ssp370", 1.5, 2.1, 3.6),
    ("ssp585", 1.6, 2.4, 4.4),
])
def test_pathways_are_table_spm1(name, near, mid, end):
    assert climate.PATHWAYS[name].points[1:] == ((2030, near), (2050, mid), (2090, end))


def test_high_end_case_is_ssp585_with_low_confidence_p83_sea_level():
    he = climate.default_cases()["high-end"]
    assert (he.gwl_c, he.rain_tier, he.year) == (4.4, "upper", 2100)
    assert he.slr_m == pytest.approx(1.60)
    assert "4.4 °C" in he.label and "1.60 m by 2100" in he.label
    assert "+4" not in he.label and "2 m" not in he.label
    assert "S2120" in he.provenance


def test_high_end_label_names_a_swapped_curve():
    curves = dict(sealevel.CURVES)
    curves["user:high"] = sealevel.SeaLevelCurve("user:high", ((2005, 0.0), (2100, 2.2)), "test")
    he = climate.default_cases(curves=curves, slr_highend="user:high")["high-end"]
    assert he.slr_m == pytest.approx(2.2)
    assert "user:high" in he.label and "low-confidence" not in he.label
