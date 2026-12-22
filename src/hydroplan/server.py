"""Local web UI: ``hydroplan serve``.

A FastAPI app with a JSON API and a single-page app. It binds to 127.0.0.1 by
default; runs are written under ``--runs-dir``. Interactive API docs are at
``/docs``.

API
---
GET  /api/search?q=...           gazetteer matches
POST /api/plan  {query|aoi|geojson, detail}            -> plan
POST /api/run   {plan, overrides, accept_placeholders} -> {job}
GET  /api/jobs/<id>              status, log, result
GET  /runs/<id>/<file>           report and outputs

When ``HYDROPLAN_DB_URL`` is set, each finished run is also loaded into the
PostGIS results store (:mod:`hydroplan.db`).
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

WEB = os.path.join(os.path.dirname(__file__), "web")
# What a bad request raises while it is planned or started: a place not found or a malformed area (ValueError,
# LookupError, TypeError), or a geocoder that cannot be reached (OSError). Anything else is a bug: a 500 and a traceback.
REQUEST_ERRORS = (ValueError, LookupError, TypeError, OSError)
HTTP_BAD_REQUEST = 400  # definition: HTTP status code 400 Bad Request
HTTP_NOT_FOUND = 404  # definition: HTTP status code 404 Not Found
HTTP_UNPROCESSABLE = 422  # definition: HTTP status code 422 Unprocessable Content, for a request that fails validation
SEARCH_LIMIT = 12  # limit: the most gazetteer matches the search API returns
UI_PORT = 8765  # definition: the web UI's default port, as README gives it (http://127.0.0.1:8765); the CLI's too


class Jobs:
    def __init__(self, runs_dir: str):
        self.runs_dir = runs_dir
        self.jobs: dict[str, dict] = {}
        self.lock = threading.Lock()

    def start(self, plan: dict, overrides: dict, accept: bool) -> str:
        from .region.runner import resolve_settings, run_region

        resolve_settings(plan, overrides, accept)  # fail fast on missing values
        jid = uuid.uuid4().hex[:10]
        job = {"id": jid, "status": "running", "log": [], "result": None, "error": None, "label": plan.get("label")}
        with self.lock:
            self.jobs[jid] = job

        def say(msg: str) -> None:
            with self.lock:
                job["log"].append(msg)

        def work() -> None:
            try:
                out = run_region(plan, os.path.join(self.runs_dir, jid), overrides, accept, say)
                out["paths"] = {k: os.path.relpath(v, os.path.join(self.runs_dir, jid)) for k, v in out["paths"].items()}
                if os.environ.get("HYDROPLAN_DB_URL"):
                    from . import db

                    say("Loading into the results database")
                    try:  # the run itself succeeded; a database problem shouldn't fail it
                        with db.connect() as conn:
                            out["db_run_id"] = db.load_run(os.path.join(self.runs_dir, jid), conn, plan.get("label"))
                    except (ImportError, OSError, *db.errors()) as exc:
                        say(f"Not loaded into the results database: {type(exc).__name__}: {exc}")
                with self.lock:
                    job["result"], job["status"] = out, "done"
            except BaseException as exc:  # the UI is told, then the thread ends with the traceback
                with self.lock:
                    job["error"], job["status"] = f"{type(exc).__name__}: {exc}", "failed"
                raise

        threading.Thread(target=work, daemon=True).start()
        return jid

    def get(self, jid: str) -> dict | None:
        with self.lock:
            job = self.jobs.get(jid)
            return json.loads(json.dumps(job, default=str)) if job else None


class PlanRequest(BaseModel):
    query: str = ""
    aoi: dict[str, Any] | None = None
    geojson: dict[str, Any] | None = None
    name: str = "Custom area"
    detail: str = "standard"


class RunRequest(BaseModel):
    plan: dict[str, Any]
    overrides: dict[str, Any] | None = None
    accept_placeholders: bool = False


def _error(msg: str, code: int) -> JSONResponse:
    # The UI reads failures from an ``error`` key.
    return JSONResponse({"error": msg}, status_code=code)


def create_app(runs_dir: str) -> FastAPI:
    os.makedirs(runs_dir, exist_ok=True)
    jobs = Jobs(runs_dir)
    app = FastAPI(title="hydroplan", summary="Climate-forward hydrology screening")
    app.state.jobs = jobs

    @app.exception_handler(RequestValidationError)
    async def _bad_request(request: Request, exc: RequestValidationError) -> JSONResponse:
        return _error(f"invalid request: {exc.errors()}", HTTP_UNPROCESSABLE)

    @app.get("/", include_in_schema=False)
    @app.get("/index.html", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(os.path.join(WEB, "index.html"))

    @app.get("/data/countries.geojson", include_in_schema=False)
    def countries() -> FileResponse:
        from .region.aoi import countries_geojson_path

        return FileResponse(countries_geojson_path(), media_type="application/geo+json")

    @app.get("/api/search")
    def search(q: str = "") -> list[dict]:
        from .region.aoi import search

        return search(q, limit=SEARCH_LIMIT)

    # Sync handlers run in FastAPI's threadpool, so slow network lookups don't block the loop.
    @app.post("/api/plan")
    def plan(body: PlanRequest):
        from .region import runner
        from .region.aoi import AOI, from_geojson, resolve

        try:
            if body.aoi:
                aoi = AOI.from_dict(body.aoi)
            elif body.geojson:
                aoi = from_geojson(body.geojson, body.name)
            else:
                aoi = resolve(body.query)
            return runner.plan_region(aoi, body.detail)
        except REQUEST_ERRORS as exc:
            return _error(f"{type(exc).__name__}: {exc}", HTTP_BAD_REQUEST)

    @app.post("/api/run")
    def run(body: RunRequest):
        try:
            return {"job": jobs.start(body.plan, body.overrides or {}, body.accept_placeholders)}
        except REQUEST_ERRORS as exc:
            return _error(f"{type(exc).__name__}: {exc}", HTTP_BAD_REQUEST)

    @app.get("/api/jobs/{jid}")
    def job(jid: str):
        return jobs.get(jid) or _error("unknown job", HTTP_NOT_FOUND)

    app.mount("/static", StaticFiles(directory=WEB), name="static")
    app.mount("/runs", StaticFiles(directory=runs_dir), name="runs")
    return app


def serve(host: str = "127.0.0.1", port: int = UI_PORT, runs_dir: str = "hydroplan-runs") -> None:
    import uvicorn

    runs_dir = os.path.abspath(runs_dir)
    print(f"hydroplan UI on http://{host}:{port}  (API docs at /docs; runs saved in {runs_dir}; Ctrl+C to stop)")
    uvicorn.run(create_app(runs_dir), host=host, port=port, log_level="warning")
