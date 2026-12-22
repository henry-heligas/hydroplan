"""Optional parts: what each provides, and the line that adds one where hydroplan runs.

An installed release is built with what every use needs and no optional part (ontology-core 0.7.1). A part is
added when a task asks for it, onto what the release holds. So when one is missing, hydroplan says which part,
what it provides and the exact line that adds it, and tells an agent to ask for it rather than install packages
itself. The owner's rule (11 December 2026): an agent gets just what the ask needs, requests more when it needs
more, and the optional parts are easy to add onto what it already has.

ontology-core lays out an installed release as

    <home>/<command>/<version>/     one folder per release
        venv/                       its environment, where this module then lives
        INSTALLED.json              its record: "from" is the repo it was built from, "version" the release

From a release the line is ontology-core's `install REPO --version V --extra NAME`, which adds the part to that
release (without --version it would go to the newest tag). From a development checkout it is
`uv sync --extra NAME` in the checkout.
"""

from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path
from typing import NoReturn

# definition: hydroplan's optional parts, the extras pyproject.toml declares -> what each provides
PARTS = {
    "maps": "the report's maps (matplotlib)",
    "geo": "GeoTIFF reading and writing and the styled GeoPackage for QGIS (rasterio, pyogrio, shapely)",
    "region": "region runs, which stream global terrain, land cover and soils (the geo part and matplotlib)",
    "web": "the local web UI, `hydroplan serve` (FastAPI, uvicorn)",
    "db": "the PostGIS results store, `hydroplan db` and `--db` (psycopg and the geo part)",
}
INSTALLED = "INSTALLED.json"  # definition: an installed release's record, beside its venv/ (ontology_core.install)
VENV = "venv"  # definition: the folder of an installed release's environment (ontology_core.install)
# assumption: ontology-core is checked out beside the repos it installs, as an ontology's path source (../ontology-core)
# expects, and is run from its checkout with `uv run ontology-core`.
CORE = "ontology-core"
HERE = Path(__file__)  # where this copy of hydroplan runs from; tests move it
ASK = "An agent should ask for it rather than install packages itself."


def release(here: Path) -> dict | None:
    """The INSTALLED.json of the installed release ``here`` lies in, or None."""
    for folder in here.parents:
        if folder.name == VENV and (folder.parent / INSTALLED).is_file():
            try:
                return json.loads((folder.parent / INSTALLED).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
    return None


def checkout(here: Path) -> Path | None:
    """The development checkout ``here`` lies in (as ``src/hydroplan/``), or None."""
    root = here.parents[2]
    return root if here.parents[1].name == "src" and (root / "pyproject.toml").is_file() else None


def line(part: str, here: Path | None = None) -> str | None:
    """The exact shell line that adds ``part`` where hydroplan runs; None from neither a release nor a checkout."""
    here = (here or HERE).resolve()
    record = release(here)
    if record and record.get("from"):
        repo = Path(record["from"])
        version = f" --version {shlex.quote(str(record['version']))}" if record.get("version") else ""
        return (f"cd {shlex.quote(str(repo.parent / CORE))} && uv run ontology-core install {shlex.quote(str(repo))}"
                f"{version} --extra {part}")
    root = checkout(here)
    return f"cd {shlex.quote(str(root))} && uv sync --extra {part}" if root else None


def message(part: str, here: Path | None = None) -> str:
    """Which part is missing, what it provides, that an agent asks for it, and the line that adds it."""
    said = f'hydroplan\'s optional part "{part}" is missing: it provides {PARTS[part]}.\n{ASK}\n'
    add = line(part, here)
    if add:
        return said + f"This line adds it:\n    {add}"
    return said + (f"hydroplan runs here from {sys.prefix}, neither an installed release nor a checkout, so no line "
                   f'can be named: the part is the extra "{part}" in hydroplan\'s pyproject.toml.')


def need(part: str) -> NoReturn:
    """Raise the ImportError that says ``part`` is missing (see message), without the failed import behind it."""
    raise ImportError(message(part)) from None
