"""Fetch reference flood maps and CMIP6 warming-level data for validating a site.

Rasters are read remotely and only a window around the area is saved, so a
global 90 MB file costs a few hundred KB. Each output gets a ``.json``
provenance record (URL, licence, retrieval time, window).

    uv run python tools/fetch_reference_data.py --bbox 72.77,18.89,73.00,19.28 --out data/reference/mumbai

Sources (checked October 2026):

* JRC/CEMS GloFAS river flood hazard v2.1, 3 arcsec, rivers >= 500 km² only
  (Baugh et al. 2024), via the source.coop mirror because the JRC FTP server
  was unreachable. CC BY 4.0.
* WRI Aqueduct Floods v2 (Ward et al. 2020), ~1 km, riverine and coastal,
  present and future per GCM. Free with attribution to WRI.
* UNOSAT TC20240702JAM, observed water extent after Hurricane Beryl, Kingston
  and St Andrew, 4 July 2024 (TerraSAR-X). CC BY-SA (via HDX).
* CMIP6 warming-level crossing years, one ensemble member per model
  (Hauser et al., doi:10.5281/zenodo.3591806). CC BY-SA 4.0.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import urllib.request
import zipfile
from datetime import datetime, timezone

JRC = "https://data.source.coop/nlebovits/jrc-glofas/depth-rp{rp}/{tile}/{tile}_RP{rp}_depth.tif"
AQ = "https://aqueduct.wridata.org/AqueductFloods20/{name}.tif"
AQ_GCMS = ("0000GFDL-ESM2M", "0000HadGEM2-ES", "00IPSL-CM5A-LR", "MIROC-ESM-CHEM", "00000NorESM1-M")
UNOSAT = "https://unosat.org/static/unosat_filesystem/3893/TC20240702JAM_SHP.zip"
EOSRS_MELISSA = ("https://data.humdata.org/dataset/f7469ff8-93a9-4047-ba01-60e6db4f467c/resource/"
                 "bb878a33-2f47-4739-bbd2-d824c7dd43e9/download/eos-rs_20251029_fpm_s1_jamaica_hurricane_melissa_v0.9.zip")
UHSLC_PORT_ROYAL = "https://uhslc.soest.hawaii.edu/data/csv/rqds/atlantic/hourly/h782a.csv"
CMIP6 = ("https://raw.githubusercontent.com/mathause/cmip_warming_levels/main/warming_levels/cmip6/csv/"
         "cmip6_warming_levels_one_ens_1850_1900.csv")

LICENCES = {
    "jrc": "CC BY 4.0; Baugh et al. 2024, JRC/CEMS GloFAS global river flood hazard maps v2.1 (source.coop mirror)",
    "aqueduct": "WRI Aqueduct Floods v2 (Ward et al. 2020); free with attribution to the World Resources Institute",
    "unosat": "CC BY-SA; UNITAR/UNOSAT TC20240702JAM",
    "eosrs": "CC BY 4.0; Earth Observatory of Singapore Remote Sensing Lab (EOS-RS), Sentinel-1 flood proxy map, "
             "Hurricane Melissa, 29 Oct 2025 (v0.9), via HDX",
    "uhslc": "UHSLC research-quality hourly sea level, Port Royal, Jamaica (station 782, 1965-1971); "
             "Caldwell et al., doi:10.7289/V5V40S7W",
    "cmip6": "CC BY-SA 4.0; Hauser, Engels, Kirchner and Knutti, cmip_warming_levels, doi:10.5281/zenodo.3591806",
}


UA = {"User-Agent": "hydroplan-reference-fetch/1.0 (+https://github.com/; research use)"}


def _open(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120)


def _record(path: str, **meta) -> None:
    meta["retrieved_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(path + ".json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)


def clip(url: str, bbox: tuple[float, float, float, float], out: str, pad_deg: float, licence: str) -> None:
    """Save the window of a remote EPSG:4326 raster covering ``bbox`` (+ padding) as a local GeoTIFF."""
    import rasterio
    from rasterio.windows import from_bounds

    w, s, e, n = bbox
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="3",
                      GDAL_HTTP_USERAGENT=UA["User-Agent"]), rasterio.open(url) as src:
        win = from_bounds(w - pad_deg, s - pad_deg, e + pad_deg, n + pad_deg, src.transform).round_offsets().round_lengths()
        # Boundless: where the window runs past the source tile, keep the grid aligned and fill with nodata
        # (an unbounded read would silently shift the data).
        fill = src.nodata if src.nodata is not None else 0
        data = src.read(1, window=win, boundless=True, fill_value=fill)
        prof = {**src.profile, "driver": "GTiff", "width": data.shape[1], "height": data.shape[0],
                "transform": src.window_transform(win), "compress": "deflate", "tiled": False}
        prof.pop("blockxsize", None), prof.pop("blockysize", None)
        with rasterio.open(out, "w", **prof) as dst:
            dst.write(data, 1)
    _record(out, url=url, licence=licence, bbox=list(bbox), pad_deg=pad_deg)
    print(f"  {os.path.basename(out)}  {data.shape[1]}x{data.shape[0]} px")


def download(url: str, out: str, licence: str) -> None:
    with _open(url) as r, open(out, "wb") as fh:
        shutil.copyfileobj(r, fh)
    _record(out, url=url, licence=licence)
    print(f"  {os.path.basename(out)}  {os.path.getsize(out):,} bytes")


def jrc_tile(lon: float, lat: float) -> str:
    """Tile name ID{n}_N{top}_W{left} for the 10-degree tile containing (lon, lat); ``n`` is looked up."""
    import math

    top, left = math.floor(lat / 10) * 10 + 10, math.floor(lon / 10) * 10
    ns, ew = ("N" if top >= 0 else "S"), ("W" if left < 0 else "E")
    suffix = f"{ns}{abs(top)}_{ew}{abs(left)}"
    with _open("https://data.source.coop/nlebovits/jrc-glofas/all_urls.txt") as r:
        for line in r.read().decode().split():
            name = line.rsplit("/", 1)[-1]
            if name.endswith(f"_{suffix}_RP100_depth.tif"):
                return name.split("_RP100")[0]
    raise SystemExit(f"no JRC tile found for {suffix}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--bbox", required=True, help="west,south,east,north in degrees")
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip", default="", help="comma-separated sources to skip: jrc,aqueduct,unosat,eosrs,uhslc,cmip6")
    a = ap.parse_args()
    bbox = tuple(float(v) for v in a.bbox.split(","))
    skip = set(filter(None, a.skip.split(",")))
    os.makedirs(a.out, exist_ok=True)

    if "jrc" not in skip:
        tile = jrc_tile((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
        print(f"JRC GloFAS river flood hazard, tile {tile}")
        for rp in (50, 100, 200):
            clip(JRC.format(rp=rp, tile=tile), bbox, os.path.join(a.out, f"jrc_rp{rp}_depth.tif"), 0.1, LICENCES["jrc"])

    if "aqueduct" not in skip:
        print("WRI Aqueduct Floods v2 (100-year)")
        names = ["inunriver_historical_000000000WATCH_1980_rp00100", "inuncoast_historical_nosub_hist_rp0100_0"]
        names += [f"inunriver_{rcp}_{gcm}_{yr}_rp00100" for rcp in ("rcp4p5", "rcp8p5") for gcm in AQ_GCMS
                  for yr in (2050, 2080)]
        for name in names:
            clip(AQ.format(name=name), bbox, os.path.join(a.out, f"aqueduct_{name}.tif"), 0.1, LICENCES["aqueduct"])

    if "unosat" not in skip:
        print("UNOSAT Hurricane Beryl water extent (observed, 4 July 2024)")
        z = os.path.join(a.out, "unosat_beryl_2024.zip")
        download(UNOSAT, z, LICENCES["unosat"])
        dest = os.path.join(a.out, "unosat_beryl_2024")
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(z) as zf:  # extractall drops absolute paths and '..' components
            zf.extractall(dest)

    if "eosrs" not in skip:
        print("EOS-RS Sentinel-1 flood proxy map, Hurricane Melissa (29 Oct 2025)")
        z = os.path.join(a.out, "eosrs_melissa_2025.zip")
        download(EOSRS_MELISSA, z, LICENCES["eosrs"])
        dest = os.path.join(a.out, "eosrs_melissa_2025")
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(dest)

    if "uhslc" not in skip:
        print("UHSLC Port Royal hourly sea level (1965-1971)")
        download(UHSLC_PORT_ROYAL, os.path.join(a.out, "uhslc_port_royal_h782a.csv"), LICENCES["uhslc"])

    if "cmip6" not in skip:
        print("CMIP6 warming-level crossing years")
        download(CMIP6, os.path.join(a.out, "cmip6_warming_levels_one_ens_1850_1900.csv"), LICENCES["cmip6"])


if __name__ == "__main__":
    main()
