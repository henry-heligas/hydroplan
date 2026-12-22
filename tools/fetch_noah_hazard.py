"""Fetch Project NOAH flood hazard maps (Philippines) for a province and clip them to an area.

    uv run python tools/fetch_noah_hazard.py --province MisamisOriental --bbox=124.534,8.371,124.76,8.594 \\
        --out data/local/cdo/noah

Source: Project NOAH (UP NOAH Center) hazard maps, ODbL, via the community mirror
https://huggingface.co/datasets/bettergovph/project-noah-hazard-maps (the NOAH site itself has no
direct download links). Flood layers have attribute ``Var``: 1 = 0.1-0.5 m (low), 2 = 0.5-1.5 m
(medium), 3 = > 1.5 m (high) for the 5-, 25- and 100-year rain-return-period scenarios. Storm-surge
advisory maps (SSA1-4) are scenarios for surge heights, not return periods.

Each layer is saved as a GeoJSON clipped to the bbox, with a provenance record. The province zip is
kept in ``<out>/raw`` so other layers can be clipped without downloading again.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone

MIRROR = "https://huggingface.co/datasets/bettergovph/project-noah-hazard-maps/resolve/main"
LAYERS = {"flood_100yr": "Flood/100yr", "flood_25yr": "Flood/25yr", "flood_5yr": "Flood/5yr",
          "surge_ssa1": "Storm Surge/StormSurgeAdvisory1", "surge_ssa2": "Storm Surge/StormSurgeAdvisory2",
          "surge_ssa3": "Storm Surge/StormSurgeAdvisory3", "surge_ssa4": "Storm Surge/StormSurgeAdvisory4"}
LICENCE = "ODbL 1.0; Project NOAH (UP NOAH Center) hazard maps via the bettergovph Hugging Face mirror"
UA = {"User-Agent": "hydroplan-validation/0.5 (research)"}


def fetch(province: str, layer: str, bbox, out: str) -> str:
    import pyogrio
    import pyogrio.raw

    url = f"{MIRROR}/{urllib.parse.quote(LAYERS[layer])}/{urllib.parse.quote(province)}.zip"
    raw = os.path.join(out, "raw", layer)
    os.makedirs(raw, exist_ok=True)
    z = os.path.join(raw, f"{province}.zip")
    if not os.path.exists(z):
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(z, "wb") as fh:
            shutil.copyfileobj(r, fh)
    with zipfile.ZipFile(z) as zf:  # extractall drops absolute paths and '..' components
        zf.extractall(raw)
    shp = sorted(glob.glob(os.path.join(raw, "**", "*.shp"), recursive=True))
    if not shp:
        raise SystemExit(f"no shapefile in {z}")
    meta, _, wkb, data = pyogrio.raw.read(shp[0], bbox=bbox)
    info = pyogrio.read_info(shp[0])
    path = os.path.join(out, f"{layer}.gpkg")
    if os.path.exists(path):
        os.remove(path)
    pyogrio.raw.write(path, wkb, list(data), list(meta["fields"]), layer=layer, driver="GPKG",
                      geometry_type="MultiPolygon", promote_to_multi=True, crs=info["crs"] or "EPSG:4326")
    with open(path + ".json", "w", encoding="utf-8") as fh:
        json.dump({"url": url, "licence": LICENCE, "source_file": os.path.basename(shp[0]), "bbox": list(bbox),
                   "features": len(wkb), "fields": list(meta["fields"]),
                   "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, fh, indent=2)
    return f"{layer}: {len(wkb)} features from {os.path.basename(shp[0])} -> {path}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--province", required=True, help="file name in the mirror, e.g. MisamisOriental")
    ap.add_argument("--bbox", required=True, help="west,south,east,north (degrees)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--layers", default="flood_100yr,flood_25yr,flood_5yr,surge_ssa2",
                    help=f"comma-separated, from: {', '.join(LAYERS)}")
    a = ap.parse_args()
    bbox = tuple(float(v) for v in a.bbox.split(","))
    for layer in a.layers.split(","):
        print(fetch(a.province, layer.strip(), bbox, a.out))


if __name__ == "__main__":
    main()
