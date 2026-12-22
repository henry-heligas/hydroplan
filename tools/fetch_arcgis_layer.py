"""Fetch features of any public ArcGIS REST layer inside a bbox as GeoJSON (paged), with provenance.

    uv run python tools/fetch_arcgis_layer.py \\
        --url https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28 \\
        --bbox=-117.33,32.35,-116.82,32.86 --where "SFHA_TF='T'" \\
        --licence "FEMA NFHL, public domain" --out data/local/sdtj/fema/sfha.geojson

Works for FeatureServer and MapServer layers that support ``query`` with ``f=geojson``.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "hydroplan-validation/0.5 (research)"}


def get(url: str, params: dict, tries: int = 4) -> dict:
    req = urllib.request.Request(f"{url}?{urllib.parse.urlencode(params)}", headers=UA)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except (ConnectionError, TimeoutError, urllib.error.URLError):
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("unreachable")


def fetch(layer_url: str, bbox, where: str = "1=1", fields: str = "*", page: int = 500) -> dict:
    base = dict(where=where, geometry=",".join(map(str, bbox)), geometryType="esriGeometryEnvelope", inSR=4326,
                spatialRel="esriSpatialRelIntersects", outFields=fields, outSR=4326, f="geojson")
    feats, offset = [], 0
    while True:
        out = get(f"{layer_url}/query", {**base, "resultOffset": offset, "resultRecordCount": page})
        if "error" in out:
            raise SystemExit(f"service error: {out['error']}")
        got = out.get("features", [])
        feats += got
        more = out.get("exceededTransferLimit") or out.get("properties", {}).get("exceededTransferLimit")
        if not got or (not more and len(got) < page):
            break
        offset += len(got)
    return {"type": "FeatureCollection", "features": feats}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--url", required=True, help="layer URL ending in /<layer id>")
    ap.add_argument("--bbox", required=True, help="west,south,east,north")
    ap.add_argument("--where", default="1=1")
    ap.add_argument("--fields", default="*")
    ap.add_argument("--licence", required=True, help="licence/attribution to record with the data")
    ap.add_argument("--out", required=True, help="output .geojson")
    a = ap.parse_args()
    bbox = tuple(float(v) for v in a.bbox.split(","))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    meta = get(a.url, {"f": "json"})
    gj = fetch(a.url, bbox, a.where, a.fields)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(gj, fh)
    with open(a.out + ".json", "w", encoding="utf-8") as fh:
        json.dump({"service": a.url, "layer_name": meta.get("name"), "where": a.where, "bbox": list(bbox),
                   "licence": a.licence, "features": len(gj["features"]),
                   "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, fh, indent=2)
    print(f"{len(gj['features'])} features of {meta.get('name')!r} -> {a.out}")


if __name__ == "__main__":
    main()
