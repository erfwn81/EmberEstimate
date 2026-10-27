import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from emberestimate.network import RangeCache


class RangeResponse:
    url = "https://example.org/image.tif"
    status = 206
    headers = {"Content-Range": "bytes 0-4/10"}

    def read(self, limit):
        return b"12345"

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class RangeBudgetTests(unittest.TestCase):
    def test_cached_ranges_preserve_meter_and_detect_tampering(self):
        with tempfile.TemporaryDirectory() as temp:
            cache = RangeCache(Path(temp), budget_bytes=20)
            cache.assets["key"] = {"url": RangeResponse.url, "size": 10}
            with patch("emberestimate.network.urlopen", return_value=RangeResponse()) as request:
                self.assertEqual(cache.read("key", 0, 4), b"12345")
                self.assertEqual(cache.read("key", 0, 4), b"12345")
                self.assertEqual(request.call_count, 1)
            self.assertEqual(cache.downloaded, 5)
            restored = RangeCache(Path(temp), budget_bytes=20)
            self.assertEqual(restored.downloaded, 5)
            (Path(temp) / "key-0-4.bin").write_bytes(b"abcde")
            with self.assertRaisesRegex(ValueError, "checksum"):
                cache.read("key", 0, 4)

    def test_over_budget_or_ignored_range_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            cache = RangeCache(Path(temp), budget_bytes=4)
            cache.assets["key"] = {"url": RangeResponse.url, "size": 10}
            with patch("emberestimate.network.urlopen") as request:
                with self.assertRaisesRegex(ValueError, "budget"):
                    cache.read("key", 0, 4)
                request.assert_not_called()
            cache.budget = 20
            response = RangeResponse()
            response.status = 200
            with patch("emberestimate.network.urlopen", return_value=response):
                with self.assertRaisesRegex(ValueError, "ignored Range"):
                    cache.read("key", 0, 4)
            ledger = json.loads((Path(temp) / "transfer-ledger.json").read_text())
            self.assertEqual(ledger["reserved_network_bytes"], 5)
