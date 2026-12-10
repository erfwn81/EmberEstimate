"""Public, account-free sources of time-stamped fire and weather information.

* GOES-16/17/18 ABI L2 Fire Detection and Characterization, CONUS, every 5 minutes
  (``noaa-goes18`` etc. on AWS Open Data). File names carry scan start and creation times.
* VIIRS enterprise active fires, I-band 375 m (``noaa-nesdis-{snpp,n20,n21}-pds``).
  Granule headers carry a footprint polygon, so granules over the study area are found
  with small range reads before any full download.
* HRRR 10 m wind and surface gust forecasts (``noaa-hrrr-bdp-pds``), fetched message by
  message through the ``.idx`` byte index.
"""

import re
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

USER_AGENT = "EmberEstimate/0.4 research"
S3_NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
GOES_BUCKET = "noaa-goes18"
VIIRS_BUCKETS = {"npp": "noaa-nesdis-snpp-pds", "n20": "noaa-nesdis-n20-pds",
                 "n21": "noaa-nesdis-n21-pds"}
HRRR_BUCKET = "noaa-hrrr-bdp-pds"
STAMP = re.compile(r"_s(\d{13,15})_e(\d{13,15})_c(\d{13,15})")


def _get(url: str, headers: dict | None = None, retries: int = 4, timeout: int = 120) -> bytes:
    if not url.startswith("https://"):
        raise ValueError("HTTPS required")
    error = None
    for attempt in range(retries):
        try:
            request = Request(url, headers={"User-Agent": USER_AGENT} | (headers or {}))
            with urlopen(request, timeout=timeout) as response:
                return response.read()
        except OSError as exc:
            error = exc
            time.sleep(2 * (attempt + 1))
    raise error


def s3_list(bucket: str, prefix: str) -> list[dict]:
    """All keys under ``prefix`` with size, via anonymous ListObjectsV2 pagination."""
    keys, token = [], None
    while True:
        params = {"list-type": "2", "prefix": prefix} | (
            {"continuation-token": token} if token else {})
        root = ET.fromstring(_get(f"https://{bucket}.s3.amazonaws.com/?{urlencode(params)}"))
        for item in root.iter(f"{S3_NS}Contents"):
            keys.append({"key": item.find(f"{S3_NS}Key").text,
                         "size": int(item.find(f"{S3_NS}Size").text)})
        if root.findtext(f"{S3_NS}IsTruncated") != "true":
            return keys
        token = root.findtext(f"{S3_NS}NextContinuationToken")


def object_url(bucket: str, key: str) -> str:
    return f"https://{bucket}.s3.amazonaws.com/{key}"


def _julian(text: str) -> datetime:
    """GOES stamp YYYYDDDHHMMSSs (day of year, tenths of a second)."""
    base = datetime.strptime(text[:7], "%Y%j").replace(tzinfo=UTC)
    return base + timedelta(hours=int(text[7:9]), minutes=int(text[9:11]),
                            seconds=int(text[11:13]) + int(text[13:14] or 0) / 10)


def file_times(name: str, calendar: bool) -> dict:
    """Scan start, scan end and creation (availability) times from a satellite file name."""
    match = STAMP.search(name)
    if not match:
        raise ValueError(f"No time stamps in {name}")
    convert = (lambda s: datetime.strptime(s[:14], "%Y%m%d%H%M%S").replace(tzinfo=UTC)) \
        if calendar else _julian
    start, end, created = (convert(group) for group in match.groups())
    return {"start": start, "end": end, "created": created}


def download(url: str, path: Path) -> int:
    if path.exists() and path.stat().st_size > 0:
        return 0
    payload = _get(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    temporary.write_bytes(payload)
    temporary.replace(path)
    return len(payload)


def goes_keys(start: datetime, end: datetime, product: str = "ABI-L2-FDCC",
              bucket: str = GOES_BUCKET) -> list[dict]:
    keys, hour = [], start.replace(minute=0, second=0, microsecond=0)
    while hour <= end:
        keys += s3_list(bucket, f"{product}/{hour:%Y/%j/%H}/")
        hour += timedelta(hours=1)
    return [k for k in keys if start <= file_times(k["key"], calendar=False)["start"] <= end]


def viirs_bounds(url: str, nbytes: int = 32_768) -> list[tuple[float, float]]:
    """Footprint polygon (lon, lat) from a VIIRS granule header via one range request."""
    header = _get(url, {"Range": f"bytes=0-{nbytes - 1}"})
    match = re.search(rb"POLYGON\(\(([-0-9., ]+)\)\)", header)
    if not match:
        raise ValueError(f"No geospatial_bounds in the first {nbytes} bytes of {url}")
    return [tuple(map(float, pair.split())) for pair in match.group(1).decode().split(",")]


def polygon_intersects_box(polygon, box) -> bool:
    """Does the lon/lat polygon intersect (west, south, east, north)?"""
    from shapely.geometry import Polygon
    from shapely.geometry import box as make_box

    shape = Polygon(polygon)
    if not shape.is_valid:
        shape = shape.buffer(0)
    return shape.intersects(make_box(*box))


def hrrr_messages(init: datetime, forecast_hour: int, wanted: list[str]) -> list[dict]:
    """Byte ranges for wanted ``VAR:level`` messages of one HRRR surface file."""
    key = f"hrrr.{init:%Y%m%d}/conus/hrrr.t{init:%H}z.wrfsfcf{forecast_hour:02d}.grib2"
    lines = _get(object_url(HRRR_BUCKET, key + ".idx")).decode().strip().splitlines()
    return parse_idx(lines, wanted, object_url(HRRR_BUCKET, key))


def parse_idx(lines: list[str], wanted: list[str], url: str) -> list[dict]:
    rows = [line.split(":") for line in lines]
    found = []
    for i, row in enumerate(rows):
        label = f"{row[3]}:{row[4]}"
        if label in wanted:
            start = int(row[1])
            end = int(rows[i + 1][1]) - 1 if i + 1 < len(rows) else None
            found.append({"label": label, "start": start, "end": end, "url": url,
                          "valid": row[5]})
    missing = set(wanted) - {f["label"] for f in found}
    if missing:
        raise ValueError(f"Missing HRRR messages {sorted(missing)} in {url}")
    return found


def fetch_message(message: dict) -> bytes:
    end = "" if message["end"] is None else message["end"]
    return _get(message["url"], {"Range": f"bytes={message['start']}-{end}"})
