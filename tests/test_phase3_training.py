import importlib.util
import tempfile
import unittest
from pathlib import Path

TORCH = all(importlib.util.find_spec(n) for n in ("torch", "torchvision", "sklearn", "yaml"))
if TORCH:
    import numpy as np
    import torch

    from ember_estimate.data.phase3 import Phase3Dataset, augment, translate
    from ember_estimate.models.siamese import DamageClassifier
    from ember_estimate.training.phase3 import cell_bootstrap, fast_scores, sqrt_inverse_weights


def record(i, label, cell):
    return {"record_id": f"r{i}", "pre_image_path": f"c/r{i}.npz", "y_binary": label,
            "y_3class": ["no_damage", "destroyed"][label], "cell": cell,
            "dataset_split": "train", "tier": "tier_B"}


@unittest.skipUnless(TORCH, "research dependencies not installed")
class AugmentationTests(unittest.TestCase):
    def test_translate_shifts_without_wraparound(self):
        image = np.arange(2 * 5 * 5, dtype=np.float32).reshape(2, 5, 5)
        moved = translate(image, 2, -1)
        self.assertTrue(np.array_equal(moved[:, 0:4, 2:], image[:, 1:5, 0:3]))
        self.assertEqual(moved[:, :, :2].sum(), 0)
        self.assertEqual(moved[:, 4, :].sum(), 0)

    def test_geometry_is_shared_and_shift_only_moves_pre(self):
        rng = np.random.default_rng(0)
        base = rng.random((3, 32, 32)).astype(np.float32)
        mask = (base[:1] > 0.5).astype(np.float32)
        for seed in range(20):
            pre, post, m = augment(base.copy(), base.copy(), mask.copy(),
                                   np.random.default_rng(seed), jitter_px=0, color=False)
            self.assertTrue(np.array_equal(pre, post))  # identical geometry
            self.assertTrue(np.array_equal(m[0] > 0, post[0] > 0.5))  # mask follows images
        pre, post, _ = augment(base.copy(), base.copy(), mask.copy(),
                               np.random.default_rng(3), jitter_px=4, color=False)
        self.assertEqual(pre.shape, post.shape)

    def test_dataset_reads_npz_and_normalizes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "c").mkdir()
            rows = [record(i, i % 2, "1_1") for i in range(4)]
            for row in rows:
                arrays = {k: np.full((3, 224, 224), 128, np.uint8) for k in ("pre", "pre_raw",
                                                                              "post")}
                np.savez(root / row["pre_image_path"], mask=np.ones((1, 224, 224), np.uint8),
                         **arrays)
            item = Phase3Dataset(rows, root, "binary", train=True)[1]
            self.assertEqual(item["pre"].shape, (3, 224, 224))
            self.assertEqual(item["mask"].shape, (1, 224, 224))
            self.assertEqual(int(item["label"]), 1)
            rows[0]["pre_image_path"] = "../escape.npz"
            with self.assertRaises(ValueError):
                Phase3Dataset(rows, root, "binary")[0]


@unittest.skipUnless(TORCH, "research dependencies not installed")
class TrainingPieceTests(unittest.TestCase):
    def test_sqrt_inverse_weights_favor_minority(self):
        weights = sqrt_inverse_weights(np.array([0] * 90 + [1] * 10), 2)
        self.assertAlmostEqual(float(weights[1] / weights[0]), 3.0, places=5)
        self.assertAlmostEqual(float(weights.mean()), 1.0, places=5)

    def test_mask_channel_starts_neutral(self):
        torch.manual_seed(0)
        model = DamageClassifier("resnet18", classes=2, mode="post", mask_channel=True).eval()
        batch = {"pre": torch.randn(1, 3, 64, 64), "post": torch.randn(1, 3, 64, 64),
                 "mask": torch.zeros(1, 1, 64, 64)}
        with torch.no_grad():
            a = model(batch)
            batch["mask"] = torch.ones(1, 1, 64, 64)
            b = model(batch)
        self.assertTrue(torch.allclose(a, b))  # zero-initialized mask weights

    def test_domain_bn_shares_weights_but_not_batchnorm(self):
        model = DamageClassifier("resnet18", classes=2, mode="paired", mask_channel=True,
                                 domain_bn=True)
        self.assertIs(model.pre_encoder.conv1.weight, model.encoder.conv1.weight)
        self.assertIsNot(model.pre_encoder.bn1.weight, model.encoder.bn1.weight)
        self.assertIsNot(model.pre_encoder.bn1.running_mean, model.encoder.bn1.running_mean)
        shared = DamageClassifier("resnet18", classes=2, mode="paired", mask_channel=True)
        extra = sum(p.numel() for p in model.parameters()) - sum(
            p.numel() for p in shared.parameters())
        bn = sum(p.numel() for m in model.encoder.modules()
                 if isinstance(m, torch.nn.BatchNorm2d) for p in m.parameters())
        self.assertEqual(extra, bn)  # only BatchNorm affine parameters are duplicated

    def test_cell_bootstrap_brackets_point_estimate(self):
        rng = np.random.default_rng(1)
        y = rng.integers(0, 2, 400)
        p = np.c_[1 - y * 0.8 - 0.1, y * 0.8 + 0.1]
        p[:40] = p[:40, ::-1]  # some errors
        cells = [f"{i % 20}_0" for i in range(400)]
        point = fast_scores(y, p, 1)
        ci = cell_bootstrap(y, p, cells, 1, resamples=200)
        self.assertLessEqual(ci["macro_f1"][0], point["macro_f1"])
        self.assertGreaterEqual(ci["macro_f1"][1], point["macro_f1"])


if __name__ == "__main__":
    unittest.main()
