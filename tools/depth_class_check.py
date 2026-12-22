"""Compare a run's present-day riverine depths with a reference map's depth classes.

    uv run python tools/depth_class_check.py out/cdo data/local/cdo/noah/flood_100yr.gpkg

The reference is polygons with an integer class field (Project NOAH ``Var``: 1 = 0.1-0.5 m,
2 = 0.5-1.5 m, 3 = > 1.5 m). Over land flooded in both maps it prints a class cross-table, the share
in the same class (and the share expected by chance with the same class proportions), and the
median modelled depth per reference class.
"""

from __future__ import annotations

import argparse

import numpy as np


def main() -> None:
    import pyogrio
    import pyogrio.raw
    import rasterio
    import shapely
    from rasterio.features import rasterize
    from rasterio.warp import transform_geom

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run")
    ap.add_argument("reference")
    ap.add_argument("--field", default="Var")
    ap.add_argument("--edges", default="0.5,1.5", help="class edges in m between classes 1|2|3")
    ap.add_argument("--case", default="present_existing")
    a = ap.parse_args()
    edges = [float(e) for e in a.edges.split(",")]
    with rasterio.open(f"{a.run}/rasters/riverine_depth_{a.case}.tif") as s:
        depth, t, crs, shape, cell = s.read(1), s.transform, s.crs, s.shape, s.res[0]
    zones = rasterio.open(f"{a.run}/rasters/planning_zones.tif").read(1)
    land = (zones > 0) & (zones != 1)
    info = pyogrio.read_info(a.reference)
    ref = np.zeros(shape, np.uint8)
    for v in range(1, len(edges) + 2):
        _, _, w, _ = pyogrio.raw.read(a.reference, where=f"{a.field} = {v}", columns=[])
        gs = transform_geom(info["crs"], crs, [shapely.geometry.mapping(g) for g in shapely.from_wkb(list(w))])
        if gs:
            ref[rasterize(((g, 1) for g in gs), out_shape=shape, transform=t, fill=0, dtype="uint8").astype(bool)] = v
    ours = np.digitize(depth, [0.05, *edges])
    m = land & (ref > 0) & (ours > 0)
    ha = cell * cell / 1e4
    k = len(edges) + 1
    print(f"{a.run}: {m.sum() * ha:,.0f} ha flooded in both")
    print(f"{'ref/run':10}" + "".join(f"{c:>10}" for c in range(1, k + 1)) + f"{'same':>8}")
    for n in range(1, k + 1):
        row = [(m & (ref == n) & (ours == c)).sum() * ha for c in range(1, k + 1)]
        print(f"{n:<10}" + "".join(f"{r:10,.0f}" for r in row) + f"{row[n - 1] / max(sum(row), 1):8.0%}")
    same = np.mean(ref[m] == ours[m])
    pr = np.array([(ref[m] == c).mean() for c in range(1, k + 1)])
    po = np.array([(ours[m] == c).mean() for c in range(1, k + 1)])
    medians = {c: round(float(np.median(depth[m & (ref == c)])), 2) for c in range(1, k + 1) if (m & (ref == c)).any()}
    print(f"same class {same:.0%} (chance {(pr * po).sum():.0%}); median run depth by reference class: {medians}")


if __name__ == "__main__":
    main()
