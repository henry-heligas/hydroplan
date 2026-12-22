"""Lightweight georeferenced raster container and I/O.

Rasters are held as float64 numpy arrays with NaN as the internal nodata
value. Row 0 is the northern edge. ESRI ASCII grids are supported natively;
GeoTIFF is supported when the optional ``rasterio`` dependency is installed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, replace

import numpy as np

from .parts import need

try:  # optional dependency
    import rasterio
    from rasterio.transform import from_origin

    HAS_RASTERIO = True
except ImportError:  # pragma: no cover - depends on environment
    HAS_RASTERIO = False

# definition: a cell's centre lies half a cell in from its edges
CELL_CENTRE_OFFSET = 0.5
# definition: nodata value of written rasters, this program's output format (docs/output-format.md)
NODATA = -9999.0


@dataclass
class Raster:
    """A single-band, north-up raster with square cells."""

    data: np.ndarray
    cellsize: float
    xll: float = 0.0
    yll: float = 0.0
    crs: str | None = None
    meta: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.data = np.asarray(self.data, dtype=np.float64)
        if self.data.ndim != 2:
            raise ValueError("Raster data must be 2-D")
        if self.cellsize <= 0:
            raise ValueError("cellsize must be positive")

    @property
    def shape(self) -> tuple[int, int]:
        return self.data.shape

    @property
    def valid(self) -> np.ndarray:
        return ~np.isnan(self.data)

    @property
    def cell_area(self) -> float:
        return self.cellsize * self.cellsize

    @property
    def extent(self) -> tuple[float, float, float, float]:
        """(xmin, xmax, ymin, ymax) for plotting."""
        nrows, ncols = self.shape
        return (
            self.xll,
            self.xll + ncols * self.cellsize,
            self.yll,
            self.yll + nrows * self.cellsize,
        )

    def like(self, data: np.ndarray) -> Raster:
        """Return a new raster sharing this raster's georeferencing."""
        data = np.asarray(data, dtype=np.float64)
        if data.shape != self.shape:
            raise ValueError(f"shape {data.shape} does not match {self.shape}")
        return replace(self, data=data, meta=dict(self.meta))

    def cell_center(self, row: int, col: int) -> tuple[float, float]:
        nrows = self.shape[0]
        x = self.xll + (col + CELL_CENTRE_OFFSET) * self.cellsize
        y = self.yll + (nrows - row - CELL_CENTRE_OFFSET) * self.cellsize
        return x, y

    def index_of(self, x: float, y: float) -> tuple[int, int]:
        nrows = self.shape[0]
        col = int((x - self.xll) // self.cellsize)
        row = nrows - 1 - int((y - self.yll) // self.cellsize)
        if not (0 <= row < nrows and 0 <= col < self.shape[1]):
            raise ValueError(f"point ({x}, {y}) is outside the raster")
        return row, col

    def check_aligned(self, other: Raster, name: str = "raster") -> None:
        if other.shape != self.shape or not np.isclose(other.cellsize, self.cellsize):
            raise ValueError(
                f"{name} grid {other.shape} @ {other.cellsize} does not match "
                f"DEM grid {self.shape} @ {self.cellsize}; resample it first"
            )


# --------------------------------------------------------------------------
# ESRI ASCII grid
# --------------------------------------------------------------------------

def read_ascii_grid(path: str) -> Raster:
    header: dict[str, str] = {}
    with open(path, encoding="ascii") as fh:
        while True:
            pos = fh.tell()
            line = fh.readline()
            if not line:
                break
            parts = line.split()
            if len(parts) == 2 and parts[0][0].isalpha():
                header[parts[0].lower()] = parts[1]
            else:
                fh.seek(pos)
                break
        data = np.loadtxt(fh, dtype=np.float64, ndmin=2)

    ncols, nrows = int(header["ncols"]), int(header["nrows"])
    cellsize = float(header["cellsize"])
    if "xllcenter" in header:
        xll = float(header["xllcenter"]) - cellsize / 2
        yll = float(header["yllcenter"]) - cellsize / 2
    else:
        xll, yll = float(header["xllcorner"]), float(header["yllcorner"])
    if data.shape != (nrows, ncols):
        raise ValueError(f"{path}: header says {nrows}x{ncols}, data is {data.shape}")
    nodata = header.get("nodata_value")
    if nodata is not None:
        data[data == float(nodata)] = np.nan

    crs = None
    prj = os.path.splitext(path)[0] + ".prj"
    if os.path.exists(prj):
        with open(prj, encoding="utf-8") as fh:
            crs = fh.read().strip() or None
    return Raster(data, cellsize, xll, yll, crs)


def write_ascii_grid(raster: Raster, path: str, nodata: float = NODATA, fmt: str = "%.4f") -> None:
    nrows, ncols = raster.shape
    data = np.where(np.isnan(raster.data), nodata, raster.data)
    with open(path, "w", encoding="ascii") as fh:
        fh.write(f"ncols {ncols}\nnrows {nrows}\n")
        fh.write(f"xllcorner {raster.xll!r}\nyllcorner {raster.yll!r}\n")
        fh.write(f"cellsize {raster.cellsize!r}\nNODATA_value {nodata}\n")
        np.savetxt(fh, data, fmt=fmt)
    if raster.crs:
        with open(os.path.splitext(path)[0] + ".prj", "w", encoding="utf-8") as fh:
            fh.write(raster.crs)


# --------------------------------------------------------------------------
# GeoTIFF (optional)
# --------------------------------------------------------------------------

def read_geotiff(path: str) -> Raster:
    if not HAS_RASTERIO:
        need("geo")
    with rasterio.open(path) as src:
        t = src.transform
        if t.b != 0 or t.d != 0:
            raise ValueError(f"{path}: rotated rasters are not supported")
        if not np.isclose(abs(t.a), abs(t.e)):
            raise ValueError(f"{path}: non-square cells ({t.a} x {t.e}); resample first")
        data = src.read(1, masked=True).astype(np.float64).filled(np.nan)
        cellsize = abs(t.a)
        xll = t.c
        yll = t.f - src.height * cellsize
        crs = src.crs.to_wkt() if src.crs else None
    return Raster(data, cellsize, xll, yll, crs)


def write_geotiff(raster: Raster, path: str, nodata: float = NODATA) -> None:
    if not HAS_RASTERIO:
        need("geo")
    nrows, ncols = raster.shape
    transform = from_origin(raster.xll, raster.yll + nrows * raster.cellsize, raster.cellsize, raster.cellsize)
    data = np.where(np.isnan(raster.data), nodata, raster.data).astype(np.float32)
    with rasterio.open(
        path, "w", driver="GTiff", height=nrows, width=ncols, count=1,
        dtype="float32", crs=raster.crs, transform=transform, nodata=nodata,
        compress="deflate",
    ) as dst:
        dst.write(data, 1)


def read_raster(path: str) -> Raster:
    ext = os.path.splitext(path)[1].lower()
    if ext in (".asc", ".txt"):
        return read_ascii_grid(path)
    if ext in (".tif", ".tiff"):
        return read_geotiff(path)
    raise ValueError(f"unsupported raster format: {path}")


def write_raster(raster: Raster, path_without_ext: str) -> str:
    """Write as GeoTIFF when rasterio is available, otherwise ESRI ASCII.

    Returns the path written.
    """
    if HAS_RASTERIO:
        path = path_without_ext + ".tif"
        write_geotiff(raster, path)
    else:
        path = path_without_ext + ".asc"
        write_ascii_grid(raster, path)
    return path
