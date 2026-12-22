"""Event runoff with the NRCS (SCS) Curve Number method.

Land cover uses a compact internal class scheme; NLCD codes can be mapped to
it with :func:`reclassify_nlcd`. Soils are NRCS hydrologic soil groups coded
1-4 (A-D).

Curve numbers are TR-55's, built on an initial abstraction Ia = 0.2 S. The
alternative ratio Ia = 0.05 S (Hawkins et al. 2002) is valid only with curve
numbers converted by their equation 9, which :func:`scs_runoff_depth` applies
itself (:func:`cn_for_ia_ratio`). No published conversion exists for any other
ratio, so any other ratio is refused. See docs/method-sensitivity.md.
"""

from __future__ import annotations

import math

import numpy as np

# TR-55 = NRCS, Urban Hydrology for Small Watersheds, Technical Release 55, 2nd ed. (June 1986),
# https://ponce.sdsu.edu/tr55.pdf [ref S2117]
# Internal land-cover classes: code -> (name, impervious fraction, CN for HSG A, B, C, D)
# source: CNs from TR-55 Tables 2-2a to 2-2c (good hydrologic condition where applicable) [ref S2117]; each row's
# impervious fraction is labelled on its line. runoff uses only the CNs; the impervious fractions feed the
# basin imperviousness report (pipeline._basin_table).
LANDCOVER: dict[int, tuple[str, float, tuple[int, int, int, int]]] = {
    1: ("Open water", 0.00, (100, 100, 100, 100)),
    # source: TR-55 Table 2-2a, commercial and business, 85% average impervious, CNs 89/92/94/95 [ref S2117]
    2: ("Developed, high intensity", 0.85, (89, 92, 94, 95)),
    # source: TR-55 Table 2-2a, residential 1/8 acre or less (town houses), 65% impervious, CNs 77/85/90/92 [ref S2117]
    3: ("Developed, medium intensity", 0.65, (77, 85, 90, 92)),
    # source: TR-55 Table 2-2a, residential 1/3 acre, 30% average impervious, CNs 57/72/81/86 [ref S2117]
    4: ("Developed, low intensity", 0.30, (57, 72, 81, 86)),
    # assumption: 10% impervious (no source), the middle of NLCD class 21's under-20% range [ref S2161]; the CNs are
    # TR-55's open space in good condition, which TR-55 treats as pervious [ref S2117]
    5: ("Developed, open space", 0.10, (39, 61, 74, 80)),
    6: ("Forest", 0.00, (30, 55, 70, 77)),
    7: ("Grassland / meadow", 0.00, (30, 58, 71, 78)),
    8: ("Agriculture", 0.00, (67, 78, 85, 89)),
    # assumption: wetland as CN 98, which is TR-55 Table 2-2a's value for paved parking lots, roofs and driveways;
    # TR-55 has no wetland row [ref S2117]
    9: ("Wetland", 0.00, (98, 98, 98, 98)),
    # assumption: 5% impervious on barren land (no source); CNs are TR-55's newly graded areas [ref S2117]
    10: ("Barren", 0.05, (77, 86, 91, 94)),
}

# definition: NLCD land-cover codes (keys, from the NLCD legend) -> this module's LANDCOVER classes (values)
# assumption: which LANDCOVER class each NLCD class joins where the two schemes differ
NLCD_TO_CLASS = {
    11: 1, 12: 1,
    21: 5, 22: 4, 23: 3, 24: 2,
    31: 10,
    41: 6, 42: 6, 43: 6,
    51: 7, 52: 7, 71: 7, 72: 7, 73: 7, 74: 7,
    81: 8, 82: 8,
    90: 9, 95: 9,
}

# Soil group where soils are unknown (AnalysisConfig.default_hsg).
# source: group C is the most common hydrologic soil group, 57.4% of the mapped global area, in HYSOGs250m: Ross et al.
# (2018), Scientific Data (https://pmc.ncbi.nlm.nih.gov/articles/PMC5952866/) [ref S2133]; dataset at ORNL DAAC
# (https://daac.ornl.gov/SOILS/guides/Global_Hydrologic_Soil_Group.html) [ref S2135]
# assumption: the most common group stands in where soils are unknown; no agency rule sets a default (NRCS NEH 630
# Chapter 7 says to observe the soil in the field, https://directives.nrcs.usda.gov/sites/default/files2/1712930597/11905.pdf
# [ref S2122])
DEFAULT_HSG = 3
# assumption: low case, group B (lower runoff); no published guidance brackets an unknown soil group
DEFAULT_HSG_LOW = 2
# assumption: high case, group D (higher runoff); no published guidance brackets an unknown soil group
DEFAULT_HSG_HIGH = 4
HSG_MAX = 4  # definition: hydrologic soil groups are coded 1-4 for A-D (module docstring)

# source: Ia = 0.2 S, NRCS TR-55 (1986) equation 2-2 [ref S2117], and NRCS NEH 630 Chapter 10 (July 2004), equation
# 10-10 (https://directives.nrcs.usda.gov/sites/default/files2/1712930608/7300.pdf) [ref S2121]; both say their curve
# numbers were built on this ratio
DEFAULT_IA_RATIO = 0.2
# source: Ia = 0.05 S, Hawkins, Jiang, Woodward, Hjelmfelt and Van Mullem (2002 conference manuscript), Runoff curve
# number method: examination of the initial abstraction ratio (https://ponce.sdsu.edu/hawkins_initial_abstraction.pdf)
# [ref S2152]: median fitted ratio near 0.05 over 307 watersheds and plots, valid only with converted curve numbers
HAWKINS_IA_RATIO = 0.05
# source: Hawkins et al. (2002) equation 9, CN0.05 = 100 / (1.879 * (100 / CN0.20 - 1) ** 1.15 + 1), its factor [ref S2152]
HAWKINS_CN_FACTOR = 1.879
# source: Hawkins et al. (2002) equation 9 (above): the exponent, from S0.05 = 1.33 S0.20^1.15 (equation 8) [ref S2152]
HAWKINS_CN_EXPONENT = 1.15
# definition: the CN method's potential retention in mm, S = 25400 / CN - 254 (scs_runoff_depth's docstring), which is
# 1000 / CN - 10 inches at 25.4 mm per inch
RETENTION_SCALE_MM = 25400.0
RETENTION_OFFSET_MM = 254.0  # definition: the 254 in S = 25400 / CN - 254 (mm), 10 inches at 25.4 mm per inch
CN_MAX = 100  # definition: the top of the curve-number scale, where S = 0 and all rain runs off


def reclassify_nlcd(nlcd: np.ndarray) -> np.ndarray:
    out = np.full(nlcd.shape, np.nan)
    for code, cls in NLCD_TO_CLASS.items():
        out[nlcd == code] = cls
    return out


def _lookup(landcover: np.ndarray, column) -> np.ndarray:
    out = np.full(landcover.shape, np.nan)
    for code, row in LANDCOVER.items():
        m = landcover == code
        if m.any():
            out[m] = column(row)
    return out


def impervious_fraction(landcover: np.ndarray) -> np.ndarray:
    return _lookup(landcover, lambda row: row[1])


def curve_number(landcover: np.ndarray, hsg: np.ndarray | None = None, default_hsg: int = DEFAULT_HSG) -> np.ndarray:
    """TR-55 curve numbers (for Ia = 0.2 S); cells with no or an invalid soil group get ``default_hsg``."""
    if not 1 <= default_hsg <= HSG_MAX:
        raise ValueError(f"default_hsg must be a hydrologic soil group 1-{HSG_MAX} (A-D), got {default_hsg!r}")
    if hsg is None:
        hsg = np.full(landcover.shape, default_hsg)
    hsg = np.where(np.isnan(hsg) | (hsg < 1) | (hsg > HSG_MAX), default_hsg, hsg).astype(int)
    cn = np.full(landcover.shape, np.nan)
    for code, (_, _, cns) in LANDCOVER.items():
        m = landcover == code
        if m.any():
            cn[m] = np.asarray(cns)[hsg[m] - 1]
    return cn


def convert_cn_to_ia_005(cn: np.ndarray) -> np.ndarray:
    """Curve numbers for Ia = 0.05 S from TR-55 curve numbers (Ia = 0.2 S).

    Hawkins et al. (2002) equation 9: CN0.05 = 100 / (1.879 * (100 / CN0.20 - 1) ** 1.15 + 1).
    CN 100 stays 100; NaN stays NaN.
    """
    cn = np.asarray(cn, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return CN_MAX / (HAWKINS_CN_FACTOR * (CN_MAX / cn - 1) ** HAWKINS_CN_EXPONENT + 1)


def cn_for_ia_ratio(cn: np.ndarray, ia_ratio: float) -> np.ndarray:
    """TR-55 curve numbers made fit for ``ia_ratio``: unchanged at 0.2, converted at 0.05.

    Any other ratio raises ValueError: TR-55 and NEH 630 say a different ratio needs a new set of curve numbers,
    and only the 0.05 set has been published (Hawkins et al. 2002).
    """
    if math.isclose(ia_ratio, DEFAULT_IA_RATIO):
        return np.asarray(cn, dtype=float)
    if math.isclose(ia_ratio, HAWKINS_IA_RATIO):
        return convert_cn_to_ia_005(cn)
    raise ValueError(f"ia_ratio must be {DEFAULT_IA_RATIO} (TR-55) or {HAWKINS_IA_RATIO} (Hawkins et al. 2002, with "
                     f"converted curve numbers); no published curve-number conversion exists for {ia_ratio!r}")


def scs_runoff_depth(precip_mm: float, cn: np.ndarray, ia_ratio: float = DEFAULT_IA_RATIO) -> np.ndarray:
    """Direct runoff depth (mm) for a storm of ``precip_mm``.

    Q = (P - Ia)^2 / (P - Ia + S), S = 25400/CN - 254, Ia = ia_ratio * S.
    ``cn`` are TR-55 curve numbers (built on Ia = 0.2 S). With ``ia_ratio=0.05`` (Hawkins et al. 2002) they are
    converted first by Hawkins et al.'s equation 9 (:func:`cn_for_ia_ratio`); any ratio other than 0.2 or 0.05
    raises ValueError.
    """
    cn = cn_for_ia_ratio(cn, ia_ratio)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = RETENTION_SCALE_MM / cn - RETENTION_OFFSET_MM
        ia = ia_ratio * s
        q = np.where(precip_mm > ia, (precip_mm - ia) ** 2 / (precip_mm - ia + s), 0.0)
    q = np.where(cn >= CN_MAX, precip_mm, q)
    q[np.isnan(cn)] = np.nan
    return q
