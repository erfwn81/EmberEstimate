import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch

APP = all(importlib.util.find_spec(name) for name in ("streamlit", "numpy", "sklearn"))
if APP:
    import numpy as np
    from streamlit.testing.v1 import AppTest

    from ember_estimate.demo import WARNING
    from ember_estimate.loss import aggregate_losses, estimate_loss

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(APP, "Install research extra")
class LossTests(unittest.TestCase):
    def estimate(self, p=None, cost=None, radius=0.1):
        return estimate_loss(
            p or [0.1, 0.1, 0.1, 0.2, 0.5],
            cost,
            [0, 0, 0.05, 0.2, 0.5],
            [0, 0.05, 0.2, 0.55, 0.95],
            [0.1, 0.2, 0.5, 0.85, 1],
            probability_radius=radius,
        )

    def test_zero_missing_cost_and_normalized_probabilities(self):
        zero = self.estimate(cost=[0, 0, 0])
        self.assertEqual(
            [zero[key] for key in ("expected_loss", "lower_estimate", "upper_estimate")],
            [0.0, 0.0, 0.0],
        )
        self.assertTrue(self.estimate()["missing_cost"])
        with self.assertRaises(ValueError):
            self.estimate([1, 1, 1, 1, 1], [0, 1, 2])
        with self.assertRaises(ValueError):
            self.estimate(cost=[3, 2, 1])

    def test_probability_cost_and_ratio_bounds_propagate(self):
        base = self.estimate(cost=[300000, 500000, 800000], radius=0)
        wide = self.estimate(cost=[300000, 500000, 800000], radius=0.2)
        self.assertLessEqual(wide["lower_estimate"], base["lower_estimate"])
        self.assertGreaterEqual(wide["upper_estimate"], base["upper_estimate"])
        self.assertLessEqual(wide["lower_estimate"], wide["expected_loss"])
        self.assertGreaterEqual(wide["upper_estimate"], wide["expected_loss"])
        for p in np.random.default_rng(17).dirichlet(np.ones(5), size=20):
            row = estimate_loss(p, [1, 2, 3], [0] * 5, [0.5] * 5, [1] * 5)
            self.assertEqual(row["lower_estimate"], 0)
            self.assertAlmostEqual(row["upper_estimate"], 3)

    def test_extreme_ratios_and_deterministic_aggregation(self):
        row = estimate_loss(
            [0, 1], [10, 20, 30], [0, 1], [0, 1], [0, 1], probability_radius=0, building_id="a"
        )
        self.assertEqual(row["expected_loss"], 20)
        other = row | {"building_id": "b"}
        self.assertEqual(aggregate_losses([row, other]), aggregate_losses([other, row]))
        with self.assertRaises(ValueError):
            aggregate_losses([row, row])
        with self.assertRaises(ValueError):
            estimate_loss([0, 1], [1, 2, 3], [0, 0], [0, 1.1], [0, 1])


@unittest.skipUnless(APP, "Install research extra")
class ApplicationTests(unittest.TestCase):
    def test_all_eight_pages_and_empty_map_filter(self):
        with patch.dict(os.environ, {"EMBER_LOCAL_QC": "0"}):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertTrue(any(WARNING in item.value for item in app.warning))
            pages = list(app.sidebar.radio[0].options)
            self.assertEqual(len(pages), 8)
            for page in pages:
                app.sidebar.radio[0].set_value(page).run()
                self.assertFalse(app.exception, page)
            app.sidebar.radio[0].set_value("Event map").run()
            app.multiselect[0].set_value([]).run()
            self.assertFalse(app.exception)

    def test_real_model_pages_are_opt_in_and_refuse_without_loopback(self):
        from streamlit import config

        with patch.dict(os.environ, {"EMBER_LOCAL_QC": "0", "EMBER_REAL_MODEL": "1"}):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
            pages = list(app.sidebar.radio[0].options)
            self.assertEqual(len(pages), 12)
            real = [p for p in pages if p.startswith("Real model")]
            for page in real:  # project config binds 127.0.0.1: pages render (or say no data)
                app.sidebar.radio[0].set_value(page).run()
                self.assertFalse(app.exception, page)
            previous = config.get_option("server.address")
            try:
                config.set_option("server.address", "0.0.0.0")
                for page in real:
                    app.sidebar.radio[0].set_value(page).run()
                    self.assertFalse(app.exception, page)
                    self.assertTrue(any("loopback" in item.value for item in app.error), page)
            finally:
                config.set_option("server.address", previous)

    @unittest.skipUnless(
        (ROOT / "data/processed/emberestimate-pilot-v0.1").exists(),
        "Local-only frozen dataset not distributed in Git",
    )
    def test_local_qc_inspection_without_label_publication(self):
        with patch.dict(os.environ, {"EMBER_LOCAL_QC": "1", "EMBER_SHOW_LOCAL_LABELS": "0"}):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
            app.sidebar.radio[0].set_value("Building inspection").run()
            self.assertFalse(app.exception)
            self.assertTrue(
                any("Official label display disabled" in item.value for item in app.caption)
            )
