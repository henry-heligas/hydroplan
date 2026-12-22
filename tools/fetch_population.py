"""Fetch gridded population (residents per pixel) for an area, from several open products.

    uv run python tools/fetch_population.py --bbox=120.90,14.34,121.14,14.79 --iso PHL --out data/reference/manila/population

Each product is clipped to the box (plus a margin) and saved as ``<out>/<product>.tif`` with a ``.json``
provenance record. Products (checked October 2026; see docs/population.md):

* ``ghs_pop_2020``: GHS-POP R2023A, epoch 2020, 3 arc-seconds (European Commission JRC), read remotely from a
  cloud-optimised copy on source.coop. CC BY 4.0.
* ``hrsl``: Meta/CIESIN High Resolution Settlement Layer, 1 arc-second, read remotely from the AWS Open Data
  COGs. CC BY 4.0. Tile vintages differ (v1.1 to v1.5).
* ``worldpop_2025``: WorldPop Global2 R2025A constrained, 2025, 3 arc-seconds. CC BY 4.0. The server doesn't
  support range requests, so the whole country file is downloaded once into ``--cache`` (PHL 64 MB, JAM 3 MB,
  VIR 0.2 MB, MEX 153 MB, IND 778 MB, USA 1.5 GB).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import urllib.request
from datetime import datetime, timezone

GHS_2020 = "https://data.source.coop/cboettig/population/raw/ghs-pop-2020-cog.tif"
HRSL = "https://dataforgood-fb-data.s3.amazonaws.com/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt"
WORLDPOP = ("https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/{ISO}/v1/100m/constrained/"
            "{iso}_pop_2025_CN_100m_R2025A_v1.tif")
PRODUCTS = {
    "ghs_pop_2020": {"source": "GHS-POP R2023A, epoch 2020, 3 arcsec (Schiavina et al. 2023, "
                               "doi:10.2905/2FF68A52-5B5B-4A22-8F40-C41DA8332CFE), cloud-optimised copy on source.coop "
                               "(cboettig/population)", "licence": "CC BY 4.0; European Commission, Joint Research Centre"},
    "hrsl": {"source": "High Resolution Settlement Layer (Meta Data for Good and CIESIN, Columbia University), "
                       "1 arcsec, AWS Open Data COGs", "licence": "CC BY 4.0; Meta and CIESIN"},
    "worldpop_2025": {"source": "WorldPop Global2 R2025A constrained 100 m, 2025 (alpha release; "
                                "doi:10.5258/SOTON/WP00839), country file", "licence": "CC BY 4.0; WorldPop, University of Southampton"},
}
UA = {"User-Agent": "hydroplan-population-fetch/1.0 (research)"}
MARGIN_DEG = 0.05  # assumption: each product is clipped this many degrees beyond every side of the box


def _clip(src_path: str, bbox, dest: str) -> dict:
    import numpy as np
    import rasterio
    from rasterio.windows import from_bounds

    w, s, e, n = bbox
    with rasterio.open(src_path) as src:
        win = from_bounds(w - MARGIN_DEG, s - MARGIN_DEG, e + MARGIN_DEG, n + MARGIN_DEG, src.transform)
        win = win.round_offsets().round_lengths()
        a = src.read(1, window=win, boundless=True, fill_value=0, masked=True).filled(0).astype("float32")
        a[~np.isfinite(a) | (a < 0)] = 0  # nodata, NaN and negative fill values hold no people
        profile = {"driver": "GTiff", "width": a.shape[1], "height": a.shape[0], "count": 1, "dtype": "float32",
                   "crs": src.crs, "transform": src.window_transform(win), "compress": "deflate", "tiled": True,
                   "nodata": None}
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with rasterio.open(dest, "w", **profile) as out:
        out.write(a, 1)
    return {"window_total": round(float(a.sum())), "shape": list(a.shape)}


def _download(url: str, dest: str) -> None:
    tmp = dest + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(tmp, "wb") as fh:
        shutil.copyfileobj(r, fh, 1 << 20)
    os.replace(tmp, dest)


def fetch(product: str, bbox, out: str, iso: str | None, cache: str) -> str:
    if product == "ghs_pop_2020":
        src, url = "/vsicurl/" + GHS_2020, GHS_2020
    elif product == "hrsl":
        src, url = "/vsicurl/" + HRSL, HRSL
    elif product == "worldpop_2025":
        if not iso:
            raise SystemExit("worldpop_2025 needs --iso (ISO 3166 alpha-3, e.g. PHL)")
        url = WORLDPOP.format(ISO=iso.upper(), iso=iso.lower())
        src = os.path.join(cache, os.path.basename(url))
        if not os.path.exists(src):
            os.makedirs(cache, exist_ok=True)
            print(f"  downloading {url}")
            _download(url, src)
    else:
        raise SystemExit(f"unknown product {product!r}; choose from {', '.join(PRODUCTS)}")
    dest = os.path.join(out, f"{product}.tif")
    check = _clip(src, bbox, dest)
    with open(dest + ".json", "w", encoding="utf-8") as fh:
        json.dump({"url": url, **PRODUCTS[product], "bbox": list(bbox), "margin_deg": MARGIN_DEG, **check,
                   "units": "residents per pixel",
                   "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}, fh, indent=2)
    return f"{product}: {check['window_total']:,} residents in the clipped window -> {dest}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--bbox", required=True, help="west,south,east,north (degrees)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--iso", help="country code for WorldPop, e.g. PHL")
    ap.add_argument("--products", default=",".join(PRODUCTS))
    ap.add_argument("--cache", default="data/reference/population_cache", help="where WorldPop country files are kept")
    a = ap.parse_args()
    bbox = tuple(float(v) for v in a.bbox.split(","))
    for p in a.products.split(","):
        print(fetch(p.strip(), bbox, a.out, a.iso, a.cache))


if __name__ == "__main__":
    main()
