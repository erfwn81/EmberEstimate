"""Complete, verified ArcGIS FeatureServer paging with an explicit field allow-list."""

import json
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def fetch_json(url: str, retries: int = 5, timeout: int = 120):
    if not url.startswith("https://"):
        raise ValueError("HTTPS required")
    error = None
    for attempt in range(retries):
        try:
            request = Request(url, headers={"User-Agent": "EmberEstimate/0.2 research"})
            with urlopen(request, timeout=timeout) as response:
                payload = json.load(response)
            # ArcGIS reports service errors with HTTP status 200.
            if isinstance(payload, dict) and "error" in payload:
                raise ValueError(f"Remote service error: {payload['error']}")
            return payload
        except (OSError, ValueError) as exc:
            error = exc
            time.sleep(2 * (attempt + 1))
    raise error


def page_features(layer_url: str, params: dict, fields: list[str], page_size: int,
                  fetch=fetch_json) -> dict:
    """Page every feature matching ``params``; fail unless the result equals the count.

    ``page_size`` must not exceed the layer's maxRecordCount. Only allow-listed attributes are
    kept, so address, owner or parcel fields cannot leak even if the service adds them.
    """
    if page_size <= 0:
        raise ValueError("Positive page size required")
    base = {"f": "json", "where": "1=1"} | params
    count = fetch(f"{layer_url}/query?" + urlencode(base | {"returnCountOnly": "true",
                                                            "returnGeometry": "false"}))["count"]
    features, seen, offset, pages = [], set(), 0, 0
    while True:
        page = fetch(f"{layer_url}/query?" + urlencode(base | {
            "outFields": ",".join(fields), "returnGeometry": "true",
            "orderByFields": "OBJECTID", "resultOffset": offset,
            "resultRecordCount": page_size}))
        rows = page.get("features", [])
        pages += 1
        for row in rows:
            identifier = row["attributes"]["OBJECTID"]
            if identifier in seen:
                raise ValueError(f"Duplicate OBJECTID {identifier} across pages")
            seen.add(identifier)
            row["attributes"] = {key: row["attributes"].get(key) for key in fields}
            features.append(row)
        offset += len(rows)
        if not rows or (not page.get("exceededTransferLimit") and len(rows) < page_size):
            break
    if len(features) != count:
        raise ValueError(f"Paged {len(features)} features but service reports {count}")
    return {"features": features, "count": count, "pages": pages,
            "spatialReference": page.get("spatialReference")}
