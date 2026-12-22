"""Global open data fetchers: terrain, land cover and soils, streamed from cloud COGs.

* **DEM**: Copernicus GLO-30 / GLO-90 DSM (AWS Open Data, free incl. commercial
  use with attribution; heights above EGM2008, sea = 0). A *surface* model:
  buildings and canopy raise urban and forest cells.
* **Land cover**: ESA WorldCover 10 m 2021 v200 (AWS Open Data, CC-BY 4.0).
* **Soils**: ISRIC SoilGrids 2.0 clay and sand (0-5 cm, CC-BY 4.0), converted
  to hydrologic soil groups with the NRCS texture rule.

Reads are windowed and decimated so GDAL pulls only the overview level needed
for the planned cell size; a national run touches kilobytes per tile, a site
run reads full resolution. Requires the optional ``rasterio`` dependency.
"""

from __future__ import annotations

import math
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

from ..parts import need
from .aoi import EARTH_RADIUS_KM

try:
    import rasterio
    from rasterio._err import CPLE_BaseError  # GDAL's own errors, which do not derive from RasterioError
    from rasterio.enums import Resampling
    from rasterio.errors import RasterioError
    from rasterio.transform import from_origin
    from rasterio.warp import reproject, transform_bounds
    from rasterio.windows import from_bounds

    HAS_RASTERIO = True
except ImportError:  # pragma: no cover - depends on environment
    HAS_RASTERIO = False

COP_BUCKET = {"glo30": "https://copernicus-dem-30m.s3.amazonaws.com",
              "glo90": "https://copernicus-dem-90m.s3.amazonaws.com"}
COP_CODE = {"glo30": "10", "glo90": "30"}
# definition: native resolution of Copernicus GLO-30 (1 arc-second) and GLO-90 (3 arc-seconds), in degrees
COP_NATIVE_DEG = {"glo30": 1 / 3600, "glo90": 3 / 3600}
WORLDCOVER = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
SOILGRIDS = "https://files.isric.org/soilgrids/latest/data/{var}/{var}_0-5cm_mean.vrt"

GDAL_ENV = dict(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
    CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.vrt",
    GDAL_HTTP_MAX_RETRY="3",
    GDAL_HTTP_RETRY_DELAY="1",
    GDAL_HTTP_TIMEOUT="60",
    VSI_CACHE="TRUE",
)
# The proxy CA bundle (or any custom CA) must be visible to GDAL's libcurl.
for _var in ("CURL_CA_BUNDLE", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE"):
    if os.environ.get(_var):
        GDAL_ENV.setdefault("CURL_CA_BUNDLE", os.environ[_var])

# assumption: ESA WorldCover class (codes defined by the product) -> hydroplan land-cover class (see runoff.LANDCOVER)
WORLDCOVER_TO_CLASS = {
    10: 6,   # tree cover -> forest
    20: 7,   # shrubland -> grassland/meadow
    30: 7,   # grassland
    40: 8,   # cropland -> agriculture
    50: 3,   # built-up -> developed, medium intensity (WorldCover has one built-up class)
    60: 10,  # bare / sparse vegetation -> barren
    70: 10,  # snow and ice -> barren
    80: 1,   # permanent water bodies -> open water
    90: 9,   # herbaceous wetland -> wetland
    95: 9,   # mangroves -> wetland
    100: 7,  # moss and lichen -> grassland
}
WORLDCOVER_WATER = 80  # definition: ESA WorldCover code for permanent water bodies
WORLDCOVER_TILE_DEG = 3  # definition: ESA WorldCover tiles span 3 x 3 degrees

M_PER_KM = 1000  # definition: metres in a kilometre
M_PER_DEG = 111_320  # definition: metres in one degree at the equator (rounded), used to convert metres and degrees
EARTH_RADIUS_M = EARTH_RADIUS_KM * M_PER_KM  # definition: the same mean radius in metres
CELL_CENTRE = 0.5  # definition: a cell's centre lies half a cell from its edge
MASK_THRESHOLD = 0.5  # definition: a 0/1 mask after resampling is True above the midpoint
FETCH_RES_FACTOR = 0.7  # assumption: fetch grids are spaced 0.7 target cells, slightly finer than the cells they feed
AVERAGE_ABOVE_NATIVE = 1.5  # assumption: average, not interpolate, when the grid is over this many times the DEM's spacing
DENSIFY_PTS = 21  # limit: points added along each edge when projecting a box
TILE_LIST_TIMEOUT_S = 60  # limit: seconds to wait for a Copernicus tile list
TILE_READ_TRIES = 3  # limit: attempts to read a tile before giving up
FETCH_WORKERS = 8  # limit: tiles read in parallel

# The NRCS texture rule in percent clay and sand (see hsg_from_texture):
HSG_CLAY_B_PCT = 10  # source: NRCS NEH 630 Ch. 7: group B from 10% clay (below it, A or B by sand)
HSG_CLAY_C_PCT = 20  # source: NRCS NEH 630 Ch. 7: group C from 20% clay
HSG_CLAY_D_PCT = 40  # source: NRCS NEH 630 Ch. 7: group D above 40% clay
HSG_SAND_A_PCT = 90  # source: NRCS NEH 630 Ch. 7: group A needs over 90% sand (and under 10% clay)
HSG_A = 1  # definition: hydrologic soil groups A-D are coded 1-4 (see runoff)
HSG_B = 2  # definition: group B
HSG_C = 3  # definition: group C
HSG_D = 4  # definition: group D
SOILGRIDS_MAX_G_PER_KG = 1000  # definition: a share in g/kg cannot exceed 1000; larger values are no-data
G_PER_KG_PER_PCT = 10.0  # definition: 10 g/kg is 1 percent


def cache_dir() -> str:
    d = os.environ.get("HYDROPLAN_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "hydroplan"))
    os.makedirs(d, exist_ok=True)
    return d


def _require_rasterio() -> None:
    if not HAS_RASTERIO:
        need("region")


@dataclass
class GeoGrid:
    """A regular lon/lat grid used to mosaic tiles before projecting."""

    west: float
    south: float
    east: float
    north: float
    res: float

    @property
    def shape(self) -> tuple[int, int]:
        return (max(1, round((self.north - self.south) / self.res)),
                max(1, round((self.east - self.west) / self.res)))

    @property
    def transform(self):
        return from_origin(self.west, self.north, self.res, self.res)

    def slot(self, w: float, s: float, e: float, n: float) -> tuple[slice, slice] | None:
        r0, r1 = round((self.north - n) / self.res), round((self.north - s) / self.res)
        c0, c1 = round((w - self.west) / self.res), round((e - self.west) / self.res)
        r0, c0 = max(r0, 0), max(c0, 0)
        r1, c1 = min(r1, self.shape[0]), min(c1, self.shape[1])
        if r1 <= r0 or c1 <= c0:
            return None
        return slice(r0, r1), slice(c0, c1)

    def lonlat(self) -> tuple[np.ndarray, np.ndarray]:
        nr, nc = self.shape
        lon = self.west + (np.arange(nc) + CELL_CENTRE) * self.res
        lat = self.north - (np.arange(nr) + CELL_CENTRE) * self.res
        return np.meshgrid(lon, lat)


def _deg_tiles(bbox, step: int):
    w, s, e, n = bbox
    for lat in range(math.floor(s / step) * step, math.ceil(n / step) * step, step):
        for lon in range(math.floor(w / step) * step, math.ceil(e / step) * step, step):
            yield lat, lon


def _cop_name(product: str, lat: int, lon: int) -> str:
    ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
    return f"Copernicus_DSM_COG_{COP_CODE[product]}_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM"


def copernicus_tile_list(product: str) -> set[str]:
    """Names of existing Copernicus tiles (ocean-only squares have none). Cached."""
    path = os.path.join(cache_dir(), f"copernicus_{product}_tiles.txt")
    if not os.path.exists(path):
        with urllib.request.urlopen(f"{COP_BUCKET[product]}/tileList.txt", timeout=TILE_LIST_TIMEOUT_S) as r:
            data = r.read()
        with open(path, "wb") as fh:
            fh.write(data)
    with open(path, encoding="utf-8") as fh:
        return {line.strip() for line in fh if line.strip()}


class TileReadError(RuntimeError):
    """A data tile that should exist could not be read; results without it would be silently wrong."""


def _read_into(mosaic: np.ndarray, grid: GeoGrid, url: str, tile_bounds, resampling, fill,
               required: bool = False, tries: int = TILE_READ_TRIES) -> bool:
    """Read the part of a remote tile that overlaps ``grid`` into ``mosaic``.

    Returns False when the tile doesn't overlap, or doesn't exist (HTTP 404) and isn't ``required``.
    Other failures are retried; if they persist, :class:`TileReadError` is raised, never a silent gap
    (a missing DEM tile would otherwise read as 0 m, i.e. sea).
    """
    w, s, e, n = grid.west, grid.south, grid.east, grid.north
    tw, ts, te, tn = tile_bounds
    iw, is_, ie, in_ = max(w, tw), max(s, ts), min(e, te), min(n, tn)
    if ie <= iw or in_ <= is_:
        return False
    slot = grid.slot(iw, is_, ie, in_)
    if slot is None:
        return False
    rs, cs = slot
    for attempt in range(tries):
        try:
            with rasterio.Env(**GDAL_ENV), rasterio.open(f"/vsicurl/{url}") as src:
                win = from_bounds(iw, is_, ie, in_, src.transform)
                data = src.read(1, window=win, out_shape=(rs.stop - rs.start, cs.stop - cs.start),
                                resampling=resampling, boundless=True, fill_value=fill)
            mosaic[rs, cs] = data
            return True
        except rasterio.errors.RasterioIOError as exc:
            if "404" in str(exc) and not required:
                return False  # the tile doesn't exist (e.g. open ocean)
            if attempt == tries - 1:
                raise TileReadError(f"could not read {url} after {tries} attempts: {exc}") from exc
            time.sleep(2 * (attempt + 1))
    return False


def fetch_dem(bbox, res_deg: float, product: str = "glo90", progress=None) -> tuple[np.ndarray, GeoGrid]:
    """Copernicus DEM mosaic on a lon/lat grid. Missing (ocean) tiles are 0 m."""
    _require_rasterio()
    res_deg = max(res_deg, COP_NATIVE_DEG[product])
    grid = GeoGrid(*bbox, res_deg)
    mosaic = np.zeros(grid.shape, dtype=np.float32)
    existing = copernicus_tile_list(product)
    jobs = []
    for lat, lon in _deg_tiles(bbox, 1):
        name = _cop_name(product, lat, lon)
        if name in existing:
            jobs.append((f"{COP_BUCKET[product]}/{name}/{name}.tif", (lon, lat, lon + 1, lat + 1)))
    if progress:
        progress(f"Reading {len(jobs)} Copernicus {product.upper()} tiles at ~{res_deg * M_PER_DEG:.0f} m")
    resampling = Resampling.average if res_deg > AVERAGE_ABOVE_NATIVE * COP_NATIVE_DEG[product] else Resampling.bilinear
    with ThreadPoolExecutor(max_workers=FETCH_WORKERS) as ex:
        list(ex.map(lambda j: _read_into(mosaic, grid, j[0], j[1], resampling, 0, required=True), jobs))
    return mosaic, grid


def fetch_landcover(grid: GeoGrid, progress=None) -> np.ndarray:
    """ESA WorldCover classes on ``grid`` (0 = no data / outside tiles)."""
    _require_rasterio()
    mosaic = np.zeros(grid.shape, dtype=np.uint8)
    jobs = []
    for lat, lon in _deg_tiles((grid.west, grid.south, grid.east, grid.north), WORLDCOVER_TILE_DEG):
        tile = f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}{'E' if lon >= 0 else 'W'}{abs(lon):03d}"
        jobs.append((WORLDCOVER.format(tile=tile), (lon, lat, lon + WORLDCOVER_TILE_DEG, lat + WORLDCOVER_TILE_DEG)))
    if progress:
        progress(f"Reading up to {len(jobs)} ESA WorldCover tiles")
    with ThreadPoolExecutor(max_workers=FETCH_WORKERS) as ex:
        list(ex.map(lambda j: _read_into(mosaic, grid, j[0], j[1], Resampling.mode, 0), jobs))
    return mosaic


def worldcover_to_classes(wc: np.ndarray) -> np.ndarray:
    out = np.full(wc.shape, np.nan)
    for code, cls in WORLDCOVER_TO_CLASS.items():
        out[wc == code] = cls
    return out


def hsg_from_texture(clay_pct: np.ndarray, sand_pct: np.ndarray) -> np.ndarray:
    """NRCS NEH 630 Ch. 7 texture rule (no restrictive layer / water table information):
    A: clay < 10% and sand > 90%; B: clay 10-20% (or clay < 10% with sand <= 90%);
    C: clay 20-40%; D: clay > 40%."""
    hsg = np.full(clay_pct.shape, np.nan)
    ok = ~(np.isnan(clay_pct) | np.isnan(sand_pct))
    c, s = clay_pct, sand_pct
    hsg[ok & (c < HSG_CLAY_B_PCT) & (s > HSG_SAND_A_PCT)] = HSG_A
    hsg[ok & (c < HSG_CLAY_B_PCT) & (s <= HSG_SAND_A_PCT)] = HSG_B
    hsg[ok & (c >= HSG_CLAY_B_PCT) & (c < HSG_CLAY_C_PCT)] = HSG_B
    hsg[ok & (c >= HSG_CLAY_C_PCT) & (c <= HSG_CLAY_D_PCT)] = HSG_C
    hsg[ok & (c > HSG_CLAY_D_PCT)] = HSG_D
    return hsg


def fetch_soils_hsg(grid: GeoGrid, progress=None) -> np.ndarray | None:
    """Hydrologic soil groups from SoilGrids texture, or None if unavailable."""
    _require_rasterio()
    from rasterio.vrt import WarpedVRT

    out = {}
    for var in ("clay", "sand"):
        try:
            with rasterio.Env(**GDAL_ENV), rasterio.open(f"/vsicurl/{SOILGRIDS.format(var=var)}") as src, \
                    WarpedVRT(src, crs="EPSG:4326", transform=grid.transform, width=grid.shape[1],
                              height=grid.shape[0], resampling=Resampling.average) as vrt:
                a = vrt.read(1).astype(float)
                a[(a < 0) | (a > SOILGRIDS_MAX_G_PER_KG)] = np.nan
                out[var] = a / G_PER_KG_PER_PCT  # g/kg -> %
        except (RasterioError, CPLE_BaseError, OSError) as exc:  # network, auth or format problems -> caller falls back
            if progress:
                progress(f"SoilGrids {var} unavailable ({type(exc).__name__}); falling back to default soils")
            return None
    return hsg_from_texture(out["clay"], out["sand"])


# --------------------------------------------------------------------------
# Projection to a local metric grid
# --------------------------------------------------------------------------

def local_crs(bbox) -> str:
    """Lambert azimuthal equal-area centred on the AOI: metric, equal-area, low distortion."""
    w, s, e, n = bbox
    return f"+proj=laea +lat_0={(s + n) / 2:.5f} +lon_0={(w + e) / 2:.5f} +datum=WGS84 +units=m +no_defs"


@dataclass
class MetricGrid:
    crs: str
    west: float
    north: float
    cell: float
    shape: tuple[int, int]

    @property
    def transform(self):
        return from_origin(self.west, self.north, self.cell, self.cell)

    @property
    def xll(self) -> float:
        return self.west

    @property
    def yll(self) -> float:
        return self.north - self.shape[0] * self.cell


def metric_grid(bbox, cell_m: float) -> MetricGrid:
    crs = local_crs(bbox)
    x0, y0, x1, y1 = transform_bounds("EPSG:4326", crs, *bbox, densify_pts=DENSIFY_PTS)
    west = math.floor(x0 / cell_m) * cell_m
    north = math.ceil(y1 / cell_m) * cell_m
    shape = (math.ceil((north - y0) / cell_m), math.ceil((x1 - west) / cell_m))
    return MetricGrid(crs, west, north, cell_m, shape)


def to_metric(arr: np.ndarray, grid: GeoGrid, mgrid: MetricGrid, categorical: bool) -> np.ndarray:
    src = arr.astype(np.float32)
    dst = np.full(mgrid.shape, np.nan, dtype=np.float32)
    reproject(src, dst, src_transform=grid.transform, src_crs="EPSG:4326", src_nodata=np.nan,
              dst_transform=mgrid.transform, dst_crs=mgrid.crs, dst_nodata=np.nan,
              resampling=Resampling.nearest if categorical else Resampling.bilinear)
    return dst.astype(np.float64)


def rasterize_polygon(geom: dict, grid: GeoGrid) -> np.ndarray:
    from rasterio.features import rasterize

    return rasterize([(geom, 1)], out_shape=grid.shape, transform=grid.transform, fill=0,
                     all_touched=True, dtype="uint8").astype(bool)


def dilate(mask: np.ndarray, cells: int) -> np.ndarray:
    out = mask.copy()
    for _ in range(max(0, cells)):
        p = np.pad(out, 1)
        out = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return out


def read_local_dem(paths: list[str], bbox, res_deg: float, progress=None) -> tuple[np.ndarray, GeoGrid]:
    """Mosaic local DEM files (any CRS, e.g. FABDEM tiles) onto a lon/lat grid; uncovered cells are 0 m (sea)."""
    _require_rasterio()
    grid = GeoGrid(*bbox, res_deg)
    mosaic = np.full(grid.shape, np.nan, dtype=np.float32)
    for p in paths:
        if progress:
            progress(f"Reading local DEM {os.path.basename(p)}")
        with rasterio.open(p) as src:
            tmp = np.full(grid.shape, np.nan, dtype=np.float32)
            reproject(rasterio.band(src, 1), tmp, src_nodata=src.nodata, dst_transform=grid.transform,
                      dst_crs="EPSG:4326", dst_nodata=np.nan, resampling=Resampling.bilinear)
        mosaic = np.where(np.isnan(mosaic), tmp, mosaic)
    if np.isnan(mosaic).all():
        raise ValueError(f"local DEM files don't cover {bbox}")
    return np.nan_to_num(mosaic, nan=0.0), grid


def read_population(path: str, mg: MetricGrid) -> tuple[np.ndarray, dict]:
    """Residents per cell of ``mg`` from a gridded population raster of counts per pixel (any CRS).

    Counts are turned into a density, resampled onto the grid and multiplied back by the cell area, then
    rescaled so the grid holds the same people as the source pixels whose centres fall on it. Returns the
    array and a check of the totals.
    """
    _require_rasterio()
    from rasterio.warp import transform as warp_transform

    with rasterio.open(path) as src:
        w, s, e, n = transform_bounds(mg.crs, src.crs, mg.west, mg.north - mg.shape[0] * mg.cell,
                                      mg.west + mg.shape[1] * mg.cell, mg.north, densify_pts=DENSIFY_PTS)
        pad = 2 * max(abs(src.transform.a), abs(src.transform.e))
        win = from_bounds(w - pad, s - pad, e + pad, n + pad, src.transform).round_offsets().round_lengths()
        counts = src.read(1, window=win, boundless=True, fill_value=0, masked=True).filled(0).astype(np.float64)
        counts[~np.isfinite(counts) | (counts < 0)] = 0
        t = src.window_transform(win)
        rows, cols = np.indices(counts.shape)
        xs, ys = t.c + (cols + CELL_CENTRE) * t.a, t.f + (rows + CELL_CENTRE) * t.e  # north-up source
        if src.crs.is_geographic:  # pixel area shrinks with latitude
            r = EARTH_RADIUS_M
            dlon, dlat = np.radians(abs(t.a)), np.radians(abs(t.e))
            area = r * r * dlon * dlat * np.cos(np.radians(ys))
        else:
            area = np.full(counts.shape, abs(t.a * t.e))
        density = counts / area
        dst = np.full(mg.shape, np.nan, dtype=np.float64)
        reproject(density, dst, src_transform=t, src_crs=src.crs, dst_transform=mg.transform, dst_crs=mg.crs,
                  dst_nodata=np.nan, resampling=Resampling.average)
        px, py = warp_transform(src.crs, mg.crs, xs.ravel(), ys.ravel())
        px, py = np.asarray(px).reshape(xs.shape), np.asarray(py).reshape(ys.shape)
        on_grid = ((px >= mg.west) & (px < mg.west + mg.shape[1] * mg.cell)
                   & (py <= mg.north) & (py > mg.north - mg.shape[0] * mg.cell))
        source_total = float(counts[on_grid].sum())
    people = np.nan_to_num(dst) * mg.cell * mg.cell
    grid_total = float(people.sum())
    if grid_total > 0:
        people *= source_total / grid_total
    return people, {"source_total": round(source_total), "resampled_total": round(grid_total),
                    "source_pixel_m": round(float(np.sqrt(np.median(area))), 1)}


def rasterize_settlements(path: str, mg: MetricGrid, count_field: str | None = None) -> tuple[np.ndarray, np.ndarray | None]:
    """Cells of ``mg`` inside the polygons in ``path`` (any CRS), e.g. mapped informal settlements, and, when
    ``count_field`` names a population attribute, each polygon's count spread evenly over its cells."""
    import pyogrio
    import pyogrio.raw
    import shapely
    from rasterio.features import rasterize
    from rasterio.warp import transform_geom

    info = pyogrio.read_info(path)
    meta, _, wkb, fields = pyogrio.raw.read(path, columns=[count_field] if count_field else [])
    keep = [(i, g) for i, g in enumerate(shapely.from_wkb(list(wkb))) if g is not None and not g.is_empty]
    if not keep:
        return np.zeros(mg.shape, bool), None
    geoms = transform_geom(info["crs"] or "EPSG:4326", mg.crs, [shapely.geometry.mapping(g) for _, g in keep])
    ids = rasterize(((g, n + 1) for n, g in enumerate(geoms)), out_shape=mg.shape, transform=mg.transform, fill=0,
                    dtype="int32")
    if not count_field:
        return ids > 0, None
    counts = np.array([float(fields[0][i]) if fields[0][i] not in (None, "") else 0.0 for i, _ in keep])
    cells = np.bincount(ids.ravel(), minlength=len(keep) + 1)[1:]
    per_cell = np.concatenate([[0.0], np.where(cells > 0, counts / np.maximum(cells, 1), 0.0)])
    return ids > 0, per_cell[ids]


def rasterize_lines(path: str, mg: MetricGrid, layer: str | None = None, where: str | None = None) -> np.ndarray:
    """Cells of ``mg`` touched by the lines in ``path`` (any CRS), e.g. mapped drains and gullies.

    ``where`` is an attribute filter (OGR SQL), e.g. ``"waterway <> 'canal'"``."""
    import pyogrio
    import pyogrio.raw
    import shapely
    from rasterio.features import rasterize
    from rasterio.warp import transform_geom

    info = pyogrio.read_info(path, layer=layer)
    _, _, wkb, _ = pyogrio.raw.read(path, layer=layer, columns=[], where=where)
    geoms = [shapely.geometry.mapping(g) for g in shapely.from_wkb(list(wkb)) if g is not None and not g.is_empty]
    if not geoms:
        return np.zeros(mg.shape, bool)
    geoms = transform_geom(info["crs"] or "EPSG:4326", mg.crs, geoms)
    return rasterize(((g, 1) for g in geoms), out_shape=mg.shape, transform=mg.transform, fill=0, all_touched=True,
                     dtype="uint8").astype(bool)
