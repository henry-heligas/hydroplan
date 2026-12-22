"""Terrain hydrology: depression filling, D8 routing, accumulation, indices.

All functions operate on :class:`~hydroplan.raster.Raster` objects or plain
numpy arrays and require only numpy. The routing core uses a *flow graph*
(downstream index per cell plus an upstream-to-downstream processing order),
which lets accumulation, HAND, basin labelling and watershed delineation all
run as a single linear pass.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np

from .raster import Raster

# D8 neighbour offsets: E, SE, S, SW, W, NW, N, NE
DR = np.array([0, 1, 1, 1, 0, -1, -1, -1])
DC = np.array([1, 1, 0, -1, -1, -1, 0, 1])
DIAG = np.array([False, True, False, True, False, True, False, True])
# definition: D8 routing looks at the eight neighbours in DR, DC
D8_NEIGHBOURS = 8
# assumption: depression filling raises each filled cell 1e-5 m above the cell it drains to, so flats slope to an outlet
FILL_EPSILON_M = 1e-5
# source: Horn (1981) 3x3 slope method, cited in slope(): the 1-2-1 weights sum to 4 on each side, over two cell widths
HORN_DIVISOR = 8
# definition: per cent in one (slope as a percentage)
PERCENT = 100.0
# assumption: TWI treats slopes flatter than tan(beta) = 0.001 (0.1%) as 0.1%, so flat cells don't divide by zero
MIN_TAN_SLOPE = 1e-3
# definition: square metres in a square kilometre
M2_PER_KM2 = 1e6


def _shift(a: np.ndarray, dr: int, dc: int, fill: float) -> np.ndarray:
    """out[r, c] = a[r + dr, c + dc], padded with ``fill`` outside the grid."""
    out = np.full_like(a, fill)
    nr, nc = a.shape
    rs_dst = slice(max(0, -dr), nr - max(0, dr))
    cs_dst = slice(max(0, -dc), nc - max(0, dc))
    rs_src = slice(max(0, dr), nr - max(0, -dr))
    cs_src = slice(max(0, dc), nc - max(0, -dc))
    out[rs_dst, cs_dst] = a[rs_src, cs_src]
    return out


def fill_depressions(dem: Raster, epsilon: float = FILL_EPSILON_M) -> Raster:
    """Priority-flood depression filling (Barnes et al., 2014) with an epsilon
    gradient so every cell has a strictly-descending path to an outlet.

    Outlets are the grid edge and any cell adjacent to nodata.
    """
    z = dem.data.copy()
    valid = ~np.isnan(z)
    nr, nc = z.shape

    edge = np.zeros_like(valid)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    near_nodata = np.zeros_like(valid)
    for k in range(D8_NEIGHBOURS):
        near_nodata |= _shift(~valid, DR[k], DC[k], False)
    seeds = valid & (edge | near_nodata)

    zf = z.ravel()
    closed = (~valid).ravel().copy()
    heap = [(zf[i], i) for i in np.flatnonzero(seeds)]
    heapq.heapify(heap)
    closed[np.flatnonzero(seeds)] = True

    drs, dcs = DR.tolist(), DC.tolist()
    while heap:
        e, i = heapq.heappop(heap)
        r, c = divmod(i, nc)
        for k in range(D8_NEIGHBOURS):
            rr, cc = r + drs[k], c + dcs[k]
            if rr < 0 or rr >= nr or cc < 0 or cc >= nc:
                continue
            j = rr * nc + cc
            if closed[j]:
                continue
            closed[j] = True
            if zf[j] < e + epsilon:
                zf[j] = e + epsilon
            heapq.heappush(heap, (zf[j], j))
    return dem.like(z)


def flow_direction(filled: Raster) -> np.ndarray:
    """D8 steepest-descent direction (0-7, see ``DR``/``DC``); -1 = outlet/nodata."""
    z = np.where(np.isnan(filled.data), np.inf, filled.data)
    best = np.zeros(z.shape)
    fdir = np.full(z.shape, -1, dtype=np.int8)
    for k in range(D8_NEIGHBOURS):
        dist = filled.cellsize * (np.sqrt(2.0) if DIAG[k] else 1.0)
        zn = _shift(z, DR[k], DC[k], np.inf)
        with np.errstate(invalid="ignore"):
            drop = (z - zn) / dist
        better = drop > best
        best[better] = drop[better]
        fdir[better] = k
    fdir[np.isnan(filled.data)] = -1
    return fdir


@dataclass
class FlowGraph:
    """Downstream index for each cell and a topological processing order.

    Loops run over a compact copy holding only valid cells, so masked sea or
    nodata around an irregular area costs nothing.
    """

    down: np.ndarray       # flat downstream index, -1 for outlets / nodata
    order: np.ndarray      # valid cell indices, upstream -> downstream
    shape: tuple[int, int]

    def __post_init__(self) -> None:
        pos = np.full(self.shape[0] * self.shape[1], -1, dtype=np.int64)
        pos[self.order] = np.arange(len(self.order))
        d = self.down[self.order]
        # Position (in ``order``) of each valid cell's downstream neighbour, or -1
        self._dpos = np.where(d >= 0, pos[np.maximum(d, 0)], -1).tolist()

    @classmethod
    def from_direction(cls, fdir: np.ndarray, filled: Raster) -> FlowGraph:
        nr, nc = fdir.shape
        rows, cols = np.indices(fdir.shape)
        k = np.where(fdir >= 0, fdir, 0)
        down = np.where(fdir >= 0, (rows + DR[k]) * nc + (cols + DC[k]), -1).ravel()
        z = filled.data.ravel()
        valid = np.flatnonzero(~np.isnan(z))
        # Downstream is always strictly lower after epsilon filling, so
        # descending elevation is a valid topological order.
        order = valid[np.argsort(-z[valid], kind="stable")]
        return cls(down.astype(np.int64), order, (nr, nc))

    def accumulate(self, weights: np.ndarray | None = None) -> np.ndarray:
        """Sum ``weights`` (default 1 per cell) over each cell's upstream area,
        inclusive of the cell itself."""
        nv = len(self.order)
        if weights is None:
            acc = [1.0] * nv
        else:
            acc = np.nan_to_num(np.asarray(weights, float).ravel()[self.order]).tolist()
        dpos = self._dpos
        for k in range(nv):
            d = dpos[k]
            if d >= 0:
                acc[d] += acc[k]
        out = np.full(self.shape[0] * self.shape[1], np.nan)
        out[self.order] = acc
        return out.reshape(self.shape)

    def propagate_from_downstream(self, seed: np.ndarray, fill=-1) -> np.ndarray:
        """For each cell, the value of the first cell downstream (inclusive)
        where ``seed`` is not ``fill``. Used for HAND drainage lookup and
        watershed labelling."""
        flat = np.asarray(seed).ravel()
        out = flat[self.order].tolist()
        dpos = self._dpos
        for k in range(len(out) - 1, -1, -1):  # downstream -> upstream
            if out[k] == fill:
                d = dpos[k]
                if d >= 0:
                    out[k] = out[d]
        res = flat.copy()
        res[self.order] = out
        return res.reshape(self.shape)

    def valid_mask(self) -> np.ndarray:
        m = np.zeros(self.shape[0] * self.shape[1], dtype=bool)
        m[self.order] = True
        return m.reshape(self.shape)


def slope(dem: Raster) -> np.ndarray:
    """Slope in percent using Horn's (1981) 3x3 method."""
    z = dem.data.copy()
    # Replace nodata with nearest-ish values so edges don't explode.
    nan = np.isnan(z)
    if nan.any():
        z[nan] = np.nanmean(z)
    p = np.pad(z, 1, mode="edge")
    a, b, c = p[:-2, :-2], p[:-2, 1:-1], p[:-2, 2:]
    d, f = p[1:-1, :-2], p[1:-1, 2:]
    g, h, i = p[2:, :-2], p[2:, 1:-1], p[2:, 2:]
    cs = dem.cellsize
    dzdx = ((c + 2 * f + i) - (a + 2 * d + g)) / (HORN_DIVISOR * cs)
    dzdy = ((g + 2 * h + i) - (a + 2 * b + c)) / (HORN_DIVISOR * cs)
    s = np.hypot(dzdx, dzdy) * PERCENT
    s[nan] = np.nan
    return s


def topographic_wetness_index(acc_cells: np.ndarray, slope_pct: np.ndarray, cellsize: float) -> np.ndarray:
    """TWI = ln(a / tan(beta)), with ``a`` the specific catchment area (m)."""
    a = acc_cells * cellsize
    tanb = np.maximum(slope_pct / PERCENT, MIN_TAN_SLOPE)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.log(a / tanb)


def extract_streams(acc_cells: np.ndarray, cellsize: float, threshold_km2: float) -> np.ndarray:
    threshold_cells = threshold_km2 * M2_PER_KM2 / (cellsize * cellsize)
    return np.nan_to_num(acc_cells) >= threshold_cells


def height_above_nearest_drainage(filled: Raster, graph: FlowGraph, streams: np.ndarray,
                                  heights: Raster | None = None):
    """HAND (Rennó et al., 2008): vertical distance from each cell to the
    stream cell it drains to. Returns (hand, drainage_index) where
    drainage_index is the flat index of that stream cell (-1 if none).

    ``heights`` measures the distance on another surface than the one routed
    over, e.g. the true terrain when ``graph`` comes from a stream-burned DEM."""
    seed = np.where(streams.ravel(), np.arange(streams.size), -1)
    drain = graph.propagate_from_downstream(seed, fill=-1)
    z = (heights or filled).data
    hand = np.full(z.shape, np.nan)
    ok = drain >= 0
    hand[ok] = z[ok] - z.ravel()[drain[ok]]
    return np.maximum(hand, 0.0), drain


def label_basins(graph: FlowGraph, min_cells: int = 1) -> np.ndarray:
    """Label every cell with the id (1..n) of the outlet it drains to.
    Basins smaller than ``min_cells`` are labelled 0."""
    n = graph.shape[0] * graph.shape[1]
    seed = np.full(n, -1)
    outlets = graph.order[graph.down[graph.order] < 0]
    seed[outlets] = outlets
    outlet_of = graph.propagate_from_downstream(seed, fill=-1).ravel()

    labels = np.zeros(n, dtype=np.int32)
    valid = outlet_of >= 0
    uniq, inverse, counts = np.unique(outlet_of[valid], return_inverse=True, return_counts=True)
    keep = counts >= min_cells
    # Rank kept basins by size (largest = 1)
    rank = np.zeros(len(uniq), dtype=np.int32)
    kept_idx = np.flatnonzero(keep)
    kept_sorted = kept_idx[np.argsort(-counts[kept_idx], kind="stable")]
    rank[kept_sorted] = np.arange(1, len(kept_sorted) + 1)
    labels[valid] = rank[inverse]
    return labels.reshape(graph.shape)


def watershed(graph: FlowGraph, row: int, col: int) -> np.ndarray:
    """Boolean mask of all cells draining through (row, col)."""
    nc = graph.shape[1]
    seed = np.full(graph.shape[0] * nc, -1)
    seed[row * nc + col] = 1
    reached = graph.propagate_from_downstream(seed, fill=-1)
    return reached == 1


def strahler_order(graph: FlowGraph, streams: np.ndarray) -> np.ndarray:
    """Strahler (1957) stream order of each stream cell; 0 off the network.

    A channel head is order 1. Where two or more inflowing channels share the
    highest order n, the channel below is n + 1; otherwise it keeps the
    highest inflowing order. Only stream cells count as inflows.
    """
    flat = streams.ravel()
    order = np.zeros(flat.size, dtype=np.int32)
    top = np.zeros(flat.size, dtype=np.int32)    # highest inflowing order
    ntop = np.zeros(flat.size, dtype=np.int32)   # how many inflows have it
    down = graph.down
    for i in graph.order[flat[graph.order]].tolist():  # stream cells, upstream -> downstream
        o = 1 if top[i] == 0 else top[i] + (ntop[i] >= 2)
        order[i] = o
        d = down[i]
        if d >= 0 and flat[d]:
            if o > top[d]:
                top[d], ntop[d] = o, 1
            elif o == top[d]:
                ntop[d] += 1
    return order.reshape(streams.shape)


def stream_segments(dem: Raster, graph: FlowGraph, streams: np.ndarray, acc_cells: np.ndarray,
                    stream_order: np.ndarray | None = None):
    """Yield (x0, y0, x1, y1, upstream_km2, strahler) for each stream cell -> downstream link.

    ``strahler`` is the order of the upstream cell (0 if ``stream_order`` isn't given).
    """
    nr, nc = graph.shape
    km2_per_cell = dem.cell_area / M2_PER_KM2
    so = stream_order.ravel() if stream_order is not None else None
    for i in np.flatnonzero(streams.ravel()):
        d = graph.down[i]
        if d < 0:
            continue
        r0, c0 = divmod(int(i), nc)
        r1, c1 = divmod(int(d), nc)
        x0, y0 = dem.cell_center(r0, c0)
        x1, y1 = dem.cell_center(r1, c1)
        yield x0, y0, x1, y1, float(acc_cells[r0, c0] * km2_per_cell), int(so[i]) if so is not None else 0
