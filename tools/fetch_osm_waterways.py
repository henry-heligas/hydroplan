"""Fetch mapped waterways (rivers, streams, gullies, drains, canals) from OpenStreetMap for an area.

    uv run python tools/fetch_osm_waterways.py --bbox=72.77,18.89,73.00,19.28 --out data/local/mumbai/osm

Writes ``waterways.geojson`` (EPSG:4326 lines with ``name`` and ``waterway``)
plus a provenance record. Data © OpenStreetMap contributors, ODbL 1.0
(https://www.openstreetmap.org/copyright); keep the attribution with any use.
Ways tagged as aqueducts or pipelines (``tunnel=culvert`` stays in) are excluded.
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

# Tried in order; the main instance often returns 502/504 under load.
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]
KINDS = "river|stream|canal|drain|ditch"


def fetch(bbox: tuple[float, float, float, float]) -> tuple[dict, str]:
    w, s, e, n = bbox
    q = f'[out:json][timeout:150];(way["waterway"~"^({KINDS})$"]({s},{w},{n},{e}););out geom tags;'
    err: Exception | None = None
    for url in OVERPASS:
        req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                     headers={"User-Agent": "hydroplan-validation/0.5 (research)"})
        try:
            with urllib.request.urlopen(req, timeout=200) as r:
                return json.load(r), url
        except urllib.error.URLError as exc:
            print(f"{url}: {exc}; trying the next instance")
            err = exc
    raise RuntimeError(f"every Overpass instance failed: {err}")


def to_geojson(osm: dict) -> dict:
    feats = []
    for el in osm["elements"]:
        tags = el.get("tags", {})
        name = tags.get("name", "")
        if el["type"] != "way" or len(el.get("geometry", [])) < 2 or "aqueduct" in name.lower():
            continue
        feats.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": [[p["lon"], p["lat"]] for p in el["geometry"]]},
            "properties": {"osm_id": el["id"], "name": name, "waterway": tags.get("waterway", ""),
                           "tunnel": tags.get("tunnel", ""), "intermittent": tags.get("intermittent", "")},
        })
    return {"type": "FeatureCollection", "features": feats}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--bbox", required=True, help="west,south,east,north")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    bbox = tuple(float(v) for v in a.bbox.split(","))
    os.makedirs(a.out, exist_ok=True)
    osm, url = fetch(bbox)
    gj = to_geojson(osm)
    path = os.path.join(a.out, "waterways.geojson")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(gj, fh)
    with open(path + ".json", "w", encoding="utf-8") as fh:
        json.dump({"url": url, "query_bbox": list(bbox), "kinds": KINDS,
                   "licence": "ODbL 1.0, © OpenStreetMap contributors",
                   "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, fh, indent=2)
    print(f"{len(gj['features'])} waterways written to {path}")


if __name__ == "__main__":
    main()
