"""Build the offline gazetteer shipped in ``hydroplan/region/data``.

Sources (all redistributable):

* Natural Earth 1:110m admin-0 countries (public domain), as bundled in the
  ``geopandas==0.14.4`` wheel (``geopandas/datasets/naturalearth_lowres``):
  country outlines for the map and AOI masks.
* Natural Earth 1:50m admin-0 map subunits (public domain), as bundled in the
  ``country-bounding-boxes==0.2.3`` sdist (``generated.py``): bounding boxes
  for every country and subunit, including small islands missing at 1:110m.
* GeoNames (CC-BY 4.0), as bundled in ``geonamescache==3.0.2``: cities with
  population >= 15,000 (``cities15000.json``), US state names, and US state
  extents derived from ``cities1000.json`` place locations.

Usage::

    pip download --no-deps geopandas==0.14.4 country-bounding-boxes==0.2.3 geonamescache==3.0.2
    # extract each archive, then:
    python tools/build_gazetteer.py --ne110 <naturalearth_lowres.shp> \\
        --subunits <country_bounding_boxes/generated.py> --geonames <geonamescache/data>
"""

from __future__ import annotations

import argparse
import ast
import gzip
import json
import math
import os
import unicodedata

import shapefile  # pyshp (build-time only)

OUT = os.path.join(os.path.dirname(__file__), "..", "src", "hydroplan", "region", "data")


def norm(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


def round_geom(geom: dict, nd: int = 2) -> dict:
    def ring(r):
        out = []
        for x, y in r:
            p = [round(x, nd), round(y, nd)]
            if not out or out[-1] != p:
                out.append(p)
        return out if len(out) >= 4 else None

    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    cleaned = []
    for poly in polys:
        rings = [ring(r) for r in poly]
        if rings and rings[0]:
            cleaned.append([r for r in rings if r])
    return {"type": "MultiPolygon", "coordinates": cleaned}


def read_subunits(path: str) -> list[dict]:
    """Parse the Country(...) literals in country_bounding_boxes/generated.py without importing it."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    rows = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "Country":
            kw = {k.arg: ast.literal_eval(k.value) for k in node.keywords}
            rows.append(kw)
    return rows


def union_bbox(boxes):
    w = min(b[0] for b in boxes)
    e = max(b[2] for b in boxes)
    if e - w > 180:  # crosses the antimeridian: keep the largest piece
        return max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
    return [w, min(b[1] for b in boxes), e, max(b[3] for b in boxes)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ne110", required=True)
    ap.add_argument("--subunits", required=True)
    ap.add_argument("--geonames", required=True)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    # --- Country outlines (1:110m) ---------------------------------------------
    r = shapefile.Reader(a.ne110)
    features = []
    for rec, shp in zip(r.records(), r.shapes()):
        features.append({
            "type": "Feature",
            "properties": {"name": rec["name"], "iso3": rec["iso_a3"], "continent": rec["continent"]},
            "geometry": round_geom(shp.__geo_interface__),
        })
    with open(os.path.join(OUT, "countries_110m.geojson"), "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": features}, fh, separators=(",", ":"))
    outline_names = {f["properties"]["name"] for f in features}

    # --- Countries and subunits (1:50m bboxes) ----------------------------------
    subs = read_subunits(a.subunits)
    entries = []
    by_admin: dict[str, list] = {}
    for s in subs:
        bbox = [round(v, 3) for v in s["bbox"]]
        by_admin.setdefault(s["admin"], []).append((s, bbox))
    for admin, items in by_admin.items():
        s0 = items[0][0]
        entries.append({
            "name": admin, "kind": "country", "iso3": s0["adm0_a3"], "iso2": s0.get("iso_a2", ""),
            "country": admin, "bbox": union_bbox([b for _, b in items]),
            "outline": next((n for n in (admin, s0["name"], s0.get("name_long"), s0.get("formal_en"))
                             if n and n in outline_names), None),
            "alt": sorted({norm(x) for x in (s0.get("name_long", ""), s0.get("formal_en") or "", s0["name"]) if x} - {norm(admin)}),
        })
        if len(items) > 1:
            for s, b in items:
                if s["subunit"] != admin:
                    entries.append({"name": s["subunit"], "kind": "subunit", "iso3": s["su_a3"], "iso2": "",
                                    "country": admin, "bbox": b, "outline": None, "alt": []})

    # --- US states from GeoNames place extents ----------------------------------
    gn = a.geonames
    states = json.load(open(os.path.join(gn, "us_states.json"), encoding="utf-8"))
    pts: dict[str, list] = {}
    for c in json.load(open(os.path.join(gn, "cities1000.json"), encoding="utf-8")).values():
        if c["countrycode"] == "US" and c["admin1code"] in states:
            pts.setdefault(c["admin1code"], []).append((c["longitude"], c["latitude"]))
    pad = 0.25
    for code, st in states.items():
        p = pts.get(code)
        if not p or code == "AK":  # Alaska's places don't bound the state; use the subunit bbox instead
            continue
        xs, ys = [x for x, _ in p], [y for _, y in p]
        entries.append({
            "name": st["name"], "kind": "state", "iso3": "USA", "iso2": "US", "country": "United States of America",
            "bbox": [round(min(xs) - pad, 3), round(min(ys) - pad, 3), round(max(xs) + pad, 3), round(max(ys) + pad, 3)],
            "outline": None, "alt": [norm(code)], "approx": True,
        })

    # --- Cities ------------------------------------------------------------------
    countries = json.load(open(os.path.join(gn, "countries.json"), encoding="utf-8"))
    for c in json.load(open(os.path.join(gn, "cities15000.json"), encoding="utf-8")).values():
        pop = int(c["population"])
        rkm = max(4.0, min(40.0, 3.0 * (pop / 1e4) ** 0.33))
        dlat = rkm / 111.32
        dlon = rkm / (111.32 * max(0.2, math.cos(math.radians(c["latitude"]))))
        cc = countries.get(c["countrycode"], {})
        entries.append({
            "name": c["name"], "kind": "city", "iso3": cc.get("iso3", ""), "iso2": c["countrycode"],
            "country": cc.get("name", c["countrycode"]), "admin1": c["admin1code"],
            "bbox": [round(c["longitude"] - dlon, 4), round(c["latitude"] - dlat, 4),
                     round(c["longitude"] + dlon, 4), round(c["latitude"] + dlat, 4)],
            "pop": pop, "outline": None, "alt": [],
        })

    with gzip.open(os.path.join(OUT, "gazetteer.json.gz"), "wt", encoding="utf-8") as fh:
        json.dump(entries, fh, separators=(",", ":"))
    kinds = {}
    for e in entries:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    print(kinds)


if __name__ == "__main__":
    main()
