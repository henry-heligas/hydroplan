import pytest

from hydroplan import records
from hydroplan.climate import ClimateCase


def test_every_record_is_ordered_low_central_high():
    for r in records.RECORDS.values():
        assert r.low_c < r.central_c < r.high_c, r.key


def test_low_baseline_gives_the_largest_uplift_and_reads_off_the_stress_test():
    rec = records.record("noaa-atlas14-vol6")
    case = ClimateCase("2050-central", "2050", 2.0, "central", 0.2, 2050)
    stress = [{"rain_uplift_pct": u, "developed_flooded_ha": u * 2.0, "flooded_land_ha": u * 3.0}
              for u in (0, 10, 20, 30, 40, 50, 60)]
    (row,) = records.spread(rec, [ClimateCase("present", "now"), case], 24.0, stress)
    up = row["rain_uplift_pct"]
    assert up["high_baseline"] < up["central"] < up["low_baseline"]
    assert up["central"] == pytest.approx(round(case.rain_uplift_pct(24.0, 0.31), 1))
    assert row["developed_flooded_ha"]["central"] == pytest.approx(up["central"] * 2.0, abs=0.01)


def test_an_uplift_beyond_the_stress_test_is_not_extrapolated():
    rec = records.record("imd-mumbai")
    case = ClimateCase("high-end", "high", 6.0, "upper", 1.0, 2100)
    stress = [{"rain_uplift_pct": u, "developed_flooded_ha": 1.0, "flooded_land_ha": 1.0} for u in (0, 30, 60)]
    (row,) = records.spread(rec, [case], 1.0, stress)
    assert row["rain_uplift_pct"]["low_baseline"] > 60
    assert row["developed_flooded_ha"]["low_baseline"] is None


def test_unknown_record_names_the_known_ones():
    with pytest.raises(ValueError, match="era5-1991-2020"):
        records.record("nope")


def test_the_stress_test_reaches_the_largest_case_uplift():
    from hydroplan.pipeline import DEFAULT_STRESS_UPLIFTS_PCT, stress_to_cover

    assert stress_to_cover(DEFAULT_STRESS_UPLIFTS_PCT, 45.0) == list(DEFAULT_STRESS_UPLIFTS_PCT)
    assert stress_to_cover(DEFAULT_STRESS_UPLIFTS_PCT, 77.3)[-2:] == [70, 80]
