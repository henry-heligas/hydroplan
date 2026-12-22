"""Region workflow: pick an area anywhere, fill defaults from local data, fetch inputs and run."""

from .aoi import AOI, from_geojson, resolve, search
from .detail import PRESETS, plan_detail
from .runner import plan_region, run_region

__all__ = ["AOI", "PRESETS", "from_geojson", "plan_detail", "plan_region", "resolve", "run_region", "search"]
