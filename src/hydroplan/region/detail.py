"""Choose the level of detail a selected area warrants.

The analysis cost scales with the number of cells, so the cell size follows
from the land area and a cell budget: a city runs at the DEM's native 30 m, an
island or US state at a few hundred metres, a country at regional-screening
resolution. Parameters that depend on resolution (stream threshold, minimum
basin size) scale with it, and each tier carries its own caveats.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

PRESETS = {"quick": 500_000, "standard": 2_000_000, "detailed": 6_000_000}  # limit: cell budget of each detail preset
# assumption: the round cell sizes (m) a plan may choose; the coarsest caps the cell size
NICE_CELLS = [30, 50, 75, 100, 150, 200, 250, 300, 400, 500, 750, 1000, 1500, 2000, 3000, 5000]
GLO30_CELL_M = 30.0  # definition: native resolution (m) of the Copernicus GLO-30 DEM
GLO90_CELL_M = 90  # definition: native resolution (m) of the Copernicus GLO-90 DEM
SITE_MAX_CELL_M = 50  # assumption: coarsest cell (m) planned as site / city detail
DISTRICT_MAX_CELL_M = 150  # assumption: coarsest cell (m) planned as district / island detail; coarser is regional

# Resolution-dependent analysis parameters:
STREAM_THRESHOLD_CELLS = 150  # assumption: a channel starts where this many cells drain to it, ...
STREAM_THRESHOLD_MIN_KM2 = 0.25  # assumption: ... but never below this drainage area (km²)
MIN_BASIN_CELLS = 500  # assumption: the smallest basin is this many cells, ...
MIN_BASIN_MIN_KM2 = 0.05  # assumption: ... but never below this area (km²)
PARAM_DECIMALS = 3  # limit: decimal places kept for those areas
# assumption: cap on river stage (m): the stage-area relation is not calibrated for large rivers
# (raising it moved scores little on Cagayan de Oro, docs/cagayan-de-oro.md)
STAGE_MAX_M = 8.0

# Cost model fitted to runs of Jamaica, Kingston, Florida and the Philippines on one core:
# per analysed (land) cell for the pipeline, per grid cell for whole-array steps, plus fetch time.
SECONDS_PER_CELL = 2.5e-5  # source: fitted to runs of Jamaica, Kingston, Florida and the Philippines on one core (detail.py)
SECONDS_PER_GRID_CELL = 2e-6  # source: fitted to the same runs (detail.py)
FETCH_SECONDS = 10  # source: fitted to the same runs (detail.py)
BYTES_PER_GRID_CELL = 400  # assumption: estimated peak memory per grid cell
M2_PER_KM2 = 1e6  # definition: square metres in a square kilometre
BYTES_PER_MB = 1e6  # definition: bytes in a megabyte (decimal)

TIER_LABELS = {
    "site": "Site / city detail",
    "district": "District / island detail",
    "regional": "Regional screening",
}

# Dropped from a run's caveats when local terrain replaces Copernicus (region.runner.prepare_region)
COPERNICUS_CAVEAT = ("Terrain is the Copernicus GLO-30/90 surface model: buildings and tree canopy raise urban and "
                     "forest cells, which understates flooding there. Swap in a bare-earth lidar DEM where one exists.")
COMMON_CAVEATS = [
    COPERNICUS_CAVEAT,
    "Imperviousness comes from ESA WorldCover's single built-up class (treated as medium-intensity development).",
]
TIER_CAVEATS = {
    "site": [],
    "district": [
        "Green-infrastructure opportunity areas and small streams are indicative at this resolution; "
        "drill into a hotspot for site detail before siting facilities.",
    ],
    "regional": [
        "Regional screening: small streams, urban drainage networks and coastal defences are not resolved. "
        "Use the results to rank hotspots, then drill into them at site detail.",
        "Slopes are smoothed at coarse resolution, so steep-slope zones are understated.",
        "Riverine stage is capped at 8 m because the stage-area relation is not calibrated for large rivers.",
    ],
}


@dataclass
class DetailPlan:
    tier: str
    tier_label: str
    cell_m: float
    dem_product: str
    budget_cells: int
    est_cells: int
    est_runtime_s: int
    est_memory_mb: int
    reason: str
    params: dict = field(default_factory=dict)
    caveats: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


GRID_TO_BUDGET = 4  # limit: full rectangular grid (incl. masked sea) may be this many times the cell budget


def plan_detail(analysis_km2: float, budget_cells: int = PRESETS["standard"], min_cell_m: float = GLO30_CELL_M,
                grid_km2: float | None = None) -> DetailPlan:
    """``analysis_km2`` drives cost; ``grid_km2`` (the AOI's bounding box) bounds memory, which
    matters for archipelagos and coastlines whose box is mostly sea."""
    if analysis_km2 <= 0:
        raise ValueError("the selected area contains no land")
    raw = math.sqrt(analysis_km2 * M2_PER_KM2 / budget_cells)
    if grid_km2:
        raw = max(raw, math.sqrt(grid_km2 * M2_PER_KM2 / (GRID_TO_BUDGET * budget_cells)))
    cell = next((c for c in NICE_CELLS if c >= max(raw, min_cell_m)), NICE_CELLS[-1])
    tier = "site" if cell <= SITE_MAX_CELL_M else "district" if cell <= DISTRICT_MAX_CELL_M else "regional"
    est_cells = int(analysis_km2 * M2_PER_KM2 / cell ** 2)
    grid_cells = int((grid_km2 or analysis_km2) * M2_PER_KM2 / cell ** 2)
    cell_km2 = cell * cell / M2_PER_KM2
    params = {
        "stream_threshold_km2": round(max(STREAM_THRESHOLD_MIN_KM2, STREAM_THRESHOLD_CELLS * cell_km2), PARAM_DECIMALS),
        "min_basin_km2": round(max(MIN_BASIN_MIN_KM2, MIN_BASIN_CELLS * cell_km2), PARAM_DECIMALS),
        "stage_max_m": STAGE_MAX_M,
    }
    if cell == min_cell_m:
        reason = f"{analysis_km2:,.0f} km² fits the {budget_cells:,}-cell budget at the DEM's native resolution."
    else:
        reason = (f"{analysis_km2:,.0f} km² at {budget_cells:,} cells needs ≥{raw:,.0f} m cells; "
                  f"rounded to {cell:g} m. Raise the detail preset or select a smaller area for finer cells.")
    return DetailPlan(
        tier, TIER_LABELS[tier], float(cell), "glo30" if cell < GLO90_CELL_M else "glo90", budget_cells, est_cells,
        int(est_cells * SECONDS_PER_CELL + grid_cells * SECONDS_PER_GRID_CELL + FETCH_SECONDS),
        int(grid_cells * BYTES_PER_GRID_CELL / BYTES_PER_MB), reason, params, COMMON_CAVEATS + TIER_CAVEATS[tier],
    )
