"""Synthetic tests for the active-fire forecasting module (no network, no real data)."""

from datetime import UTC, datetime, timedelta

import pytest

# Skipped unless the active-fire extras are installed (see pyproject `active-fire`).
for _module in ("numpy", "pandas", "scipy", "shapely", "sklearn", "rasterio"):
    pytest.importorskip(_module)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from emberestimate.active_fire import FIRES, dataset, detections, modeling, sources  # noqa: E402


def test_file_times_goes_and_viirs():
    goes = sources.file_times(
        "OR_ABI-L2-FDCC-M6_G18_s20250071901172_e20250071903545_c20250071904132.nc",
        calendar=False)
    assert goes["start"] == datetime(2025, 1, 7, 19, 1, 17, 200000, tzinfo=UTC)
    assert goes["created"] == datetime(2025, 1, 7, 19, 4, 13, 200000, tzinfo=UTC)
    viirs = sources.file_times(
        "EFIRE-VIIRSI_v1r3_n20_s202501071945353_e202501071946598_c202501072017560.nc",
        calendar=True)
    assert viirs["start"] == datetime(2025, 1, 7, 19, 45, 35, tzinfo=UTC)
    assert viirs["created"] == datetime(2025, 1, 7, 20, 17, 56, tzinfo=UTC)
    with pytest.raises(ValueError):
        sources.file_times("no_stamps.nc", calendar=True)


def test_parse_idx_ranges_and_missing():
    lines = ["1:0:d=2025010718:REFC:entire atmosphere:3 hour fcst:",
             "2:100:d=2025010718:UGRD:10 m above ground:3 hour fcst:",
             "3:250:d=2025010718:VGRD:10 m above ground:3 hour fcst:",
             "4:400:d=2025010718:GUST:surface:3 hour fcst:"]
    found = sources.parse_idx(lines, ["UGRD:10 m above ground", "GUST:surface"], "https://x")
    assert [(f["label"], f["start"], f["end"]) for f in found] == [
        ("UGRD:10 m above ground", 100, 249), ("GUST:surface", 400, None)]
    with pytest.raises(ValueError):
        sources.parse_idx(lines, ["TMP:2 m above ground"], "https://x")


def test_polygon_intersects_box():
    square = [(-119, 33), (-118, 33), (-118, 34), (-119, 34), (-119, 33)]
    assert sources.polygon_intersects_box(square, (-118.5, 33.5, -117.5, 34.5))
    assert not sources.polygon_intersects_box(square, (-117, 35, -116, 36))


def test_viirs_geolocation_interpolation_is_exact_for_linear_fields():
    step = detections.VIIRS_SAMPLE_STEP
    offset = (32, 32)
    rows = offset[0] + step * np.arange(4)
    cols = offset[1] + step * np.arange(5)
    field = 30 + 0.001 * rows[:, None] + 0.002 * cols[None, :]
    probe_rows, probe_cols = np.array([40, 100, 200, 250]), np.array([10, 90, 170, 300])
    values = detections.interpolate_geolocation(field, offset, probe_rows, probe_cols)
    np.testing.assert_allclose(values, 30 + 0.001 * probe_rows + 0.002 * probe_cols)


def test_sample_offset_recovers_grid_alignment():
    rng = np.random.default_rng(0)
    full = rng.integers(3, 6, size=(256, 320)).astype(np.uint8)
    sampled = full[32::64, 16::64][:4, :5]
    assert detections.sample_offset(full, sampled) == (32, 16)


def _detection(x, y, available, observed=None, source="viirs_n20", radius=200.0):
    return {"source": source, "x": x, "y": y, "available": available,
            "observed": observed or available - timedelta(minutes=30), "footprint": None,
            "radius_m": radius, "frp_mw": None, "code": 8}


def test_attribution_is_causal():
    ignition = FIRES["palisades"]["ignition"]
    sx, sy = dataset.lonlat_to_utm(*dataset.SEEDS_LONLAT["palisades"])
    t = [ignition + timedelta(hours=h) for h in (1, 2, 3)]
    frame = pd.DataFrame([
        _detection(sx + 1000, sy, t[0]),          # A: near seed
        _detection(sx + 7000, sy, t[0]),          # D: only linked through C, which is later
        _detection(sx + 4000, sy, t[1]),          # C: links A to B/D
        _detection(sx + 7200, sy, t[2]),          # B: reachable once C is known
        _detection(sx + 30000, sy, t[2]),         # far away: another fire
    ])
    kept = dataset.attribute_detections(frame, "palisades")
    assert sorted(kept.index) == [0, 2, 3]


def test_known_fire_reads_only_available_detections():
    t0 = datetime(2025, 1, 7, 20, tzinfo=UTC)
    frame = pd.DataFrame([_detection(0, 0, t0), _detection(5000, 0, t0 + timedelta(hours=2))])
    known = dataset.known_fire(frame, pd.Timestamp(t0 + timedelta(hours=1)))
    assert list(known.index) == [0]
    distance = dataset.distance_to_known(np.array([[4900.0, 0.0]]), known)
    assert distance[0] == pytest.approx(4900 - 200)


def test_distance_inside_goes_footprint_is_zero():
    t0 = datetime(2025, 1, 7, 20, tzinfo=UTC)
    square = [(0.0, 0.0), (2000.0, 0.0), (2000.0, 2000.0), (0.0, 2000.0)]
    goes = _detection(1000, 1000, t0, source="goes18")
    goes["footprint"] = square
    frame = pd.DataFrame([goes])
    distance = dataset.distance_to_known(np.array([[1000.0, 1000.0], [3000.0, 1000.0]]), frame)
    np.testing.assert_allclose(distance, [0.0, 1000.0])


def test_ember_exposure_matches_brute_force():
    rng = np.random.default_rng(1)
    xy = rng.uniform(0, 8000, size=(60, 2))
    fxy = rng.uniform(0, 8000, size=(15, 2))
    u, v = rng.normal(size=15), rng.normal(size=15)
    expected = np.zeros(len(xy))
    for i in range(len(xy)):
        for j in range(len(fxy)):
            d = np.hypot(*(xy[i] - fxy[j]))
            if d > 4 * dataset.EMBER_SCALE_M:
                continue
            cos = np.dot(xy[i] - fxy[j], (u[j], v[j])) / max(d * np.hypot(u[j], v[j]), 1e-6)
            expected[i] += np.exp(-d / dataset.EMBER_SCALE_M) * (0.25 + 0.75 * np.clip(cos, 0, 1))
    np.testing.assert_allclose(dataset.ember_exposure(xy, fxy, u, v), expected, rtol=1e-9)


def test_hrrr_run_respects_latency(tmp_path):
    from rasterio.crs import CRS

    for hour in (17, 18, 19):
        np.savez(tmp_path / f"hrrr_20250107{hour}_f03.npz", ugrd=np.ones((2, 2)),
                 vgrd=np.zeros((2, 2)), gust=np.full((2, 2), 9.0),
                 transform=np.array([3000.0, 0, 300000, 0, -3000.0, 3800000]),
                 crs_wkt=np.array(CRS.from_epsg(32611).to_wkt()),
                 init=np.array(f"2025-01-07T{hour}:00:00+00:00"), lead_hours=np.array(3))
    winds = dataset.Winds(tmp_path)
    issue = pd.Timestamp("2025-01-07T20:30:00+00:00")
    assert winds.run_for(issue) == pd.Timestamp("2025-01-07T18:00:00+00:00")
    with pytest.raises(ValueError):
        winds.run_for(pd.Timestamp("2025-01-07T18:59:00+00:00"))


def test_rotation_is_identity_on_the_central_meridian_and_preserves_speed():
    u, v = dataset.rotate_to_earth(np.array([3.0]), np.array([4.0]), np.array([-97.5]))
    np.testing.assert_allclose([u[0], v[0]], [3.0, 4.0])
    u, v = dataset.rotate_to_earth(np.array([3.0]), np.array([4.0]), np.array([-118.5]))
    assert np.hypot(u[0], v[0]) == pytest.approx(5.0)


def test_recall_at_and_metrics():
    y = np.array([1, 0, 1, 0, 0, 0, 0, 0, 0, 1])
    score = np.array([0.9, 0.1, 0.2, 0.3, 0.4, 0.5, 0.05, 0.02, 0.01, 0.8])
    assert modeling.recall_at(y, score, 0.2) == pytest.approx(2 / 3)
    result = modeling.metrics(y, np.clip(score, 0.01, 0.99))
    assert 0 <= result["roc_auc"] <= 1 and result["positives"] == 3


def test_eligible_issues_needs_both_classes():
    frame = pd.DataFrame({"issue": ["a"] * 120 + ["b"] * 120,
                          "destroyed": [1] * 60 + [0] * 60 + [1] * 100 + [0] * 20})
    assert modeling.eligible_issues(frame) == ["a"]


def test_block_bootstrap_paired_difference_is_zero_for_identical_scores():
    rng = np.random.default_rng(2)
    n = 400
    frame = pd.DataFrame({"issue": np.repeat(["a", "b"], n // 2),
                          "block": rng.integers(0, 40, n).astype(str),
                          "destroyed": rng.integers(0, 2, n)})
    frame["s1"] = rng.random(n)
    frame["s2"] = frame["s1"]
    boot = modeling.block_bootstrap(frame, ["s1", "s2"], ["a", "b"], reps=50)
    assert boot["s2_minus_s1"]["ci95"] == [0.0, 0.0]


# --------------------------------------------------------------------------- revision 5 (Park)
def test_study_areas_keep_la_paths_and_add_park():
    from pathlib import Path

    from emberestimate.active_fire import AREAS, fires_in, raw_dir

    assert fires_in("la2025") == ["palisades", "eaton"]
    assert fires_in("park2024") == ["park"]
    assert raw_dir("palisades") == raw_dir("eaton") == Path("data/active_fire/raw")
    assert raw_dir("park") == Path("data/active_fire/raw/park2024")
    assert AREAS["la2025"]["detections"] == "detections_all.pkl"
    assert FIRES["park"]["role"] == "test"
    assert FIRES["park"]["ignition"] == datetime(2024, 7, 24, 21, 52, 43, tzinfo=UTC)
    assert "park" in dataset.SEEDS_LONLAT
    issues = dataset.issue_times("park")
    assert issues[0] == pd.Timestamp("2024-07-24 22:00", tz="UTC")
    assert issues[-1] == pd.Timestamp("2024-07-26 10:00", tz="UTC") and len(issues) == 37


def test_post_event_footprints_are_dropped():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "scripts" / "phase3_sources.py"
    spec = importlib.util.spec_from_file_location("phase3_sources", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    ignition = FIRES["park"]["ignition"]
    ms = lambda moment: moment.timestamp() * 1000  # noqa: E731
    dates = [ms(datetime(2018, 6, 1, tzinfo=UTC)), ms(ignition - timedelta(seconds=1)),
             ms(ignition), ms(datetime(2024, 9, 10, tzinfo=UTC)), None]
    features = [{"attributes": {"OBJECTID": i + 1, "IMAGE_DATE": d}}
                for i, d in enumerate(dates)]
    kept, dropped = module.drop_post_event(features, ignition.isoformat())
    assert [f["attributes"]["OBJECTID"] for f in kept] == [1, 2]
    assert dropped == 3
    module.configure("park")
    assert module.FOOTPRINTS_BEFORE == ignition.isoformat() and module.MS_TILES == []
    module.configure("palisades")
    assert module.FOOTPRINTS_BEFORE is None and module.EVENT_DATE == "2025-01-07"


def test_naip_catalog_parses_flight_dates(monkeypatch):
    import io
    import json

    from emberestimate.active_fire import features_r4

    payload = {"features": [{"attributes": {"Name": "m_4012159_sw_10_060_20240711",
                                            "QQDATE": 0}},
                            {"attributes": {"Name": "odd_name", "QQDATE": 1722556800000}}]}
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(features_r4, "urlopen", fake_urlopen)
    items = features_r4.naip_catalog((0.0, 0.0, 1000.0, 1000.0))
    assert items[0]["flown"] == pd.Timestamp("2024-07-11", tz="UTC")
    assert items[1]["flown"] == pd.Timestamp("2024-08-02", tz="UTC")  # from QQDATE
    assert "Category" in seen["url"] and "2024" in seen["url"]
    late = [i["name"] for i in items if i["flown"] >= FIRES["park"]["ignition"]]
    assert late == ["odd_name"]


def test_footprint_free_feature_sets():
    import importlib.util
    import sys
    from pathlib import Path

    folder = Path(__file__).resolve().parents[1] / "scripts" / "active_fire"
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location("park_test", folder / "park_test.py")
        park = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(park)
    finally:
        sys.path.remove(str(folder))
    assert len(park.FOOTPRINT_DERIVED) == 9
    assert not set(park.FOOTPRINT_DERIVED) & set(park.R5_NOFP)
    assert not set(park.FOOTPRINT_DERIVED) & set(park.SD_NOFP)
    assert len(park.SD_NOFP) == len(park.SD) - 5
    assert set(park.R5_NOFP) == set(park.R5) - set(park.FOOTPRINT_DERIVED)
    assert "ndvi_r0_30" in park.R5_NOFP and "log_fire_points" in park.R5_NOFP


def test_runner_scores_park_only_once(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path
    from types import SimpleNamespace

    path = Path(__file__).resolve().parents[1] / "scripts/active_fire/run_all.py"
    spec = importlib.util.spec_from_file_location("run_all", path)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    calls = []
    monkeypatch.setattr(runner, "run", lambda label, arguments, cap=True: calls.append(arguments))
    options = SimpleNamespace(skip_fetch=True, trials=25)

    lock, models = tmp_path / "park_test.json", tmp_path / "manifest.json"
    monkeypatch.setattr(runner, "PARK_LOCK", lock)
    monkeypatch.setattr(runner, "PARK_MODELS", models)
    runner.run_park(options)
    steps = [Path(arguments[0]).name + " " + " ".join(arguments[1:2]) for arguments in calls]
    assert "park_test.py fit" in steps and steps[-1] == "park_test.py score"
    assert not any("fetch_inputs" in step for step in steps)  # --skip-fetch is honoured

    calls.clear()
    models.write_text("{}")  # frozen models are reused, never refitted
    runner.run_park(options)
    assert [Path(arguments[0]).name for arguments in calls].count("park_test.py") == 1

    calls.clear()
    lock.write_text("{}")  # once scored, nothing about Park runs again
    runner.run_park(options)
    assert calls == []
