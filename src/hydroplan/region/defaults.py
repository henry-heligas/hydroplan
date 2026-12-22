"""Local defaults for a selected region, each tagged with its source and status.

Status values tell the user how much to trust each setting:

* ``fetched``     - from an authoritative local service (e.g. NOAA Atlas 14)
* ``estimated``   - derived from a global dataset; screening quality
* ``assumption``  - a documented convention the user should review
* ``default``     - a generic toolset default
* ``placeholder`` - no local value found; the run is blocked until the user
  enters one or explicitly accepts placeholders
* ``user``        - entered by the user
"""

from __future__ import annotations

import json
import math
import os
import re
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass

import numpy as np

from .. import records as R
from ..runoff import DEFAULT_HSG

DATA = os.path.join(os.path.dirname(__file__), "data")
USER_AGENT = "hydroplan/0.2 (+https://github.com/henry-heligas/Test-Git-WSL)"
GUMBEL_EULER = 0.5772156649  # definition: the Euler-Mascheroni constant (the Gumbel mean is mu + gamma * beta)
# source: Hershfield (1961); WMO. Fixed-interval daily maxima -> sliding 24-h maxima
HERSHFIELD_DAILY_TO_24H = 1.13
HOURS_PER_DAY = 24  # definition: hours in a day
FETCH_TIMEOUT_S = 30  # limit: seconds to wait for a rainfall service
ERA5_TIMEOUT_S = 60  # limit: seconds to wait for the Open-Meteo archive (a 30-year daily series)
MIN_ANNUAL_MAXIMA = 10  # assumption: fewest annual maxima a Gumbel fit accepts
ERA5_START_YEAR = 1991  # assumption: first year of the ERA5 rainfall record used
ERA5_END_YEAR = 2020  # assumption: last year of the ERA5 rainfall record used
ERA5_DURATION_H = HOURS_PER_DAY  # definition: ERA5 daily totals give 24-hour design storms only
BLOCK_CENTRE = 0.5  # definition: a block's centre lies half a block from its edge
COORD_DECIMALS = 4  # limit: decimal places kept for a sampled lon/lat (about 10 m)
DESIGN_DURATION_H = 24.0  # assumption: toolset default storm duration; 24 h suits volume-driven stormwater and river floods
DESIGN_RETURN_PERIOD_YR = 100  # assumption: the 1%-annual-chance design standard (docs/glossary.md)
FLOOD_STAGE_M = 2.0  # assumption: toolset default river flood stage at the reference area, uncalibrated
STAGE_REF_AREA_KM2 = 10.0  # assumption: toolset default reference drainage area for the flood stage

PFDS_URL = ("https://hdsc.nws.noaa.gov/cgi-bin/hdsc/new/fe_text_mean.csv?"
            "lat={lat:.4f}&lon={lon:.4f}&data=depth&units=metric&series=pds")
# ERA5 by name: Open-Meteo's default "best match" blends in the IFS forecast model from 2017, and its documentation
# advises ERA5 alone for climate work (https://open-meteo.com/en/docs/historical-weather-api [ref S2190])
OPEN_METEO_URL = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat:.4f}&longitude={lon:.4f}"
                  "&start_date={start}-01-01&end_date={end}-12-31&daily=precipitation_sum&timezone=GMT&models=era5")
US_ISO3 = {"USA", "PRI", "VIR", "GUM", "ASM", "MNP"}
# A rainfall service that is down, refuses, or answers with something else: the next source is tried.
LOOKUP_ERRORS = (OSError, ValueError, KeyError)  # urllib (OSError), a body that does not parse (ValueError), a missing field


@dataclass
class Setting:
    key: str
    label: str
    value: float | str | None
    unit: str
    status: str
    source: str
    note: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def profile_hints(iso3: str | None) -> dict[str, str]:
    with open(os.path.join(DATA, "profiles.json"), encoding="utf-8") as fh:
        prof = json.load(fh)
    hints = dict(prof["_default"])
    for key, p in prof.items():
        if key.startswith("_"):
            continue
        if iso3 and (iso3 == key or iso3 in p.get("applies_to", [])):
            hints.update({k: v for k, v in p.items() if k != "applies_to"})
    return hints


def _get(url: str, timeout: float = FETCH_TIMEOUT_S) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# --------------------------------------------------------------------------
# Design rainfall providers
# --------------------------------------------------------------------------

def parse_pfds_csv(text: str, duration_h: float, return_period: int) -> float:
    """Pick one depth (mm) from a NOAA PFDS ``fe_text_mean.csv`` response."""
    aris = None
    label = f"{duration_h:g}-hr:" if duration_h <= HOURS_PER_DAY else f"{duration_h / HOURS_PER_DAY:g}-day:"
    for line in text.splitlines():
        cells = [c.strip() for c in line.split(",")]
        if cells and cells[0].lower().startswith("by duration for ari"):
            aris = [int(float(c)) for c in cells[1:] if re.fullmatch(r"\d+(\.\d+)?", c)]
        elif aris and cells and cells[0].lower() == label.lower():
            vals = [float(c) for c in cells[1:] if c]
            if return_period not in aris:
                raise ValueError(f"PFDS has no {return_period}-yr column (has {aris})")
            return vals[aris.index(return_period)]
    raise ValueError(f"PFDS response has no {label} row for the requested ARI")


def noaa_pfds(lat: float, lon: float, duration_h: float, return_period: int) -> float:
    text = _get(PFDS_URL.format(lat=lat, lon=lon)).decode("utf-8", "replace")
    return parse_pfds_csv(text, duration_h, return_period)


def gumbel_quantile(annual_maxima: np.ndarray, return_period: float) -> float:
    """Gumbel (EV1) quantile fitted by L-moments."""
    x = np.sort(np.asarray(annual_maxima, dtype=float))
    n = len(x)
    if n < MIN_ANNUAL_MAXIMA:
        raise ValueError(f"need at least {MIN_ANNUAL_MAXIMA} annual maxima")
    b0 = x.mean()
    b1 = np.sum(np.arange(n) / (n - 1) * x) / n
    l2 = 2 * b1 - b0
    beta = l2 / math.log(2)
    mu = b0 - GUMBEL_EULER * beta
    return float(mu - beta * math.log(-math.log(1 - 1 / return_period)))


def annual_maxima(dates: list[str], values: list[float | None]) -> np.ndarray:
    by_year: dict[str, float] = {}
    for d, v in zip(dates, values):
        if v is None:
            continue
        y = d[:4]
        by_year[y] = max(by_year.get(y, 0.0), float(v))
    return np.array(list(by_year.values()))


def era5_design_storm(lat: float, lon: float, return_period: int, start: int = ERA5_START_YEAR,
                      end: int = ERA5_END_YEAR) -> float:
    """24-h design depth (mm) from ERA5 daily totals via the Open-Meteo archive API."""
    js = json.loads(_get(OPEN_METEO_URL.format(lat=lat, lon=lon, start=start, end=end), timeout=ERA5_TIMEOUT_S))
    am = annual_maxima(js["daily"]["time"], js["daily"]["precipitation_sum"])
    return gumbel_quantile(am, return_period) * HERSHFIELD_DAILY_TO_24H


def record_settings(key: str, how: str) -> tuple[Setting, Setting]:
    """The ``rain_record`` setting and the baseline warming it gives (``baseline_gwl_c``); ``how`` says why."""
    rec = R.record(key)
    return (Setting("rain_record", "Rainfall record", rec.key, "", "estimated" if key != R.GENERIC else "assumption",
                    rec.name, how),
            Setting("baseline_gwl_c", "Baseline rainfall record warming level", rec.central_c, "°C", "estimated",
                    rec.source, f"{rec.describe()}. A lower baseline gives more uplift; the run reports the range."))


def design_rainfall(points: list[tuple[float, float]], iso3: str | None, duration_h: float,
                    return_period: int, progress=None) -> tuple[list[dict], Setting, Setting, Setting]:
    """Sample design rainfall at points; return (samples, storm, rainfall record, baseline GWL) settings."""
    samples: list[dict] = []
    errors: list[str] = []
    source = None
    if iso3 in US_ISO3:
        for lon, lat in points:
            try:
                samples.append({"lon": lon, "lat": lat, "mm": round(noaa_pfds(lat, lon, duration_h, return_period), 1)})
            except LOOKUP_ERRORS as exc:
                errors.append(f"PFDS {type(exc).__name__}")
        if samples:
            source = "NOAA Atlas 14 (Precipitation Frequency Data Server)"
    if not samples and duration_h == ERA5_DURATION_H:
        for lon, lat in points:
            try:
                samples.append({"lon": lon, "lat": lat, "mm": round(era5_design_storm(lat, lon, return_period), 1)})
            except LOOKUP_ERRORS as exc:
                errors.append(f"ERA5/Open-Meteo {type(exc).__name__}")
        if samples:
            source = "ERA5 daily maxima 1991-2020 (Open-Meteo archive), Gumbel L-moments, x1.13 to 24 h"
    if progress and errors:
        progress("Design rainfall lookups failed: " + ", ".join(sorted(set(errors))))

    label = f"{return_period}-yr {duration_h:g}-h design rainfall"
    if samples:
        vals = [s["mm"] for s in samples]
        rng = f" (range {min(vals):g}-{max(vals):g} mm over {len(vals)} points)" if len(vals) > 1 else ""
        if source.startswith("NOAA"):
            storm = Setting("storm_mm", label, round(float(np.median(vals)), 1), "mm", "fetched", source,
                            f"Median of sampled points{rng}; mapped across the area by inverse-distance weighting.")
            rec, gwl = record_settings(R.ATLAS14, "Fetched from Atlas 14; name the volume with --set rain_record=")
        else:
            storm = Setting("storm_mm", label, round(float(np.median(vals)), 1), "mm", "estimated", source,
                            "ERA5 is a ~30 km areal reanalysis and usually understates point rainfall extremes, "
                            f"strongly so for convective storms. Screening only; replace with local IDF values{rng}.")
            rec, gwl = record_settings(R.ERA5, "Fetched from ERA5")
        return samples, storm, rec, gwl

    storm = Setting("storm_mm", label, None, "mm", "placeholder", "No reachable local rainfall service",
                    "Enter the design depth from the local IDF source (see hints)."
                    + (" ERA5 fallback only supports 24-h storms." if duration_h != ERA5_DURATION_H else ""))
    rec, gwl = record_settings(R.GENERIC, "Source unknown: name the record of your design depth with --set rain_record=")
    return [], storm, rec, gwl


def sample_points(land: np.ndarray, lon: np.ndarray, lat: np.ndarray, n: int) -> list[tuple[float, float]]:
    """Up to n*n well-spread land points (lon, lat) from a probe land mask."""
    if not land.any():
        return []
    rows, cols = np.nonzero(land)
    pts = []
    nr, nc = land.shape
    for i in range(n):
        for j in range(n):
            cy, cx = (i + BLOCK_CENTRE) * nr / n, (j + BLOCK_CENTRE) * nc / n
            in_block = (rows >= i * nr / n) & (rows < (i + 1) * nr / n) & (cols >= j * nc / n) & (cols < (j + 1) * nc / n)
            if not in_block.any():
                continue
            k = np.argmin((rows[in_block] - cy) ** 2 + (cols[in_block] - cx) ** 2)
            r, c = rows[in_block][k], cols[in_block][k]
            pts.append((round(float(lon[r, c]), COORD_DECIMALS), round(float(lat[r, c]), COORD_DECIMALS)))
    return pts


def idw(samples: list[dict], x: np.ndarray, y: np.ndarray, sx: np.ndarray, sy: np.ndarray, power: float = 2.0) -> np.ndarray:
    """Inverse-distance-weighted surface of sample values at projected points (x, y)."""
    vals = np.array([s["mm"] for s in samples], dtype=float)
    if len(vals) == 1:
        return np.full(x.shape, vals[0])
    num = np.zeros(x.shape)
    den = np.zeros(x.shape)
    for v, px, py in zip(vals, sx, sy):
        d2 = (x - px) ** 2 + (y - py) ** 2
        w = 1.0 / np.maximum(d2, 1.0) ** (power / 2)
        num += w * v
        den += w
    return num / den


def static_settings(coastal: bool) -> list[Setting]:
    s = [
        Setting("storm_duration_h", "Design storm duration", DESIGN_DURATION_H, "h", "default", "Toolset default",
                "24 h suits volume-driven stormwater and river flooding; short bursts need sub-daily IDF data."),
        Setting("return_period_yr", "Design return period", DESIGN_RETURN_PERIOD_YR, "yr", "default", "1%-annual-chance standard"),
        Setting("flood_stage_m", "Riverine flood stage at reference area", FLOOD_STAGE_M, "m", "assumption", "Toolset default",
                "Calibrate against a mapped flood (e.g. a national 1%-AEP flood map) before relying on extents."),
        Setting("stage_ref_area_km2", "Reference drainage area for the flood stage", STAGE_REF_AREA_KM2, "km²", "default",
                "Toolset default"),
        Setting("default_hsg", "Soil group where no soil data", DEFAULT_HSG, "1-4 = A-D", "assumption",
                "C, the most common group in the global HYSOGs250m map (57.4 % of land); no agency sets a default",
                "Vary it with --method default_hsg=low (B) or high (D); see docs/method-sensitivity.md"),
        Setting("slr_central", "Sea-level curve, central case", "ar6:ssp245:p50", "", "default", "IPCC AR6 global mean",
                "Global placeholder; load regional curves including land motion."),
        Setting("slr_upper", "Sea-level curve, upper case", "ar6:ssp585:p83", "", "default", "IPCC AR6 global mean"),
        Setting("slr_highend", "Sea-level curve, high-end storyline", "ar6:llhi", "", "default",
                "IPCC AR6 low-likelihood high-impact storyline"),
    ]
    if coastal:
        s.append(Setting("coastal_level_m", "Present-day 1%-AEP extreme still-water level", None, "m above MSL",
                         "placeholder", "No global service reachable",
                         "Needed for coastal flooding. Enter the local value (see hints) or accept the 1.5 m placeholder."))
    return s


# assumption: PLACEHOLDER coastal 1%-AEP still-water level (m above MSL), used only when the user accepts
# placeholders; no citable value was found. Replace it with the local value.
COASTAL_PLACEHOLDER_M = 1.5
