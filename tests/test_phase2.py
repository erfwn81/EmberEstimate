import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

PHASE2 = all(importlib.util.find_spec(name) for name in ("cv2", "rasterio", "shapely", "numpy"))
if PHASE2:
    import cv2
    import numpy as np
    from shapely.geometry import Point, Polygon

    from emberestimate.association import associate, esri_polygon
    from emberestimate.auxiliary import nasa_features
    from emberestimate.manifest import create_manifest
    from emberestimate.raster import (
        building_mask,
        grid,
        quality,
        read_grid,
        registered_crop,
        write_rgb,
    )
    from emberestimate.registration import correct_translation, flow_ties, measure_translation
    from emberestimate.schema import REQUIRED, validate_dataset, validate_record


def inspection(identifier, x, y, kind="Single Family Residence Single Story"):
    return {"attributes": {"OBJECTID": identifier, "STRUCTURETYPE": kind},
            "geometry": {"x": x, "y": y}}


def footprint(x=0, y=0):
    return {"attributes": {"BUILD_ID": 1, "IMAGE_DATE": 1704067200000},
            "geometry": {"rings": [[[x, y], [x, y + 10], [x + 10, y + 10],
                                     [x + 10, y], [x, y]]]}}


@unittest.skipUnless(PHASE2, "Install phase2 extra")
class AssociationTests(unittest.TestCase):
    def test_inside_near_missing_and_ambiguity(self):
        rows, _, _ = associate([inspection(1, 5, 5), inspection(2, 12, 25),
                                inspection(3, 100, 100)], [footprint(), footprint(0, 20)])
        statuses = [r["association_status"] for r in rows]
        self.assertEqual(statuses, ["matched", "review", "unmatched"])
        self.assertEqual(rows[1]["association_distance_m"], 2)
        rows, _, _ = associate([inspection(1, 11, 5)], [footprint(), footprint(12, 0)])
        self.assertEqual(rows[0]["association_method"], "near_multiple_footprints")

    def test_shared_overlapping_invalid_and_accessory(self):
        rows, _, _ = associate([inspection(1, 4, 4), inspection(2, 6, 6)], [footprint()])
        self.assertTrue(all(r["association_status"] == "review" for r in rows))
        rows, _, _ = associate([inspection(1, 4, 4)], [footprint(), footprint(2, 2)])
        self.assertIn("overlapping_footprints", rows[0]["review_reason"])
        invalid = footprint()
        invalid["geometry"]["rings"] = [[[0, 0], [10, 10], [10, 0], [0, 10], [0, 0]]]
        _, _, invalids = associate([], [invalid])
        self.assertEqual(len(invalids), 1)
        rows, _, _ = associate([inspection(1, 5, 5, "Utility Misc Structure")], [footprint()])
        self.assertIn("accessory_requires_explicit_review", rows[0]["review_reason"])

    def test_holes_and_multipart(self):
        shape = footprint()["geometry"]
        shape["rings"].append([[2, 2], [2, 8], [8, 8], [8, 2], [2, 2]])
        self.assertEqual(esri_polygon(shape).area, 64)
        multi = {"rings": footprint()["geometry"]["rings"] + footprint(20, 20)["geometry"]["rings"]}
        self.assertEqual(esri_polygon(multi).geom_type, "MultiPolygon")

    def test_stale_post_event_and_unknown_type(self):
        old = footprint()
        old["attributes"]["IMAGE_DATE"] = 946684800000
        rows, _, _ = associate([inspection(1, 5, 5, "uncertain")], [old])
        self.assertIn("old_footprint_requires_staleness_review", rows[0]["review_reason"])
        self.assertIn("ambiguous_structure_type", rows[0]["review_reason"])
        old["attributes"]["IMAGE_DATE"] = 1767225600000
        rows, _, _ = associate([inspection(1, 5, 5)], [old])
        self.assertIn("post_event_footprint_imagery", rows[0]["review_reason"])


@unittest.skipUnless(PHASE2, "Install phase2 extra")
class RegistrationTests(unittest.TestCase):
    def test_controlled_integer_and_subpixel_shifts(self):
        rng = np.random.default_rng(7)
        pre = rng.integers(0, 256, (256, 256, 3), dtype=np.uint8)
        pre = cv2.GaussianBlur(pre, (3, 3), 0)
        mask = np.zeros((256, 256), dtype=bool)
        mask[20:-20, 20:-20] = True
        for dx, dy in [(4, -3), (3.25, -2.5)]:
            with self.subTest(dx=dx):
                post = cv2.warpAffine(pre, np.float32([[1, 0, dx], [0, 1, dy]]), (256, 256))
                result = measure_translation(pre, post, mask, 0.3)
                self.assertAlmostEqual(result["shift_x_px"], dx, delta=0.25)
                self.assertAlmostEqual(result["shift_y_px"], dy, delta=0.25)
                self.assertLess(result["alignment_error_px"], 0.3)
                self.assertEqual(result["alignment_status"], "accept")
                corrected, _ = correct_translation(post, np.ones(mask.shape, bool), result)
                self.assertLess(np.mean(abs(corrected[30:-30].astype(float) - pre[30:-30])), 15)

    def test_textureless_and_incompatible_images(self):
        image = np.zeros((64, 64, 3), np.uint8)
        result = measure_translation(image, image, np.ones((64, 64), bool), 0.3)
        self.assertEqual(result["alignment_status"], "unmeasurable")
        with self.assertRaises(ValueError):
            measure_translation(image, image[:20], np.ones((64, 64), bool), 0.3)

    def test_optical_flow_is_checked_against_controlled_shift(self):
        rng = np.random.default_rng(9)
        pre = cv2.GaussianBlur(rng.integers(0, 256, (192, 192), dtype=np.uint8), (3, 3), 0)
        post = cv2.warpAffine(pre, np.float32([[1, 0, 2], [0, 1, -3]]), (192, 192))
        ties = flow_ties(pre, post, np.ones(pre.shape, bool))
        self.assertGreater(len(ties), 9)
        displacement = np.median([p1 - p0 for p0, p1 in ties], axis=0)
        np.testing.assert_allclose(displacement, [2, -3], atol=0.2)

    def test_missing_sift_descriptors_still_attempts_independent_fallbacks(self):
        rng = np.random.default_rng(12)
        pre = cv2.GaussianBlur(rng.integers(0, 256, (192, 192), dtype=np.uint8), (3, 3), 0)
        post = cv2.warpAffine(pre, np.float32([[1, 0, 3], [0, 1, -2]]), (192, 192))
        sift = Mock()
        sift.detectAndCompute.return_value = ([], None)
        with patch("emberestimate.registration.cv2.SIFT_create", return_value=sift):
            result = measure_translation(pre, post, np.ones(pre.shape, bool), 0.3)
        self.assertEqual(result["alignment_status"], "accept")
        self.assertAlmostEqual(result["shift_x_px"], 3, delta=0.25)
        self.assertAlmostEqual(result["shift_y_px"], -2, delta=0.25)
        self.assertIn(result["method"], {
            "stable_reference_mutual_NCC_translation_holdout_v1",
            "stable_reference_forward_backward_LK_translation_holdout_v1",
        })


@unittest.skipUnless(PHASE2, "Install phase2 extra")
class RasterTests(unittest.TestCase):
    def test_registration_uses_neighbor_pixels_instead_of_inventing_nodata_borders(self):
        transform, width, height = grid((0, 0, 100, 100), 1)
        data = np.ones((3, height, width), np.uint8) * 128
        registration = {"correction_applied": True, "shift_x_px": 6, "shift_y_px": 4}
        _, valid, _ = registered_crop(data, np.ones((height, width), bool), transform,
                                       (30, 30, 70, 70), 1, registration)
        self.assertTrue(valid.all())

    def test_common_grid_crop_and_mask(self):
        import rasterio
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "image.tif"
            transform, width, height = grid((0, 0, 20, 20), 1)
            data = np.random.default_rng(3).integers(0, 256, (3, height, width), dtype=np.uint8)
            write_rgb(path, data, np.ones((height, width), bool), transform)
            with rasterio.open(path) as source:
                crop, valid, crop_transform = read_grid(source, (5, 5, 15, 15), 1)
            self.assertEqual(crop.shape, (3, 10, 10))
            self.assertTrue(valid.all())
            mask = building_mask(Polygon([(6, 6), (6, 9), (9, 9), (9, 6)]),
                                 crop_transform, valid.shape)
            self.assertEqual(mask.sum(), 9)

    def test_nodata_and_flat_color_are_distinct(self):
        data = np.zeros((3, 10, 10), np.uint8)
        data[0] = 200
        self.assertTrue(quality(data, np.zeros((10, 10), bool))["all_nodata"])
        q = quality(data, np.ones((10, 10), bool))
        self.assertTrue(q["empty_crop"])
        self.assertFalse(q["all_nodata"])
        with self.assertRaises(ValueError):
            grid((0, 0, 1, 1), 0)

    def test_nasa_binary_context_and_nodata(self):
        import rasterio
        from rasterio.transform import from_origin
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "nasa.tif"
            data = np.ones((5, 5), np.uint8)
            data[0] = 255
            with rasterio.open(path, "w", driver="GTiff", width=5, height=5, count=1,
                               dtype="uint8", crs="EPSG:32611", nodata=255,
                               transform=from_origin(0, 200, 40, 40)) as image:
                image.write(data, 1)
            result = nasa_features(path, Point(100, 100))
            self.assertTrue(result["nasa_valid_pixel"])
            self.assertEqual(result["nasa_radar_change_fraction_60m"], 1)
            outside = nasa_features(path, Point(100, 190))
            self.assertFalse(outside["nasa_valid_pixel"])


@unittest.skipUnless(PHASE2, "Install phase2 extra")
class SchemaManifestTests(unittest.TestCase):
    def record(self):
        row = dict.fromkeys(REQUIRED)
        return row | {"record_id": "record-1", "building_id": "b-1", "fire_id": "eaton_2025",
                      "dataset_version": "emberestimate-pilot-v0.1", "crs": "EPSG:32611",
                      "pre_capture_date": "2025-01-01", "post_capture_date": "2025-01-10",
                      "gsd_pre_m": 0.36, "gsd_post_m": 0.42,
                      "damage_label_original": "Destroyed (>50%)",
                      "damage_label_normalized": "destroyed", "quality_flags": [],
                      "review_reason": [], "review_status": "review"}

    def test_missing_fields_dates_labels_geometry_and_duplicate_flags(self):
        errors, _ = validate_record({})
        self.assertTrue(errors)
        row = self.record() | {"pre_capture_date": "2025-02-01", "footprint_wkt": "invalid",
                               "damage_label_original": "invented"}
        _, issues = validate_record(row)
        self.assertIn("impossible_or_inconsistent_capture_dates", issues)
        self.assertIn("invalid_geometry", issues)
        self.assertIn("unrecognized_original_label", issues)
        report = validate_dataset([self.record(), self.record() | {"record_id": "record-2"}])
        self.assertIn("duplicate_building_event", report[0]["quality_issues"])

    def test_accepted_unresolved_record_is_rejected(self):
        report = validate_dataset([self.record() | {"review_status": "accepted"}])
        self.assertIn("accepted_record_has_blocking_quality_issues", report[0]["errors"])

    def test_missing_pairs_all_nodata_and_mismatched_grids_are_flagged(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            row = self.record() | {"pre_image_path": "pre.tif", "post_image_path": "post.tif",
                                   "mask_path": "mask.png"}
            _, issues = validate_record(row, root)
            self.assertIn("missing_asset:pre_image_path", issues)
            transform, width, height = grid((0, 0, 20, 20), 1)
            data = np.zeros((3, height, width), np.uint8)
            write_rgb(root / "pre.tif", data, np.zeros((height, width), bool), transform)
            other, _, _ = grid((1, 0, 21, 20), 1)
            write_rgb(root / "post.tif", data, np.ones((height, width), bool), other)
            Image.fromarray(np.ones((height, width), np.uint8)).save(root / "mask.png")
            _, issues = validate_record(row, root)
            self.assertIn("all_nodata_crop:pre_image_path", issues)
            self.assertIn("incompatible_image_pair_grids", issues)

    def test_deterministic_manifest_independent_of_row_order(self):
        rows = [self.record(), self.record() | {"record_id": "r2", "building_id": "b2"}]
        args = {"created_at": "2026-10-27T00:00:00Z", "source_versions": {}, "limitations": []}
        first, _ = create_manifest(rows, **args)
        second, _ = create_manifest(list(reversed(rows)), **args)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        self.assertFalse(first["training_ready"])
