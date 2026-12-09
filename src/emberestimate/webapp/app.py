"""FastAPI app: JSON API under /api and the built React front end (web/dist) at /.

Start it with ``scripts/run_app.py``, which binds 127.0.0.1 only. The middleware below also
refuses any non-loopback client, as a second guard.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.middleware.gzip import GZipMiddleware

from emberestimate.webapp import data, photos

LOOPBACK = {"127.0.0.1", "::1", "localhost", "testclient"}
# The built front end lives in the repository, even when EMBER_ROOT points at other data.
WEB_DIST = Path(os.environ.get("EMBER_WEB_DIST")
                or Path(__file__).resolve().parents[3] / "web/dist").resolve()

app = FastAPI(title="EmberEstimate", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=2048)


@app.middleware("http")
async def loopback_only(request: Request, call_next):
    host = request.client.host if request.client else ""
    if host not in LOOPBACK:
        return JSONResponse({"detail": "This app only serves your own computer."},
                            status_code=403)
    return await call_next(request)


@app.get("/api/meta")
def get_meta():
    return data.meta()


@app.get("/api/replay/{fire}")
def get_replay(fire: str, population: str = "dins"):
    try:
        return data.replay_bundle(fire, population)
    except KeyError as error:
        raise HTTPException(404, str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(409, f"Not built on this computer yet: {error}") from error


@app.get("/api/results")
def get_results():
    return data.results()


@app.get("/api/data")
def get_data():
    return data.data_summary()


@app.get("/api/photo/{fire}/{population}/{index}/{when}")
def get_photo(fire: str, population: str, index: int, when: str):
    """Before (NAIP 2024) or after (NOAA, 28 Jan 2025) aerial photo centred on one home."""
    if when not in ("before", "after"):
        raise HTTPException(404, "when must be before or after")
    try:
        bundle = data.replay_bundle(fire, population)
    except (KeyError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error
    lon, lat = bundle["buildings"]["lon"], bundle["buildings"]["lat"]
    if not 0 <= index < len(lon):
        raise HTTPException(404, "no such home")
    try:
        payload = photos.photo(lon[index], lat[index], when, data.data_dir() / "photos")
    except photos.PhotoUnavailable as error:
        raise HTTPException(404, str(error)) from error
    return Response(payload, media_type="image/jpeg",
                    headers={"Cache-Control": "public, max-age=86400"})


@app.get("/{path:path}", include_in_schema=False)
def front_end(path: str):
    index = WEB_DIST / "index.html"
    if path.startswith("api/"):
        raise HTTPException(404)
    candidate = (WEB_DIST / path).resolve()
    if path and candidate.is_file() and WEB_DIST in candidate.parents:
        # Vite puts a content hash in asset names, so they can be cached for good.
        cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(candidate, headers={"Cache-Control": cache})
    if index.exists():
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
    return JSONResponse({"detail": "Front end not built. Run: cd web && npm install && "
                                   "npm run build"}, status_code=503)
