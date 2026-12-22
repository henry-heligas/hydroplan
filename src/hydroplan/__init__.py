"""hydroplan: climate-forward hydrology screening for master planning."""

__version__ = "0.8.1"  # before the imports, so submodules can import it

from .climate import RAIN_TIERS, ClimateCase, default_cases
from .pipeline import AnalysisConfig, AnalysisResult, Inputs, run_analysis
from .raster import Raster, read_raster, write_raster

__all__ = [
    "AnalysisConfig", "AnalysisResult", "ClimateCase", "Inputs", "RAIN_TIERS",
    "Raster", "default_cases", "read_raster", "run_analysis", "write_raster",
]
