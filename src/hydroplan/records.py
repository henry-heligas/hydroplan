"""Rainfall records, and the global warming already in each.

A design storm taken from a rainfall record carries the climate of the years the record covers. hydroplan scales it
by the warming between that baseline and a case's warming level, so every record needs its baseline: the mean global
surface temperature over its data years, in degC above 1850-1900.

Each record has three values:

* **central**: the mean of the Indicators of Global Climate Change four-dataset series over the record's years
  (Forster et al. 2026, https://essd.copernicus.org/articles/18/3889/2026; data
  https://github.com/ClimateIndicator/data, v2026.06.02);
* **low** and **high**: the lowest and highest such mean across four datasets (IGCC, HadCRUT 5.1, NOAAGlobalTemp
  6.0, Berkeley Earth) and across the plausible data years where a record's years are not published.

A lower baseline means more warming still to add, so **low is the cautious end**. ``docs/rainfall-records.md`` gives
each record's data years, the arithmetic and the links.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PERCENT = 100.0  # definition: percent per unit fraction
UPLIFT_DECIMALS = 1  # definition: rain uplifts are reported to 0.1 %
AREA_DECIMALS = 2  # definition: areas read off the stress test are reported to 0.01 ha


@dataclass(frozen=True)
class RainRecord:
    """A rainfall record and the warming level (degC above 1850-1900) of the years it covers."""

    key: str
    name: str
    years: str
    low_c: float
    central_c: float
    high_c: float
    source: str

    def describe(self) -> str:
        return (f"{self.name} ({self.years}): {self.central_c:g} °C above 1850-1900, "
                f"range {self.low_c:g}-{self.high_c:g} °C across four temperature datasets")


IGCC = "IGCC four-dataset GMST (Forster et al. 2026)"  # definition: how labels name the temperature series

# source: given for each record below; the method is in this module's docstring and docs/rainfall-records.md
RECORDS: dict[str, RainRecord] = {r.key: r for r in (
    # source: NOAA Atlas 14 Vol. 3 (2006) station lists, https://www.weather.gov/media/owp/oh/hdsc/docs/Atlas14_Volume3.pdf
    # [ref S2132]; region-7 growth-curve stations (0.43) and the St Thomas at-site stations (0.51) averaged; IGCC
    RainRecord("noaa-atlas14-vol3", "NOAA Atlas 14 Volume 3 (Puerto Rico and the US Virgin Islands)",
               "station records 1899-2004; St Thomas stations 1972-2003", 0.37, 0.47, 0.59,
               f"NOAA Atlas 14 Vol. 3 station years; {IGCC}"),
    # source: NOAA Atlas 14 Vol. 6 (2011, rev. 2014) station lists, https://www.weather.gov/media/owp/oh/hdsc/docs/
    # Atlas14_Volume6.pdf [ref S2137]; 18 stations around San Diego-Tijuana, 1850-2010, median end year 2006; IGCC
    RainRecord("noaa-atlas14-vol6", "NOAA Atlas 14 Volume 6 (California)",
               "station records 1850-2010, median end year 2006", 0.25, 0.31, 0.39,
               f"NOAA Atlas 14 Vol. 6 station years; {IGCC}"),
    # source: NOAA Atlas 14 Vols 3 and 6 [ref S2132, S2137]: mean of Vol. 3 all stations (0.30), Vol. 6 statewide
    # (0.34) and a typical 54-year record ending 2004 (0.42); IGCC. Used where the volume isn't named
    RainRecord("noaa-atlas14", "NOAA Atlas 14 (volume not named)",
               "typically about 54 years ending 2004-2010", 0.24, 0.35, 0.50,
               f"NOAA Atlas 14 Vols 3 and 6 station years; {IGCC}"),
    # source: Illinois State Water Survey Bulletin 75 (2020) is trend-adjusted to represent 2017 (Bulletin 76
    # abstract, https://www.ideals.illinois.edu/items/132431 [ref S2141]); central is IGCC's human-induced warming in
    # 2017 (likely 0.9-1.4) [ref S2109]; low reads the adjustment as 2008-2017, high is Berkeley Earth's 2017
    RainRecord("isws-bulletin75", "ISWS Bulletin 75 (Illinois)",
               "data 1948-2017, trend-adjusted to represent 2017", 0.92, 1.14, 1.27,
               "ISWS Bulletins 75-76; IGCC human-induced warming in 2017"),
    # source: ERA5 1991-2020 as fetched by hydroplan; IGCC 0.87, and Copernicus publishes 0.88 for ERA5's 1991-2020
    # offset (Global Climate Highlights 2025) [ref S2107]
    RainRecord("era5-1991-2020", "ERA5 reanalysis 1991-2020 (Open-Meteo archive)",
               "1991-2020", 0.79, 0.87, 0.97, f"Fixed window; {IGCC}; Copernicus GCH 2025"),
    # source: PAGASA Mactan station (from 1972) and the UP DREAM reports' 37-year RIDF record [ref S2164, S2168,
    # S2174]; window between 1972-2008 and 1980-2016; IGCC
    RainRecord("pagasa-mactan", "PAGASA Mactan RIDF (Cebu)",
               "37 years, between 1972-2008 and 1980-2016", 0.51, 0.66, 0.82,
               f"PAGASA Mactan station start; UP DREAM reports; {IGCC}"),
    # source: PAGASA Science Garden station (from 1961) [ref S2173]; the record's length isn't published, so its end
    # is taken as 2000-2017; IGCC. The weakest evidence of the set
    RainRecord("pagasa-science-garden", "PAGASA Science Garden RIDF (Metro Manila)",
               "from 1961, end year not published (2000-2017 assumed)", 0.37, 0.50, 0.66,
               f"PAGASA Science Garden station start; {IGCC}"),
    # source: UP DREAM Davao River Basin report's 26-year RIDF record [ref S2156, S2176]; years not published, window
    # taken to end 2000-2014; IGCC
    RainRecord("pagasa-davao", "PAGASA Davao RIDF",
               "26 years, ending 2000-2014 (years not published)", 0.46, 0.65, 0.87,
               f"UP DREAM Davao report; {IGCC}"),
    # source: UP DREAM Cagayan de Oro River Basin report's 26-year Lumbia RIDF record [ref S2160]; as Davao
    RainRecord("pagasa-lumbia", "PAGASA Lumbia RIDF (Cagayan de Oro)",
               "26 years, ending 2000-2014 (years not published)", 0.46, 0.65, 0.87,
               f"UP DREAM Cagayan de Oro report; {IGCC}"),
    # source: IMD Colaba 1901-2004 and Santacruz 1950-2004 (Current Science 106(5), 2014, https://www.currentscience.
    # ac.in/Volumes/106/05/0698.pdf [ref S2143]); the design value averages the two, so the baseline averages their
    # IGCC means (0.25, 0.41)
    RainRecord("imd-mumbai", "IMD Colaba and Santacruz (Mumbai)",
               "Colaba 1901-2004, Santacruz 1950-2004", 0.19, 0.33, 0.49, f"Current Science 2014 station years; {IGCC}"),
    # source: IGCC means for the 1961-1990, 1971-2000 and 1981-2010 windows [ref S2108]
    RainRecord("generic-late-20th-century", "A late-20th-century record (years not known)",
               "a 30-year window between 1961 and 2010", 0.35, 0.49, 0.68, f"{IGCC} over 1961-2010 windows"),
)}

ATLAS14 = "noaa-atlas14"  # definition: the record a NOAA Atlas 14 lookup gets when its volume isn't named
ERA5 = "era5-1991-2020"  # definition: the record of hydroplan's ERA5 fallback
GENERIC = "generic-late-20th-century"  # definition: the record assumed when the source is unknown


def record(key: str) -> RainRecord:
    """The record called ``key``; a ValueError names the known ones."""
    if key not in RECORDS:
        raise ValueError(f"unknown rainfall record {key!r}; known: {', '.join(RECORDS)}")
    return RECORDS[key]


def _read_off(stress: list[dict], uplift_pct: float, field: str) -> float | None:
    """``field`` read off the stress test at ``uplift_pct`` (linear between steps); None outside the swept range."""
    xs = [s["rain_uplift_pct"] for s in stress]
    if not xs or uplift_pct < min(xs) or uplift_pct > max(xs):
        return None
    return round(float(np.interp(uplift_pct, xs, [s[field] for s in stress])), AREA_DECIMALS)


def spread(rec: RainRecord, cases: list, duration_h: float, stress: list[dict]) -> list[dict]:
    """For each climate case: the rain uplift at the record's high, central and low baseline, and the developed land
    flooded at each, read off the rainfall stress test (rain only, present-day sea level). No extra flood runs.

    ``cases`` are :class:`~hydroplan.climate.ClimateCase` objects. A low baseline gives the largest uplift.
    """
    rows = []
    for c in cases:
        if c.gwl_c is None:
            continue
        up = {k: round(c.rain_uplift_pct(duration_h, b), UPLIFT_DECIMALS)
              for k, b in (("high_baseline", rec.high_c), ("central", rec.central_c), ("low_baseline", rec.low_c))}
        rows.append({
            "case": c.name,
            "rain_uplift_pct": up,
            "developed_flooded_ha": {k: _read_off(stress, u, "developed_flooded_ha") for k, u in up.items()},
            "flooded_land_ha": {k: _read_off(stress, u, "flooded_land_ha") for k, u in up.items()},
        })
    return rows
