"""Upstream inflow: catchment area that drains into the site from outside it.

A region run routes water only inside its area, so a river rising outside
(e.g. a large river rising in the hills beyond the site) would enter as a tiny stream
and get a tiny flood stage. This routes a coarse DEM over a wider box, finds
every flow link that crosses into the site, and returns the upstream area
behind each one as an inflow point for :class:`hydroplan.pipeline.Inputs`.

The box grows until no inflowing catchment touches its edge (or a size limit
is reached, which is reported). Coarse routing is good enough here: only the
total area behind each entry matters, and it is snapped to the fine channel
in the pipeline.
"""

from __future__ import annotations

import math

import numpy as np
from rasterio.warp import transform_bounds

from .. import terrain
from ..raster import Raster
from . import sources as S
from .aoi import MAX_LAT_DEG, MAX_LON_DEG
from .detail import M2_PER_KM2

# assumption: first search-box margin (degrees) around the site; it doubles while inflowing catchments reach
# the box's edge (on one study site, 0.25 against 0.6 changed the largest entry by under 2%)
START_BUFFER_DEG = 0.25
MAX_BUFFER_DEG = 2.0  # limit: widest search box margin (degrees)
MAX_COARSE_CELLS = 1_500_000  # limit: cells in the coarse routing grid
MIN_COARSE_CELL_M = 250.0  # limit: finest coarse routing cell (m)
COARSE_TO_SITE_CELLS = 3  # limit: a coarse routing cell is at least this many site cells wide
INFLOW_RADIUS_CELLS = 1.5  # assumption: an inflow joins the fine cell with most flow within this many coarse cells


def entry_links(down: np.ndarray, inside: np.ndarray, covered: np.ndarray) -> np.ndarray:
    """Coarse cells outside the site's footprint that drain straight into its land.

    ``inside`` marks site land; ``covered`` marks everything the site grid analyses, sea included.
    A cell on the site's own sea (e.g. a river mouth whose channel sits at sea level and so joins
    the sea mask) can drain back onto land in coarse routing; counting it would add the river's
    whole catchment a second time, so only cells off the footprint count.
    """
    src = np.flatnonzero(~covered & (down >= 0))
    return src[inside[down[src]]]


def upstream_inflow(aoi_bbox, site_valid: np.ndarray, mg: S.MetricGrid, min_area_km2: float = 1.0,
                    start_buffer_deg: float = START_BUFFER_DEG, max_buffer_deg: float = MAX_BUFFER_DEG,
                    max_cells: int = MAX_COARSE_CELLS,
                    progress=None, footprint: np.ndarray | None = None) -> tuple[list[dict], dict]:
    """Inflow points ``{x, y, area_km2, radius_m}`` in the site grid's CRS, and diagnostics.

    ``site_valid`` is the site's fine-grid mask (True on analysed land cells) on ``mg``; ``footprint``
    (default ``site_valid``) also includes the site's sea, which is never an entry.
    Entries smaller than ``min_area_km2`` are ignored.
    """
    footprint = site_valid if footprint is None else footprint
    say = progress or (lambda m: None)
    w, s, e, n = aoi_bbox
    buf = start_buffer_deg
    while True:
        box = (max(-MAX_LON_DEG, w - buf), max(-MAX_LAT_DEG, s - buf), min(MAX_LON_DEG, e + buf), min(MAX_LAT_DEG, n + buf))
        x0, y0, x1, y1 = transform_bounds("EPSG:4326", mg.crs, *box, densify_pts=S.DENSIFY_PTS)
        cell = max(MIN_COARSE_CELL_M, COARSE_TO_SITE_CELLS * mg.cell, math.sqrt((x1 - x0) * (y1 - y0) / max_cells))
        say(f"Routing upstream catchments over a {buf:g}° buffer at {cell:,.0f} m")
        dem, grid = S.fetch_dem(box, S.FETCH_RES_FACTOR * cell / S.M_PER_DEG, "glo90", progress)
        dem = np.where(dem <= 0, np.nan, dem)  # sea and missing tiles are outlets
        west, north = math.floor(x0 / cell) * cell, math.ceil(y1 / cell) * cell
        cg = S.MetricGrid(mg.crs, west, north, cell, (math.ceil((north - y0) / cell), math.ceil((x1 - west) / cell)))
        cdem = S.to_metric(dem, grid, cg, categorical=False)
        filled = terrain.fill_depressions(Raster(cdem, cell, cg.xll, cg.yll))
        g = terrain.FlowGraph.from_direction(terrain.flow_direction(filled), filled)
        acc = g.accumulate().ravel()

        # Coarse cells whose centre falls on an analysed fine cell are "inside the site".
        rows, cols = np.indices(cg.shape)
        fr = np.floor((mg.north - (cg.north - (rows + S.CELL_CENTRE) * cell)) / mg.cell).astype(int)
        fc = np.floor(((cg.west + (cols + S.CELL_CENTRE) * cell) - mg.west) / mg.cell).astype(int)
        ok = (fr >= 0) & (fr < mg.shape[0]) & (fc >= 0) & (fc < mg.shape[1])
        inside = np.zeros(cg.shape, bool)
        inside[ok] = site_valid[fr[ok], fc[ok]]
        inside = inside.ravel()
        covered = np.zeros(cg.shape, bool)
        covered[ok] = footprint[fr[ok], fc[ok]]
        covered = covered.ravel() | inside

        down = g.down
        src = entry_links(down, inside, covered | np.isnan(acc))
        # Does any inflowing catchment reach the box edge? Then the box is too small. The lon/lat box
        # projects to a skewed shape on the metric grid, so "edge" means valid cells next to where the
        # box's coverage ends, not the grid's outer rows (which lie outside the box and hold no data).
        inbox = S.to_metric(np.ones(grid.shape, np.float32), grid, cg, categorical=True) > S.MASK_THRESHOLD
        edge = (inbox & S.dilate(~inbox, 1)).astype(float)
        edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = 1
        touches = g.accumulate(edge).ravel()
        area = acc[src] * cell * cell / M2_PER_KM2
        big = area >= min_area_km2
        open_ = bool((touches[src][big] > 0).any())
        if not open_ or buf >= max_buffer_deg:
            break
        buf = min(2 * buf, max_buffer_deg)

    points = []
    for i, a in zip(src[big], area[big]):
        r, c = divmod(int(down[i]), cg.shape[1])
        points.append({"x": cg.west + (c + S.CELL_CENTRE) * cell, "y": cg.north - (r + S.CELL_CENTRE) * cell,
                       "area_km2": round(float(a), 2), "radius_m": INFLOW_RADIUS_CELLS * cell})
    points.sort(key=lambda p: -p["area_km2"])
    diag = {"buffer_deg": buf, "coarse_cell_m": round(cell, 1), "entries": len(points),
            "total_inflow_km2": round(sum(p["area_km2"] for p in points), 1),
            "catchments_closed": not open_,
            "largest_km2": [p["area_km2"] for p in points[:5]]}
    return points, diag
