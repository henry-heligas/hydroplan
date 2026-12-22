"""Climate framing: global warming levels, rainfall uplift and planning cases.

Design choices follow ``reports/Climate modeling state of the art.md``:

* The hazard axis is the **global warming level** (GWL, deg C above
  1850-1900). "When" a GWL is reached lives in a separate, swappable pathway
  table, so the CMIP7 scenarios can replace the SSPs without touching the
  hazard logic.
* Rainfall uplift is **duration-dependent**, at the rates of Australian
  Rainfall and Runoff (ARR) v4.2 (2024), Book 1 Chapter 6, Tables 1.6.1 and
  1.6.5: central 15 %/degC of global warming at <= 1 h falling to 8 %/degC at
  >= 24 h. It is compounded over the warming above the **baseline dataset's
  own warming level**, which the user must state, to avoid double counting
  trends already in the baseline record.
* Results come in **three tiers**: ARR's central estimate and the lower and
  upper edges of its ~66 % *likely* range. Sea level is indexed by year and
  scenario, not GWL (see :mod:`hydroplan.sealevel`).

Every built-in number carries a label: its source, or that it is a definition
or an assumption. The sources, with their ids in the owner's reference library:

* [ref S2144] Australian Rainfall and Runoff v4.2, Book 1, Chapter 6, Tables
  1.6.1 and 1.6.5, https://www.arr-software.org/pdfs/ARR_190514_Book1_V4.2.pdf
* [ref S2120] IPCC AR6 WG1, Summary for Policymakers, Table SPM.1,
  https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf
* [ref S2102] Forster et al. 2026, Indicators of Global Climate Change 2025,
  ESSD 18, 3889, https://essd.copernicus.org/articles/18/3889/2026/
* [ref S2109] IGCC human-induced warming headlines, v2026.06.02,
  https://raw.githubusercontent.com/ClimateIndicator/data/v2026.06.02/data/anthropogenic_warming/Assessment-Update-2025_GMST_headlines.csv
* [ref S2107] Copernicus Climate Change Service (C3S), Global Climate
  Highlights 2025,
  https://climate.copernicus.eu/sites/default/files/custom-uploads/GCH-2025/GCH2025-full-report.pdf
"""

from __future__ import annotations

import bisect
import csv
import math
from dataclasses import dataclass

from . import sealevel

# ---------------------------------------------------------------------------
# Rainfall scaling
# ---------------------------------------------------------------------------

# source: Australian Rainfall and Runoff (ARR) v4.2 (2024), Book 1, Chapter 6, rates of change per degC of
# global warming: Table 1.6.1 for <= 1 h and >= 24 h, Table 1.6.5 for the durations between [ref S2144],
# https://www.arr-software.org/pdfs/ARR_190514_Book1_V4.2.pdf
# definition: one row per duration, (duration h, lower, central, upper), rates as fractions per degC (ARR's %/degC / 100);
# central is ARR's central (median) estimate, lower and upper are the edges of its ~66 % likely range. The 1 h row
# stands for every duration <= 1 h, the 24 h row for every duration >= 24 h.
ARR_RATES: tuple[tuple[float, float, float, float], ...] = (
    (1, 0.07, 0.15, 0.28),  # source: ARR v4.2 Book 1 Table 1.6.1, <= 1 h: 15, likely 7-28 %/degC [ref S2144]
    (1.5, 0.061, 0.137, 0.256),  # source: ARR v4.2 Book 1 Table 1.6.5, 1.5 h: 13.7 (6.1-25.6) %/degC [ref S2144]
    (2, 0.055, 0.128, 0.24),  # source: ARR v4.2 Book 1 Table 1.6.5, 2 h: 12.8 (5.5-24.0) %/degC [ref S2144]
    (3, 0.047, 0.118, 0.22),  # source: ARR v4.2 Book 1 Table 1.6.5, 3 h: 11.8 (4.7-22.0) %/degC [ref S2144]
    (4.5, 0.04, 0.108, 0.203),  # source: ARR v4.2 Book 1 Table 1.6.5, 4.5 h: 10.8 (4.0-20.3) %/degC [ref S2144]
    (6, 0.036, 0.102, 0.192),  # source: ARR v4.2 Book 1 Table 1.6.5, 6 h: 10.2 (3.6-19.2) %/degC [ref S2144]
    (9, 0.031, 0.095, 0.178),  # source: ARR v4.2 Book 1 Table 1.6.5, 9 h: 9.5 (3.1-17.8) %/degC [ref S2144]
    (12, 0.027, 0.09, 0.169),  # source: ARR v4.2 Book 1 Table 1.6.5, 12 h: 9.0 (2.7-16.9) %/degC [ref S2144]
    (18, 0.023, 0.084, 0.157),  # source: ARR v4.2 Book 1 Table 1.6.5, 18 h: 8.4 (2.3-15.7) %/degC [ref S2144]
    (24, 0.02, 0.08, 0.15),  # source: ARR v4.2 Book 1 Table 1.6.1, >= 24 h: 8, likely 2-15 %/degC [ref S2144]
)


@dataclass(frozen=True)
class RainfallScaling:
    """Fractional increase in design rainfall per degC of global warming, by storm duration.

    ``points`` are (duration h, rate) rows sorted by duration. At a tabulated
    duration the rate is the tabulated value; between rows it is interpolated
    linearly in log(duration). Below the first row the first row's rate
    applies, and above the last row the last row's.
    """

    name: str
    points: tuple[tuple[float, float], ...]
    provenance: str

    def rate(self, duration_h: float) -> float:
        if duration_h <= 0:
            raise ValueError("duration must be positive")
        pts = self.points
        if duration_h <= pts[0][0]:
            return pts[0][1]
        if duration_h >= pts[-1][0]:
            return pts[-1][1]
        i = bisect.bisect_left([d for d, _ in pts], duration_h)
        d1, r1 = pts[i]
        if duration_h == d1:
            return r1
        d0, r0 = pts[i - 1]
        # assumption: between ARR's table rows the rate is interpolated linearly in log(duration); ARR publishes rows only
        f = (math.log(duration_h) - math.log(d0)) / (math.log(d1) - math.log(d0))
        return r0 + f * (r1 - r0)

    def multiplier(self, duration_h: float, delta_gwl_c: float) -> float:
        """Compounded uplift ``(1 + rate) ** delta_gwl``, the form of ARR's worked examples (300 mm x 1.08^2.4 = 361 mm)."""
        return (1.0 + self.rate(duration_h)) ** delta_gwl_c


_ARR_DURATIONS, _ARR_LOWER, _ARR_CENTRAL, _ARR_UPPER = zip(*ARR_RATES)
_ARR_CITE = ("Australian Rainfall and Runoff v4.2 (2024), Book 1 Ch. 6, Table 1.6.1 (<= 1 h and >= 24 h) and "
             "Table 1.6.5 (between) [ref S2144]; per °C of global warming, compounded; log-duration interpolation "
             "between table rows is a hydroplan assumption")

RAIN_TIERS: dict[str, RainfallScaling] = {
    "lower": RainfallScaling(
        "lower", tuple(zip(_ARR_DURATIONS, _ARR_LOWER)),
        f"Lower edge of ARR's ~66 % likely range, 7 %/°C at <= 1 h to 2 %/°C at >= 24 h: {_ARR_CITE}",
    ),
    "central": RainfallScaling(
        "central", tuple(zip(_ARR_DURATIONS, _ARR_CENTRAL)),
        f"ARR's central (median) estimate, 15 %/°C at <= 1 h to 8 %/°C at >= 24 h: {_ARR_CITE}",
    ),
    "upper": RainfallScaling(
        "upper", tuple(zip(_ARR_DURATIONS, _ARR_UPPER)),
        f"Upper edge of ARR's ~66 % likely range, 28 %/°C at <= 1 h to 15 %/°C at >= 24 h: {_ARR_CITE}",
    ),
}

# ---------------------------------------------------------------------------
# Warming pathways: "when" lookup, kept separate from the hazard axis
# ---------------------------------------------------------------------------

# source: long-term (human-induced) warming in 2025, degC above 1850-1900, the central of three published estimates:
# low 1.37 (IGCC human-induced warming, SR1.5 definition: Forster et al. 2026, Indicators of Global Climate Change 2025,
# ESSD 18, 3889, https://essd.copernicus.org/articles/18/3889/2026/ [ref S2102]; IGCC headlines file [ref S2109]);
# central 1.38 (IGCC headlines file, unmarked row [ref S2109]; C3S Global Climate Highlights 2025, five-year mean and
# # LOESS estimates [ref S2107]); high 1.41 (C3S Global Trend Monitor, December 2025 estimate [ref S2107]). It is not one
# year's observed temperature, which carries year-to-year noise.
CURRENT_GWL = (2025, 1.38)
MAX_EXTRAPOLATION_YEARS = 10  # assumption: a pathway runs on past its last point by at most 10 years (e.g. 2090 -> 2100)
# source: IPCC AR6 WG1 Table SPM.1's periods 2021-2040, 2041-2060 and 2081-2100 [ref S2120]; assumption: each 20-year
# mean is placed at about its middle year (AR6 reports period means, not years)
AR6_PERIOD_YEARS = (2030, 2050, 2090)


@dataclass(frozen=True)
class Pathway:
    name: str
    points: tuple[tuple[int, float], ...]  # (year, GWL) sorted by year
    provenance: str

    def gwl_at(self, year: int) -> float:
        pts = self.points
        if year < pts[0][0]:
            raise ValueError(f"{self.name}: no GWL before {pts[0][0]}")
        for (y0, g0), (y1, g1) in zip(pts, pts[1:]):
            if y0 <= year <= y1:
                return g0 + (g1 - g0) * (year - y0) / (y1 - y0)
        # Extrapolate the last segment by at most MAX_EXTRAPOLATION_YEARS (e.g. 2090 -> 2100)
        (y0, g0), (y1, g1) = pts[-2], pts[-1]
        if year <= y1 + MAX_EXTRAPOLATION_YEARS:
            return g1 + (g1 - g0) * (year - y1) / (y1 - y0)
        raise ValueError(f"{self.name}: no GWL after {y1 + MAX_EXTRAPOLATION_YEARS}")

    def crossing_year(self, gwl: float) -> int | None:
        """First year the pathway reaches ``gwl``, or None if it never does."""
        for year in range(self.points[0][0], self.points[-1][0] + MAX_EXTRAPOLATION_YEARS + 1):
            if self.gwl_at(year) >= gwl:
                return year
        return None


def _ar6(name: str, near: float, mid: float, long: float) -> Pathway:
    near_year, mid_year, long_year = AR6_PERIOD_YEARS
    return Pathway(
        name,
        (CURRENT_GWL, (near_year, near), (mid_year, mid), (long_year, long)),
        "IPCC AR6 WG1 Table SPM.1 best estimates for 2021-2040, 2041-2060 and 2081-2100 [ref S2120]; "
        f"{CURRENT_GWL[0]} anchored to long-term warming of {CURRENT_GWL[1]:g} °C (IGCC; C3S)",
    )


# source: IPCC AR6 WG1 Summary for Policymakers, Table SPM.1, best estimates for 2021-2040, 2041-2060 and 2081-2100,
# degC above 1850-1900 [ref S2120], https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf
PATHWAYS: dict[str, Pathway] = {
    p.name: p
    for p in [
        _ar6("ssp119", 1.5, 1.6, 1.4),  # source: Table SPM.1 row SSP1-1.9 [ref S2120]
        _ar6("ssp126", 1.5, 1.7, 1.8),  # source: Table SPM.1 row SSP1-2.6 [ref S2120]
        _ar6("ssp245", 1.5, 2.0, 2.7),  # source: Table SPM.1 row SSP2-4.5 [ref S2120]
        _ar6("ssp370", 1.5, 2.1, 3.6),  # source: Table SPM.1 row SSP3-7.0 [ref S2120]
        _ar6("ssp585", 1.6, 2.4, 4.4),  # source: Table SPM.1 row SSP5-8.5 [ref S2120]
    ]
}


def load_pathways(path: str) -> dict[str, Pathway]:
    """Load pathways from CSV with columns ``pathway,year,gwl_c``.

    Use this to swap in CMIP7 ScenarioMIP pathways (H, M, ML, L, VL...) or
    local assessments without code changes.
    """
    rows: dict[str, list[tuple[int, float]]] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.setdefault(r["pathway"], []).append((int(r["year"]), float(r["gwl_c"])))
    return {
        name: Pathway(name, tuple(sorted(pts)), f"user file {path}")
        for name, pts in rows.items() if len(pts) >= 2
    }


# ---------------------------------------------------------------------------
# Planning cases
# ---------------------------------------------------------------------------

PERCENT = 100.0  # definition: percent per unit fraction
SLR_DECIMALS = 3  # definition: sea levels are given to the millimetre (3 decimals of a metre)
# assumption: the central (stormwater design) case's year, for pipes and inlets of 25-50 yr life; the climate report
# proposes 2050-2075 for them, as its own inference (reports/Climate modeling state of the art.md)
CENTRAL_CASE_YEAR = 2050
# assumption: the upper (flood zoning) case's year, for trunk drainage and zoning of 50-100 yr life; the climate report
# proposes 2075-2100 for trunk drainage, as its own inference
UPPER_CASE_YEAR = 2100
# source: the high-end storyline's warming, SSP5-8.5's best estimate for 2081-2100, degC above 1850-1900 (very likely
# 3.3-5.7): IPCC AR6 WG1 Summary for Policymakers, Table SPM.1 [ref S2120],
# https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf
HIGHEND_GWL_C = 4.4
# source: the year the high-end storyline reads its sea level, 2100, the last year of AR6 WG1 Chapter 9 Table 9.9 used
# here, where the SSP5-8.5 low-confidence 83rd percentile (the ar6:llhi curve) is 1.60 m [ref S2127]
HIGHEND_YEAR = 2100
CUSTOM_CASE_FIELDS = 4  # definition: a custom case spec has four fields, name:gwl_c:tier:slr_m


@dataclass(frozen=True)
class ClimateCase:
    """One combination of rainfall (by GWL and tier) and sea level (by year).

    ``gwl_c=None`` means "the baseline record's own climate" (no uplift).
    """

    name: str
    label: str
    gwl_c: float | None = None
    rain_tier: str = "central"
    slr_m: float = 0.0
    year: int | None = None
    provenance: str = ""

    def rain_multiplier(self, duration_h: float, baseline_gwl_c: float) -> float:
        if self.gwl_c is None:
            return 1.0
        return RAIN_TIERS[self.rain_tier].multiplier(duration_h, self.gwl_c - baseline_gwl_c)

    def rain_uplift_pct(self, duration_h: float, baseline_gwl_c: float) -> float:
        return (self.rain_multiplier(duration_h, baseline_gwl_c) - 1.0) * PERCENT


def case_from_pathway(
    name: str, label: str, pathway: str, year: int, rain_tier: str,
    slr_curve: str, pathways: dict[str, Pathway] | None = None,
    curves: dict[str, sealevel.SeaLevelCurve] | None = None,
) -> ClimateCase:
    pw = (pathways or PATHWAYS)[pathway]
    curve = (curves or sealevel.CURVES)[slr_curve]
    return ClimateCase(
        name, label, round(pw.gwl_at(year), 2), rain_tier, round(curve.at(year), SLR_DECIMALS), year,
        f"GWL from pathway {pathway} in {year}; rain tier {rain_tier}; sea level {slr_curve}",
    )


def default_cases(
    pathways: dict[str, Pathway] | None = None,
    curves: dict[str, sealevel.SeaLevelCurve] | None = None,
    slr_central: str = "ar6:ssp245:p50",
    slr_upper: str = "ar6:ssp585:p83",
    slr_highend: str = sealevel.LLHI_CURVE,
) -> dict[str, ClimateCase]:
    """Present day plus the three tiers recommended for master planning.

    * ``2050-central``: stormwater pipes/inlets (25-50 yr life) - design case
    * ``2100-upper``: trunk drainage, flood zoning (50-100 yr) - zoning case.
      SSP2-4.5 reaches ~2.9 degC by 2100, close to the preliminary CMIP7
      "Medium" pathway; the upper tiers carry the high-side risk
    * ``high-end``: critical facilities (100+ yr) - siting stress test.
      SSP5-8.5's best-estimate warming for 2081-2100 (4.4 degC, AR6 WG1 Table
      SPM.1) with AR6's low-confidence 83rd-percentile sea level (1.60 m by
      2100, AR6 WG1 Table 9.9), the upper rain tier. ARR v4.2 uses SSP5-8.5 the
      same way, "to notionally represent a plausible upper bound on the
      projected climate impacts", while noting that it "is not consistent with
      expected emission trends" [ref S2144]
    """
    curves = curves or sealevel.CURVES
    highend_slr = round(curves[slr_highend].at(HIGHEND_YEAR), SLR_DECIMALS)
    highend_sea = (f"AR6's low-confidence 83rd-percentile sea level ({highend_slr:.2f} m by {HIGHEND_YEAR})"
                   if slr_highend == sealevel.LLHI_CURVE else f"sea level {slr_highend} ({highend_slr:g} m by {HIGHEND_YEAR})")
    cases = [
        ClimateCase("present", "Present day (baseline record)", None, "central", 0.0, None,
                    "Baseline design rainfall and present-day water levels"),
        case_from_pathway("2050-central", "2050 central (SSP2-4.5)", "ssp245", CENTRAL_CASE_YEAR,
                          "central", slr_central, pathways, curves),
        case_from_pathway("2100-upper", "2100 upper (SSP2-4.5 warming, upper rain and sea level)",
                          "ssp245", UPPER_CASE_YEAR, "upper", slr_upper, pathways, curves),
        ClimateCase("high-end", f"High-end: SSP5-8.5 end-of-century warming ({HIGHEND_GWL_C:g} °C) with {highend_sea}",
                    HIGHEND_GWL_C, "upper", highend_slr, HIGHEND_YEAR,
                    f"Stress-test storyline: GWL {HIGHEND_GWL_C:g} °C, SSP5-8.5's best estimate for 2081-2100 "
                    f"(IPCC AR6 WG1 Table SPM.1 [ref S2120]); upper rain tier; sea level {slr_highend} in {HIGHEND_YEAR}"),
    ]
    return {c.name: c for c in cases}


def parse_case(spec: str, cases: dict[str, ClimateCase]) -> ClimateCase:
    """Resolve a case name, or a custom spec ``name:gwl_c:tier:slr_m``."""
    if spec in cases:
        return cases[spec]
    parts = spec.split(":")
    if len(parts) == CUSTOM_CASE_FIELDS:
        name, gwl, tier, slr = parts
        if tier not in RAIN_TIERS:
            raise ValueError(f"rain tier must be one of {sorted(RAIN_TIERS)}")
        return ClimateCase(name, f"Custom: {name} (+{gwl} degC, {tier}, SLR {slr} m)",
                           float(gwl), tier, float(slr), None, "user-defined case")
    raise ValueError(f"unknown case {spec!r}; use one of {sorted(cases)} or name:gwl_c:tier:slr_m")


# ---------------------------------------------------------------------------
# Climate-model ensembles: one warming pathway per model and scenario
# ---------------------------------------------------------------------------
#
# Hazard stays indexed by GWL. What differs between climate models is how fast
# they warm, so each model/scenario pair gets its own pathway (GWL by year), and
# a target year then gives one GWL, hence one rainfall uplift, per member. Sea
# level comes from the scenario's curve and is the same for every model.
# Regional rainfall responses that differ between models (e.g. Caribbean
# drying) are not represented: the rainfall rate tiers carry that uncertainty.

ENSEMBLE_GWL_DECIMALS = 3  # definition: ensemble members' warming levels are given to 0.001 degC
PERCENTILE_SCALE = 100  # definition: percentiles run from 0 to 100
TIMING_PERCENTILES = (10, 50, 90)  # definition: the percentiles of gwl_timing's p10, median and p90 fields


@dataclass(frozen=True)
class EnsembleMember:
    model: str
    scenario: str
    year: int
    gwl_c: float
    slr_m: float


def load_model_pathways(path: str) -> dict[tuple[str, str], Pathway]:
    """Per-model pathways from CSV with columns ``model,scenario,year,gwl_c``.

    Rows can be a GWL time series or GWL crossing years (e.g. from
    ``tools/cmip6_warming_levels.py``); each (model, scenario) needs two or more.
    """
    rows: dict[tuple[str, str], list[tuple[int, float]]] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.setdefault((r["model"], r["scenario"]), []).append((int(r["year"]), float(r["gwl_c"])))
    return {
        key: Pathway(f"{key[0]} {key[1]}", tuple(sorted(pts)), f"user file {path}")
        for key, pts in rows.items() if len(pts) >= 2
    }


def ensemble_members(
    model_pathways: dict[tuple[str, str], Pathway],
    years: list[int],
    scenarios: list[str] | None = None,
    curves: dict[str, sealevel.SeaLevelCurve] | None = None,
    slr_curve: str = "ar6:{scenario}:p50",
) -> tuple[list[EnsembleMember], list[str]]:
    """Members for each model x scenario x year, plus notes on combinations that were skipped.

    A combination is skipped when the year lies outside the model's pathway
    (e.g. the model never reaches the next warming level in the data) or the
    scenario has no sea-level curve.
    """
    curves = curves or sealevel.CURVES
    members, skipped = [], []
    for (model, scn), pw in sorted(model_pathways.items()):
        if scenarios and scn not in scenarios:
            continue
        curve = curves.get(slr_curve.format(scenario=scn))
        if curve is None:
            skipped.append(f"{model} {scn}: no sea-level curve {slr_curve.format(scenario=scn)!r}")
            continue
        for y in years:
            try:
                g = pw.gwl_at(y)
            except ValueError:
                skipped.append(f"{model} {scn} {y}: outside the model's pathway")
                continue
            members.append(EnsembleMember(model, scn, y, round(g, ENSEMBLE_GWL_DECIMALS), round(curve.at(y), SLR_DECIMALS)))
    return members, skipped


def first_reached(pw: Pathway, gwl: float) -> int | None:
    """First year the pathway's points reach ``gwl``, interpolating between points but never extrapolating.

    None means "not within the data" (for crossing-year data: not by the last central year, usually 2090).
    """
    pts = pw.points
    if pts[0][1] >= gwl:
        return pts[0][0]
    for (y0, g0), (y1, g1) in zip(pts, pts[1:]):
        if g0 < gwl <= g1:
            return round(y0 + (gwl - g0) / (g1 - g0) * (y1 - y0))
    return None


def gwl_timing(
    model_pathways: dict[tuple[str, str], Pathway],
    levels: dict[str, float],
    scenarios: list[str] | None = None,
) -> list[dict]:
    """When each model reaches each named warming level, by scenario.

    Models that don't reach a level within their data count as later than every
    year that is reached, so percentiles stay unbiased; a percentile that falls
    among them is reported as None ("after the data").
    """
    out = []
    by_scn: dict[str, list[Pathway]] = {}
    for (_, scn), pw in sorted(model_pathways.items()):
        if not scenarios or scn in scenarios:
            by_scn.setdefault(scn, []).append(pw)
    last = max(pw.points[-1][0] for pws in by_scn.values() for pw in pws) if by_scn else None
    low, mid, high = TIMING_PERCENTILES
    for name, gwl in levels.items():
        for scn, pws in sorted(by_scn.items()):
            years = sorted((y for y in (first_reached(pw, gwl) for pw in pws)), key=lambda y: (y is None, y or 0))
            reached = [y for y in years if y is not None]

            def pct(q: float, years=years):
                y = years[min(len(years) - 1, int(round(q / PERCENTILE_SCALE * (len(years) - 1))))]
                return y

            out.append({"case": name, "gwl_c": gwl, "scenario": scn, "models": len(pws), "reached": len(reached),
                        "data_until": last, "earliest": reached[0] if reached else None,
                        "p10": pct(low), "median": pct(mid), "p90": pct(high)})
    return out


def screen_models(
    model_pathways: dict[tuple[str, str], Pathway], tolerance_c: float, year: int = CURRENT_GWL[0],
    observed_c: float = CURRENT_GWL[1],
) -> tuple[dict[tuple[str, str], Pathway], list[str]]:
    """Drop models whose warming in ``year`` is more than ``tolerance_c`` from ``observed_c``.

    ``observed_c`` defaults to the present long-term (human-induced) warming
    level, :data:`CURRENT_GWL`, not one year's observed temperature. A simple
    observational screen for "hot" (and cold) models. A model is judged
    on the mean of its scenarios' warming in ``year`` (they share the historical
    run, so they differ little), so the result doesn't depend on which scenarios
    are later selected: screen the full set first. Returns the kept pathways and
    the dropped model names.
    """
    values: dict[str, list[float]] = {}
    for (model, _), pw in sorted(model_pathways.items()):
        try:
            values.setdefault(model, []).append(pw.gwl_at(year))
        except ValueError:
            continue
    dropped = sorted(m for m, v in values.items() if abs(sum(v) / len(v) - observed_c) > tolerance_c)
    return {k: v for k, v in model_pathways.items() if k[0] not in dropped}, dropped
