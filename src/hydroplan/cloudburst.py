"""Cloudburst screening: where a short, intense storm ponds (the "bluespot" fill-and-spill method).

Riverine screening asks how high rivers rise. In a cloudburst, rain that the drains can't take runs over the
surface to the nearest hollow, fills it, and spills downhill to the next. Following Balstrøm and Crawford (2018,
*Computers & Geosciences* 116:64-73), as used in Copenhagen's cloudburst plan and Denmark's national screening:

1. **Bluespots** are the hollows in the terrain: connected cells where depression filling raises the surface,
   kept if they are at least ``min_depth_m`` deep somewhere. Each has a storage capacity (filled minus true
   terrain, times cell area) and a pour point.
2. **Local catchments.** Every cell drains, along the flow paths, to the first bluespot downstream (or off the
   map). Its event runoff, after a drainage allowance for what the sewers carry, goes there.
3. **Fill and spill.** Bluespots are processed upstream to downstream. Each stores up to its capacity; anything
   more spills to the next bluespot below its pour point, or leaves the area.
4. **Water level.** A part-filled bluespot rises to the level that holds its stored volume; a full one to its
   spill level. Depth is that level minus the ground.

It needs only the terrain, land cover and soils the riverine screening already uses, and runs in seconds. It
ignores timing (the storm is treated as falling at once), flow across the surface between bluespots, and the
pipe network beyond the uniform drainage allowance.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

from . import terrain
from .raster import Raster
from .terrain import D8_NEIGHBOURS, DC, DR, FlowGraph

# assumption: a hollow is a bluespot only if it is at least 0.1 m deep somewhere (docs/cloudburst.md)
BLUESPOT_MIN_DEPTH_M = 0.1
# assumption: a cell is in a hollow only where filling raises it more than 1 cm
HOLLOW_MIN_FILL_M = 0.01


@dataclass
class Bluespots:
    labels: np.ndarray      # bluespot id per cell (0 = none), on the grid
    to_spot: np.ndarray     # first bluespot downstream of each cell, inclusive (0 = drains off the map)
    capacity_m3: np.ndarray  # index = id (index 0 unused)
    next_spot: np.ndarray   # where each bluespot spills to (0 = off the map)
    order: np.ndarray       # bluespot ids, upstream to downstream
    cells: list[np.ndarray]  # per id, flat cell indices sorted by ground height
    z_sorted: list[np.ndarray]
    spill: np.ndarray       # spill level per id

    @property
    def count(self) -> int:
        return len(self.order)


def _components(mask: np.ndarray) -> tuple[np.ndarray, int]:
    """8-connected labels of ``mask`` (1..n)."""
    nr, nc = mask.shape
    lab = np.zeros(mask.shape, np.int32)
    flat_m, flat_l = mask.ravel(), lab.ravel()
    n = 0
    drs, dcs = DR.tolist(), DC.tolist()
    for start in np.flatnonzero(flat_m):
        if flat_l[start]:
            continue
        n += 1
        flat_l[start] = n
        q = deque([int(start)])
        while q:
            i = q.popleft()
            r, c = divmod(i, nc)
            for k in range(D8_NEIGHBOURS):
                rr, cc = r + drs[k], c + dcs[k]
                if 0 <= rr < nr and 0 <= cc < nc:
                    j = rr * nc + cc
                    if flat_m[j] and not flat_l[j]:
                        flat_l[j] = n
                        q.append(j)
    return lab, n


def hollow_level(dem: Raster) -> Raster:
    """The level water stands at in each hollow: the depression fill without the epsilon slope.

    Flow routing needs the slope (every cell must drain somewhere), but measuring hollows on it is wrong: the slope
    rises 1e-5 m a cell, so a flat a few thousand cells long rises centimetres, joins any real hollow beside it and
    multiplies that hollow's capacity (tests/test_cloudburst.py).
    """
    return terrain.fill_depressions(dem, epsilon=0.0)


def find_bluespots(dem: np.ndarray, filled: np.ndarray, valid: np.ndarray, graph: FlowGraph, cell_area: float,
                   min_depth_m: float = BLUESPOT_MIN_DEPTH_M, eps_m: float = HOLLOW_MIN_FILL_M) -> Bluespots:
    """Bluespots on ``dem`` (true terrain), given the level water stands at (``hollow_level``) and the flow graph."""
    depth = np.where(valid, filled - dem, 0.0)
    cand, n = _components(depth > eps_m)
    # keep hollows that are deep enough somewhere
    maxd = np.zeros(n + 1)
    np.maximum.at(maxd, cand.ravel(), depth.ravel())
    keep = maxd >= min_depth_m
    keep[0] = False
    remap = np.zeros(n + 1, np.int64)
    remap[keep] = np.arange(1, int(keep.sum()) + 1)
    labels = remap[cand].astype(np.int32)
    m = int(keep.sum())

    flat = labels.ravel()
    cap = np.bincount(flat, weights=np.where(flat > 0, depth.ravel(), 0.0), minlength=m + 1) * cell_area
    to_spot = graph.propagate_from_downstream(np.where(labels > 0, labels, -1), fill=-1)
    to_spot = np.where(to_spot < 0, 0, to_spot).astype(np.int32)

    # Pour point: each bluespot's most downstream cell in the flow order; it spills to the first bluespot
    # downstream of that cell's neighbour.
    pos = np.full(flat.size, -1, np.int64)
    pos[graph.order] = np.arange(len(graph.order))
    exit_pos = np.full(m + 1, -1, np.int64)
    sel = flat > 0
    np.maximum.at(exit_pos, flat[sel], pos[np.flatnonzero(sel)])
    next_spot = np.zeros(m + 1, np.int32)
    ts = to_spot.ravel()
    for b in range(1, m + 1):
        if exit_pos[b] < 0:
            continue
        d = graph.down[graph.order[exit_pos[b]]]
        next_spot[b] = ts[d] if d >= 0 else 0
    order = np.argsort(exit_pos[1:], kind="stable") + 1

    idx = np.argsort(flat, kind="stable")
    starts = np.searchsorted(flat[idx], np.arange(m + 2))
    zf, ff = dem.ravel(), filled.ravel()
    cells, z_sorted, spill = [np.empty(0, np.int64)], [np.empty(0)], np.zeros(m + 1)
    for b in range(1, m + 1):
        c = idx[starts[b]:starts[b + 1]]
        o = np.argsort(zf[c])
        cells.append(c[o])
        z_sorted.append(zf[c[o]])
        spill[b] = float(np.max(ff[c])) if c.size else 0.0
    return Bluespots(labels, to_spot, cap, next_spot, order, cells, z_sorted, spill)


def fill_and_spill(bs: Bluespots, local_m3: np.ndarray) -> tuple[np.ndarray, float]:
    """Volume stored in each bluespot, and the volume that leaves the area, for runoff ``local_m3`` per
    bluespot (index 0 = runoff that drains off the map without meeting a bluespot)."""
    inflow = np.asarray(local_m3, float).copy()
    stored = np.zeros_like(inflow)
    out = float(inflow[0])
    for b in bs.order:
        stored[b] = min(inflow[b], bs.capacity_m3[b])
        spill = inflow[b] - stored[b]
        if spill > 0:
            if bs.next_spot[b] > 0:
                inflow[bs.next_spot[b]] += spill
            else:
                out += spill
    return stored, out


def ponding_depth(bs: Bluespots, stored_m3: np.ndarray, shape: tuple[int, int], cell_area: float) -> np.ndarray:
    """Water depth on the grid: each bluespot filled to the level that holds its stored volume."""
    depth = np.zeros(shape[0] * shape[1])
    for b in range(1, len(stored_m3)):
        v = stored_m3[b] / cell_area  # in cell-metres
        if v <= 0:
            continue
        z = bs.z_sorted[b]
        k = np.arange(1, z.size + 1)
        # volume held when the level reaches z[i]: sum over lower cells of (z[i] - z[j])
        vol_at = z * k - np.cumsum(z)
        i = int(np.searchsorted(vol_at, v, side="right")) - 1
        level = min(bs.spill[b], z[i] + (v - vol_at[i]) / (i + 1))
        depth[bs.cells[b]] = np.maximum(0.0, level - z)
    return depth.reshape(shape)
