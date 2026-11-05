import importlib.util
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

DEPS = all(importlib.util.find_spec(n) for n in ("torch", "rasterio", "shapely", "cv2", "yaml"))
if DEPS:
    import numpy as np
    import rasterio
    import torch
    from rasterio.transform import from_origin

    from ember_estimate.inference import Backend, run
    from ember_estimate.models.siamese import DamageClassifier
    from ember_estimate.training.checkpointing import save_checkpoint

CONFIG = {"task": "binary", "model": {"backbone": "tiny", "mode": "paired",
                                      "mask_channel": False, "pretrained": False}}


def raster(path, seed, origin=(360000.0, 3770300.0), size=700):
    rng = np.random.default_rng(seed)
    data = rng.integers(0, 255, (3, size, size), dtype=np.uint8)
    with rasterio.open(path, "w", driver="GTiff", width=size, height=size, count=3,
                       dtype="uint8", crs="EPSG:32611",
                       transform=from_origin(*origin, 0.3, 0.3)) as dst:
        dst.write(data)


def release(directory, onnx=False):
    torch.manual_seed(0)
    model = DamageClassifier(backbone="tiny", classes=2, mode="paired")
    save_checkpoint(directory / "model.pt", model, torch.optim.AdamW(model.parameters()))
    (directory / "release.json").write_text(json.dumps({"config": CONFIG, "temperature": 1.5}))
    if onnx:
        class Wrapper(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.model = model.eval()

            def forward(self, pre, post, mask):
                return self.model({"pre": pre, "post": post, "mask": mask}) / 1.5

        x = torch.zeros(2, 3, 224, 224)
        torch.onnx.export(Wrapper().eval(), (x, x, torch.zeros(2, 1, 224, 224)),
                          str(directory / "model.onnx"), input_names=["pre", "post", "mask"],
                          output_names=["logits"], dynamo=False,
                          dynamic_axes={k: {0: "n"} for k in ("pre", "post", "mask", "logits")})


@unittest.skipUnless(DEPS, "inference dependencies not installed")
class PredictTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        raster(self.root / "pre.tif", 1)
        raster(self.root / "post.tif", 2)
        squares = [(360050, 3770200, "Single Family Residence Single Story"),
                   (360100, 3770150, "Utility Misc Structure"), (360150, 3770100, None)]
        features = []
        for i, (x, y, kind) in enumerate(squares):
            ring = [[x, y], [x + 12, y], [x + 12, y + 12], [x, y + 12], [x, y]]
            properties = {"address": "123 Private Lane", "owner": "Someone"}
            if kind:
                properties["structure_type"] = kind
            features.append({"type": "Feature", "id": f"b{i}", "properties": properties,
                             "geometry": {"type": "Polygon", "coordinates": [ring]}})
        (self.root / "footprints.geojson").write_text(json.dumps({
            "type": "FeatureCollection", "features": features,
            "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::32611"}}}))

    def tearDown(self):
        self.temp.cleanup()

    def arguments(self, backend):
        return Namespace(footprints=self.root / "footprints.geojson", bbox=None,
                         pre=str(self.root / "pre.tif"), post=str(self.root / "post.tif"),
                         model=self.root, backend=backend, device="cpu", batch_size=2,
                         output=self.root / f"out_{backend}.geojson")

    def test_torch_backend_writes_calibrated_flagged_geojson_without_addresses(self):
        release(self.root)
        summary = run(self.arguments("torch"))
        self.assertEqual(summary["buildings"], 3)
        output = json.loads((self.root / "out_torch.geojson").read_text())
        self.assertEqual([f["id"] for f in output["features"]], ["b0", "b1", "b2"])
        for feature in output["features"]:
            properties = feature["properties"]
            self.assertNotIn("address", properties)
            self.assertNotIn("owner", properties)
            self.assertTrue(0 <= properties["p_destroyed"] <= 1)
            self.assertAlmostEqual(sum(properties["class_probabilities"].values()), 1, 5)
            self.assertIn("coarse_unmeasurable_georeference_fallback", properties["flags"])
        self.assertIn("accessory_or_small_structure", output["features"][1]["properties"]["flags"])
        lon, lat = output["features"][0]["geometry"]["coordinates"][0][0]
        self.assertTrue(-119 < lon < -118 and 34 < lat < 35)  # EPSG:4326 output
        self.assertIn("Not an insurance", output["properties"]["notice"])

    @unittest.skipUnless(DEPS and importlib.util.find_spec("onnxruntime"), "onnxruntime")
    def test_onnx_backend_matches_torch(self):
        release(self.root, onnx=True)
        pre = np.random.default_rng(3).standard_normal((2, 3, 224, 224)).astype(np.float32)
        post = np.random.default_rng(4).standard_normal((2, 3, 224, 224)).astype(np.float32)
        mask = np.ones((2, 1, 224, 224), np.float32)
        a = Backend(self.root, "torch", "cpu")(pre, post, mask)
        b = Backend(self.root, "onnx", "cpu")(pre, post, mask)
        self.assertLess(float(np.abs(a - b).max()), 1e-5)
        run(self.arguments("onnx"))
        self.assertEqual(len(json.loads((self.root / "out_onnx.geojson").read_text())
                             ["features"]), 3)


if __name__ == "__main__":
    unittest.main()
