"""Meter and cache HTTPS range reads used by GDAL, refusing unbounded downloads."""

import hashlib
import json
import multiprocessing
import re
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen


class RangeCache:
    PHASE = "Phase 2"
    MAX_BUDGET = 1_000_000_000

    def __init__(self, directory: Path, budget_bytes: int = 1_000_000_000):
        if not 0 < budget_bytes <= self.MAX_BUDGET:
            raise ValueError(f"{self.PHASE} range-read budget must be at most "
                             f"{self.MAX_BUDGET / 1e9:g} GB")
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.budget = budget_bytes
        ledger = directory / "transfer-ledger.json"
        previous = json.loads(ledger.read_text()) if ledger.exists() else {}
        self.downloaded = previous.get("reserved_network_bytes", 0)
        self.assets = {}
        self.events = previous.get("events", [])
        self.lock = threading.Lock()

    def register(self, url: str) -> str:
        if not url.startswith("https://"):
            raise ValueError("HTTPS required")
        key = hashlib.sha256(url.encode()).hexdigest()
        if key not in self.assets:
            with urlopen(Request(url, method="HEAD"), timeout=45) as response:
                size = int(response.headers["Content-Length"])
                if response.headers.get("Accept-Ranges", "").lower() != "bytes":
                    raise ValueError("Byte-range support required")
            self.assets[key] = {"url": url, "size": size}
            (self.directory / "assets.json").write_text(json.dumps(self.assets))
        return key

    def read(self, key: str, start: int, end: int) -> bytes:
        asset = self.assets[key]
        end = min(end, asset["size"] - 1)
        if start < 0 or start > end or end - start + 1 > 32_000_000:
            raise ValueError("Invalid or oversized byte range")
        cache = self.directory / f"{key}-{start}-{end}.bin"
        # Serialize network reads so concurrent GDAL requests cannot race the budget.
        with self.lock:
            if cache.exists():
                data = cache.read_bytes()
                if len(data) != end - start + 1:
                    raise ValueError("Truncated range cache")
                expected_hash = next((event["sha256"] for event in self.events
                                      if event["url"] == asset["url"]
                                      and event["start"] == start and event["end"] == end), None)
                if expected_hash != hashlib.sha256(data).hexdigest():
                    raise ValueError("Range cache checksum mismatch")
                return data
            expected = end - start + 1
            if self.downloaded + expected > self.budget:
                raise ValueError(f"{self.PHASE} network byte budget exhausted")
            # Reserve before I/O, including failed responses, conservatively.
            self.downloaded += expected
            (self.directory / "transfer-ledger.json").write_text(json.dumps({
                "reserved_network_bytes": self.downloaded, "budget_bytes": self.budget,
                "events": self.events,
            }, indent=2) + "\n")
            request = Request(asset["url"], headers={"Range": f"bytes={start}-{end}"})
            with urlopen(request, timeout=60) as response:
                if response.status != 206:
                    raise ValueError("Server ignored Range; refusing full object")
                if response.headers.get("Content-Range") != f"bytes {start}-{end}/{asset['size']}":
                    raise ValueError("Unexpected Content-Range")
                data = response.read(expected + 1)
            if len(data) != expected:
                raise ValueError("Unexpected range payload length")
            cache.write_bytes(data)
            self.events.append({"url": asset["url"], "start": start, "end": end,
                                "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            (self.directory / "transfer-ledger.json").write_text(json.dumps({
                "reserved_network_bytes": self.downloaded, "budget_bytes": self.budget,
                "events": self.events,
            }, indent=2) + "\n")
            return data

    @contextmanager
    def server(self):
        cache = self

        class Handler(BaseHTTPRequestHandler):
            def refresh_assets(self):
                path = cache.directory / "assets.json"
                if path.exists():
                    cache.assets.update(json.loads(path.read_text()))

            def log_message(self, *args):
                pass

            def do_HEAD(self):
                self.refresh_assets()
                key = self.path.rsplit("/", 1)[-1].removesuffix(".tif")
                if key not in cache.assets:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "image/tiff")
                self.send_header("Content-Length", str(cache.assets[key]["size"]))
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()

            def do_GET(self):
                self.refresh_assets()
                key = self.path.rsplit("/", 1)[-1].removesuffix(".tif")
                match = re.fullmatch(r"bytes=(\d+)-(\d+)", self.headers.get("Range", ""))
                if key not in cache.assets or not match:
                    with (cache.directory / "range-errors.jsonl").open("a") as log:
                        log.write(json.dumps({"path": self.path,
                                              "range": self.headers.get("Range"),
                                              "error": "unregistered or multi-range request"}
                                             ) + "\n")
                    self.send_error(400, "Explicit registered byte range required")
                    return
                start, end = map(int, match.groups())
                try:
                    data = cache.read(key, start, end)
                except Exception as exc:
                    with (cache.directory / "range-errors.jsonl").open("a") as log:
                        log.write(json.dumps({"url": cache.assets[key]["url"],
                                              "start": start, "end": end,
                                              "error": str(exc)}) + "\n")
                    self.send_error(502, str(exc))
                    return
                end = start + len(data) - 1
                self.send_response(206)
                self.send_header("Content-Type", "image/tiff")
                self.send_header("Content-Length", str(len(data)))
                content_range = f"bytes {start}-{end}/{cache.assets[key]['size']}"
                self.send_header("Content-Range", content_range)
                self.end_headers()
                self.wfile.write(data)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        # GDAL may retain the caller's GIL during TIFF reads. A separate process prevents
        # a Python HTTP-thread/GDAL deadlock. This bounded acquisition helper targets Linux.
        worker = multiprocessing.get_context("fork").Process(
            target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            worker.terminate()
            worker.join(timeout=5)
            server.server_close()
            ledger = self.directory / "transfer-ledger.json"
            if ledger.exists():
                current = json.loads(ledger.read_text())
                self.downloaded = current["reserved_network_bytes"]
                self.events = current["events"]


class Phase3RangeCache(RangeCache):
    """Separate ledger and 10 GB ceiling for Phase 3; the Phase 2 cache keeps its 1 GB cap."""

    PHASE = "Phase 3"
    MAX_BUDGET = 10_000_000_000

    def __init__(self, directory: Path, budget_bytes: int = 10_000_000_000):
        super().__init__(directory, budget_bytes)
