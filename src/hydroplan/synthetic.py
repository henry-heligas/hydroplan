"""Synthetic coastal-valley landscape for demos and tests."""

from __future__ import annotations

import numpy as np

from .pipeline import Inputs
from .raster import Raster

# The valley is invented, so its numbers are assumptions that describe the synthetic scene. Positions are fractions:
# t runs from 0 at the coast (south edge) to 1 at the north edge, x from 0 at the west edge to 1 at the east, and
# dist is the distance across the valley from the river, as a fraction of the valley's width.

VALLEY_CELLS = 160  # assumption: the synthetic valley's size, 160 x 160 cells
VALLEY_CELLSIZE_M = 10.0  # assumption: the synthetic valley's cell size, so it is 1.6 km across
VALLEY_SEED = 7  # assumption: the synthetic valley's random seed (any fixed value keeps the demo reproducible)
VALLEY_ORIGIN_M = (500000.0, 4100000.0)  # assumption: the synthetic valley's lower-left corner (x, y), an invented place

KERNEL_CENTRE = 4  # assumption: the terrain smoothing weights a cell as much as its four neighbours together
KERNEL_SUM = 8  # definition: the smoothing weights' total (four neighbours at 1, the centre at 4), so it averages

# assumption: the synthetic river's course (centre x, swing, half-waves): mid-valley, swinging 0.08 of the width
# either side over three half-waves from the north edge to the coast
RIVER_COURSE = (0.5, 0.08, 3)
# assumption: the synthetic valley floor's long profile (rise in m, exponent, depth at the coast in m): it climbs
# 70 m * t ** 1.5 inland from 2 m below sea level
FLOOR_PROFILE = (70, 1.5, 2.0)
# assumption: the synthetic valley's sides (rise in m, exponent, inland gain, coastal share): they climb
# 30 m * dist ** 1.2 from the river, scaled by 3 t kept between 0.3 and 1, so the valley is shallow near the coast
VALLEY_SIDES = (30, 1.2, 3, 0.3)
# assumption: the synthetic valley's rolling hills (height in m, half-waves across, half-waves along), fading to the coast
HILLS = (4, 5, 4)
# assumption: the synthetic terrain's roughness (standard deviation in m, smoothing passes)
TERRAIN_NOISE = (1.5, 6)

# The runoff.LANDCOVER codes and hydrologic soil groups the valley uses
LC_WATER = 1  # definition: runoff.LANDCOVER's code for open water
LC_HIGH = 2  # definition: runoff.LANDCOVER's code for high-intensity development
LC_MEDIUM = 3  # definition: runoff.LANDCOVER's code for medium-intensity development
LC_LOW = 4  # definition: runoff.LANDCOVER's code for low-intensity development
LC_FOREST = 6  # definition: runoff.LANDCOVER's code for forest
LC_AGRICULTURE = 8.0  # definition: runoff.LANDCOVER's code for agriculture (a float, so the land-cover grid is float)
LC_WETLAND = 9  # definition: runoff.LANDCOVER's code for wetland
HSG_B = 2.0  # definition: hydrologic soil group B, coded 1-4 for A-D (runoff module)
HSG_C = 3.0  # definition: hydrologic soil group C, coded 1-4 for A-D (runoff module)
HSG_D = 4.0  # definition: hydrologic soil group D, coded 1-4 for A-D (runoff module)

# Zones of the synthetic valley, as bounds on t and dist in the order the code compares them
# assumption: the synthetic valley's forested uplands and ridges: north of t 0.55, or farther than 0.33 from the river
UPLANDS = (0.55, 0.33)
# assumption: the synthetic valley's riparian wetland strip: within 0.06 of the river, north of t 0.1
WETLAND_STRIP = (0.06, 0.1)
# assumption: the synthetic valley's existing coastal town: south of t 0.22, 0.1 to 0.3 from the river
TOWN = (0.22, 0.1, 0.3)
# assumption: the synthetic town's medium-intensity core: south of t 0.14, 0.12 to 0.2 from the river
TOWN_CORE = (0.14, 0.12, 0.2)
# assumption: the synthetic plan's valley-floor expansion: t 0.15 to 0.4, 0.03 to 0.2 from the river
FLOOR_EXPANSION = (0.15, 0.4, 0.03, 0.2)
# assumption: the synthetic plan's waterfront district: south of t 0.15, 0.2 to 0.35 from the river
WATERFRONT = (0.15, 0.2, 0.35)
# assumption: the synthetic plan's hillside suburb: t 0.4 to 0.55, 0.22 to 0.32 from the river
HILLSIDE_SUBURB = (0.4, 0.55, 0.22, 0.32)
# assumption: the synthetic valley's soils: group B north of t 0.5, C down to t 0.15, D on the coastal plain
SOIL_BANDS = (0.5, 0.15)


def _smooth(a: np.ndarray, passes: int) -> np.ndarray:
    for _ in range(passes):
        p = np.pad(a, 1, mode="edge")
        a = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + KERNEL_CENTRE * p[1:-1, 1:-1]) / KERNEL_SUM
    return a


def coastal_valley(n: int = VALLEY_CELLS, cellsize: float = VALLEY_CELLSIZE_M, seed: int = VALLEY_SEED) -> Inputs:
    """A river valley draining south to the sea, with existing and proposed land cover.

    The proposed plan deliberately puts some development on the valley floor
    and the coastal plain so the analysis has conflicts to find.
    """
    rng = np.random.default_rng(seed)
    r, c = np.indices((n, n))
    t = 1.0 - r / (n - 1)            # 1 at north edge, 0 at south (coast)
    x = c / (n - 1)
    river_x, swing, half_waves = RIVER_COURSE
    center = river_x + swing * np.sin(half_waves * np.pi * t)
    floor_rise, floor_exponent, coast_depth = FLOOR_PROFILE
    base = floor_rise * t ** floor_exponent - coast_depth
    side_rise, side_exponent, inland_gain, coastal_share = VALLEY_SIDES
    valley = side_rise * np.abs(x - center) ** side_exponent * np.clip(t * inland_gain, coastal_share, 1)
    hill_height, waves_across, waves_along = HILLS
    hills = hill_height * np.sin(waves_across * np.pi * x) * np.cos(waves_along * np.pi * t) * t
    noise_sd, noise_passes = TERRAIN_NOISE
    noise = _smooth(rng.normal(0, noise_sd, (n, n)), noise_passes)
    z = base + valley + hills + noise
    dem = Raster(z, cellsize, *VALLEY_ORIGIN_M)

    dist = np.abs(x - center)
    sea = z <= 0
    lc = np.full((n, n), LC_AGRICULTURE)                       # agriculture
    upland_t, ridge_dist = UPLANDS
    lc[(t > upland_t) | (dist > ridge_dist)] = LC_FOREST        # forested uplands and ridges
    strip_dist, strip_t = WETLAND_STRIP
    lc[(dist < strip_dist) & (t > strip_t)] = LC_WETLAND        # riparian wetland strip
    t_max, dist_min, dist_max = TOWN
    lc[(t < t_max) & (dist > dist_min) & (dist < dist_max)] = LC_LOW  # existing coastal town
    t_max, dist_min, dist_max = TOWN_CORE
    lc[(t < t_max) & (dist > dist_min) & (dist < dist_max)] = LC_MEDIUM
    lc[sea] = LC_WATER

    proposed = lc.copy()
    t_min, t_max, dist_min, dist_max = FLOOR_EXPANSION        # valley-floor expansion
    proposed[(t > t_min) & (t < t_max) & (dist > dist_min) & (dist < dist_max) & (lc != LC_WATER)] = LC_MEDIUM
    t_max, dist_min, dist_max = WATERFRONT                      # waterfront district
    proposed[(t < t_max) & (dist >= dist_min) & (dist < dist_max) & (lc != LC_WATER)] = LC_HIGH
    t_min, t_max, dist_min, dist_max = HILLSIDE_SUBURB        # hillside suburb
    proposed[(t > t_min) & (t < t_max) & (dist > dist_min) & (dist < dist_max)] = LC_LOW

    b_above, c_above = SOIL_BANDS
    hsg = np.where(t > b_above, HSG_B, np.where(t > c_above, HSG_C, HSG_D))

    like = dem.like
    return Inputs(dem=dem, landcover=like(lc), soils=like(hsg), proposed_landcover=like(proposed))
