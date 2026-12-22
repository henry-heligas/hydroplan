"""Built-in sea-level curves: IPCC AR6 WG1 Chapter 9 Table 9.9, global mean, relative to 1995-2014 [ref S2127]."""

import pytest

from hydroplan import sealevel

# Table 9.9 "Total" rows, (p17, p50, p83) in metres.
TABLE_9_9 = {
    "ssp119": {2030: (0.08, 0.09, 0.12), 2050: (0.15, 0.18, 0.23), 2090: (0.26, 0.35, 0.49), 2100: (0.28, 0.38, 0.55)},
    "ssp126": {2030: (0.08, 0.09, 0.12), 2050: (0.16, 0.19, 0.25), 2090: (0.30, 0.39, 0.54), 2100: (0.32, 0.44, 0.62)},
    "ssp245": {2030: (0.08, 0.09, 0.12), 2050: (0.17, 0.20, 0.26), 2090: (0.38, 0.48, 0.65), 2100: (0.44, 0.56, 0.76)},
    "ssp370": {2030: (0.08, 0.10, 0.12), 2050: (0.18, 0.22, 0.27), 2090: (0.46, 0.56, 0.74), 2100: (0.55, 0.68, 0.90)},
    "ssp585": {2030: (0.09, 0.10, 0.12), 2050: (0.20, 0.23, 0.29), 2090: (0.52, 0.63, 0.83), 2100: (0.63, 0.77, 1.01)},
}
LOW_CONFIDENCE = {2030: (0.09, 0.10, 0.15), 2050: (0.20, 0.24, 0.40), 2090: (0.52, 0.71, 1.30), 2100: (0.63, 0.88, 1.60)}
CASES = [(scn, year, pct, vals[i]) for scn, rows in TABLE_9_9.items() for year, vals in rows.items()
         for i, pct in enumerate(("p17", "p50", "p83"))]


@pytest.mark.parametrize("scn, year, pct, value", CASES, ids=lambda x: str(x))
def test_curves_pass_through_table_9_9(scn, year, pct, value):
    assert sealevel.CURVES[f"ar6:{scn}:{pct}"].at(year) == value


def test_ssp126_p83_2050_is_corrected():
    assert sealevel.CURVES["ar6:ssp126:p83"].at(2050) == 0.25  # was 0.24; Table 9.9 gives 0.19 (0.16-0.25)


def test_llhi_is_the_low_confidence_p83():
    llhi = sealevel.CURVES["ar6:llhi"]
    assert llhi.at(2100) == 1.60
    assert [llhi.at(y) for y in (2030, 2050, 2090)] == [0.15, 0.40, 1.30]
    assert "SPM.8" in llhi.provenance and "83rd percentile" in llhi.provenance
    median = sealevel.CURVES["ar6:ssp585lc:p50"]
    assert [median.at(y) for y in LOW_CONFIDENCE] == [v[1] for v in LOW_CONFIDENCE.values()]


def test_old_keys_kept_and_p17_added():
    for scn in TABLE_9_9:
        for pct in ("p17", "p50", "p83"):
            assert f"ar6:{scn}:{pct}" in sealevel.CURVES
    assert "ar6:llhi" in sealevel.CURVES


def test_curves_start_at_zero_rise_and_never_fall():
    for name, curve in sealevel.CURVES.items():
        assert curve.at(2005) == 0.0, name
        values = [curve.at(y) for y in range(2005, 2101)]
        assert all(a <= b for a, b in zip(values, values[1:])), name


def test_percentiles_ordered_every_year():
    for scn in TABLE_9_9:
        for y in range(2005, 2101, 5):
            lo, mid, hi = (sealevel.CURVES[f"ar6:{scn}:{p}"].at(y) for p in ("p17", "p50", "p83"))
            assert lo <= mid <= hi


def test_linear_between_published_years_and_no_extrapolation():
    c = sealevel.CURVES["ar6:ssp245:p50"]
    assert c.at(2040) == pytest.approx((0.09 + 0.20) / 2)
    assert c.at(2017) == pytest.approx(0.09 * 12 / 25)
    with pytest.raises(ValueError):
        c.at(2101)
    with pytest.raises(ValueError):
        c.at(2000)
