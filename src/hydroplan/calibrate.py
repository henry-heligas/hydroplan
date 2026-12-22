"""Calibrate the riverine flood stage against reference floodplains: ``hydroplan region calibrate``.

Present-day river extents in hydroplan are set by ``flood_stage_m`` (stage at the
reference drainage area), not by rainfall. This sweeps that one parameter over
inputs prepared once, runs only the present-day case, and scores the riverine
extent against each reference (e.g. official 100-year floodplains) with the
critical success index (see :mod:`hydroplan.compare`).

To guard against overfitting with few references, it also reports a
leave-one-out check: the stage that is best on all *other* references, scored on
each one.
"""

from __future__ import annotations

import dataclasses
import json
import math
import os
from types import SimpleNamespace

import numpy as np

from .compare import BLOCK_MAJORITY, M_PER_KM, _vector_on_grid, reference_on_grid, scores
from .pipeline import FLOOD_MIN_DEPTH_M, M2_PER_HA, run_analysis

# assumption: a reference is scored only within 0.5 km of its own flooding unless its spec says otherwise
REFERENCE_FOCUS_KM = 0.5


@dataclasses.dataclass
class Reference:
    name: str
    path: str
    focus_km: float | None = REFERENCE_FOCUS_KM  # score only near the reference's flooding (it covers one reach)
    threshold: float = FLOOD_MIN_DEPTH_M


def parse_reference(spec: str) -> Reference:
    """``name=path`` or ``name=path:focus_km``."""
    name, _, path = spec.partition("=")
    head, _, tail = path.rpartition(":")
    try:
        return Reference(name, head, float(tail)) if head else Reference(name, path)
    except ValueError:
        return Reference(name, path)


PARAMETERS = {"flood_stage_m": "riverine_depth", "stage_max_m": "riverine_depth", "coastal_level_m": "coastal_depth"}


COMPONENTS = {"riverine": "riverine_depth", "coastal": "coastal_depth", "total": "flood_depth"}


def calibrate_stage(prep, references: list[Reference], stages: list[float], progress=None,
                    parameter: str = "flood_stage_m", cell_m: float | None = None, component: str | None = None,
                    extent: str | None = None) -> dict:
    """CSI (and hit rate, false alarms, bias) of present-day flooding per parameter value and reference.

    ``parameter`` is ``flood_stage_m`` (scored on riverine flooding) or ``coastal_level_m`` (coastal
    flooding). ``cell_m`` coarsens the comparison grid, e.g. to a coarse reference's resolution.
    ``component`` overrides which flooding is scored (riverine, coastal or total, e.g. total for maps
    that combine river and coastal zones). ``extent`` (polygons) limits scoring to where the references
    have coverage, e.g. FEMA FIRM panels on the US side of a border.
    """
    from .compare import block_fraction

    if parameter not in PARAMETERS:
        raise ValueError(f"parameter must be one of {sorted(PARAMETERS)}")
    from .region.sources import dilate

    say = progress or (lambda m: None)
    mg = prep.mg
    grid = SimpleNamespace(crs=mg.crs, shape=mg.shape, transform=mg.transform, bounds=None, res=(mg.cell, mg.cell))
    refs = {}
    for r in references:
        frac = (_vector_on_grid(r.path, grid, None) if r.path.lower().endswith((".geojson", ".gpkg", ".shp", ".json"))
                else reference_on_grid(r.path, _RasterGrid(mg), r.threshold)[0])
        wet = frac >= BLOCK_MAJORITY
        if not wet.any():
            raise ValueError(f"reference {r.name} shows no flooding on the grid")
        focus = dilate(wet, math.ceil(r.focus_km * M_PER_KM / mg.cell)) if r.focus_km else np.ones(mg.shape, bool)
        refs[r.name] = (wet, focus)

    covered = _vector_on_grid(extent, grid, None) >= BLOCK_MAJORITY if extent else np.ones(mg.shape, bool)
    depth_attr = COMPONENTS[component] if component else PARAMETERS[parameter]
    base_cfg = dataclasses.replace(prep.cfg, cases=["present"], stormwater_case="present", zoning_case="present",
                                   highend_case=None, stress_uplifts_pct=[0.0], ensemble=[], ensemble_pathways={})
    k = max(1, round((cell_m or mg.cell) / mg.cell))

    def agg(a: np.ndarray) -> np.ndarray:
        return block_fraction(a, k) >= BLOCK_MAJORITY

    rows = []
    for st in stages:
        say(f"{parameter} = {st:g}")
        res = run_analysis(prep.inputs, dataclasses.replace(base_cfg, **{parameter: st}), prep.catalog)
        run_wet = getattr(res.role("baseline"), depth_attr) > FLOOD_MIN_DEPTH_M
        land = (res.zones > 0) & (res.zones != 1) & covered
        row = {"value": st}
        for name, (wet, focus) in refs.items():
            row[name] = dataclasses.asdict(scores(agg(run_wet), agg(wet), agg(land & focus), (k * mg.cell) ** 2 / M2_PER_HA))
        rows.append(row)

    def best(names):
        return max(rows, key=lambda r: np.mean([r[n]["critical_success_index"] or 0 for n in names]))["value"]

    names = list(refs)
    joint = best(names)
    loo = {}
    for n in names:
        others = [m for m in names if m != n]
        if others:
            st = best(others)
            loo[n] = {"stage_from_others": st,
                      "csi": next(r for r in rows if r["value"] == st)[n]["critical_success_index"],
                      "csi_at_own_best": next(r for r in rows if r["value"] == best([n]))[n]["critical_success_index"]}
    return {"parameter": parameter, "stage_ref_area_km2": prep.cfg.stage_ref_area_km2,
            "references": [dataclasses.asdict(r) for r in references], "sweep": rows,
            "best_joint": joint, "best_each": {n: best([n]) for n in names}, "leave_one_out": loo}


class _RasterGrid:
    """Minimal rasterio-dataset-like view of a MetricGrid for :func:`reference_on_grid`."""

    def __init__(self, mg):
        from rasterio.crs import CRS

        self.crs, self.shape, self.transform = CRS.from_string(mg.crs), mg.shape, mg.transform
        x0, y1 = mg.west, mg.north
        self.bounds = (x0, y1 - mg.shape[0] * mg.cell, x0 + mg.shape[1] * mg.cell, y1)
        self.res = (mg.cell, mg.cell)


def write(result: dict, out_dir: str) -> str:
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "calibration.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    return path
