"""Before/after aerial photos of one home, fetched on demand and cached on disk.

* before: USDA NAIP (public domain), pinned to the 2024 flights so no post-fire frame slips in.
  Read through the NAIP ImageServer ``exportImage`` call (a small JPEG per request).
* after: NOAA National Geodetic Survey emergency-response aerial imagery of the 2025 California
  fires, flown 28 January 2025 (public domain, about 7.5 cm). The GeoTIFFs on AWS Open Data are
  internally tiled with overviews, so a ~70 m window is a few range requests.

Photos are written to ``data/active_fire/photos`` (git-ignored, like all data). A photo that cannot
be produced (no network, outside the imagery) raises ``PhotoUnavailable`` and the app shows a
placeholder. Nothing here reads addresses or owner information.
"""

from __future__ import annotations

import io
import json
import re
import threading
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

import numpy as np

HALF_M = 35.0  # half-width of the photo footprint on the ground
SIZE = 320  # output pixels per side
NAIP = "https://apps.geo.fpac.usda.gov/geo-imagery/rest/services/naip/conus_naip/ImageServer"
NAIP_RULE = {"mosaicMethod": "esriMosaicNorthwest", "where": "Name LIKE '%_2024%'"}
ERI_BUCKET = "https://noaa-eri-pds.s3.amazonaws.com"
ERI_PREFIX = "2025_California_Fires/20250128a_RGB/"
ERI_NAME = re.compile(r"C(\d{3})(\d{2})(\d{2})w(\d{2})(\d{2})(\d{2})n\.tif$")
USER_AGENT = "EmberEstimate/0.3 research app"
_lock = threading.Lock()


class PhotoUnavailable(Exception):
    """No photo can be produced for this place and time."""


def _get(url: str, timeout: float = 30.0) -> bytes:
    with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout) as response:
        return response.read()


def _box(lon: float, lat: float) -> tuple[float, float, float, float]:
    dlat = HALF_M / 111_320.0
    dlon = HALF_M / (111_320.0 * np.cos(np.radians(lat)))
    return lon - dlon, lat - dlat, lon + dlon, lat + dlat


def before_photo(lon: float, lat: float) -> bytes:
    west, south, east, north = _box(lon, lat)
    params = {"bbox": f"{west},{south},{east},{north}", "bboxSR": "4326", "imageSR": "4326",
              "size": f"{SIZE},{SIZE}", "format": "jpg", "f": "image",
              "mosaicRule": json.dumps(NAIP_RULE)}
    try:
        payload = _get(f"{NAIP}/exportImage?{urlencode(params, quote_via=quote)}")
    except OSError as error:
        raise PhotoUnavailable(f"NAIP not reachable: {error}") from error
    if not payload.startswith(b"\xff\xd8"):
        raise PhotoUnavailable("NAIP returned no image")
    return payload


def _eri_index(cache: Path) -> list[tuple[float, float, str]]:
    """(west, north, key) of every post-fire GeoTIFF; corners are encoded in the file names."""
    path = cache / "eri_index.json"
    if path.exists():
        return [tuple(item) for item in json.loads(path.read_text())]
    import xml.etree.ElementTree as ET

    namespace = "{http://s3.amazonaws.com/doc/2006-03-01/}"
    entries, token = [], None
    while True:
        query = {"list-type": "2", "prefix": ERI_PREFIX}
        if token:
            query["continuation-token"] = token
        try:
            root = ET.fromstring(_get(f"{ERI_BUCKET}/?{urlencode(query)}"))
        except OSError as error:
            raise PhotoUnavailable(f"NOAA imagery not reachable: {error}") from error
        for item in root.iter(f"{namespace}Key"):
            match = ERI_NAME.search(item.text or "")
            if match:
                d, m, s, ld, lm, ls = map(int, match.groups())
                entries.append((-(d + m / 60 + s / 3600), ld + lm / 60 + ls / 3600, item.text))
        token_node = root.find(f"{namespace}NextContinuationToken")
        if token_node is None:
            break
        token = token_node.text
    cache.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries))
    return entries


def after_photo(lon: float, lat: float, cache: Path) -> bytes:
    import rasterio
    from PIL import Image
    from rasterio.windows import from_bounds

    tile = 0.0125 + 1e-4  # 45 arc-seconds plus the small overlap the tiles carry
    candidates = [key for west, north, key in _eri_index(cache)
                  if west - 1e-4 <= lon < west + tile and north - tile < lat <= north + 1e-4]
    if not candidates:
        raise PhotoUnavailable("outside the NOAA post-fire imagery")
    west, south, east, north = _box(lon, lat)
    options = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
               "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif", "GDAL_HTTP_TIMEOUT": "30"}
    for key in candidates:
        try:
            with rasterio.Env(**options), rasterio.open(f"/vsicurl/{ERI_BUCKET}/{key}") as src:
                window = from_bounds(west, south, east, north, src.transform)
                pixels = src.read([1, 2, 3], window=window, out_shape=(3, SIZE, SIZE),
                                  boundless=True, fill_value=0)
        except Exception as error:  # rasterio raises its own error types for network failures
            raise PhotoUnavailable(f"NOAA imagery not readable: {error}") from error
        if (pixels.max(axis=0) > 0).mean() < 0.6:  # mostly outside this tile; try the next
            continue
        buffer = io.BytesIO()
        Image.fromarray(np.moveaxis(pixels, 0, -1)).save(buffer, "JPEG", quality=85)
        return buffer.getvalue()
    raise PhotoUnavailable("no NOAA frame covers this home")


def photo(lon: float, lat: float, when: str, cache: Path) -> bytes:
    """JPEG bytes for ``when`` in {"before", "after"}, served from the disk cache when present."""
    if when not in ("before", "after"):
        raise ValueError(when)
    path = cache / f"{when}_{lon:.6f}_{lat:.6f}.jpg"
    if path.exists():
        return path.read_bytes()
    payload = before_photo(lon, lat) if when == "before" else after_photo(lon, lat, cache)
    with _lock:
        cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    return payload
