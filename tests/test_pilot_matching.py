import importlib.util
import unittest

PILOT_INSTALLED = all(importlib.util.find_spec(name) for name in ("rasterio", "shapely", "PIL"))
if PILOT_INSTALLED:
    from scripts.inspect_pilot import unique_matches


def label(identifier, x, y):
    return {"attributes": {"OBJECTID": identifier}, "geometry": {"x": x, "y": y}}


def footprint(ring):
    return {"geometry": {"rings": [ring]}}


@unittest.skipUnless(PILOT_INSTALLED, "Install the pilot extra for geospatial tests")
class PilotMatchTests(unittest.TestCase):
    def setUp(self):
        self.square = footprint([[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]])

    def test_unique_inside_and_unmatched(self):
        matches, rejected = unique_matches([label(1, 5, 5), label(2, 20, 20)], [self.square])
        self.assertEqual(len(matches), 1)
        self.assertEqual(rejected[0]["inspection_id"], 2)

    def test_shared_footprint_is_ambiguous(self):
        matches, rejected = unique_matches([label(1, 4, 4), label(2, 6, 6)], [self.square])
        self.assertEqual(matches, [])
        self.assertEqual(len(rejected), 2)

    def test_overlapping_footprints_are_ambiguous(self):
        matches, rejected = unique_matches([label(1, 4, 4)], [self.square, self.square])
        self.assertEqual(matches, [])
        self.assertEqual(rejected[0]["candidate_count"], 2)

    def test_ambiguous_point_also_excludes_shared_unique_candidate(self):
        other = footprint([[8, 8], [8, 12], [12, 12], [12, 8], [8, 8]])
        matches, rejected = unique_matches([label(1, 5, 5), label(2, 9, 9)],
                                          [self.square, other])
        self.assertEqual(matches, [])
        self.assertEqual(len(rejected), 2)

    def test_boundary_point_needs_review(self):
        matches, rejected = unique_matches([label(1, 0, 5)], [self.square])
        self.assertEqual(matches, [])
        self.assertEqual(len(rejected), 1)

    def test_complex_or_invalid_geometry_requires_review(self):
        multi = {"geometry": {"rings": self.square["geometry"]["rings"] * 2}}
        with self.assertRaises(ValueError):
            unique_matches([], [multi])
        invalid = footprint([[0, 0], [10, 10], [10, 0], [0, 10], [0, 0]])
        with self.assertRaises(ValueError):
            unique_matches([], [invalid])
