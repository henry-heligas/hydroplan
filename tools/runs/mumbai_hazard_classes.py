"""The sea's flooding by depth-only hazard class for runs already made, from their rasters (docs/mumbai.md).

A region run streams its terrain, land cover and soils, so running it again needs the network. The hazard classes
need only a run's coastal depth and population rasters, which it wrote to disk. This reads them and applies the
function a new run uses for summary["hazard_classes"] (pipeline.hazard_class_summary), then checks that the classes
add up to the run's own coastal_flooded_ha and people_coastal before writing <out>/<run>.json.

    uv run python tools/runs/mumbai_hazard_classes.py out/mumbai_copernicus_080 out/mumbai_fabdem_080 \
        --out out/mumbai_hazard_classes
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone

import numpy as np
import rasterio

from hydroplan import __version__
from hydroplan.pipeline import FLOOD_MIN_DEPTH_M, M2_PER_HA, _mid, hazard_class_summary

ROUNDING_HA = 0.05  # limit: six classes, each rounded to 0.01 ha, may add up to a little more or less than the run's own figure


def _read(path: str) -> tuple[np.ndarray, float, str]:
    """A run raster with nodata as 0, its cell area in m² and the file's sha256."""
    with rasterio.open(path) as src:
        a = src.read(1, masked=True).astype(float).filled(0.0)
        area = abs(src.res[0] * src.res[1])
    with open(path, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    return np.nan_to_num(a), area, sha


def one(run: str, out_dir: str) -> str:
    with open(os.path.join(run, "summary.json"), encoding="utf-8") as fh:
        s = json.load(fh)["summary"]
    rasters, files = os.path.join(run, "rasters"), {}
    coastal, area = {}, None
    for c in s["cases"]:
        key, name = f"{c['case']}/{c['landuse']}", f"coastal_depth_{c['case']}_{c['landuse']}.tif"
        coastal[key], area, files[name] = _read(os.path.join(rasters, name))
    pop = {}
    for product in s.get("population", {}).get("products", []):
        name = f"population_{product}.tif"
        pop[product], _, files[name] = _read(os.path.join(rasters, name))
    hc = hazard_class_summary(coastal, pop, area)
    for c in s["cases"]:  # the classes split the run's own coastal figures
        rows = hc["results"][f"{c['case']}/{c['landuse']}"]
        assert abs(sum(r["land_ha"] for r in rows) - c["coastal_flooded_ha"]) <= ROUNDING_HA, c["case"]
        if pop:
            wet = coastal[f"{c['case']}/{c['landuse']}"] > FLOOD_MIN_DEPTH_M
            assert _mid({k: int(round(float(p[wet].sum()))) for k, p in pop.items()}) == c["people_coastal"], c["case"]
    doc = {
        "what": "The sea's flooding by depth-only hazard class (summary['hazard_classes'], output format 1.8), "
                "computed from the rasters of a run made before 1.8",
        "run": os.path.abspath(run),
        "hydroplan_version": __version__,
        "made_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cell_ha": area / M2_PER_HA,
        "rasters_sha256": files,
        "hazard_classes": hc,
    }
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, os.path.basename(os.path.normpath(run)) + ".json")
    if os.path.exists(path):
        raise SystemExit(f"{path} exists: choose a new --out folder")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2)
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("runs", nargs="+", help="run folders (summary.json and rasters/)")
    ap.add_argument("--out", required=True, help="a new folder for the results; files already there are not replaced")
    a = ap.parse_args()
    for run in a.runs:
        print(one(run, a.out))


if __name__ == "__main__":
    main()
