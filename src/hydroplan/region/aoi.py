"""Areas of interest: offline gazetteer search, bounding boxes and polygons.

The gazetteer ships with the package (see ``tools/build_gazetteer.py``):
Natural Earth countries and subunits (public domain), US states with extents
estimated from GeoNames places, and GeoNames cities with population >= 15,000
(CC-BY 4.0). Anything else can be selected as a bounding box or a GeoJSON
polygon (e.g. drawn in the web UI or exported from a GIS).
"""

from __future__ import annotations

import gzip
import json
import math
import os
import unicodedata
from dataclasses import asdict, dataclass, field
from functools import lru_cache

DATA = os.path.join(os.path.dirname(__file__), "data")
KIND_RANK = {"country": 0, "state": 1, "subunit": 2, "city": 3}  # assumption: search lists countries, then states, subunits, cities
OTHER_KIND_RANK = 9  # definition: any other kind ranks after every kind in KIND_RANK
SEARCH_LIMIT = 10  # limit: matches a gazetteer search returns
RESOLVE_CANDIDATES = 5  # limit: matches fetched when resolving a name (the best one is used)
BBOX_PARTS = 4  # definition: a box is written west,south,east,north
MAX_LON_DEG = 180  # definition: longitudes run from -180 to 180 degrees
MAX_LAT_DEG = 90  # definition: latitudes run from -90 to 90 degrees
# assumption: areas treat the Earth as a sphere of this mean radius (km)
EARTH_RADIUS_KM = 6371.0088


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


@lru_cache(maxsize=1)
def gazetteer() -> list[dict]:
    with gzip.open(os.path.join(DATA, "gazetteer.json.gz"), "rt", encoding="utf-8") as fh:
        entries = json.load(fh)
    for e in entries:
        e["_n"] = _norm(e["name"])
    return entries


@lru_cache(maxsize=1)
def country_outlines() -> dict[str, dict]:
    with open(os.path.join(DATA, "countries_110m.geojson"), encoding="utf-8") as fh:
        fc = json.load(fh)
    return {f["properties"]["name"]: f["geometry"] for f in fc["features"]}


def countries_geojson_path() -> str:
    return os.path.join(DATA, "countries_110m.geojson")


@dataclass
class AOI:
    name: str
    kind: str                                  # country | state | subunit | city | bbox | polygon
    bbox: tuple[float, float, float, float]    # west, south, east, north (degrees)
    country: str | None = None
    iso2: str | None = None
    iso3: str | None = None
    polygon: dict | None = None                # GeoJSON geometry in lon/lat, used to mask the analysis
    notes: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        w, s, e, n = (float(v) for v in self.bbox)
        if not (-MAX_LON_DEG <= w < e <= MAX_LON_DEG and -MAX_LAT_DEG <= s < n <= MAX_LAT_DEG):
            raise ValueError(f"invalid bbox {self.bbox}: need west < east, south < north "
                             "(areas crossing the antimeridian are not supported)")
        self.bbox = (w, s, e, n)

    @property
    def center(self) -> tuple[float, float]:
        w, s, e, n = self.bbox
        return (w + e) / 2, (s + n) / 2

    @property
    def bbox_area_km2(self) -> float:
        w, s, e, n = self.bbox
        r = EARTH_RADIUS_KM
        return (math.radians(e - w) * r * r * abs(math.sin(math.radians(n)) - math.sin(math.radians(s))))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> AOI:
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    @property
    def label(self) -> str:
        if self.kind in ("city", "state", "subunit") and self.country:
            return f"{self.name}, {self.country}"
        return self.name


def _entry_to_aoi(e: dict) -> AOI:
    notes = []
    polygon = country_outlines().get(e["outline"]) if e.get("outline") else None
    if e["kind"] == "state":
        notes.append("State extent is a bounding box estimated from GeoNames places, so it includes some "
                     "neighbouring land; upload or draw the boundary for exact statistics.")
    if e["kind"] == "city":
        notes.append(f"City area is a box sized by population ({e.get('pop', 0):,}); draw a polygon to "
                     "match a municipal boundary or watershed.")
    if e["kind"] == "country" and polygon is None:
        notes.append("No outline available at 1:110m for this country; using its bounding box.")
    return AOI(e["name"], e["kind"], tuple(e["bbox"]), e.get("country"), e.get("iso2") or None,
               e.get("iso3") or None, polygon, notes)


def search(query: str, limit: int = SEARCH_LIMIT) -> list[dict]:
    """Ranked gazetteer matches for ``query`` (exact, then prefix, then substring)."""
    q = _norm(query)
    if not q:
        return []
    scored = []
    for e in gazetteer():
        n = e["_n"]
        if n == q or q in e.get("alt", []):
            score = 0
        elif n.startswith(q):
            score = 1
        elif q in n:
            score = 2
        else:
            continue
        scored.append((score, KIND_RANK.get(e["kind"], OTHER_KIND_RANK), -(e.get("pop") or 0), e["name"], e))
    scored.sort(key=lambda t: t[:4])
    out = []
    for *_, e in scored[:limit]:
        a = _entry_to_aoi(e)
        out.append({"label": a.label, "kind": a.kind, "bbox": a.bbox, "aoi": a.to_dict()})
    return out


def parse_bbox(text: str) -> tuple[float, float, float, float] | None:
    parts = text.replace(" ", "").split(",")
    if len(parts) != BBOX_PARTS:
        return None
    try:
        return tuple(float(p) for p in parts)  # type: ignore[return-value]
    except ValueError:
        return None


def resolve(query: str) -> AOI:
    """Turn a place name, ``west,south,east,north`` box, or GeoJSON file path into an AOI."""
    query = query.strip()
    bbox = parse_bbox(query)
    if bbox:
        return AOI(f"Box {query}", "bbox", bbox)
    if query.lower().endswith((".geojson", ".json")) and os.path.exists(query):
        with open(query, encoding="utf-8") as fh:
            return from_geojson(json.load(fh), name=os.path.basename(query))
    hits = search(query, limit=RESOLVE_CANDIDATES)
    if not hits:
        raise LookupError(f"no place matches {query!r}; try a country, US state or city name, "
                          "a 'west,south,east,north' box, or a GeoJSON file")
    return AOI.from_dict(hits[0]["aoi"])


def from_geojson(obj: dict, name: str = "Custom area") -> AOI:
    """AOI from a GeoJSON Feature, FeatureCollection (first feature) or geometry in lon/lat."""
    geom = obj
    if obj.get("type") == "FeatureCollection":
        geom = obj["features"][0]["geometry"]
        name = obj["features"][0].get("properties", {}).get("name", name)
    elif obj.get("type") == "Feature":
        geom = obj["geometry"]
        name = obj.get("properties", {}).get("name", name)
    if geom["type"] not in ("Polygon", "MultiPolygon"):
        raise ValueError("GeoJSON area must be a Polygon or MultiPolygon")
    xs, ys = [], []
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        for x, y in poly[0]:
            xs.append(x)
            ys.append(y)
    return AOI(name, "polygon", (min(xs), min(ys), max(xs), max(ys)), polygon=geom)
