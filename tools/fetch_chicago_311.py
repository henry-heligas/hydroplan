"""Fetch City of Chicago 311 "Water in Basement" complaints (sr_short_code AAF) for a date range and box.

    uv run python tools/fetch_chicago_311.py --start 2023-07-02 --end 2023-07-08 --out data/local/chicago/311/aaf_2023-07.geojson

Source: Chicago Data Portal dataset v6vf-nfxy (311 Service Requests; the system started 18 Dec 2018). Duplicates
(``duplicate`` true) are dropped. These are complaint locations with reporting bias, not flood extents.
Terms: City of Chicago data portal terms of use (data provided "as is"; not an open licence).
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://data.cityofchicago.org/resource/v6vf-nfxy.json"
TERMS = "City of Chicago Data Portal terms of use, https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--bbox", default="-87.94,41.64,-87.52,42.03")
    ap.add_argument("--code", default="AAF")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    w, s, e, n = (float(v) for v in a.bbox.split(","))
    where = (f"sr_short_code='{a.code}' AND created_date between '{a.start}T00:00:00' and '{a.end}T23:59:59' "
             f"AND within_box(location,{n},{w},{s},{e})")
    url = API + "?" + urllib.parse.urlencode({"$where": where, "$limit": 50000,
                                               "$select": "sr_number,created_date,duplicate,community_area,ward,latitude,longitude"})
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "hydroplan-311/1.0 (research)"}), timeout=120) as r:
        rows = json.load(r)
    feats = []
    for row in rows:
        if str(row.get("duplicate", "")).lower() == "true" or not row.get("latitude"):
            continue
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [float(row["longitude"]), float(row["latitude"])]},
                      "properties": {"sr_number": row["sr_number"], "created": row["created_date"],
                                     "community_area": row.get("community_area"), "ward": row.get("ward")}})
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh)
    with open(a.out + ".json", "w", encoding="utf-8") as fh:
        json.dump({"url": url, "rows": len(rows), "kept": len(feats), "licence": TERMS,
                   "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}, fh, indent=1)
    print(f"{len(feats)} of {len(rows)} complaints kept -> {a.out}")


if __name__ == "__main__":
    main()
