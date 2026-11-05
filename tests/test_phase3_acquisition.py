import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from emberestimate.arcgis import page_features
from emberestimate.network import Phase3RangeCache, RangeCache


def fake_service(rows, count=None, page_limit=2, duplicate=False):
    def fetch(url):
        query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        if query.get("returnCountOnly") == "true":
            return {"count": len(rows) if count is None else count}
        size = min(int(query["resultRecordCount"]), page_limit)
        offset = int(query["resultOffset"])
        if duplicate and offset:
            offset -= 1
        page = rows[offset:offset + size]
        return {"features": [{"attributes": dict(row), "geometry": {"x": 0, "y": 0}}
                             for row in page],
                "exceededTransferLimit": offset + size < len(rows),
                "spatialReference": {"wkid": 32611}}
    return fetch


ROWS = [{"OBJECTID": i, "DAMAGE": "No Damage", "PROP_ADDR": "private"} for i in range(1, 6)]


class PagerTests(unittest.TestCase):
    def test_pages_through_server_transfer_limit_and_drops_unlisted_fields(self):
        # Server caps pages at 2 even though 1000 were requested; the pager must keep going.
        result = page_features("https://example.org/0", {}, ["OBJECTID", "DAMAGE"], 1000,
                               fetch=fake_service(ROWS))
        self.assertEqual([r["attributes"]["OBJECTID"] for r in result["features"]],
                         [1, 2, 3, 4, 5])
        self.assertTrue(all("PROP_ADDR" not in r["attributes"] for r in result["features"]))
        self.assertEqual(result["pages"], 3)

    def test_exact_multiple_of_page_size_terminates(self):
        result = page_features("https://example.org/0", {}, ["OBJECTID"], 2,
                               fetch=fake_service(ROWS[:4]))
        self.assertEqual(len(result["features"]), 4)

    def test_count_mismatch_and_duplicates_fail(self):
        with self.assertRaisesRegex(ValueError, "service reports 6"):
            page_features("https://example.org/0", {}, ["OBJECTID"], 2,
                          fetch=fake_service(ROWS, count=6))
        with self.assertRaisesRegex(ValueError, "Duplicate OBJECTID"):
            page_features("https://example.org/0", {}, ["OBJECTID"], 2,
                          fetch=fake_service(ROWS, duplicate=True))


class Phase3CacheTests(unittest.TestCase):
    def test_phase3_cap_is_separate_and_phase2_cap_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(Phase3RangeCache(Path(temp) / "p3").budget, 10_000_000_000)
            with self.assertRaisesRegex(ValueError, "Phase 3 range-read budget"):
                Phase3RangeCache(Path(temp) / "p3b", budget_bytes=10_000_000_001)
            with self.assertRaisesRegex(ValueError, "Phase 2 range-read budget"):
                RangeCache(Path(temp) / "p2", budget_bytes=2_000_000_000)


if __name__ == "__main__":
    unittest.main()
