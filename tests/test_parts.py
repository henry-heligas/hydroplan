"""A missing optional part names itself, what it provides and the exact line that adds it.

Installed releases are built without extras (ontology-core 0.7.1); one is added when a task asks for it. So
each message tells an agent to ask for the part rather than install packages itself, and gives the line: from
an installed release, ontology-core's `install REPO --version V --extra NAME` with the repo from the release's
INSTALLED.json; from a development checkout, `uv sync --extra NAME` in that checkout.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

from hydroplan import cli, db, parts, raster
from hydroplan.raster import Raster
from hydroplan.region import sources

ROOT = Path(__file__).resolve().parents[1]  # the checkout these tests run from
ASK = "An agent should ask for it rather than install packages itself."


def _release(tmp_path: Path, version: str = "0.8.1") -> tuple[Path, Path]:
    """A release laid out as ontology-core installs one; returns (where this module would live, the repo)."""
    rel = tmp_path / "ontologies" / "hydroplan" / version
    here = rel / "venv" / "lib" / "python3.13" / "site-packages" / "hydroplan" / "parts.py"
    here.parent.mkdir(parents=True)
    repo = tmp_path / "code" / "climate_hydrology_toolset"
    (rel / "INSTALLED.json").write_text(json.dumps({"tool": "hydroplan", "version": version, "name": "hydroplan",
                                                    "repo": repo.name, "from": str(repo), "extras": []}))
    return here, repo


def _geotiff_read(monkeypatch):
    monkeypatch.setattr(raster, "HAS_RASTERIO", False)
    raster.read_geotiff("dem.tif")


def _geotiff_write(monkeypatch):
    monkeypatch.setattr(raster, "HAS_RASTERIO", False)
    raster.write_geotiff(Raster(np.zeros((2, 2)), 1.0), "dem.tif")


def _database(monkeypatch):
    monkeypatch.setitem(sys.modules, "psycopg", None)  # import psycopg now fails
    db.connect()


def _region(monkeypatch):
    monkeypatch.setattr(sources, "HAS_RASTERIO", False)
    sources.fetch_dem((-77.0, 17.9, -76.7, 18.1), 0.01)


def _web_ui(monkeypatch):
    monkeypatch.setitem(sys.modules, "fastapi", None)  # import fastapi now fails
    monkeypatch.delitem(sys.modules, "hydroplan.server", raising=False)
    cli.main(["serve"])


# (part, what asks for it): the five places that once said `pip install` or `uv sync`
ASKS = [("geo", _geotiff_read), ("geo", _geotiff_write), ("db", _database), ("region", _region), ("web", _web_ui)]


def _said(monkeypatch, capsys, ask) -> str:
    """What the person or agent reads when ``ask`` finds its part missing."""
    try:
        ask(monkeypatch)
    except ImportError as exc:
        return str(exc)
    except SystemExit as exit_:  # the CLI: argparse prints the message and exits 2
        assert exit_.code == 2
        return capsys.readouterr().err
    raise AssertionError("the missing part was not reported")


@pytest.mark.parametrize(("part", "ask"), ASKS, ids=[f"{p}-{a.__name__.strip('_')}" for p, a in ASKS])
def test_a_missing_part_from_a_checkout_names_uv_sync_in_that_checkout(part, ask, monkeypatch, capsys):
    said = _said(monkeypatch, capsys, ask)
    assert f'hydroplan\'s optional part "{part}" is missing: it provides {parts.PARTS[part]}.' in said
    assert ASK in said
    assert f"cd {ROOT} && uv sync --extra {part}" in said
    assert "pip" not in said


@pytest.mark.parametrize(("part", "ask"), ASKS, ids=[f"{p}-{a.__name__.strip('_')}" for p, a in ASKS])
def test_a_missing_part_from_an_installed_release_names_ontology_core_install(part, ask, monkeypatch, capsys, tmp_path):
    here, repo = _release(tmp_path)
    monkeypatch.setattr(parts, "HERE", here)
    said = _said(monkeypatch, capsys, ask)
    assert f'hydroplan\'s optional part "{part}" is missing: it provides {parts.PARTS[part]}.' in said
    assert ASK in said
    # The repo comes from INSTALLED.json's "from", ontology-core sits beside it, and the release is the one running.
    assert (f"cd {repo.parent / 'ontology-core'} && uv run ontology-core install {repo} --version 0.8.1 --extra {part}"
            in said)
    assert "pip" not in said and "uv sync" not in said


def test_the_line_adds_the_part_to_the_release_that_runs_not_the_newest(tmp_path):
    here, repo = _release(tmp_path, "0.7.0")
    assert parts.line("geo", here) == (f"cd {repo.parent / 'ontology-core'} && uv run ontology-core install {repo} "
                                       "--version 0.7.0 --extra geo")


def test_paths_with_spaces_are_quoted(tmp_path):
    here, repo = _release(tmp_path / "my code")
    assert parts.line("db", here) == (f"cd '{repo.parent / 'ontology-core'}' && uv run ontology-core install '{repo}' "
                                      "--version 0.8.1 --extra db")


def test_from_neither_a_release_nor_a_checkout_it_says_so(tmp_path):
    here = tmp_path / "env" / "lib" / "python3.13" / "site-packages" / "hydroplan" / "parts.py"
    assert parts.line("web", here) is None
    said = parts.message("web", here)
    assert 'hydroplan\'s optional part "web" is missing' in said and ASK in said
    assert 'the extra "web" in hydroplan\'s pyproject.toml' in said


def test_need_raises_the_message_as_an_import_error(monkeypatch, tmp_path):
    here, _ = _release(tmp_path)
    monkeypatch.setattr(parts, "HERE", here)
    with pytest.raises(ImportError) as exc:
        parts.need("maps")
    assert str(exc.value) == parts.message("maps")


def test_every_declared_extra_is_a_part():
    tomllib = pytest.importorskip("tomllib")
    extras = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]
    assert set(parts.PARTS) == set(extras)
