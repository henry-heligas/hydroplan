"""Screening-level flood hazard mapping.

* Riverine: HAND-based inundation (Nobre et al., 2016; NOAA OWP "HAND-FIM").
  Each drainage cell gets a flood stage that scales with contributing area via
  hydraulic geometry (depth ~ Q^0.40, Q ~ A^0.658 => depth ~ A^0.26; see
  STAGE_AREA_EXPONENT and docs/method-sensitivity.md), then with the
  scenario-to-baseline runoff ratio of its upstream catchment. Any cell whose
  HAND is below the stage of the stream it drains to is inundated.
* Coastal: hydraulically-connected "bathtub" inundation from a sea mask at a
  given still-water level (e.g. MHHW + surge + sea-level rise).

These are planning screens, not substitutes for hydraulic models (HEC-RAS,
FEMA FIRMs). Calibrate ``stage_m`` against a known flood (e.g. the effective
1%-annual-chance stage) before relying on absolute extents.
"""

from __future__ import annotations

from collections import deque

import numpy as np

from .terrain import M2_PER_KM2

# source: Leopold & Maddock (1953), The hydraulic geometry of stream channels and some physiographic implications,
# USGS Professional Paper 252, at-a-station average depth exponent f = 0.40 over 20 cross sections
# (https://pubs.usgs.gov/pp/0252/report.pdf) [ref S2165]: flood depth grows with discharge to the 0.4
DEPTH_DISCHARGE_EXPONENT = 0.4
# assumption: the flood stage is given at a 10 km² reference drainage area (flood_stage_m is calibrated there)
STAGE_REF_AREA_KM2 = 10.0
# Stage grows with drainage area as depth ~ Q^f times Q ~ A^theta, so stage ~ A^(f * theta).
# source: f = 0.40, Leopold & Maddock (1953), USGS PP 252, at-a-station average (their downstream average is also 0.4)
# (https://pubs.usgs.gov/pp/0252/report.pdf) [ref S2165]; theta = 0.658, the median of twelve published flood
# discharge-area exponents: eleven USGS 1%-annual-exceedance equations, West Virginia SIR 2010-5033 (0.855, 0.800, 0.674)
# (https://pubs.usgs.gov/sir/2010/5033/pdf/sir2010-5033.pdf) [ref S2175], Tennessee SIR 2024-5130 (0.708, 0.736, 0.642,
# 0.572) (https://pubs.usgs.gov/publication/sir20245130/full) [ref S2177], Arizona SIR 2014-5211 Table 9 (0.599, 0.421,
# 0.516, 0.605) (https://pubs.usgs.gov/sir/2014/5211/downloads/sir2014-5211.pdf) [ref S2182], and the UK FEH QMED
# equation, Kjeldsen et al. 2008, Environment Agency SC050050 Table 4.5 (0.851) [ref S2179]
# (https://assets.publishing.service.gov.uk/media/602e5c0f8fa8f54331b080e6/Improving_the_FEH_Statistical_Procedures_for_Flood_Frequency_Estimation_Technical_Report.pdf);
# 0.40 x 0.658 = 0.263, rounded to 0.26
STAGE_AREA_EXPONENT = 0.26
# source: low case, Eaton (2010 preprint, Treatise on Fluvial Geomorphology) compiled downstream depth fit f = 0.384
# (https://blogs.ubc.ca/beaton/files/2015/02/Eaton-2010-TiFG.pdf) [ref S2171] times the lowest theta, 0.421, Arizona SIR
# 2014-5211 Table 9, flood region 2 (Colorado Plateau) [ref S2182]: 0.384 x 0.421 = 0.162, rounded to 0.16
STAGE_AREA_EXPONENT_LOW = 0.16
# source: high case, Eaton (2010 preprint) dimensionless depth fit f = 0.421 [ref S2171] times the highest theta, 0.855,
# West Virginia SIR 2010-5033, Eastern Panhandle [ref S2175]: 0.421 x 0.855 = 0.360, rounded to 0.36
STAGE_AREA_EXPONENT_HIGH = 0.36


def drainage_stage(
    drain: np.ndarray,
    acc_cells: np.ndarray,
    cellsize: float,
    stage_m: float,
    ref_area_km2: float = STAGE_REF_AREA_KM2,
    area_exponent: float = STAGE_AREA_EXPONENT,
    runoff_ratio: np.ndarray | None = None,
    max_stage_m: float | None = None,
) -> np.ndarray:
    """Flood stage (m above channel) assigned to every cell via its drainage cell."""
    flat_acc = acc_cells.ravel()
    stage = np.full(drain.shape, np.nan)
    ok = drain >= 0
    d = drain[ok]
    area_km2 = flat_acc[d] * cellsize * cellsize / M2_PER_KM2
    s = stage_m * (area_km2 / ref_area_km2) ** area_exponent
    if runoff_ratio is not None:
        ratio = np.nan_to_num(runoff_ratio.ravel()[d], nan=1.0)
        s = s * np.maximum(ratio, 0.0) ** DEPTH_DISCHARGE_EXPONENT
    if max_stage_m is not None:
        s = np.minimum(s, max_stage_m)
    stage[ok] = s
    return stage


def riverine_depth(hand: np.ndarray, stage: np.ndarray) -> np.ndarray:
    depth = stage - hand
    depth = np.where(depth > 0, depth, 0.0)
    depth[np.isnan(hand)] = 0.0
    return depth


def default_sea_mask(dem: np.ndarray, sea_level: float = 0.0) -> np.ndarray:
    """Cells at or below ``sea_level`` connected to the grid edge."""
    below = np.nan_to_num(dem, nan=np.inf) <= sea_level
    edge = np.zeros_like(below)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    return connected_flood(below, edge & below)


def connected_flood(passable: np.ndarray, seeds: np.ndarray) -> np.ndarray:
    """4-connected flood fill of ``passable`` cells reachable from ``seeds``.

    4-connectivity is used deliberately so water does not leak diagonally
    through one-cell-wide levees or berms.
    """
    nr, nc = passable.shape
    out = seeds & passable
    q = deque(zip(*np.nonzero(out)))
    while q:
        r, c = q.popleft()
        for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= rr < nr and 0 <= cc < nc and passable[rr, cc] and not out[rr, cc]:
                out[rr, cc] = True
                q.append((rr, cc))
    return out


def coastal_depth(dem: np.ndarray, sea_mask: np.ndarray, water_level: float) -> np.ndarray:
    """Depth of connected inundation over land at ``water_level`` (sea cells excluded)."""
    z = np.nan_to_num(dem, nan=np.inf)
    flooded = connected_flood((z <= water_level) | sea_mask, sea_mask)
    depth = np.where(flooded & ~sea_mask, water_level - z, 0.0)
    return np.maximum(depth, 0.0)
