import importlib.util
import unittest

PHASE3 = all(importlib.util.find_spec(n) for n in ("numpy", "scipy", "cv2", "shapely"))
if PHASE3:
    import numpy as np

    from emberestimate.phase3 import (
        LEAK_DISTANCE_M,
        apply_leak_buffer,
        apply_lut,
        assert_no_leakage,
        assign_tier,
        assoc_status,
        cell_of,
        coarse_shift,
        crop_nodata,
        histogram_lut,
        regional_accepted,
        spatial_split,
        y_3class,
        y_binary,
    )


@unittest.skipUnless(PHASE3, "phase3 dependencies not installed")
class AssociationAndLabelTests(unittest.TestCase):
    def test_every_association_method_maps_to_one_tag(self):
        cases = [
            ({"association_method": "unique_point_in_polygon",
              "association_status": "matched"}, "clean_match"),
            ({"association_method": "unique_point_in_polygon",
              "association_status": "review"}, "flagged_footprint"),
            ({"association_method": "near_single_footprint",
              "association_status": "review"}, "single_nearby_10m"),
            ({"association_method": "near_multiple_footprints",
              "association_status": "review"}, "multi_nearby"),
            ({"association_method": "none", "association_status": "unmatched"},
             "missing_footprint"),
            ({"association_method": "near_single_footprint", "association_status": "review",
              "footprint_source": "microsoft_ml_2026_02_03"}, "ms_fallback"),
        ]
        for record, expected in cases:
            self.assertEqual(assoc_status(record), expected)
        with self.assertRaises(ValueError):
            assoc_status({"association_method": "guess", "association_status": "review"})

    def test_derived_labels_keep_dins_semantics(self):
        self.assertEqual(y_binary("Destroyed (>50%)"), 1)
        for label in ("No Damage", "Affected (1-9%)", "Minor (10-25%)", "Major (26-50%)"):
            self.assertEqual(y_binary(label), 0)
        self.assertEqual(y_3class("Major (26-50%)"), "damaged")
        self.assertEqual(y_3class("No Damage"), "no_damage")
        self.assertEqual(y_3class("Destroyed (>50%)"), "destroyed")
        with self.assertRaises(ValueError):
            y_3class("Inaccessible")


@unittest.skipUnless(PHASE3, "phase3 dependencies not installed")
class TierTests(unittest.TestCase):
    def test_d023a_tier_a_uses_consistency_not_magnitude(self):
        self.assertEqual(assign_tier("clean_match", True, 2.0, 0.05), "tier_A")
        self.assertEqual(assign_tier("single_nearby_10m", True, 0.4, 0.0), "tier_A")
        self.assertEqual(assign_tier("clean_match", True, 2.01, 0.0), "tier_B")
        self.assertEqual(assign_tier("clean_match", True, 0.5, 0.06), "tier_B")
        self.assertEqual(assign_tier("clean_match", True, None, 0.0), "tier_B")
        self.assertEqual(assign_tier("clean_match", True, 0.5, 0.21), "review")

    def test_unmeasurable_coarse_falls_back_to_georeference_tier_b(self):
        self.assertEqual(assign_tier("clean_match", False, None, 0.0), "tier_B")
        self.assertEqual(assign_tier("clean_match", False, 0.1, 0.0), "tier_B")  # not confident

    def test_association_and_mask_gates(self):
        for tag in ("flagged_footprint", "multi_nearby", "ms_fallback"):
            self.assertEqual(assign_tier(tag, True, 0.1, 0.0), "tier_B")
        self.assertEqual(assign_tier("missing_footprint", True, 0.1, 0.0), "review")
        self.assertEqual(assign_tier("clean_match", True, 0.1, 0.0, mask_fraction=0.49),
                         "review")
        with self.assertRaises(ValueError):
            assign_tier("clean_match", True, 0.1, 1.5)

    def test_d024_excludes_small_and_unverifiable_structures(self):
        for kind in ("Utility Misc Structure", "Motor Home", "Mobile Home Single Wide",
                     "Mobile Home Double Wide", "Mobile Home Triple Wide"):
            self.assertEqual(assign_tier("clean_match", True, 0.1, 0.0, structure_type=kind,
                                         footprint_area_m2=200), "review")
        self.assertEqual(assign_tier("clean_match", True, 0.1, 0.0,
                                     structure_type="Single Family Residence Single Story",
                                     footprint_area_m2=59.9), "review")
        self.assertEqual(assign_tier("clean_match", True, 0.1, 0.0,
                                     structure_type="Single Family Residence Single Story",
                                     footprint_area_m2=60.0), "tier_A")

    def test_regional_flag_needs_measurement_and_ties(self):
        self.assertTrue(regional_accepted({"alignment_error_m": 1.2, "validation_ties": 4,
                                           "fit_inliers": 8}))
        self.assertFalse(regional_accepted({"alignment_error_m": 1.21, "validation_ties": 4,
                                            "fit_inliers": 8}))
        self.assertFalse(regional_accepted({"alignment_error_m": None}))


@unittest.skipUnless(PHASE3, "phase3 dependencies not installed")
class CoarseShiftTests(unittest.TestCase):
    def scene(self, size=1024, seed=3):
        import cv2
        rng = np.random.default_rng(seed)
        base = cv2.GaussianBlur(rng.integers(0, 255, (size, size)).astype(np.float32), (0, 0), 3)
        base = cv2.normalize(base, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        return np.dstack([base] * 3)

    def test_recovers_known_shift_in_metres_with_quadrant_agreement(self):
        pre = self.scene()
        post = np.roll(pre, (8, -12), axis=(0, 1))  # 12 px west, 8 px south in image terms
        result = coarse_shift(pre, post, np.ones(pre.shape[:2], bool), 0.3)
        self.assertTrue(result["confident"])
        self.assertAlmostEqual(result["shift_x_px"], -12, delta=1.0)
        self.assertAlmostEqual(result["shift_y_px"], 8, delta=1.0)
        self.assertAlmostEqual(result["coarse_dx_m"], -3.6, delta=0.3)
        self.assertAlmostEqual(result["coarse_dy_m"], -2.4, delta=0.3)  # north positive
        self.assertGreaterEqual(result["agreeing_quadrants"], 3)
        self.assertEqual(result["measured_quadrants"], 4)
        self.assertLess(result["quadrant_spread_m"], 1.0)  # one translation fits the scene

    def test_featureless_or_masked_scene_is_not_confident(self):
        flat = np.full((512, 512, 3), 90, np.uint8)
        self.assertFalse(coarse_shift(flat, flat, np.ones((512, 512), bool), 0.3)["confident"])
        pre = self.scene(512)
        masked = coarse_shift(pre, pre, np.zeros((512, 512), bool), 0.3)
        self.assertFalse(masked["confident"])
        self.assertIsNone(masked["coarse_shift_m"])


@unittest.skipUnless(PHASE3, "phase3 dependencies not installed")
class CropTests(unittest.TestCase):
    def test_nodata_fraction_and_all_nodata_assertion(self):
        valid = np.ones((224, 224), bool)
        valid[:, :45] = False
        self.assertAlmostEqual(crop_nodata(valid), 45 / 224)
        with self.assertRaises(AssertionError):
            crop_nodata(np.zeros((224, 224), bool))

    def test_histogram_lut_matches_reference_distribution(self):
        rng = np.random.default_rng(0)
        source = rng.integers(0, 128, (5000, 3)).astype(np.uint8)
        reference = rng.integers(128, 256, (5000, 3)).astype(np.uint8)
        lut = histogram_lut(source, reference)
        image = source[:224 * 22].T.reshape(3, 224, 22)
        matched = apply_lut(image, lut)
        self.assertEqual(matched.shape, image.shape)
        self.assertGreater(matched.min(), 120)
        self.assertTrue(np.all(np.diff(lut.astype(int), axis=1) >= 0))  # monotone


def grid_buildings(spacing=40.0, extent=4000.0, seed=1):
    rng = np.random.default_rng(seed)
    rows, identifier = [], 0
    for x in np.arange(0, extent, spacing):
        for y in np.arange(0, extent, spacing):
            # Spatially clustered destruction, as in a real fire.
            label = int(rng.random() < (0.8 if x < extent / 2 else 0.3))
            rows.append((identifier, float(x) + 1, float(y) + 1, label))
            identifier += 1
    return rows


@unittest.skipUnless(PHASE3, "phase3 dependencies not installed")
class SplitTests(unittest.TestCase):
    def test_split_has_no_cell_or_distance_leakage_and_balanced_ratios(self):
        buildings = grid_buildings()
        forced = {cell_of(100, 100), cell_of(600, 100)}
        split, cell, report = spatial_split(buildings, forced, attempts=300)
        self.assertLessEqual(report["max_ratio_gap"], 0.05)
        for identifier, *_ in buildings:
            if cell[identifier] in forced and split[identifier] != "buffer":
                self.assertEqual(split[identifier], "test")
        used = {k: v for k, v in split.items() if v != "buffer"}
        self.assertEqual(set(used.values()), {"train", "val", "test"})
        self.assertGreater(report["buffer_buildings"], 0)
        assert_no_leakage(buildings, split, cell)  # independent re-check
        self.assertEqual(spatial_split(buildings, forced, attempts=300)[0], split)  # seeded

    def test_block_unit_split_keeps_blocks_whole_and_reports_gap(self):
        buildings = grid_buildings()
        unit = {b[0]: f"{int(b[1] // 937.5)}_{int(b[2] // 937.5)}" for b in buildings}
        forced = {unit[buildings[0][0]]}
        split, units, report = spatial_split(buildings, forced, attempts=300, unit=unit,
                                             strict=False)
        self.assertIn("within_tolerance", report)
        per_block = {}
        for identifier, *_ in buildings:
            if split[identifier] != "buffer":
                per_block.setdefault(units[identifier], set()).add(split[identifier])
        self.assertTrue(all(len(s) == 1 for s in per_block.values()))
        self.assertEqual(per_block[next(iter(forced))], {"test"})
        assert_no_leakage(buildings, split, units)

    def test_leak_assertion_detects_close_cross_split_pair(self):
        buildings = [(1, 0.0, 0.0, 1), (2, LEAK_DISTANCE_M - 1, 0.0, 0)]
        split = {1: "train", 2: "test"}
        cell = {1: "a", 2: "b"}
        with self.assertRaises(AssertionError):
            assert_no_leakage(buildings, split, cell)
        buffered = apply_leak_buffer(buildings, split)
        self.assertEqual(buffered, {1: "buffer", 2: "test"})  # train loses to test
        assert_no_leakage(buildings, buffered, cell)

    def test_leak_assertion_detects_shared_cell(self):
        buildings = [(1, 0.0, 0.0, 1), (2, 400.0, 0.0, 0)]
        with self.assertRaises(AssertionError):
            assert_no_leakage(buildings, {1: "train", 2: "val"}, {1: "c", 2: "c"})


if __name__ == "__main__":
    unittest.main()
