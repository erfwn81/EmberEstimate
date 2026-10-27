import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ML = all(importlib.util.find_spec(name) for name in ("torch", "torchvision", "sklearn", "yaml"))
if ML:
    import numpy as np
    import torch
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo

    from ember_estimate.data.datasets import BuildingDataset
    from ember_estimate.data.samplers import balanced_sampler
    from ember_estimate.data.splits import validate_splits
    from ember_estimate.data.synthetic import generate
    from ember_estimate.data.transforms import transform_pair
    from ember_estimate.data.validation import validate_training_records
    from ember_estimate.data.xbd import adapt_pair
    from ember_estimate.evaluation.calibration import fit_temperature
    from ember_estimate.evaluation.error_analysis import review_prediction
    from ember_estimate.evaluation.evaluate import evaluate
    from ember_estimate.evaluation.metrics import classification_metrics
    from ember_estimate.models.siamese import DamageClassifier
    from ember_estimate.training.checkpointing import load_checkpoint
    from ember_estimate.training.engine import train


@unittest.skipUnless(ML, "Install research extra")
class ResearchPipelineTests(unittest.TestCase):
    def test_real_destroyed_only_records_fail_training_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            rows = generate(Path(temp) / "data", {"train": 10, "validation": 10})
            self.assertEqual(validate_training_records(rows)["gate"], "D_synthetic_software_only")
            real = [
                r
                | {
                    "synthetic": False,
                    "review_status": "accepted",
                    "label_index": 4,
                    "rights_training": "unresolved",
                }
                for r in rows
            ]
            with self.assertRaises(ValueError):
                validate_training_records(real, scientific=True)
            with self.assertRaises(ValueError):
                validate_training_records(real, scientific=False)

    def test_event_tile_building_and_crop_overlap_leakage(self):
        with tempfile.TemporaryDirectory() as temp:
            rows = generate(Path(temp) / "data", {"train": 5, "validation": 5})
            for key in ("fire_id", "tile_id", "building_id", "crop_group"):
                altered = copy.deepcopy(rows)
                altered[-1][key] = altered[0][key]
                with self.subTest(key=key), self.assertRaises(ValueError):
                    validate_splits(altered)
            rows[0].update(crop_bounds=[0, 0, 10, 10], crop_crs="EPSG:32611")
            rows[-1].update(crop_bounds=[9, 9, 12, 12], crop_crs="EPSG:32611")
            with self.assertRaises(ValueError):
                validate_splits(rows)

    def test_duplicate_pixels_and_path_escape_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data"
            rows = generate(root, {"train": 5, "validation": 5})
            metadata = PngInfo()
            metadata.add_text("comment", "different encoding, identical decoded pixels")
            with Image.open(root / rows[0]["pre_image_path"]) as duplicate:
                duplicate.save(root / rows[-1]["pre_image_path"], pnginfo=metadata)
            with self.assertRaises(ValueError):
                validate_splits(rows, root)
            rows[0]["pre_image_path"] = "../outside.png"
            with self.assertRaises(ValueError):
                validate_splits(rows, root)

    def test_joint_augmentation_and_missing_optional_features(self):
        image = Image.fromarray(
            np.random.default_rng(1).integers(0, 255, (32, 32, 3), dtype=np.uint8)
        )
        mask = Image.new("L", (32, 32), 255)
        a = transform_pair(image, image, mask, 24, augment=True, seed=5)
        b = transform_pair(image, image, mask, 24, augment=True, seed=5)
        self.assertTrue(torch.equal(a[0], a[1]))
        self.assertTrue(all(torch.equal(x, y) for x, y in zip(a, b, strict=True)))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data"
            rows = generate(root, {"train": 5})
            rows[0]["mask_path"] = None
            rows[1]["context"] = [0.8, 1.0]
            rows[1]["nasa_auxiliary_features"] = {"nasa_valid_pixel": True}
            (root / "records.json").write_text(json.dumps(rows))
            row = BuildingDataset(root / "records.json", "train", context_dim=2)[0]
            self.assertFalse(row["context_present"])
            self.assertFalse(row["mask_present"])
            self.assertEqual(row["context"].tolist(), [0.0, 0.0])
            optional = BuildingDataset(root / "records.json", "train")[1]
            self.assertEqual(optional["context"].numel(), 0)
            self.assertTrue(json.loads(optional["nasa_auxiliary_features"])["nasa_valid_pixel"])

    def test_all_backbones_and_input_modes_forward(self):
        torch.set_num_threads(2)
        batch = {
            "pre": torch.rand(2, 3, 64, 64),
            "post": torch.rand(2, 3, 64, 64),
            "mask": torch.ones(2, 1, 64, 64),
            "context": torch.zeros(2, 2),
            "context_present": torch.zeros(2, dtype=torch.bool),
            "structure_index": torch.zeros(2, dtype=torch.long),
        }
        for backbone in ("tiny", "resnet18", "efficientnet_b0", "mobilenet_v3_small"):
            with self.subTest(backbone=backbone):
                model = DamageClassifier(backbone, classes=5).eval()
                with torch.no_grad():
                    self.assertEqual(tuple(model(batch).shape), (2, 5))
        for mode in ("post", "pre", "difference", "paired"):
            model = DamageClassifier(
                "tiny", classes=5, mode=mode, use_mask=True, context_dim=2, structure_classes=4
            )
            loss = model(batch).square().mean()
            loss.backward()
            self.assertTrue(torch.isfinite(loss))

    def test_absent_metrics_are_explicit_and_calibration_never_uses_test(self):
        result = classification_metrics([0, 0], [[0.8, 0.1, 0.1], [0.6, 0.3, 0.1]])
        self.assertIsNone(result["per_class"][2]["recall"])
        self.assertIsNone(result["per_class"][2]["roc_auc"])
        self.assertIsNone(result["severe_recall"])
        self.assertEqual(result["absent_classes"], [1, 2])
        with self.assertRaises(ValueError):
            classification_metrics([0], [[0.8, 0.8]])
        logits, labels = (
            torch.tensor([[3.0, 1.0], [3.0, 1.0], [1.0, 3.0], [1.0, 3.0]]),
            [0, 1, 0, 1],
        )
        with self.assertRaises(ValueError):
            fit_temperature(logits, labels, split="test")
        temperature = fit_temperature(logits, labels)
        self.assertGreater(temperature, 0)
        before = torch.nn.functional.cross_entropy(logits, torch.tensor(labels))
        after = torch.nn.functional.cross_entropy(logits / temperature, torch.tensor(labels))
        self.assertLessEqual(after, before)

    def test_review_triggers_and_balanced_sampler_are_deterministic(self):
        result = review_prediction([0.2] * 5, synthetic=True)
        self.assertTrue(result["human_review_required"])
        self.assertIn("poor_or_unknown_alignment", result["human_review_reasons"])
        self.assertIsNone(result["calibrated_confidence"])
        self.assertEqual(
            list(balanced_sampler([0, 0, 0, 1], 2, 17)), list(balanced_sampler([0, 0, 0, 1], 2, 17))
        )

    def test_xbd_generated_format_fixture_preserves_unknowns_and_review(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = Image.fromarray(
                np.random.default_rng(2).integers(0, 255, (64, 64, 3), dtype=np.uint8)
            )
            image.save(root / "tile_pre_disaster.png")
            image.save(root / "tile_post_disaster.png")
            feature = {
                "properties": {"uid": "generated-uid", "subtype": "minor-damage"},
                "wkt": "POLYGON ((10 10, 30 10, 30 30, 10 30, 10 10))",
            }
            meta = {"features": {"xy": [feature]}}
            for name in ("pre.json", "post.json"):
                (root / name).write_text(json.dumps(meta))
            rows, excluded = adapt_pair(
                root / "tile_pre_disaster.png",
                root / "tile_post_disaster.png",
                root / "pre.json",
                root / "post.json",
                root / "out",
                event="santa-rosa-wildfire",
                fixture=True,
            )
            self.assertEqual(rows[0]["label_index"], 1)
            self.assertEqual(rows[0]["structure_type"], "unknown")
            self.assertEqual(rows[0]["review_status"], "review")
            self.assertTrue(rows[0]["synthetic"])
            self.assertFalse(excluded)

    def test_training_checkpoint_and_inference_roundtrip_is_reproducible(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            generate(root / "data", {"train": 10, "validation": 10, "test": 10})
            config = {
                "manifest": str(root / "data/records.json"),
                "scientific": False,
                "output": str(root / "run1"),
                "epochs": 1,
                "image_size": 32,
                "batch_size": 5,
                "device": "cpu",
                "seed": 17,
                "model": {
                    "backbone": "tiny",
                    "classes": 5,
                    "mode": "paired",
                    "pretrained": False,
                    "context_dim": 0,
                },
            }
            first = train(config)
            train(config | {"output": str(root / "run2")})
            a, b = [load_checkpoint(root / run / "best.pt")["model"] for run in ("run1", "run2")]
            self.assertTrue(all(torch.equal(a[key], b[key]) for key in a))
            result = evaluate(
                config | {"evaluation_output": str(root / "evaluation")}, root / "run1/best.pt"
            )
            self.assertEqual(result["kind"], "software_smoke_only")
            self.assertEqual(result["metrics"]["records"], 10)
            self.assertIsNone(first["test_metrics"])

    def test_external_evaluation_requires_protocol_taxonomy_and_disjoint_events(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            generate(root / "development", {"train": 10, "validation": 10}, seed=17)
            protocol = root / "protocol.md"
            protocol.write_text("Registered software-only external evaluation fixture")
            config = {
                "manifest": str(root / "development/records.json"),
                "scientific": False,
                "protocol": str(protocol),
                "output": str(root / "training"),
                "epochs": 1,
                "image_size": 32,
                "batch_size": 5,
                "device": "cpu",
                "model": {"backbone": "tiny", "classes": 5, "mode": "post", "pretrained": False},
            }
            train(config)
            rows = generate(root / "external", {"test": 10}, seed=31)
            for row in rows:
                for key in ("record_id", "building_id", "fire_id", "tile_id", "crop_group"):
                    row[key] = "external-" + row[key]
            manifest = root / "external/records.json"
            manifest.write_text(json.dumps(rows))
            external = config | {
                "manifest": str(manifest),
                "external_evaluation": True,
                "evaluation_output": str(root / "evaluation"),
            }
            result = evaluate(external, root / "training/best.pt")
            self.assertEqual(result["metrics"]["records"], 10)
            for row in rows:
                row["taxonomy"] = "different_five_class_taxonomy"
            manifest.write_text(json.dumps(rows))
            with self.assertRaisesRegex(ValueError, "taxonomy"):
                evaluate(external, root / "training/best.pt")
            for row in rows:
                row["taxonomy"] = "synthetic_shapes_5"
                row["fire_id"] = "smoke_train"
            manifest.write_text(json.dumps(rows))
            with self.assertRaisesRegex(ValueError, "Cross-split"):
                evaluate(external, root / "training/best.pt")
