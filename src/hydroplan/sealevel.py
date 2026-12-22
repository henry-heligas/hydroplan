"""Sea-level-rise curves indexed by year and scenario.

Sea level is committed and path-dependent, so unlike rainfall it is *not*
indexed by global warming level. Built-in curves are AR6 global means (IPCC
AR6 WG1 Chapter 9, Table 9.9 [ref S2127],
https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter09.pdf).
For real sites load **regional, vertical-land-motion-inclusive** values (NOAA
2022 Interagency scenarios via the NASA Sea Level Projection Tool, or AR6
regional projections) with :func:`load_curves`.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass


@dataclass(frozen=True)
class SeaLevelCurve:
    name: str
    points: tuple[tuple[int, float], ...]  # (year, metres above reference)
    provenance: str

    def at(self, year: int) -> float:
        """The value at a point exactly; between points, linear in year."""
        pts = self.points
        if not pts[0][0] <= year <= pts[-1][0]:
            raise ValueError(f"{self.name}: year {year} outside {pts[0][0]}-{pts[-1][0]}")
        for y, v in pts:
            if y == year:
                return v
        for (y0, v0), (y1, v1) in zip(pts, pts[1:]):
            if y0 < year < y1:
                return v0 + (v1 - v0) * (year - y0) / (y1 - y0)
        return pts[-1][1]


_AR6_CITE = "IPCC AR6 WG1 Chapter 9, Table 9.9, global mean sea-level rise relative to 1995-2014 [ref S2127]"
_SSP_NAMES = {"ssp119": "SSP1-1.9", "ssp126": "SSP1-2.6", "ssp245": "SSP2-4.5", "ssp370": "SSP3-7.0", "ssp585": "SSP5-8.5"}
# The percentiles stored for each year, in order, and what Table 9.9 calls them ("Median values (likely ranges)")
AR6_PERCENTILES = {
    "p17": "17th percentile (lower edge of the likely range)",
    "p50": "median",
    "p83": "83rd percentile (upper edge of the likely range)",
}

# source: IPCC AR6 WG1 Chapter 9 (Ocean, Cryosphere and Sea Level Change), Table 9.9, "Total" rows: global mean
# sea-level rise in metres relative to 1995-2014, median and likely range [ref S2127],
# https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter09.pdf
# definition: scenario -> {year: (p17, p50, p83)}; a likely range is the 17th-83rd percentile
_AR6 = {
    "ssp119": {
        2030: (0.08, 0.09, 0.12),  # source: Table 9.9, Total (2030), SSP1-1.9: 0.09 (0.08-0.12) [ref S2127]
        2050: (0.15, 0.18, 0.23),  # source: Table 9.9, Total (2050), SSP1-1.9: 0.18 (0.15-0.23) [ref S2127]
        2090: (0.26, 0.35, 0.49),  # source: Table 9.9, Total (2090), SSP1-1.9: 0.35 (0.26-0.49) [ref S2127]
        2100: (0.28, 0.38, 0.55),  # source: Table 9.9, Total (2100), SSP1-1.9: 0.38 (0.28-0.55) [ref S2127]
    },
    "ssp126": {
        2030: (0.08, 0.09, 0.12),  # source: Table 9.9, Total (2030), SSP1-2.6: 0.09 (0.08-0.12) [ref S2127]
        2050: (0.16, 0.19, 0.25),  # source: Table 9.9, Total (2050), SSP1-2.6: 0.19 (0.16-0.25) [ref S2127]
        2090: (0.30, 0.39, 0.54),  # source: Table 9.9, Total (2090), SSP1-2.6: 0.39 (0.30-0.54) [ref S2127]
        2100: (0.32, 0.44, 0.62),  # source: Table 9.9, Total (2100), SSP1-2.6: 0.44 (0.32-0.62) [ref S2127]
    },
    "ssp245": {
        2030: (0.08, 0.09, 0.12),  # source: Table 9.9, Total (2030), SSP2-4.5: 0.09 (0.08-0.12) [ref S2127]
        2050: (0.17, 0.20, 0.26),  # source: Table 9.9, Total (2050), SSP2-4.5: 0.20 (0.17-0.26) [ref S2127]
        2090: (0.38, 0.48, 0.65),  # source: Table 9.9, Total (2090), SSP2-4.5: 0.48 (0.38-0.65) [ref S2127]
        2100: (0.44, 0.56, 0.76),  # source: Table 9.9, Total (2100), SSP2-4.5: 0.56 (0.44-0.76) [ref S2127]
    },
    "ssp370": {
        2030: (0.08, 0.10, 0.12),  # source: Table 9.9, Total (2030), SSP3-7.0: 0.10 (0.08-0.12) [ref S2127]
        2050: (0.18, 0.22, 0.27),  # source: Table 9.9, Total (2050), SSP3-7.0: 0.22 (0.18-0.27) [ref S2127]
        2090: (0.46, 0.56, 0.74),  # source: Table 9.9, Total (2090), SSP3-7.0: 0.56 (0.46-0.74) [ref S2127]
        2100: (0.55, 0.68, 0.90),  # source: Table 9.9, Total (2100), SSP3-7.0: 0.68 (0.55-0.90) [ref S2127]
    },
    "ssp585": {
        2030: (0.09, 0.10, 0.12),  # source: Table 9.9, Total (2030), SSP5-8.5: 0.10 (0.09-0.12) [ref S2127]
        2050: (0.20, 0.23, 0.29),  # source: Table 9.9, Total (2050), SSP5-8.5: 0.23 (0.20-0.29) [ref S2127]
        2090: (0.52, 0.63, 0.83),  # source: Table 9.9, Total (2090), SSP5-8.5: 0.63 (0.52-0.83) [ref S2127]
        2100: (0.63, 0.77, 1.01),  # source: Table 9.9, Total (2100), SSP5-8.5: 0.77 (0.63-1.01) [ref S2127]
    },
}
# source: the same table's last column, "SSP5-8.5 low confidence": median and 17th-83rd percentile of a p-box that
# includes SEJ- and MICI-based projections, which Table 9.9 says is not an assessed likely range [ref S2127]
# definition: {year: (p17, p50, p83)}
_AR6_SSP585_LOW_CONFIDENCE = {
    2030: (0.09, 0.10, 0.15),  # source: Table 9.9, Total (2030), SSP5-8.5 low confidence: 0.10 (0.09-0.15) [ref S2127]
    2050: (0.20, 0.24, 0.40),  # source: Table 9.9, Total (2050), SSP5-8.5 low confidence: 0.24 (0.20-0.40) [ref S2127]
    2090: (0.52, 0.71, 1.30),  # source: Table 9.9, Total (2090), SSP5-8.5 low confidence: 0.71 (0.52-1.30) [ref S2127]
    2100: (0.63, 0.88, 1.60),  # source: Table 9.9, Total (2100), SSP5-8.5 low confidence: 0.88 (0.63-1.60) [ref S2127]
}
# source: AR6 sea level is relative to 1995-2014 (Table 9.9 [ref S2127]); the curves start from zero at 2005, the middle
# of that period
AR6_ZERO_YEAR = 2005
# The low-likelihood, high-impact curve. Its key is kept because study plan files store it.
LLHI_CURVE = "ar6:llhi"


def _curve(name: str, by_year: dict[int, float], provenance: str) -> SeaLevelCurve:
    """Piecewise linear from 0 at AR6_ZERO_YEAR through the published years."""
    return SeaLevelCurve(name, ((AR6_ZERO_YEAR, 0.0), *sorted(by_year.items())), provenance)


def _builtin() -> dict[str, SeaLevelCurve]:
    curves: dict[str, SeaLevelCurve] = {}
    for scn, rows in _AR6.items():
        for i, (pct, meaning) in enumerate(AR6_PERCENTILES.items()):
            key = f"ar6:{scn}:{pct}"
            curves[key] = _curve(key, {y: v[i] for y, v in rows.items()},
                                 f"{_AR6_CITE}: {_SSP_NAMES[scn]} {meaning}; 0 at {AR6_ZERO_YEAR}, linear between years")
    lc = _AR6_SSP585_LOW_CONFIDENCE
    p50, p83 = list(AR6_PERCENTILES).index("p50"), list(AR6_PERCENTILES).index("p83")
    curves["ar6:ssp585lc:p50"] = _curve(
        "ar6:ssp585lc:p50", {y: v[p50] for y, v in lc.items()},
        f"{_AR6_CITE}: SSP5-8.5 low-confidence median (projections including low-confidence ice-sheet processes); "
        f"0 at {AR6_ZERO_YEAR}, linear between years",
    )
    curves[LLHI_CURVE] = _curve(
        LLHI_CURVE, {y: v[p83] for y, v in lc.items()},
        f"Low-likelihood, high-impact sea level: the 83rd percentile of the SSP5-8.5 low-confidence projections, "
        f"{_AR6_CITE}, the dashed curve of Figure SPM.8 (IPCC AR6 WG1 Summary for Policymakers [ref S2120]), "
        f"which 'does not constitute part of a likely range'; 0 at {AR6_ZERO_YEAR}, linear between years",
    )
    return curves


CURVES: dict[str, SeaLevelCurve] = _builtin()


def load_curves(path: str, prefix: str = "user") -> dict[str, SeaLevelCurve]:
    """Load curves from CSV with columns ``scenario,year,slr_m``.

    Curves are named ``{prefix}:{scenario}``. Values should be relative to the
    same datum as the coastal water level given to the analysis.
    """
    rows: dict[str, list[tuple[int, float]]] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.setdefault(r["scenario"], []).append((int(r["year"]), float(r["slr_m"])))
    return {
        f"{prefix}:{name}": SeaLevelCurve(f"{prefix}:{name}", tuple(sorted(pts)), f"user file {path}")
        for name, pts in rows.items() if len(pts) >= 2
    }
