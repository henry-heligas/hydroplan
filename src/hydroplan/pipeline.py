"""End-to-end analysis: terrain -> runoff -> flood hazard -> planning zones.

Climate cases play distinct planning roles (see :func:`climate.default_cases`):

* **stormwater case** (central tier) sizes detention / green infrastructure;
* **zoning case** (upper tier) draws the Conserve / Adapt flood zones;
* **high-end case** marks where critical facilities should not go.

A rainfall **stress test** (decision scaling) sweeps uplifts independently of
any scenario to find where the plan starts to fail, then shows where each
case falls on that curve.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import cloudburst, flood, runoff, terrain
from .climate import RAIN_TIERS, ClimateCase, EnsembleMember, Pathway, default_cases, gwl_timing, parse_case
from .raster import Raster
from .spec import FLOOD_SOURCE_CODES, PEOPLE_FIELDS, PLUVIAL_FIELDS
from .terrain import M2_PER_KM2

FLOOD_MIN_DEPTH_M = 0.05  # assumption: depths of 5 cm or less are treated as noise, not flooding
# assumption: land-cover classes 2-4 (developed high, medium and low intensity in runoff.LANDCOVER) count as developed
# and sewered; developed open space (5) does not
DEVELOPED_CLASSES = (2, 3, 4)
# assumption: where no land-cover map is given, every cell is grassland / meadow (runoff.LANDCOVER class 7)
DEFAULT_LANDCOVER_CLASS = 7.0
BASELINE_CASE = "present"

# definition: square metres in a hectare
M2_PER_HA = 1e4
# definition: millimetres in a metre
MM_PER_M = 1000.0
# definition: per cent in one
PERCENT = 100

# definition: planning zone code of the blue network, this program's output format (spec.ZONE_CODES)
ZONE_BLUE = 1
# definition: planning zone code of Conserve / floodable open space (spec.ZONE_CODES)
ZONE_CONSERVE = 2
# definition: planning zone code of Adapt (spec.ZONE_CODES)
ZONE_ADAPT = 3
# definition: planning zone code of Limit disturbance, steep slopes (spec.ZONE_CODES)
ZONE_STEEP = 4
# definition: planning zone code of Green infrastructure opportunity (spec.ZONE_CODES)
ZONE_GI = 5
# definition: planning zone code of Preferred development (spec.ZONE_CODES)
ZONE_PREFERRED = 6

# Planning zone code -> (name, guidance, colour)
ZONES: dict[int, tuple[str, str, str]] = {
    ZONE_BLUE: ("Blue network", "Protect channels, waterbodies and riparian corridors", "#2b6cb0"),
    ZONE_CONSERVE: ("Conserve / floodable open space", "Deep flooding in the zoning case: keep free of buildings; use for parks, wetlands, floodable landscapes", "#63b3ed"),
    ZONE_ADAPT: ("Adapt", "Shallow flooding in the zoning case: elevate finished floors, flood-resilient design", "#f6ad55"),
    ZONE_STEEP: ("Limit disturbance", "Steep slopes: erosion and landslide risk; minimise grading and impervious cover", "#a0785a"),
    ZONE_GI: ("Green infrastructure opportunity", "Natural wet/accumulation areas: site bioretention, swales, detention and wetlands here", "#48bb78"),
    ZONE_PREFERRED: ("Preferred development", "Lower hydrologic constraint under the zoning case", "#e2e8f0"),
}

# AnalysisConfig defaults; a run can override each one.
# assumption: baseline design storm depth when none is given (a site's own design rainfall replaces it)
DEFAULT_STORM_MM = 100.0
# assumption: the design storm lasts 24 hours
DEFAULT_STORM_DURATION_H = 24.0
# assumption: the stress test sweeps rainfall uplift from 0 to 60% in steps of 10%
DEFAULT_STRESS_UPLIFTS_PCT = (0, 10, 20, 30, 40, 50, 60)
# assumption: a channel starts where the drainage area reaches 0.5 km²
DEFAULT_STREAM_THRESHOLD_KM2 = 0.5
# Initial abstraction Ia = 0.2 S, with its sources at runoff.DEFAULT_IA_RATIO (TR-55; NEH 630 Chapter 10).
DEFAULT_IA_RATIO = runoff.DEFAULT_IA_RATIO
# Green-infrastructure storage depth: footprint = detention volume / depth (as the Minnesota manual sizes bioretention,
# A = V / D). source: Minnesota Stormwater Manual, Design criteria for bioretention, maximum ponding depth of 18 inches
# whatever the soil infiltration rate, the deepest bioretention storage a manual allows (18 in x 0.0254 m/in = 0.4572 m)
# (https://stormwater.pca.state.mn.us/index.php/Design_criteria_for_bioretention) [ref S2195]
DEFAULT_GI_STORAGE_DEPTH_M = 0.457
# source: low case, United Utilities, S104 SuDS guidance document: bio-retention, v1 (Oct 2022): surface storage
# normally at most 150-300 mm, citing CIRIA C753 chapter 18 [ref S2197]; 0.30 m is the top of that range
# (https://cumbria.unitedutilities.com/globalassets/documents/builders--developers-docs/s104-suds-guidance-document-bio-retention.v1.pdf)
GI_STORAGE_DEPTH_LOW_M = 0.30
# source: high case, Buckinghamshire Council, Design standards for SuDS components: in ponds, wetlands, infiltration and
# detention basins the water should not normally exceed 2 m deep in the most extreme design event [ref S2198]
# (https://www.buckinghamshire.gov.uk/environment/flooding-and-flood-risk-management/submitting-a-surface-water-drainage-strategy-guidance/flooding-guidance-for-developers/design-standards-for-suds-components)
GI_STORAGE_DEPTH_HIGH_M = 2.0
# Flooding this deep or more is deep (Conserve zone, deep_flooded_ha, people_deep).
# source: Australian Institute for Disaster Resilience, Guideline 7-3 Flood Hazard (2017, 2nd ed.), Table 2: limiting
# still-water depth 0.5 m for hazard class H2, unsafe for small vehicles
# (https://knowledge.aidr.org.au/media/3518/adr-guideline-7-3.pdf) [ref S2186]
DEFAULT_DEEP_FLOOD_M = 0.5
# source: low case, AIDR Guideline 7-3 (2017) Table 2: limiting still-water depth 0.3 m for H1, generally safe [ref S2186]
DEEP_FLOOD_LOW_M = 0.3
# source: high case, AIDR Guideline 7-3 (2017) Table 2: limiting still-water depth 1.2 m for H3, unsafe for vehicles,
# children and the elderly [ref S2186]
DEEP_FLOOD_HIGH_M = 1.2
# Hazard classes by depth alone (summary["hazard_classes"]): name, limiting still-water depth in m (None: no limit) and
# what the class means. A depth at a class's limit falls in that class.
# source: AIDR Guideline 7-3 (2017, 2nd ed.), Table 2, combined hazard curves - vulnerability thresholds: limiting still
# water depth 0.3, 0.5, 1.2, 2.0 and 4.0 m for H1 to H5, none for H6, and each class's description
# (https://knowledge.aidr.org.au/media/3518/adr-guideline-7-3.pdf) [ref S2186]. The table's velocity and
# depth-times-velocity limits are not applied, because no velocity is modelled: a class read from depth is a floor.
HAZARD_CLASSES = (
    ("H1", 0.3, "generally safe for vehicles, people and buildings"),
    ("H2", 0.5, "unsafe for small vehicles"),
    ("H3", 1.2, "unsafe for vehicles, children and the elderly"),
    ("H4", 2.0, "unsafe for vehicles and people"),
    ("H5", 4.0, "unsafe for vehicles and people; all building types vulnerable to structural damage, some less "
                "robust building types vulnerable to failure"),
    ("H6", None, "unsafe for vehicles and people; all building types considered vulnerable to failure"),
)
# definition: what every depth-only hazard class says of itself, this program's output format
HAZARD_CLASS_CAVEAT = "a floor: speed of water is not modelled"
# definition: why river flooding is not classed by depth, this program's output format
HAZARD_CLASS_NOT_CLASSED = ("river flooding: its depth is a flood stage fitted to flood extent, not to depth, less the "
                            "height above the nearest channel, and it has not matched reference depths "
                            "(docs/mumbai.md, docs/cagayan-de-oro.md)")
# assumption: land at a slope of 25% or more is steep (Limit disturbance zone)
DEFAULT_STEEP_SLOPE_PCT = 25.0
# assumption: the wettest 15% of land by TWI (85th percentile and up) is the green-infrastructure opportunity
DEFAULT_WET_TWI_PERCENTILE = 85.0
# assumption: basins smaller than 0.05 km² are not labelled or reported
DEFAULT_MIN_BASIN_KM2 = 0.05
# assumption: mapped channels (Inputs.burn) are lowered 5 m in the routing surface
DEFAULT_BURN_DEPTH_M = 5.0
# limit: climate-model members are binned by warming in steps of 0.05 °C, one simulation per bin (binning moves
# rainfall by well under 1%)
DEFAULT_ENSEMBLE_GWL_STEP_C = 0.05
# assumption: residential density of 30,000 people/km² or more is very dense (docs/population.md)
DEFAULT_DENSE_PEOPLE_KM2 = 30000.0
# assumption: density is judged on blocks 3 cells across (~90 m at 30 m), as single resampled cells are noisy
DEFAULT_DENSE_BLOCK_CELLS = 3
# source: Thomson et al. (2021, Urban Science 5:48) and the 2025 preprint data (Thomson, Mahmoud et al.), per
# docs/population.md: median gridded/community count ratios of 0.35-0.49 in mapped slums, inverted and rounded to 2-3
DEFAULT_DENSE_UPLIFT = (2.0, 3.0)

# assumption: an inflow point without its own radius_m snaps to the highest-accumulation cell within 3 cells
INFLOW_SNAP_RADIUS_CELLS = 3
# assumption: a bluespot within 1e-6 m³ of its capacity counts as full (floating-point tolerance)
BLUESPOT_FULL_TOLERANCE_M3 = 1e-6
# assumption: green-infrastructure footprints are reported to 0.001 ha (10 m²)
GI_FOOTPRINT_DECIMALS = 3
# assumption: binned warming levels are rounded to 0.001 °C, which clears floating-point noise from the binning step
GWL_BIN_DECIMALS = 3
# definition: ensemble spread statistics in summary.json (output format): name -> percentile
SPREAD_PERCENTILES = {"min": 0, "p10": 10, "median": 50, "p90": 90, "max": 100}
# assumption: display choice, quantities of 100 or more are shown whole with thousands separators, smaller ones to 3
# significant digits
WHOLE_QUANTITY_FROM = 100
# assumption: a central-case runoff rise of more than 15% makes the stormwater insight a warning
RUNOFF_RISE_WARNING_PCT = 15
# assumption: in the stress test, developed-land flooding "climbs noticeably" once it is up by at least 0.1 ha and
# at least 10% (STRESS_RISE_MIN_FRACTION) on the no-uplift run
STRESS_RISE_MIN_HA = 0.1
# assumption: the relative part of the stress-test rise above: at least 10% more developed land flooded
STRESS_RISE_MIN_FRACTION = 0.1


@dataclass
class AnalysisConfig:
    baseline_gwl_c: float | None = None      # GWL represented by the baseline rainfall record (required)
    storm_mm: float = DEFAULT_STORM_MM       # baseline design storm depth (e.g. Atlas 14 1%-AEP)
    storm_duration_h: float = DEFAULT_STORM_DURATION_H
    cases: list[str] = field(default_factory=lambda: ["present", "2050-central", "2100-upper", "high-end"])
    stormwater_case: str = "2050-central"
    zoning_case: str = "2100-upper"
    highend_case: str | None = "high-end"
    stress_uplifts_pct: list[float] = field(default_factory=lambda: list(DEFAULT_STRESS_UPLIFTS_PCT))
    stream_threshold_km2: float = DEFAULT_STREAM_THRESHOLD_KM2
    flood_stage_m: float = 2.0               # flood stage at the reference drainage area (calibrate!)
    stage_ref_area_km2: float = flood.STAGE_REF_AREA_KM2
    stage_area_exponent: float = flood.STAGE_AREA_EXPONENT
    stage_max_m: float | None = None         # cap on riverine stage (large rivers at coarse resolution)
    coastal_level_m: float | None = None     # present-day extreme still-water level; None disables coastal
    sea_level_datum_m: float = 0.0           # used to derive a sea mask when none is given
    ia_ratio: float = DEFAULT_IA_RATIO      # 0.2 (TR-55) or 0.05 (curve numbers converted); see runoff.cn_for_ia_ratio
    default_hsg: int = runoff.DEFAULT_HSG    # soil group (1-4 = A-D) where no soils raster is given or a cell has none
    gi_storage_depth_m: float = DEFAULT_GI_STORAGE_DEPTH_M
    deep_flood_m: float = DEFAULT_DEEP_FLOOD_M
    steep_slope_pct: float = DEFAULT_STEEP_SLOPE_PCT
    wet_twi_percentile: float = DEFAULT_WET_TWI_PERCENTILE
    min_basin_km2: float = DEFAULT_MIN_BASIN_KM2
    burn_depth_m: float = DEFAULT_BURN_DEPTH_M  # how far Inputs.burn channels are lowered for routing only
    ensemble: list[EnsembleMember] = field(default_factory=list)  # climate-model members (climate.ensemble_members)
    ensemble_tier: str = "central"           # rain tier applied to every member
    ensemble_gwl_step_c: float = DEFAULT_ENSEMBLE_GWL_STEP_C  # members within this GWL step share one simulation
    ensemble_pathways: dict[tuple[str, str], Pathway] = field(default_factory=dict)  # for timing and coverage
    ensemble_notes: list[str] = field(default_factory=list)  # e.g. models removed by screening
    dense_people_km2: float = DEFAULT_DENSE_PEOPLE_KM2  # residential density above which gridded population is least reliable
    dense_block_cells: int = DEFAULT_DENSE_BLOCK_CELLS  # density is judged on blocks this many cells across (~90 m at 30 m)
    # Sensitivity: residents of very dense cells could be this many times what the maps show (median gridded/field
    # count ratios of 0.35-0.49 in mapped slums, Thomson et al. 2021 and later). Reported as a band, never applied.
    dense_uplift: tuple[float, float] = DEFAULT_DENSE_UPLIFT
    # Cloudburst (bluespot) screening, off unless cloudburst_mm is set: a short design storm (e.g. the 100-year,
    # 1-hour depth), uplifted with each case's rain tier at its own duration, minus a drainage allowance (what the
    # sewers carry over the storm, on developed land), filled into the terrain's hollows. See cloudburst.py.
    cloudburst_mm: float | None = None
    cloudburst_duration_h: float = 1.0
    drainage_mm: float = 0.0
    bluespot_min_depth_m: float = cloudburst.BLUESPOT_MIN_DEPTH_M


# The method parameters a sensitivity run can move, one at a time (docs/method-sensitivity.md).
METHOD_LEVELS = ("low", "central", "high", "alternative")


@dataclass(frozen=True)
class MethodScenario:
    """One method parameter: the AnalysisConfig field it sets, its published low / central / high, units and source.

    ``alternative`` is a different method rather than a bound (the 0.05 initial abstraction ratio); ``low`` and
    ``high`` are None where the evidence gives no range.
    """

    config_field: str
    low: float | None
    central: float
    high: float | None
    units: str
    source: str
    alternative: float | None = None

    def value(self, level: str) -> float:
        if level not in METHOD_LEVELS:
            raise ValueError(f"unknown level {level!r}; use one of {', '.join(METHOD_LEVELS)}")
        v = getattr(self, level)
        if v is None:
            have = [lv for lv in METHOD_LEVELS if getattr(self, lv) is not None]
            raise ValueError(f"{self.config_field} has no {level} value; it has {', '.join(have)}")
        return v


# Each value is a named constant labelled with its source where it is defined.
METHOD_SCENARIOS: dict[str, MethodScenario] = {s.config_field: s for s in (
    MethodScenario(
        "stage_area_exponent", flood.STAGE_AREA_EXPONENT_LOW, flood.STAGE_AREA_EXPONENT, flood.STAGE_AREA_EXPONENT_HIGH,
        "dimensionless (stage ~ drainage area ^ exponent)",
        "Depth exponent (Leopold & Maddock 1953, USGS PP 252; Eaton 2010 preprint) times flood discharge-area exponent "
        "(USGS 1% equations SIR 2010-5033, 2024-5130, 2014-5211; UK FEH QMED, EA SC050050) "
        "[ref S2165, S2171, S2175, S2177, S2182, S2179]"),
    MethodScenario(
        "gi_storage_depth_m", GI_STORAGE_DEPTH_LOW_M, DEFAULT_GI_STORAGE_DEPTH_M, GI_STORAGE_DEPTH_HIGH_M, "m",
        "Bioretention surface storage (United Utilities S104 / CIRIA C753), Minnesota Stormwater Manual 18 in "
        "ponding cap, Buckinghamshire Council 2 m detention basin depth [ref S2197, S2195, S2198]"),
    MethodScenario(
        "deep_flood_m", DEEP_FLOOD_LOW_M, DEFAULT_DEEP_FLOOD_M, DEEP_FLOOD_HIGH_M, "m",
        "AIDR Guideline 7-3 Flood Hazard (2017) Table 2, still-water depth limits of H1, H2, H3 [ref S2186]"),
    MethodScenario(
        "ia_ratio", None, runoff.DEFAULT_IA_RATIO, None, "fraction of potential retention S",
        "0.2: NRCS TR-55 (1986) and NEH 630 Ch. 10; alternative 0.05 with curve numbers converted by Hawkins et al. "
        "(2002) eq. 9 [ref S2117, S2121, S2152]",
        alternative=runoff.HAWKINS_IA_RATIO),
    MethodScenario(
        "default_hsg", runoff.DEFAULT_HSG_LOW, runoff.DEFAULT_HSG, runoff.DEFAULT_HSG_HIGH, "soil group, 1-4 = A-D",
        "C is the most common group (57.4%) in the global HYSOGs250m map, Ross et al. 2018 [ref S2133]; "
        "B and D bracket it (no agency default)"),
)}


def stress_to_cover(uplifts_pct, need_pct: float) -> list[float]:
    """The stress-test uplifts, extended in their last step until they reach ``need_pct`` (the largest uplift a case
    can take), so every case can be read off the stress test."""
    out = sorted(uplifts_pct)
    if len(out) < 2:
        return out
    step = out[-1] - out[-2]
    while out[-1] < need_pct:
        out.append(out[-1] + step)
    return out


def with_method(cfg: AnalysisConfig, name: str, level: str) -> AnalysisConfig:
    """A copy of ``cfg`` with one method parameter (a METHOD_SCENARIOS key) set to its low, central, high or
    alternative value, e.g. ``with_method(cfg, "stage_area_exponent", "low")``. Every other setting is kept."""
    if name not in METHOD_SCENARIOS:
        raise ValueError(f"unknown method parameter {name!r}; use one of {', '.join(METHOD_SCENARIOS)}")
    return replace(cfg, **{name: METHOD_SCENARIOS[name].value(level)})


@dataclass
class Inputs:
    dem: Raster
    landcover: Raster | None = None           # internal class codes (see runoff.LANDCOVER)
    soils: Raster | None = None               # hydrologic soil group 1-4 (A-D)
    proposed_landcover: Raster | None = None  # master-plan land cover to test
    sea_mask: Raster | None = None            # 1 = sea
    storm_grid: Raster | None = None          # spatially varying baseline design depth (mm); overrides storm_mm
    burn: Raster | None = None                # 1 on mapped channels to burn into the routing surface
    # Catchment draining in from outside the grid: [{x, y, area_km2, radius_m}] in the DEM's CRS
    # (see region.inflow). Each is added at the highest-accumulation cell within radius_m of (x, y).
    inflow: list[dict] = field(default_factory=list)
    # Residents per cell from one or more gridded population products, name -> Raster. Results are the
    # median across products, with the smallest and largest as a range (see docs/population.md).
    population: dict[str, Raster] = field(default_factory=dict)
    # Optional informal-settlement map rasterised to the grid: 1 inside a mapped settlement, and (if the map has
    # community counts) each settlement's residents spread evenly over its cells.
    informal: Raster | None = None
    informal_people: Raster | None = None


@dataclass
class CaseResult:
    case: ClimateCase
    landuse: str                     # "existing" or "proposed"
    precip_mm: float
    runoff_mm: np.ndarray
    riverine_depth: np.ndarray
    coastal_depth: np.ndarray
    stats: dict
    pluvial_depth: np.ndarray | None = None  # cloudburst ponding, kept apart from flood_depth
    flood_source: np.ndarray | None = None   # uint8 codes (spec.FLOOD_SOURCE_CODES, 0 = not flooded); see flood_source()

    @property
    def key(self) -> str:
        return f"{self.case.name}/{self.landuse}"

    @property
    def flood_depth(self) -> np.ndarray:
        return np.maximum(self.riverine_depth, self.coastal_depth)

    @property
    def flooded(self) -> np.ndarray:
        return self.flood_depth > FLOOD_MIN_DEPTH_M


@dataclass
class AnalysisResult:
    config: AnalysisConfig
    inputs: Inputs
    filled: Raster
    graph: terrain.FlowGraph
    acc_cells: np.ndarray
    slope_pct: np.ndarray
    twi: np.ndarray
    streams: np.ndarray
    hand: np.ndarray
    basins: np.ndarray
    sea_mask: np.ndarray
    results: list[CaseResult]
    roles: dict[str, str]            # role -> result key
    zones: np.ndarray
    climate_emergent: np.ndarray
    highend_flood: np.ndarray
    basin_table: list[dict]
    stress_test: list[dict]
    summary: dict
    insights: list[dict]
    stream_order: np.ndarray | None = None  # Strahler order on stream cells, 0 elsewhere
    ensemble: list[dict] = field(default_factory=list)  # one row per climate-model member

    def result(self, key: str) -> CaseResult:
        return next(r for r in self.results if r.key == key)

    def role(self, role: str) -> CaseResult:
        return self.result(self.roles[role])

    def raster(self, data: np.ndarray) -> Raster:
        return self.inputs.dem.like(data)


def _ha(mask: np.ndarray, cell_area: float) -> float:
    return float(np.count_nonzero(mask) * cell_area / M2_PER_HA)


_SOURCE = {name: code for code, name in FLOOD_SOURCE_CODES.items()}


def flood_source(riverine: np.ndarray, coastal: np.ndarray, ponded: np.ndarray | None = None) -> np.ndarray:
    """Where each cell's flooding comes from, as ``spec.FLOOD_SOURCE_CODES``: 0 not flooded, 1 sea only, 2 river
    only, 3 both, 4 rain ponding only. Flooding is a depth over ``FLOOD_MIN_DEPTH_M``, as in the case stats;
    ``ponded`` marks cloudburst ponding over that depth, coded only where neither the sea nor a river floods."""
    sea, river = coastal > FLOOD_MIN_DEPTH_M, riverine > FLOOD_MIN_DEPTH_M
    code = np.zeros(sea.shape, np.uint8)
    code[sea] = _SOURCE["sea"]
    code[river] = _SOURCE["river"]
    code[sea & river] = _SOURCE["both"]
    if ponded is not None:
        code[ponded & (code == 0)] = _SOURCE["rain"]
    return code


def _people(m: _Model, mask: np.ndarray, dense: bool = False) -> dict[str, int]:
    """Residents inside ``mask`` for each population product (only its very dense cells if ``dense``)."""
    return {k: int(round(float(p[mask & m.dense[k]].sum() if dense else p[mask].sum()))) for k, p in m.pop.items()}


def _mid(each: dict[str, int]) -> int:
    """Headline across population products: the median (the mean of two)."""
    return int(round(float(np.median(list(each.values())))))


def hazard_classes(depth: np.ndarray, pop: dict[str, np.ndarray], cell_area: float) -> list[dict]:
    """Land and residents in each depth-only hazard class (``HAZARD_CLASSES``) where ``depth`` floods.

    Flooding is a depth over ``FLOOD_MIN_DEPTH_M``, as in the case stats. ``people`` is the median across population
    products and ``people_low``/``people_high`` the smallest and largest, per class (so the lows of the classes need
    not add up to the low of their total); all three are None without population. Each class is a floor on the
    hazard: the guideline's classes also limit velocity, which is not modelled.
    """
    rows, lower = [], FLOOD_MIN_DEPTH_M
    for name, limit, _ in HAZARD_CLASSES:
        mask = depth > lower if limit is None else (depth > lower) & (depth <= limit)
        each = {k: int(round(float(p[mask].sum()))) for k, p in pop.items()}
        rows.append({"class": name, "land_ha": round(_ha(mask, cell_area), 2),
                     "people": _mid(each) if each else None,
                     "people_low": min(each.values()) if each else None,
                     "people_high": max(each.values()) if each else None})
        lower = limit
    return rows


def hazard_class_summary(coastal: dict[str, np.ndarray], pop: dict[str, np.ndarray], cell_area: float) -> dict:
    """``summary["hazard_classes"]``: the sea's flooding of each result (result key -> coastal depth) by depth-only
    hazard class, with what the classes mean and what they leave out."""
    return {
        "component": "coastal",
        "caveat": HAZARD_CLASS_CAVEAT,
        "not_classed": HAZARD_CLASS_NOT_CLASSED,
        "classes": [{"class": name, "max_depth_m": limit, "meaning": meaning,
                     "label": f"{name}, {meaning} ({HAZARD_CLASS_CAVEAT})"} for name, limit, meaning in HAZARD_CLASSES],
        "results": {key: hazard_classes(depth, pop, cell_area) for key, depth in coastal.items()},
    }


def _people_stats(m: _Model, riv: np.ndarray, coast: np.ndarray, depth: np.ndarray) -> dict:
    """People fields of a case's stats (None without population data). Each is the median across products;
    ``people_flooded_low``/``_high`` are the smallest and largest product."""
    if not m.pop:
        return dict.fromkeys(PEOPLE_FIELDS)
    flooded = depth > FLOOD_MIN_DEPTH_M
    each = _people(m, flooded)
    return {
        "people_total": _mid(_people(m, m.valid)),
        "people_flooded": _mid(each),
        "people_flooded_low": min(each.values()),
        "people_flooded_high": max(each.values()),
        "people_riverine": _mid(_people(m, riv > FLOOD_MIN_DEPTH_M)),
        "people_coastal": _mid(_people(m, coast > FLOOD_MIN_DEPTH_M)),
        "people_coastal_and_riverine": _mid(_people(m, (coast > FLOOD_MIN_DEPTH_M) & (riv > FLOOD_MIN_DEPTH_M))),
        "people_deep": _mid(_people(m, depth >= m.cfg.deep_flood_m)),
        "people_dense_flooded": _mid(_people(m, flooded, dense=True)),
    }


def _block_mean(a: np.ndarray, k: int) -> np.ndarray:
    """Mean over the k x k block centred on each cell (edges use the cells available)."""
    if k <= 1:
        return a
    r = k // 2
    pad = np.pad(a, r)
    ones = np.pad(np.ones_like(a), r)
    c = lambda x: np.pad(x, ((1, 0), (1, 0))).cumsum(0).cumsum(1)  # noqa: E731
    sa, so = c(pad), c(ones)
    win = lambda S: S[k:, k:] - S[:-k, k:] - S[k:, :-k] + S[:-k, :-k]  # noqa: E731
    return win(sa) / np.maximum(win(so), 1)


class _Model:
    """Terrain-derived state shared by every case and stress-test run."""

    def __init__(self, inputs: Inputs, cfg: AnalysisConfig, progress=None):
        dem = inputs.dem
        self.dem, self.cfg = dem, cfg
        self.valid = dem.valid
        self.ca = dem.cell_area
        say = progress or (lambda msg: None)
        say(f"Routing flow over {int(self.valid.sum()):,} cells")
        self.filled = terrain.fill_depressions(dem)  # true terrain: outputs, slopes and HAND heights
        route = self.filled
        self.burned = 0
        if inputs.burn is not None and cfg.burn_depth_m > 0:
            # Stream burning: lower mapped drains and gullies so flow follows them (on flat ground a surface DEM
            # routes water across streets and buildings instead). Only routing uses the burned surface.
            b = (np.nan_to_num(inputs.burn.data) > 0) & self.valid
            self.burned = int(b.sum())
            say(f"Burning {self.burned:,} mapped channel cells {cfg.burn_depth_m:g} m into the routing surface")
            route = terrain.fill_depressions(dem.like(np.where(b, dem.data - cfg.burn_depth_m, dem.data)))
        fdir = terrain.flow_direction(route)
        self.graph = terrain.FlowGraph.from_direction(fdir, route)
        self.route = route
        self.acc = self.graph.accumulate()
        self.weights = np.ones(dem.shape)  # cells of contributing area per cell, incl. upstream inflow
        self.inflow = self._snap_inflow(inputs.inflow, dem) if inputs.inflow else []
        if self.inflow:
            say(f"Adding {sum(p['area_km2'] for p in self.inflow):,.0f} km² of upstream catchment at "
                f"{len(self.inflow)} inflow points")
            self.acc = self.graph.accumulate(self.weights)
        self.slope_pct = terrain.slope(dem)
        self.twi = terrain.topographic_wetness_index(self.acc, terrain.slope(self.filled), dem.cellsize)
        self.streams = terrain.extract_streams(self.acc, dem.cellsize, cfg.stream_threshold_km2)
        self.hand, self.drain = terrain.height_above_nearest_drainage(self.route, self.graph, self.streams,
                                                                      heights=self.filled)
        self.basins = terrain.label_basins(self.graph, max(1, int(cfg.min_basin_km2 * M2_PER_KM2 / self.ca)))

        if inputs.landcover is not None:
            lc = inputs.landcover.data
        else:
            lc = np.where(self.valid, DEFAULT_LANDCOVER_CLASS, np.nan)  # assume meadow if unknown
        self.landuses = {"existing": lc}
        if inputs.proposed_landcover is not None:
            self.landuses["proposed"] = inputs.proposed_landcover.data
        self.plan_state = "proposed" if "proposed" in self.landuses else "existing"
        hsg = inputs.soils.data if inputs.soils is not None else None
        self.cn = {k: runoff.curve_number(v, hsg, cfg.default_hsg) for k, v in self.landuses.items()}

        if inputs.sea_mask is not None:
            self.sea = np.nan_to_num(inputs.sea_mask.data) > 0
        elif cfg.coastal_level_m is not None:
            self.sea = flood.default_sea_mask(dem.data, cfg.sea_level_datum_m)
        else:
            self.sea = np.zeros(dem.shape, dtype=bool)
        self.water = (lc == 1) | self.sea | self.streams
        self.land = self.valid & ~self.water
        self.base_acc_vol: np.ndarray | None = None
        self.pop = {k: np.where(self.valid, np.nan_to_num(r.data), 0.0) for k, r in inputs.population.items()}
        # Very dense cells per product, judged on ~90 m blocks: single 30 m cells of a resampled grid are noisy
        self.dense = {k: _block_mean(p, cfg.dense_block_cells) / (self.ca / M2_PER_KM2) >= cfg.dense_people_km2
                      for k, p in self.pop.items()}
        self.informal = (np.nan_to_num(inputs.informal.data) > 0) & self.valid if inputs.informal is not None else None
        self.informal_people = (np.nan_to_num(inputs.informal_people.data) if inputs.informal_people is not None
                                else None)
        self.bluespots = None
        self.cloudburst_full: dict[str, int] = {}  # result key -> bluespots filled to the brim
        if cfg.cloudburst_mm:
            say("Finding bluespots (hollows that fill in a cloudburst)")
            level = cloudburst.hollow_level(dem)
            self.bluespots = cloudburst.find_bluespots(dem.data, level.data, self.valid & ~self.sea, self.graph,
                                                       self.ca, cfg.bluespot_min_depth_m)
        self.storm = inputs.storm_grid.data if inputs.storm_grid is not None else cfg.storm_mm
        self.storm_mean = float(np.nanmean(np.where(self.valid, self.storm, np.nan))) \
            if inputs.storm_grid is not None else float(cfg.storm_mm)

    def _snap_inflow(self, points: list[dict], dem: Raster) -> list[dict]:
        """Add each inflow's area (in cells) at the highest-accumulation valid cell near it."""
        nr, nc = dem.shape
        top = dem.yll + nr * dem.cellsize
        acc = np.nan_to_num(self.acc, nan=-1)
        snapped = []
        for p in points:
            r, c = int((top - p["y"]) // dem.cellsize), int((p["x"] - dem.xll) // dem.cellsize)
            k = max(1, int(math.ceil(p.get("radius_m", INFLOW_SNAP_RADIUS_CELLS * dem.cellsize) / dem.cellsize)))
            r0, r1, c0, c1 = max(0, r - k), min(nr, r + k + 1), max(0, c - k), min(nc, c + k + 1)
            if r0 >= r1 or c0 >= c1:
                continue
            win = acc[r0:r1, c0:c1]
            if win.max() < 0:
                continue
            i, j = np.unravel_index(int(np.argmax(win)), win.shape)
            self.weights[r0 + i, c0 + j] += p["area_km2"] * M2_PER_KM2 / self.ca
            snapped.append({**p, "row": int(r0 + i), "col": int(c0 + j)})
        return snapped

    def simulate(self, precip_mm, slr_m: float, state: str):
        cfg = self.cfg
        q_mm = runoff.scs_runoff_depth(precip_mm, self.cn[state], cfg.ia_ratio)
        # Inflowing catchment is assumed to produce the runoff depth of the cell it enters at.
        acc_vol = self.graph.accumulate(q_mm / MM_PER_M * self.ca * self.weights)
        if self.base_acc_vol is None:
            self.base_acc_vol = acc_vol  # first run = baseline climate, existing land use
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.where(self.base_acc_vol > 0, acc_vol / self.base_acc_vol, 1.0)
        stage = flood.drainage_stage(
            self.drain, self.acc, self.dem.cellsize, cfg.flood_stage_m,
            cfg.stage_ref_area_km2, cfg.stage_area_exponent, ratio, cfg.stage_max_m,
        )
        riv = flood.riverine_depth(self.hand, stage)
        if cfg.coastal_level_m is not None and self.sea.any():
            coast = flood.coastal_depth(self.dem.data, self.sea, cfg.coastal_level_m + slr_m)
        else:
            coast = np.zeros(self.dem.shape)
        riv[~self.land] = 0.0
        coast[~self.land] = 0.0
        return q_mm, riv, coast

    def simulate_cloudburst(self, mult: float, state: str) -> tuple[np.ndarray, dict]:
        """Ponding depth from the cloudburst storm times ``mult``, and its totals."""
        cfg, bs = self.cfg, self.bluespots
        p = cfg.cloudburst_mm * mult
        q = np.nan_to_num(runoff.scs_runoff_depth(p, self.cn[state], cfg.ia_ratio))
        sewered = np.isin(self.landuses[state], DEVELOPED_CLASSES)
        q = np.where(sewered, np.maximum(0.0, q - cfg.drainage_mm), q)
        vol = np.where(self.valid & ~self.sea, q, 0.0) / MM_PER_M * self.ca
        local = np.bincount(bs.to_spot.ravel(), weights=vol.ravel(), minlength=bs.count + 1)
        stored, out = cloudburst.fill_and_spill(bs, local)
        depth = cloudburst.ponding_depth(bs, stored, self.dem.shape, self.ca)
        depth[~self.valid] = 0.0
        full = int(np.sum(stored[1:] >= bs.capacity_m3[1:] - BLUESPOT_FULL_TOLERANCE_M3))
        return depth, {"precip_mm": round(p, 1), "stored_m3": round(float(stored.sum())), "spilled_m3": round(out),
                       "bluespots_full": full}

    def volume(self, q_mm: np.ndarray, mask: np.ndarray | None = None) -> float:
        m = self.valid if mask is None else mask
        return float(np.nansum(q_mm[m]) / MM_PER_M * self.ca)


def run_analysis(
    inputs: Inputs,
    config: AnalysisConfig | None = None,
    catalog: dict[str, ClimateCase] | None = None,
    progress=None,
) -> AnalysisResult:
    cfg = config or AnalysisConfig()
    if cfg.baseline_gwl_c is None:
        raise ValueError(
            "baseline_gwl_c is required: the global warming level (degC above 1850-1900) "
            "represented by the baseline rainfall record. Uplift is applied from this level "
            "to avoid double counting trends already in the record (e.g. about 0.35 for NOAA "
            "Atlas 14, 0.87 for ERA5 1991-2020; see docs/rainfall-records.md)."
        )
    dem = inputs.dem
    for name in ("landcover", "soils", "proposed_landcover", "sea_mask", "storm_grid"):
        r = getattr(inputs, name)
        if r is not None:
            dem.check_aligned(r, name)

    catalog = catalog or default_cases()
    names = list(dict.fromkeys([BASELINE_CASE, *cfg.cases]))
    cases = [parse_case(n, catalog) if n != BASELINE_CASE else catalog[BASELINE_CASE] for n in names]
    by_name = {c.name: c for c in cases}
    for role_name in (cfg.stormwater_case, cfg.zoning_case, cfg.highend_case):
        if role_name is not None and role_name not in by_name:
            raise ValueError(f"case {role_name!r} is assigned a role but is not in cases {names}")

    say = progress or (lambda msg: None)
    m = _Model(inputs, cfg, progress)
    ca = m.ca

    # ---- Case runs -----------------------------------------------------------
    results: list[CaseResult] = []
    for state in m.landuses:
        developed = np.isin(m.landuses[state], DEVELOPED_CLASSES)
        for case in cases:
            say(f"Simulating {case.name} with {state} land use")
            mult = case.rain_multiplier(cfg.storm_duration_h, cfg.baseline_gwl_c)
            p = m.storm_mean * mult
            q_mm, riv, coast = m.simulate(m.storm * mult, case.slr_m, state)
            depth = np.maximum(riv, coast)
            flooded = depth > FLOOD_MIN_DEPTH_M
            stats = {
                "case": case.name,
                "label": case.label,
                "landuse": state,
                "gwl_c": case.gwl_c if case.gwl_c is not None else cfg.baseline_gwl_c,
                "rain_tier": case.rain_tier if case.gwl_c is not None else "-",
                "year": case.year,
                "precip_mm": round(p, 1),
                "precip_change_pct": round((mult - 1) * PERCENT, 1),
                "sea_level_rise_m": case.slr_m,
                "mean_runoff_mm": round(float(np.nanmean(q_mm[m.valid])), 1),
                "runoff_volume_m3": round(m.volume(q_mm)),
                "flooded_land_ha": round(_ha(flooded, ca), 2),
                "riverine_flooded_ha": round(_ha(riv > FLOOD_MIN_DEPTH_M, ca), 2),
                "coastal_flooded_ha": round(_ha(coast > FLOOD_MIN_DEPTH_M, ca), 2),
                "coastal_and_riverine_ha": round(_ha((coast > FLOOD_MIN_DEPTH_M) & (riv > FLOOD_MIN_DEPTH_M), ca), 2),
                "deep_flooded_ha": round(_ha(depth >= cfg.deep_flood_m, ca), 2),
                "developed_flooded_ha": round(_ha(flooded & developed, ca), 2),
                "developed_ha": round(_ha(developed, ca), 2),
                **_people_stats(m, riv, coast, depth),
                **dict.fromkeys(PLUVIAL_FIELDS),
            }
            pluvial = ponded = None
            if m.bluespots is not None:
                pluvial, info = m.simulate_cloudburst(case.rain_multiplier(cfg.cloudburst_duration_h, cfg.baseline_gwl_c),
                                                      state)
                ponded = (pluvial > FLOOD_MIN_DEPTH_M) & m.land
                stats.update(pluvial_mm=info["precip_mm"], pluvial_flooded_ha=round(_ha(ponded, ca), 2),
                             pluvial_stored_m3=info["stored_m3"], pluvial_spilled_m3=info["spilled_m3"],
                             developed_pluvial_ha=round(_ha(ponded & developed, ca), 2),
                             people_pluvial=_mid(_people(m, ponded)) if m.pop else None)
                m.cloudburst_full[f"{case.name}/{state}"] = info["bluespots_full"]
                pluvial = pluvial.astype(np.float32)
            results.append(CaseResult(case, state, p, q_mm.astype(np.float32), riv.astype(np.float32),
                                      coast.astype(np.float32), stats, pluvial, flood_source(riv, coast, ponded)))

    key = lambda name: f"{name}/{m.plan_state}"  # noqa: E731
    roles = {
        "baseline": f"{BASELINE_CASE}/existing",
        "stormwater": key(cfg.stormwater_case),
        "zoning": key(cfg.zoning_case),
    }
    if cfg.highend_case:
        roles["highend"] = key(cfg.highend_case)
    get = lambda role: next(r for r in results if r.key == roles[role])  # noqa: E731
    base, zoning = get("baseline"), get("zoning")

    climate_emergent = zoning.flooded & ~base.flooded
    highend_flood = get("highend").flooded if "highend" in roles else np.zeros(dem.shape, bool)

    # ---- Planning zones ------------------------------------------------------
    d = zoning.flood_depth
    land = m.land
    twi_threshold = float(np.nanpercentile(m.twi[land], cfg.wet_twi_percentile)) if land.any() else np.inf
    zones = np.zeros(dem.shape, dtype=np.int8)
    zones[m.valid] = ZONE_PREFERRED
    zones[land & (np.nan_to_num(m.twi) >= twi_threshold)] = ZONE_GI
    zones[land & (m.slope_pct >= cfg.steep_slope_pct)] = ZONE_STEEP
    zones[land & (d > FLOOD_MIN_DEPTH_M)] = ZONE_ADAPT
    zones[land & (d >= cfg.deep_flood_m)] = ZONE_CONSERVE
    zones[m.valid & m.water] = ZONE_BLUE

    say("Summarising basins, stress test and insights")
    basin_table = _basin_table(m, base, get("stormwater"), zoning, zones)
    stress = _stress_test(m, base, cases)
    if cfg.ensemble:
        say(f"Simulating {len(cfg.ensemble)} climate-model ensemble members")
    ensemble = _ensemble(m, base, cfg)
    summary = _summary(m, results, roles, zones, climate_emergent, highend_flood, basin_table, stress, cases)
    if ensemble or cfg.ensemble_pathways:
        summary["ensemble"] = _ensemble_summary(ensemble, cfg, cases)
    insights = _insights(summary, basin_table, stress, results, roles, cfg)

    return AnalysisResult(
        cfg, inputs, m.filled, m.graph, m.acc, m.slope_pct, m.twi, m.streams, m.hand, m.basins, m.sea,
        results, roles, zones, climate_emergent, highend_flood, basin_table, stress, summary, insights,
        stream_order=terrain.strahler_order(m.graph, m.streams), ensemble=ensemble,
    )


def basin_sums(basins: np.ndarray, values: np.ndarray) -> np.ndarray:
    """Per-basin sums of ``values`` (NaN-safe) indexed by basin id, in one pass."""
    return np.bincount(basins.ravel(), weights=np.nan_to_num(values.ravel().astype(float)),
                       minlength=int(basins.max()) + 1)


def _basin_table(m: _Model, base: CaseResult, central: CaseResult, upper: CaseResult, zones) -> list[dict]:
    cfg, ca = m.cfg, m.ca
    b = m.basins
    n = np.bincount(b.ravel(), minlength=int(b.max()) + 1)
    imp_exist = basin_sums(b, runoff.impervious_fraction(m.landuses["existing"]))
    imp_plan = basin_sums(b, runoff.impervious_fraction(m.landuses[m.plan_state]))
    vol = lambda r: basin_sums(b, r.runoff_mm) / MM_PER_M * ca  # noqa: E731
    v_base, v_c, v_u = vol(base), vol(central), vol(upper)
    gi = basin_sums(b, zones == ZONE_GI)
    fl_b, fl_u = basin_sums(b, base.flooded), basin_sums(b, upper.flooded)
    rows = []
    for i in np.flatnonzero(n[1:]) + 1:
        det_c, det_u = max(0.0, v_c[i] - v_base[i]), max(0.0, v_u[i] - v_base[i])
        rows.append({
            "basin": int(i),
            "area_ha": round(float(n[i] * ca / M2_PER_HA), 2),
            "impervious_existing_pct": round(float(imp_exist[i] / n[i]) * PERCENT, 1),
            "impervious_plan_pct": round(float(imp_plan[i] / n[i]) * PERCENT, 1),
            "runoff_baseline_m3": round(float(v_base[i])),
            "runoff_central_m3": round(float(v_c[i])),
            "runoff_upper_m3": round(float(v_u[i])),
            "detention_central_m3": round(det_c),
            "detention_upper_m3": round(det_u),
            "gi_footprint_central_ha": round(det_c / cfg.gi_storage_depth_m / M2_PER_HA, GI_FOOTPRINT_DECIMALS),
            "gi_footprint_upper_ha": round(det_u / cfg.gi_storage_depth_m / M2_PER_HA, GI_FOOTPRINT_DECIMALS),
            "gi_opportunity_ha": round(float(gi[i] * ca / M2_PER_HA), 2),
            "flooded_baseline_pct": round(float(fl_b[i] / n[i] * PERCENT), 1),
            "flooded_zoning_pct": round(float(fl_u[i] / n[i] * PERCENT), 1),
        })
    rows.sort(key=lambda r: r["detention_central_m3"], reverse=True)
    return rows


def _stress_test(m: _Model, base: CaseResult, cases: list[ClimateCase]) -> list[dict]:
    """Decision scaling: sweep rainfall uplift on the plan, sea level held at present."""
    cfg, ca = m.cfg, m.ca
    developed = np.isin(m.landuses[m.plan_state], DEVELOPED_CLASSES)
    v_base = m.volume(base.runoff_mm)
    rows = []
    for u in cfg.stress_uplifts_pct:
        q_mm, riv, coast = m.simulate(m.storm * (1 + u / float(PERCENT)), 0.0, m.plan_state)
        flooded = np.maximum(riv, coast) > FLOOD_MIN_DEPTH_M
        v = m.volume(q_mm)
        rows.append({
            "rain_uplift_pct": u,
            "runoff_volume_m3": round(v),
            "detention_needed_m3": round(max(0.0, v - v_base)),
            "flooded_land_ha": round(_ha(flooded, ca), 2),
            "developed_flooded_ha": round(_ha(flooded & developed, ca), 2),
            "people_flooded": _mid(_people(m, flooded)) if m.pop else None,
            "cases_near": [
                c.name for c in cases if c.gwl_c is not None
                and abs(c.rain_uplift_pct(cfg.storm_duration_h, cfg.baseline_gwl_c) - u)
                <= _half_step(cfg.stress_uplifts_pct, u)
            ],
        })
    return rows


def _ensemble(m: _Model, base: CaseResult, cfg: AnalysisConfig) -> list[dict]:
    """One row per climate-model member, with the planned land use.

    Members are binned by GWL (``ensemble_gwl_step_c``) and sea level (0.01 m);
    each bin is simulated once. Binning moves rainfall by well under 1%.
    """
    if not cfg.ensemble:
        return []
    ca, step = m.ca, cfg.ensemble_gwl_step_c
    developed = np.isin(m.landuses[m.plan_state], DEVELOPED_CLASSES)
    v_base = m.volume(base.runoff_mm)
    cache: dict[tuple[float, float], dict] = {}
    rows = []
    for mem in cfg.ensemble:
        key = (round(round(mem.gwl_c / step) * step, GWL_BIN_DECIMALS), round(mem.slr_m, 2))
        if key not in cache:
            mult = RAIN_TIERS[cfg.ensemble_tier].multiplier(cfg.storm_duration_h, key[0] - cfg.baseline_gwl_c)
            q_mm, riv, coast = m.simulate(m.storm * mult, key[1], m.plan_state)
            flooded = np.maximum(riv, coast) > FLOOD_MIN_DEPTH_M
            cache[key] = {
                "rain_uplift_pct": round((mult - 1) * PERCENT, 1),
                "flooded_land_ha": round(_ha(flooded, ca), 2),
                "riverine_flooded_ha": round(_ha(riv > FLOOD_MIN_DEPTH_M, ca), 2),
                "coastal_flooded_ha": round(_ha(coast > FLOOD_MIN_DEPTH_M, ca), 2),
                "developed_flooded_ha": round(_ha(flooded & developed, ca), 2),
                "climate_emergent_ha": round(_ha(flooded & ~base.flooded, ca), 2),
                "detention_m3": round(max(0.0, m.volume(q_mm) - v_base)),
                "people_flooded": _mid(_people(m, flooded)) if m.pop else None,
            }
        rows.append({"model": mem.model, "scenario": mem.scenario, "year": mem.year, "gwl_c": mem.gwl_c,
                     "gwl_bin_c": key[0], "slr_m": key[1], **cache[key]})
    return rows


ENSEMBLE_METRICS = ("gwl_c", "rain_uplift_pct", "flooded_land_ha", "developed_flooded_ha", "climate_emergent_ha",
                    "detention_m3")


def _ensemble_summary(rows: list[dict], cfg: AnalysisConfig, cases: list[ClimateCase]) -> dict:
    """Spread across models for each scenario and year (min, p10, median, p90, max), with coverage, and the
    timing of each case's warming level across models."""
    groups: dict[tuple[str, int], list[dict]] = {}
    for r in rows:
        groups.setdefault((r["scenario"], r["year"]), []).append(r)
    in_file: dict[str, int] = {}
    for _, scn in cfg.ensemble_pathways:
        in_file[scn] = in_file.get(scn, 0) + 1
    spread = []
    for (scn, year), rs in sorted(groups.items()):
        entry = {"scenario": scn, "year": year, "models": len(rs), "models_in_scenario": in_file.get(scn, len(rs))}
        for k in ENSEMBLE_METRICS + (("people_flooded",) if rs[0].get("people_flooded") is not None else ()):
            v = np.array([r[k] for r in rs], float)
            entry[k] = {q: round(float(x), 2) for q, x in zip(SPREAD_PERCENTILES,
                                                              np.percentile(v, list(SPREAD_PERCENTILES.values())))}
        spread.append(entry)
    scenarios = sorted({r["scenario"] for r in rows}) or None
    levels = {c.name: c.gwl_c for c in cases if c.gwl_c is not None}
    return {"rain_tier": cfg.ensemble_tier, "members": len(rows),
            "simulations": len({(r["gwl_bin_c"], r["slr_m"]) for r in rows}), "spread": spread,
            "timing": gwl_timing(cfg.ensemble_pathways, levels, scenarios) if cfg.ensemble_pathways else [],
            "notes": list(cfg.ensemble_notes)}


def _population_summary(m: _Model, results, roles, zones, emergent) -> dict:
    """Residents by product, case, planning zone and density, for the report and pages."""
    cfg = m.cfg
    by_role = {role: next(r for r in results if r.key == key) for role, key in roles.items()}
    zs = by_role["zoning"].stats
    lo, hi = cfg.dense_uplift
    out = {
        "products": list(m.pop),
        "headline": "median across products",
        "total": _people(m, m.valid),
        "flooded": {r.key: _people(m, r.flooded) for r in results},
        "climate_emergent": _people(m, emergent),
        "zones": {ZONES[z][0]: _mid(_people(m, zones == z)) for z in ZONES},
        "dense_people_km2": cfg.dense_people_km2,
        "dense_block_m": cfg.dense_block_cells * m.dem.cellsize,
        "dense_share_of_flooded_pct": round(PERCENT * zs["people_dense_flooded"] / max(1, zs["people_flooded"]), 1),
        # If very dense cells hold lo-hi times what the maps show, exposure would be:
        "dense_uplift": [lo, hi],
        "sensitivity": {role: [round(r.stats["people_flooded"] + (f - 1) * r.stats["people_dense_flooded"])
                               for f in (lo, hi)] for role, r in by_role.items()},
    }
    if m.informal is not None:
        ca = m.ca
        inf = {"area_ha": round(_ha(m.informal, ca), 2), "by_role": {}}
        for role, r in by_role.items():
            hit = m.informal & r.flooded
            row = {"flooded_ha": round(_ha(hit, ca), 2), "people_flooded_grid": _mid(_people(m, hit))}
            if m.informal_people is not None:
                row["people_flooded_community"] = int(round(float(m.informal_people[hit].sum())))
            inf["by_role"][role] = row
        inf["people_grid"] = _mid(_people(m, m.informal))
        if m.informal_people is not None:
            inf["people_community"] = int(round(float(m.informal_people[m.informal].sum())))
        out["informal"] = inf
    return out


def _half_step(values: list[float], v: float) -> float:
    s = sorted(values)
    i = s.index(v)
    gaps = [b - a for a, b in zip(s, s[1:])] or [0]
    return (gaps[min(i, len(gaps) - 1)]) / 2


def _summary(m, results, roles, zones, emergent, highend, basin_table, stress, cases) -> dict:
    cfg, ca, dem = m.cfg, m.ca, m.dem
    zone_ha = {ZONES[z][0]: round(_ha(zones == z, ca), 2) for z in ZONES}
    total_ha = _ha(m.valid, ca)
    summary = {
        "site_area_ha": round(total_ha, 2),
        "cellsize_m": dem.cellsize,
        "elevation_range_m": [round(float(np.nanmin(dem.data)), 2), round(float(np.nanmax(dem.data)), 2)],
        "roles": roles,
        "assumptions": {
            "baseline_gwl_c": cfg.baseline_gwl_c,
            "storm_mm": round(m.storm_mean, 1),
            "storm_spatially_varying": not np.isscalar(m.storm),
            "storm_duration_h": cfg.storm_duration_h,
            "uplift_convention": "compounded (1 + rate) ** (GWL_case - GWL_baseline)",
            "method": {name: getattr(cfg, name) for name in METHOD_SCENARIOS},
            "rain_tiers": {
                t.name: {"rate_at_duration_pct_per_c": round(t.rate(cfg.storm_duration_h) * PERCENT, 1),
                         "provenance": t.provenance}
                for t in RAIN_TIERS.values()
            },
            "cases": [
                {"name": c.name, "label": c.label, "gwl_c": c.gwl_c, "rain_tier": c.rain_tier,
                 "rain_uplift_pct": round(c.rain_uplift_pct(cfg.storm_duration_h, cfg.baseline_gwl_c), 1),
                 "slr_m": c.slr_m, "year": c.year, "provenance": c.provenance}
                for c in cases
            ],
            "flood_stage_m": cfg.flood_stage_m,
            "coastal_level_m": cfg.coastal_level_m,
            "upstream_inflow": [{k: p[k] for k in ("x", "y", "area_km2")} for p in m.inflow],
        },
        "cases": [r.stats for r in results],
        "zones_ha": zone_ha,
        "zones_pct": {k: round(v / total_ha * PERCENT, 1) for k, v in zone_ha.items()},
        "climate_emergent_flood_ha": round(_ha(emergent, ca), 2),
        "highend_flood_ha": round(_ha(highend, ca), 2),
        "detention_central_m3": int(sum(r["detention_central_m3"] for r in basin_table)),
        "detention_upper_m3": int(sum(r["detention_upper_m3"] for r in basin_table)),
        "stress_test": stress,
    }
    if m.pop:
        summary["population"] = _population_summary(m, results, roles, zones, emergent)
    if cfg.coastal_level_m is not None:
        summary["hazard_classes"] = hazard_class_summary({r.key: r.coastal_depth for r in results}, m.pop, m.ca)
    if m.bluespots is not None:
        bs = m.bluespots
        summary["cloudburst"] = {
            "storm_mm": cfg.cloudburst_mm, "duration_h": cfg.cloudburst_duration_h, "drainage_mm": cfg.drainage_mm,
            "bluespot_min_depth_m": cfg.bluespot_min_depth_m, "bluespots": bs.count,
            "capacity_m3": round(float(bs.capacity_m3.sum())),
            "bluespot_area_ha": round(_ha(bs.labels > 0, ca), 2),
            "rain_uplift_pct": {c.name: round(c.rain_uplift_pct(cfg.cloudburst_duration_h, cfg.baseline_gwl_c), 1)
                                for c in cases},
            "bluespots_full": m.cloudburst_full,
        }
    if m.plan_state == "proposed":
        new_dev = np.isin(m.landuses["proposed"], DEVELOPED_CLASSES) & ~np.isin(m.landuses["existing"], DEVELOPED_CLASSES)
        summary["proposed_development"] = {
            "new_developed_ha": round(_ha(new_dev, ca), 2),
            "new_developed_in_conserve_ha": round(_ha(new_dev & (zones == ZONE_CONSERVE), ca), 2),
            "new_developed_in_adapt_ha": round(_ha(new_dev & (zones == ZONE_ADAPT), ca), 2),
            "new_developed_in_steep_ha": round(_ha(new_dev & (zones == ZONE_STEEP), ca), 2),
            "new_developed_on_gi_opportunity_ha": round(_ha(new_dev & (zones == ZONE_GI), ca), 2),
            "new_developed_in_climate_emergent_ha": round(_ha(new_dev & emergent, ca), 2),
            "new_developed_in_highend_flood_ha": round(_ha(new_dev & highend, ca), 2),
        }
    return summary


def _q(x: float) -> str:
    """Readable quantity: thousands separators for large values, 3 significant digits otherwise."""
    return f"{x:,.0f}" if abs(x) >= WHOLE_QUANTITY_FROM else f"{x:.3g}"


def _insights(summary, basin_table, stress, results, roles, cfg) -> list[dict]:
    out: list[dict] = []

    def add(level: str, title: str, detail: str) -> None:
        out.append({"level": level, "title": title, "detail": detail})

    get = lambda role: next(r for r in results if r.key == roles[role])  # noqa: E731
    base, sw, zo = get("baseline"), get("stormwater"), get("zoning")
    bs, ss, zs = base.stats, sw.stats, zo.stats
    dur = cfg.storm_duration_h
    a_spatial = summary["assumptions"].get("storm_spatially_varying", False)

    add("info", "Design rainfall range",
        f"The {bs['precip_mm']:g} mm{' (area mean)' if a_spatial else ''}, {dur:g}-h baseline storm (record at +{cfg.baseline_gwl_c:g} °C) becomes "
        f"{ss['precip_mm']:g} mm in the {sw.case.label} case (+{ss['precip_change_pct']:g}%) and "
        f"{zs['precip_mm']:g} mm in the {zo.case.label} case (+{zs['precip_change_pct']:g}%). "
        "Use the central value for sizing and the upper value for zoning and stress tests.")

    pop = summary.get("population")
    if pop and bs["people_flooded"] is not None:
        n = len(pop["products"])
        rng = (f" (median of {n} population maps; {_q(bs['people_flooded_low'])}–{_q(bs['people_flooded_high'])})"
               if n > 1 else "")
        lo, hi = pop["sensitivity"]["baseline"]
        add("critical" if bs["people_flooded"] > 0 else "info", "People in the flood extent",
            f"About {_q(bs['people_flooded'])} residents{rng} live in today's 100-year flood extent, "
            f"{_q(zs['people_flooded'])} in the {zo.case.label} case. This is exposure, not displacement. "
            f"{pop['dense_share_of_flooded_pct']:g}% of those in the {zo.case.label} case live in very dense areas "
            f"(≥ {pop['dense_people_km2']:,.0f} people/km²), where gridded population is least reliable and informal "
            f"settlements are most often undercounted; if those areas hold {pop['dense_uplift'][0]:g}–"
            f"{pop['dense_uplift'][1]:g} times what the maps show, today's exposure would be {_q(lo)}–{_q(hi)}.")

    if bs["runoff_volume_m3"] > 0:
        dv = (ss["runoff_volume_m3"] / bs["runoff_volume_m3"] - 1) * PERCENT
        drivers = "climate change and the proposed plan" if sw.landuse == "proposed" else "climate change"
        add("warning" if dv > RUNOFF_RISE_WARNING_PCT else "info", "Stormwater storage",
            f"Runoff rises {dv:+.0f}% in the central case from {drivers}. Holding it to today's volume needs "
            f"~{summary['detention_central_m3']:,} m³ of storage (central) to "
            f"~{summary['detention_upper_m3']:,} m³ (upper).")

    if sw.landuse == "proposed" and bs["runoff_volume_m3"] > 0:
        clim_only = next((r for r in results if r.case.name == sw.case.name and r.landuse == "existing"), None)
        total = ss["runoff_volume_m3"] - bs["runoff_volume_m3"]
        if clim_only and total > 0:
            c = clim_only.stats["runoff_volume_m3"] - bs["runoff_volume_m3"]
            add("info", "Attribution of runoff increase",
                f"In the central case {max(c, 0) / total * PERCENT:.0f}% of the added runoff comes from climate "
                f"change and {max(total - c, 0) / total * PERCENT:.0f}% from the proposed land-use change.")

    emergent = summary["climate_emergent_flood_ha"]
    add("warning" if emergent > 0 else "info", "Climate-emergent flood zone",
        f"{_q(emergent)} ha that is dry in today's design flood floods in the zoning case "
        f"(flooded land {_q(bs['flooded_land_ha'])} → {_q(zs['flooded_land_ha'])} ha). "
        "Regulate to the future flood line, not today's.")

    if zs["coastal_flooded_ha"] > 0:
        both = (f"{_q(zs['coastal_and_riverine_ha'])} ha of it also floods from the rivers "
                f"({_q(bs['coastal_and_riverine_ha'])} ha today), so the coastal and riverine areas overlap: don't "
                "add them. " if zs["coastal_and_riverine_ha"] > 0 else "None of it also floods from the rivers. ")
        add("warning", "Sea-level rise exposure",
            f"{_q(zs['coastal_flooded_ha'])} ha is inundated from the coast with {zo.case.slr_m:g} m of "
            f"sea-level rise (vs {_q(bs['coastal_flooded_ha'])} ha today). {both}Include sea-level rise in outfall "
            "tailwater for coastal drainage design.")

    if "highend" in roles and summary["highend_flood_ha"] > 0:
        add("warning", "High-end storyline",
            f"{_q(summary['highend_flood_ha'])} ha floods under the high-end storyline. Keep critical facilities "
            "(hospitals, emergency services, substations, water treatment) out of this footprint.")

    if zs["developed_flooded_ha"] > 0:
        add("critical", "Development in the future floodplain",
            f"{_q(zs['developed_flooded_ha'])} ha of {'planned' if zo.landuse == 'proposed' else 'existing'} "
            "developed land lies in the zoning-case flood extent.")

    pd = summary.get("proposed_development")
    if pd:
        bad = pd["new_developed_in_conserve_ha"] + pd["new_developed_in_adapt_ha"]
        if bad > 0:
            add("critical", "Master-plan conflicts",
                f"{_q(bad)} ha of new development is sited in future flood zones "
                f"({_q(pd['new_developed_in_conserve_ha'])} ha Conserve, {_q(pd['new_developed_in_adapt_ha'])} ha Adapt); "
                f"{_q(pd['new_developed_in_climate_emergent_ha'])} ha of it would look safe on present-day maps.")
        if pd["new_developed_on_gi_opportunity_ha"] > 0:
            add("warning", "Development on natural drainage",
                f"{_q(pd['new_developed_on_gi_opportunity_ha'])} ha of new development covers high-wetness "
                "areas best reserved for green stormwater infrastructure.")

    if stress:
        d0 = stress[0]["developed_flooded_ha"]
        threshold = next((s for s in stress[1:]
                          if s["developed_flooded_ha"] - d0 >= max(STRESS_RISE_MIN_HA, STRESS_RISE_MIN_FRACTION * d0)), None)
        marks = ", ".join(
            f"{c['name']} ≈ +{c['rain_uplift_pct']:g}%" for c in summary["assumptions"]["cases"] if c["gwl_c"] is not None
        )
        if threshold:
            add("warning", "Stress test (decision scaling)",
                f"Holding sea level at present, flooding of developed land starts climbing noticeably at about +{threshold['rain_uplift_pct']:g}% "
                f"design rainfall ({_q(d0)} → {_q(threshold['developed_flooded_ha'])} ha). Cases: {marks}.")
        else:
            add("info", "Stress test (decision scaling)",
                f"Holding sea level at present, developed-land flooding stays near {_q(d0)} ha up to +{stress[-1]['rain_uplift_pct']:g}% rainfall. "
                f"Cases: {marks}.")

    ens = summary.get("ensemble")
    if ens and ens["spread"]:
        parts = [f"{e['year']} {e['scenario']} ({e['models']}/{e['models_in_scenario']} models, "
                 f"+{e['gwl_c']['min']:g} to +{e['gwl_c']['max']:g} °C): "
                 f"{_q(e['developed_flooded_ha']['min'])}–{_q(e['developed_flooded_ha']['max'])} ha "
                 f"(median {_q(e['developed_flooded_ha']['median'])})"
                 for e in ens["spread"]]
        partial = any(e["models"] < e["models_in_scenario"] for e in ens["spread"])
        add("info", "Climate-model spread",
            f"Developed land flooded across {ens['members']} model/scenario/year members, {ens['rain_tier']} rain tier, "
            f"planned land use: " + "; ".join(parts) + ". Models differ in when they reach each warming level; "
            "regional rainfall differences between models are not included."
            + (" Where fewer models than the scenario has are listed, the rest have no warming level for that year in "
               "the data (usually cooler models between levels), so that spread leans warm." if partial else ""))
    if ens and ens.get("timing"):
        zo_case = next((t for t in ens["timing"] if t["case"] == roles["zoning"].split("/")[0]), None)
        if zo_case:
            rows = [t for t in ens["timing"] if t["case"] == zo_case["case"]]
            yr = lambda y, t: str(y) if y is not None else f"after {t['data_until']}"  # noqa: E731
            add("info", "When the zoning case arrives",
                f"Across models, the zoning case's +{zo_case['gwl_c']:g} °C is reached (10th percentile–median–90th) in "
                + "; ".join(f"{t['scenario']}: {yr(t['p10'], t)}–{yr(t['median'], t)}–{yr(t['p90'], t)} "
                            f"({t['reached']}/{t['models']} models by {t['data_until']})" for t in rows)
                + ". Zoning to this case protects against the year the warmer models get there, not just the scenario's date.")

    top = [b for b in basin_table if b["detention_central_m3"] > 0][:3]
    if top:
        parts = [f"basin {b['basin']} ({b['detention_central_m3']:,}–{b['detention_upper_m3']:,} m³ ≈ "
                 f"{_q(b['gi_footprint_central_ha'])}–{_q(b['gi_footprint_upper_ha'])} ha of GI"
                 f"{'; ' + _q(b['gi_opportunity_ha']) + ' ha natural opportunity area' if b['gi_opportunity_ha'] else ''})"
                 for b in top]
        add("info", "Stormwater priorities", "Largest storage needs (central–upper): " + ", ".join(parts) + ".")

    pref = ZONES[ZONE_PREFERRED][0]
    add("info", "Developable land",
        f"{summary['zones_pct'].get(pref, 0):g}% of the site ({_q(summary['zones_ha'][pref])} ha) is in the "
        "Preferred development zone under the zoning case.")

    order = {"critical": 0, "warning": 1, "info": 2}
    out.sort(key=lambda i: order[i["level"]])
    return out
