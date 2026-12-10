"""Protocol revision 4 helpers: fire registry, download schedule, metrics and bootstrap."""

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pytest

# Skipped unless the research extras are installed (lighter CI jobs lack them).
for _module in ("numpy", "pandas", "sklearn"):
    pytest.importorskip(_module)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from emberestimate.active_fire import fires, pooled  # noqa: E402
from emberestimate.active_fire.dataset import Winds  # noqa: E402
from emberestimate.active_fire.fires import REGISTRY  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _fetch_script():
    path = ROOT / "scripts" / "active_fire" / "fetch_multifire.py"
    spec = importlib.util.spec_from_file_location("fetch_multifire_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_registry_roles():
    assert fires.TEST == ["mountain", "camp"]
    assert {"palisades", "eaton", "woolsey"} <= set(fires.DEVELOPMENT)
    assert set(fires.EXCLUDED) == {"saddleridge", "lake", "bond", "border32", "highland",
                                   "nixon", "franklin"}
    roles = [fires.DEVELOPMENT, fires.EXCLUDED, fires.TEST]
    assert sum(len(r) for r in roles) == len(REGISTRY)
    assert not set(fires.DEVELOPMENT) & set(fires.EXCLUDED)


def test_registry_sources_follow_the_date():
    assert REGISTRY["woolsey"].goes == 16      # 2018-11, before GOES-17 was operational
    assert REGISTRY["bobcat"].goes == 17
    assert REGISTRY["airport"].goes == 18
    assert not REGISTRY["valley"].viirs and REGISTRY["bridge"].viirs
    assert REGISTRY["woolsey"].landfire == "LF2016"
    assert REGISTRY["highland"].landfire == "LF2023"
    assert REGISTRY["borel"].landfire == "LF2024"
    assert REGISTRY["palisades"].shared_inputs and not REGISTRY["mountain"].shared_inputs
    assert REGISTRY["camp"].goes == 16 and REGISTRY["camp"].landfire == "LF2016"
    assert not REGISTRY["camp"].viirs
    for fire in REGISTRY.values():
        assert fire.discovered.tzinfo is not None
        lon, lat = fire.origin
        if fire.key == "camp":  # revision 7 test fire, Northern California
            assert -122 < lon < -121 and 39 < lat < 40
        else:
            assert -120 < lon < -116 and 32 < lat < 36  # Southern California and Kern


def test_hrrr_schedule_covers_the_first_issue_with_even_runs():
    script = _fetch_script()
    discovered = datetime(2025, 1, 7, 18, 30, tzinfo=UTC)
    inits = script.hrrr_inits(discovered)
    assert all(t.hour % 2 == 0 and t.minute == 0 for t in inits)
    assert inits[0] <= discovered.replace(minute=0) - pd.Timedelta(hours=3)
    assert inits[-1] <= discovered + pd.Timedelta(hours=38)
    first_issue = pd.Timestamp(discovered).ceil("h")
    assert any(pd.Timestamp(t) <= first_issue - pd.Timedelta(hours=2) for t in inits)


def test_dem_tiles_cover_the_box():
    script = _fetch_script()
    assert script.dem_tiles((-118.6, 34.05, -118.4, 34.2)) == ["n35w119"]
    tiles = script.dem_tiles((-119.1, 33.9, -118.9, 34.1))
    assert set(tiles) == {"n34w119", "n34w120", "n35w119", "n35w120"}


def test_winds_use_only_even_hour_runs():
    winds = Winds.__new__(Winds)
    winds.every_hours = 2
    start = pd.Timestamp("2025-01-07T17:00", tz="UTC")
    winds.runs = {start + pd.Timedelta(hours=h): {} for h in range(6)}
    assert winds.run_for(pd.Timestamp("2025-01-07T22:00", tz="UTC")).hour == 20
    assert winds.run_for(pd.Timestamp("2025-01-07T21:00", tz="UTC")).hour == 18
    with pytest.raises(ValueError):  # only the odd-hour 17:00 run is old enough
        winds.run_for(pd.Timestamp("2025-01-07T19:00", tz="UTC"))
    winds.every_hours = 1  # revision 3 used every hourly run
    assert winds.run_for(pd.Timestamp("2025-01-07T19:00", tz="UTC")).hour == 17


def test_weighted_auc_matches_sklearn_with_ties_and_weights():
    from sklearn.metrics import roc_auc_score

    rng = np.random.default_rng(3)
    y = rng.integers(0, 2, 400)
    score = np.round(rng.normal(size=400) + y, 1)  # many ties
    weight = rng.integers(0, 4, 400).astype(float)
    assert pooled.weighted_auc(y, score) == pytest.approx(roc_auc_score(y, score))
    assert pooled.weighted_auc(y, score, weight) == pytest.approx(
        roc_auc_score(y, score, sample_weight=weight))
    assert np.isnan(pooled.weighted_auc(np.ones(5), np.arange(5)))


def _synthetic_fire(seed: int, n: int = 300, issues: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    frames = []
    for k in range(issues):
        y = rng.integers(0, 2, n)
        frames.append(pd.DataFrame({
            "issue": pd.Timestamp("2025-01-07T19:00", tz="UTC") + pd.Timedelta(hours=k),
            "record_id": np.arange(n), "destroyed": y,
            "block": rng.integers(0, 40, n), "good": y + rng.normal(0, 0.8, n),
            "noise": rng.normal(size=n)}))
    return pd.concat(frames, ignore_index=True)


def test_eligible_issues_need_both_classes():
    frame = _synthetic_fire(0)
    assert len(pooled.eligible(frame)) == 3
    frame.loc[frame["issue"] == frame["issue"].min(), "destroyed"] = 0
    assert len(pooled.eligible(frame)) == 2


def test_fire_metrics_and_stratified_bootstrap():
    frames = {"a": _synthetic_fire(1), "b": _synthetic_fire(2)}
    metrics = pooled.fire_metrics(frames["a"], ["good", "noise"])
    assert metrics["eligible_issues"] == 3
    assert metrics["good"]["macro_roc_auc"] > 0.75 > metrics["noise"]["macro_roc_auc"]
    boot = pooled.stratified_bootstrap(frames, ["good", "noise"], reps=60, seed=0, base="noise")
    low, high = boot["good_minus_noise"]["ci95"]
    assert 0 < low < high
    assert boot["good_minus_noise"]["share_above_zero"] == 1.0
    same = pooled.stratified_bootstrap(frames, ["good", "noise"], reps=20, seed=0, base="good")
    assert same["noise_minus_good"]["ci95"][1] < 0


def test_pool_weights_each_fire_by_sqrt_rows():
    parts = {"a": pd.DataFrame({"x": range(10)}), "b": pd.DataFrame({"x": range(40)})}
    pooled_frame = pooled.pool(parts, {"a": 100, "b": 400})
    totals = pooled_frame.groupby(np.repeat(["a", "b"], [10, 40]))["weight"].sum()
    assert totals["a"] == pytest.approx(10.0) and totals["b"] == pytest.approx(20.0)


def test_fit_depends_only_on_relative_weights():
    rng = np.random.default_rng(5)
    n = 600
    frame = pd.DataFrame({f: rng.normal(size=n) for f in pooled.V4_FEATURES})
    frame["destroyed"] = (frame["log_d_known"] + rng.normal(0, 1, n) < 0).astype(int)
    weight = rng.uniform(0.5, 2.0, n)
    for kind in ("V4_logistic", "V4_hgb"):
        small = pooled.fit(kind, frame.assign(weight=weight * 1e-4)).predict(frame)
        large = pooled.fit(kind, frame.assign(weight=weight)).predict(frame)
        np.testing.assert_allclose(small, large, rtol=1e-6, atol=1e-9)
