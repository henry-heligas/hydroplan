"""Preview the study pages locally, with a stand-in for claude.ai so the local-knowledge form works.

    uv run python tools/site_pages/preview.py            # build the pages, write previews, serve them
    uv run python tools/site_pages/preview.py --no-build --port 8010

Writes ``out/pages/preview/<page>.html`` for each built page and serves that folder at
http://127.0.0.1:8000/ (open ``studies_hub.html``). Each preview carries ``preview_shim.js``, a mock of the
claude.ai runtime (``window.claude.use``): its database lives in this browser's localStorage and follows
the same access rules as the published hub, so a student sees only their own entries and only editors
review. A toolbar in the corner switches between Student A, Student B, an Editor and a signed-out visitor;
"Reset data" clears the mock database. Nothing leaves your machine, and the published pages are unchanged.
"""

from __future__ import annotations

import argparse
import functools
import glob
import http.server
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SKELETON = ('<!doctype html><html><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<script src="preview_shim.js"></script></head><body>')


def write_previews(pages: str, out: str) -> list[str]:
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(HERE, "preview_shim.js"), encoding="utf-8") as fh:
        shim = fh.read()
    with open(os.path.join(out, "preview_shim.js"), "w", encoding="utf-8") as fh:
        fh.write(shim)
    names = []
    for path in sorted(glob.glob(os.path.join(pages, "*.html"))):
        name = os.path.basename(path)
        with open(path, encoding="utf-8") as fh:
            body = fh.read()
        with open(os.path.join(out, name), "w", encoding="utf-8") as fh:
            fh.write(SKELETON + body + "</body></html>")
        names.append(name)
    return names


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--no-build", action="store_true", help="use the pages already in out/pages")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-serve", action="store_true", help="write the previews and stop")
    a = ap.parse_args()
    pages, out = os.path.join(ROOT, "out/pages"), os.path.join(ROOT, "out/pages/preview")
    if not a.no_build:
        subprocess.run([sys.executable, os.path.join(HERE, "build.py")], check=True)
    names = write_previews(pages, out)
    print(f"{len(names)} previews in {out}")
    if a.no_serve:
        return
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=out)
    with http.server.ThreadingHTTPServer(("127.0.0.1", a.port), handler) as srv:
        print(f"Open http://127.0.0.1:{a.port}/studies_hub.html#contribute  (Ctrl+C to stop)")
        srv.serve_forever()


if __name__ == "__main__":
    main()
