"""Fetch USGS Short-Term Network (STN) high-water marks for a flood event as GeoJSON points.

    uv run python tools/fetch_usgs_hwm.py --event 340 --bbox=-117.33,32.35,-116.82,32.86 \\
        --out data/local/sdtj/usgs_hwm_2024jan.geojson

Event ids are listed at https://api.waterdata.usgs.gov/stnservices/events.json (340 = "2024 Jan CA
Flood"). Each point carries ``height_above_ground_m`` (0 means the mark is on a channel bank, not
overbank flooding; None if not recorded), ``elev_navd88_m`` (from each mark's own record),
``waterbody``, ``quality``, ``environment`` and ``description``. USGS data, public domain.
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.request
from datetime import datetime, timezone

API = "https://api.waterdata.usgs.gov/stnservices"
UA = {"User-Agent": "hydroplan-validation/0.5 (research)"}
FT = 0.3048  # definition: metres per (international) foot


def _get(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return json.load(r)


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--event", type=int, required=True)
    ap.add_argument("--bbox", required=True, help="west,south,east,north")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    w, s, e, n = (float(v) for v in a.bbox.split(","))
    hwms = [h for h in _get(f"{API}/events/{a.event}/hwms/")
            if w <= h["longitude_dd"] <= e and s <= h["latitude_dd"] <= n]
    feats = []
    for h in hwms:
        detail = _get(f"{API}/hwms/{h['id']}/")
        hag = _num(h.get("height_above_ground"))
        elev = _num(detail.get("elev_ft"))
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [h["longitude_dd"], h["latitude_dd"]]},
            "properties": {
                "hwm_id": h["id"], "event": h.get("eventName"), "waterbody": h.get("waterbody") or "",
                "height_above_ground_m": round(hag * FT, 3) if hag is not None else None,
                "elev_navd88_m": round(elev * FT, 3) if elev is not None else None,
                "quality": h.get("hwmQualityName") or "", "type": h.get("hwmTypeName") or "",
                "environment": h.get("environment") or "", "description": h.get("siteDescription") or "",
            },
        })
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh)
    with open(a.out + ".json", "w", encoding="utf-8") as fh:
        json.dump({"source": f"{API}/events/{a.event}/hwms/", "licence": "USGS, public domain",
                   "features": len(feats), "bbox": [w, s, e, n],
                   "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, fh, indent=2)
    print(f"{len(feats)} high-water marks -> {a.out}")


if __name__ == "__main__":
    main()
