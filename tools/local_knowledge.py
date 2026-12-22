"""Turn accepted local-knowledge contributions from the hub page into per-site layers the runs can use.

    uv run python -I tools/local_knowledge.py local_knowledge_accepted.geojson --out data/local

Input is either the GeoJSON the hub's "Download accepted as GeoJSON" button saves, or a JSON export of the
page's database (``{"reports": [{"id": <contributor>, "data": {"entries": [...]}}],
"reviews": [{"id": <contributor>, "data": {"entries": {<entry id>: {"status": ...}}}}]}``), from which only
entries reviewed as accepted are kept. Contributors are never written out, only the entries.

For each study area it writes ``<out>/<site dir>/community/``:

* ``flood_marks.geojson``: past floods with coordinates (and ``depth_m`` where given), ready for
  ``hydroplan compare-points --label-field place``;
* ``settlements.geojson``: settlements the maps miss, with ``households`` where given;
* ``all.geojson``: every accepted entry with coordinates, and ``unlocated.json`` for those with only a place name.

Treat the input as untrusted data: it was typed by viewers of the page.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone

# hub site key -> data directory used by the studies
SITE_DIRS = {"cagayan-de-oro": "cdo", "san-diego-tijuana": "sdtj",
             "mumbai": "mumbai", "metro-manila": "manila", "cebu-city": "cebu", "davao-city": "davao", "chicago": "chicago"}
KEEP = ("id", "site", "kind", "place", "text", "when", "depth_m", "households", "source", "created", "note")


def _entries(doc: dict) -> list[dict]:
    """Accepted entries from either input form."""
    if doc.get("type") == "FeatureCollection":
        out = []
        for f in doc.get("features", []):
            p = dict(f.get("properties") or {})
            g = f.get("geometry") or {}
            if g.get("type") == "Point":
                p["lon"], p["lat"] = g["coordinates"][:2]
            out.append(p)
        return out
    status = {}
    for r in doc.get("reviews", []):
        for eid, v in ((r.get("data") or {}).get("entries") or {}).items():
            status[eid] = v
    out = []
    for rep in doc.get("reports", []):
        for e in (rep.get("data") or {}).get("entries") or []:
            st = status.get(e.get("id"), {})
            if st.get("status") == "accepted":
                out.append({**e, "note": st.get("note")})
    return out


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("input")
    ap.add_argument("--out", default="data/local")
    a = ap.parse_args()
    with open(a.input, encoding="utf-8") as fh:
        entries = _entries(json.load(fh))
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    by_site: dict[str, list[dict]] = {}
    for e in entries:
        if e.get("site") in SITE_DIRS:
            by_site.setdefault(e["site"], []).append(e)
    for site, es in sorted(by_site.items()):
        d = os.path.join(a.out, SITE_DIRS[site], "community")
        os.makedirs(d, exist_ok=True)
        feats, unlocated = [], []
        for e in es:
            props = {k: e.get(k) for k in KEEP}
            props["depth_m"], props["households"] = _num(e.get("depth_m")), _num(e.get("households"))
            lat, lon = _num(e.get("lat")), _num(e.get("lon"))
            if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                unlocated.append(props)
                continue
            feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": props})
        layers = {"all": feats, "flood_marks": [f for f in feats if f["properties"]["kind"] == "flood"],
                  "settlements": [f for f in feats if f["properties"]["kind"] == "settlement"]}
        for name, fs in layers.items():
            path = os.path.join(d, f"{name}.geojson")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"type": "FeatureCollection", "features": fs}, fh, ensure_ascii=False, indent=1)
            with open(path + ".json", "w", encoding="utf-8") as fh:
                json.dump({"source": "Local knowledge contributed on the study hub page and accepted on review",
                           "input": os.path.basename(a.input), "features": len(fs), "created_utc": stamp,
                           "licence": "Contributed for this academic study; not for redistribution without the "
                                      "contributors' and instructor's agreement"}, fh, indent=1)
        with open(os.path.join(d, "unlocated.json"), "w", encoding="utf-8") as fh:
            json.dump(unlocated, fh, ensure_ascii=False, indent=1)
        print(f"{site}: {len(feats)} located ({len(layers['flood_marks'])} flood marks, "
              f"{len(layers['settlements'])} settlements), {len(unlocated)} with a place name only -> {d}")
    if not by_site:
        print("no accepted entries for the known study areas")


if __name__ == "__main__":
    main()
