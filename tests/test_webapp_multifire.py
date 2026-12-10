"""Web app on made-up data in the revision 4 (multi-fire) layout."""

import base64
import json

import pytest

# Skipped unless the web-app and research extras are installed (lighter CI jobs lack them).
for _module in ("numpy", "pandas", "fastapi", "httpx", "rasterio"):
    pytest.importorskip(_module)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from emberestimate.active_fire.fires import EXCLUDED, REGISTRY  # noqa: E402
from emberestimate.webapp import app as webapp  # noqa: E402
from emberestimate.webapp import data  # noqa: E402

FIRE = "woolsey"
N_INSPECTED, N_OTHER, HOURS = 30, 10, 3


def _write_multi(root):
    rng = np.random.default_rng(0)
    directory = root / "data/active_fire/multi" / FIRE
    directory.mkdir(parents=True)
    n = N_INSPECTED + N_OTHER
    ids = np.arange(1, n + 1)
    inspected = ids <= N_INSPECTED
    damage = np.where(inspected, ids % 5, 9)  # 0..4 for inspected homes, 9 otherwise
    buildings = pd.DataFrame({
        "record_id": ids, "x": 334_000 + rng.uniform(0, 2000, n),
        "y": 3_780_000 + rng.uniform(0, 2000, n), "destroyed": (damage == 4).astype(int),
        "inspected": inspected, "damage_code": damage})
    buildings.to_parquet(directory / "buildings.parquet")
    first = pd.Timestamp(REGISTRY[FIRE].discovered).ceil("h")
    issues = [first + pd.Timedelta(hours=h) for h in range(HOURS)]
    rows = pd.DataFrame([{"record_id": i, "issue": t, "reached": bool(i <= 5 * h)}
                         for h, t in enumerate(issues) for i in ids])
    rows.to_parquet(directory / "rows.parquet")
    ahead = rows[~rows["reached"]].copy()
    ahead["V4_hgb"] = rng.uniform(size=len(ahead))
    ahead["V4_ensemble"] = rng.uniform(size=len(ahead))
    ahead["distance"] = -rng.uniform(0, 5000, len(ahead))
    ahead["R3_palisades"] = rng.uniform(size=len(ahead))
    columns = ["record_id", "issue", "V4_hgb", "V4_ensemble", "distance"]
    # The earlier model's column only in the regional file: the inspected one shows the fallback.
    ahead[[*columns, "R3_palisades"]].to_parquet(directory / "scores_regional.parquet")
    ahead[ahead["record_id"] <= N_INSPECTED][columns].to_parquet(
        directory / "scores_inspected.parquet")
    ring = [[334_000, 3_780_000], [336_000, 3_780_000], [336_000, 3_782_000],
            [334_000, 3_782_000], [334_000, 3_780_000]]
    pd.DataFrame({
        "available": [issues[0] - pd.Timedelta(minutes=20), issues[1] - pd.Timedelta(minutes=5)],
        "source": ["goes16", "viirs_npp"], "footprint": [ring, None],
        "x": [335_000.0, 335_500.0], "y": [3_781_000.0, 3_781_500.0]}).to_pickle(
        directory / "detections.pkl")

    reports = root / "reports/active_fire"
    reports.mkdir(parents=True)
    columns = ["distance", "R3_palisades", "V4_hgb"]
    report = {
        "selected_model": "V4_hgb", "fires": [FIRE, "palisades"],
        "summary": {c: {"mean_auc_over_fires": a, "mean_recall10_over_fires": 0.3}
                    for c, a in zip(columns, (0.70, 0.74, 0.80), strict=True)},
        "bootstrap_vs_distance": {
            **{c: {"ci95": [0.6, 0.9]} for c in columns},
            "V4_hgb_minus_distance": {"ci95": [0.04, 0.16], "share_above_zero": 1.0}},
        "bootstrap_vs_R3_palisades": {"V4_hgb_minus_R3_palisades": {"ci95": [-0.01, 0.12]}},
        "per_fire": {FIRE: {"name": "Woolsey", "year": 2018, "buildings": n,
                            "destroyed_buildings": 6, "eligible_issues": 0}},
        "palisades_experiment": {"columns": {"distance": "Distance to the fire only"},
                                 "metrics": {"distance": {"macro_roc_auc": 0.61,
                                                          "macro_recall_at_10pct": 0.2}}}}
    (reports / "multifire_development_regional.json").write_text(json.dumps(report))
    return root


@pytest.fixture(scope="module")
def multi_root(tmp_path_factory):
    return _write_multi(tmp_path_factory.mktemp("multi"))


@pytest.fixture
def client(multi_root, monkeypatch):
    monkeypatch.setenv("EMBER_ROOT", str(multi_root))
    data.replay_bundle.cache_clear()
    yield TestClient(webapp.app)
    data.replay_bundle.cache_clear()


def test_meta_lists_registry_fires_grouped(client):
    meta = client.get("/api/meta").json()
    fires = {f["key"]: f for f in meta["fires"]}
    # Only fires with forecasts are listed, plus the test fires (locked until scored once).
    assert set(fires) == {FIRE, "mountain", "camp"}
    assert fires["camp"]["group"] == "test" and not fires["camp"]["available"]
    assert not set(fires) & set(EXCLUDED)
    assert fires[FIRE]["available"] and fires[FIRE]["group"] == "earlier"
    assert fires["mountain"]["group"] == "test" and not fires["mountain"]["available"]
    stamps = [f["discovered_utc"] for f in meta["fires"]]
    assert stamps == sorted(stamps, reverse=True)
    assert meta["rankings"]["model"].endswith("trained on other fires")


def test_regional_bundle_uses_the_selected_model_and_damage_codes(client, multi_root):
    bundle = client.get(f"/api/replay/{FIRE}?population=regional").json()
    assert bundle["source"] == "multi" and len(bundle["hours"]) == HOURS
    n = len(bundle["buildings"]["id"])
    assert n == N_INSPECTED + N_OTHER
    damage = np.array(bundle["buildings"]["damage"])
    inspected = np.array(bundle["buildings"]["inspected"])
    assert set(damage[inspected == 0]) == {9} and set(damage[inspected == 1]) <= {0, 1, 2, 3, 4}
    assert ((damage == 4) == np.array(bundle["buildings"]["destroyed"]).astype(bool)).all()

    # Percentiles follow the selected column (V4_hgb), not the other model column.
    raw = np.frombuffer(base64.b64decode(bundle["rankings"]["model"]), dtype=np.uint8)
    model = raw.reshape(HOURS, n)
    scores = pd.read_parquet(multi_root / f"data/active_fire/multi/{FIRE}/scores_regional.parquet")
    first = scores[scores["issue"] == scores["issue"].min()]
    top = first.loc[first["V4_hgb"].idxmax(), "record_id"]
    assert model[0][bundle["buildings"]["id"].index(int(top))] == 100
    assert bundle["detections"]["goes"] and bundle["detections"]["goes"][0]["t"] == 0


def test_earlier_model_is_offered_when_its_scores_exist(client, multi_root):
    regional = client.get(f"/api/replay/{FIRE}?population=regional").json()
    assert set(regional["rankings"]) == {"model", "earlier", "distance"}
    assert regional["default_ranking"] == "model" and regional["ranking_note"] is None
    assert regional["ranking_labels"]["earlier"].startswith("Earlier model")
    n = len(regional["buildings"]["id"])
    earlier = np.frombuffer(base64.b64decode(regional["rankings"]["earlier"]),
                            dtype=np.uint8).reshape(HOURS, n)
    scores = pd.read_parquet(multi_root / f"data/active_fire/multi/{FIRE}/scores_regional.parquet")
    first = scores[scores["issue"] == scores["issue"].min()]
    top = first.loc[first["R3_palisades"].idxmax(), "record_id"]
    assert earlier[0][regional["buildings"]["id"].index(int(top))] == 100

    inspected = client.get(f"/api/replay/{FIRE}?population=dins").json()
    assert set(inspected["rankings"]) == {"model", "distance"}
    assert "default_ranking" not in inspected
    assert client.get("/api/meta").json()["rankings"]["earlier"].startswith("Earlier model")


def test_palisades_opens_on_the_model_trained_on_it():
    columns = {"model": "V4_ensemble", "earlier": "R3_palisades", "distance": "distance"}
    palisades = data._ranking_choice("palisades", columns)
    assert palisades["default_ranking"] == "earlier" and "Palisades" in palisades["ranking_note"]
    assert "neighbourhoods of this fire" in palisades["ranking_labels"]["earlier"]
    assert data._ranking_choice("eaton", columns)["default_ranking"] == "model"
    assert data._ranking_choice("palisades", {"model": "V4_ensemble", "distance": "d"}) == {}


def test_inspected_bundle_keeps_inspected_homes_only(client):
    bundle = client.get(f"/api/replay/{FIRE}?population=dins").json()
    assert len(bundle["buildings"]["id"]) == N_INSPECTED
    assert set(bundle["buildings"]["inspected"]) == {1}


def test_results_include_the_multifire_summary(client):
    multi = client.get("/api/results").json()["multifire"]
    assert multi["selected"] == "V4_hgb"
    regional = multi["populations"]["regional"]
    assert regional["columns"] == ["distance", "R3_palisades", "V4_hgb"]
    assert regional["summary"]["V4_hgb"]["auc"] == pytest.approx(0.80)
    assert regional["vs_distance"]["ci95"] == [0.04, 0.16]
    assert regional["per_fire"][0]["hours"] == 0
    assert multi["populations"]["dins"] is None and multi["test"] is None


# --------------------------------------------------------------------------- revision 7
@pytest.fixture(scope="module")
def v7_root(tmp_path_factory):
    """The revision 4 layout plus revision 7 score files (both pooled models)."""
    root = _write_multi(tmp_path_factory.mktemp("v7"))
    directory = root / "data/active_fire/multi" / FIRE
    rng = np.random.default_rng(1)
    for population in ("regional", "inspected"):
        scores = pd.read_parquet(directory / f"scores_{population}.parquet",
                                 columns=["record_id", "issue", "distance"])
        scores["V4_ensemble"] = rng.uniform(size=len(scores))
        scores["V7_ensemble"] = rng.uniform(size=len(scores))
        scores["R3_palisades"] = rng.uniform(size=len(scores))
        scores.to_parquet(directory / f"scores_v7_{population}.parquet")
    return root


@pytest.fixture
def v7_client(v7_root, monkeypatch):
    monkeypatch.setenv("EMBER_ROOT", str(v7_root))
    test = v7_root / "reports/active_fire/camp_test.json"
    test.unlink(missing_ok=True)
    data.replay_bundle.cache_clear()
    yield TestClient(webapp.app), test
    test.unlink(missing_ok=True)
    data.replay_bundle.cache_clear()


def _camp_result(path, supported: bool):
    path.write_text(json.dumps({"primary_result": {"difference": 0.02 if supported else -0.01,
                                                   "ci95": [0.01, 0.03] if supported
                                                   else [-0.03, 0.01],
                                                   "supported": supported}}))
    data.replay_bundle.cache_clear()


def test_revision7_bundles_carry_both_pooled_models(v7_client):
    client, _ = v7_client
    bundle = client.get(f"/api/replay/{FIRE}?population=regional").json()
    assert list(bundle["rankings"]) == ["model", "alternative", "earlier", "distance"]
    # Before the Camp test, last round's model stays the default (registered rule).
    assert bundle["ranking_short"] == {"model": "Last round's model",
                                       "alternative": "New model"}
    assert bundle["default_ranking"] == "model" and bundle["ranking_note"] is None
    assert client.get("/api/meta").json()["rankings"]["alternative"].startswith("New model")


def test_new_model_leads_only_after_a_supported_camp_test(v7_client):
    client, test = v7_client
    _camp_result(test, supported=True)
    bundle = client.get(f"/api/replay/{FIRE}?population=regional").json()
    assert bundle["ranking_short"]["model"] == "New model"
    assert bundle["model_label"].startswith("New model (revision 7)")
    _camp_result(test, supported=False)
    bundle = client.get(f"/api/replay/{FIRE}?population=regional").json()
    assert bundle["ranking_short"]["model"] == "Last round's model"
    assert "did not rank homes better" in bundle["ranking_note"]


def _v7_metrics(auc):
    return {"macro_roc_auc": auc, "macro_recall_at_10pct": 0.4,
            "destruction_weighted_auc": auc - 0.01, "early_auc": auc - 0.02,
            "arrival_recall": 0.7, "arrival_precision": 0.1, "arrival_base_rate": 0.05,
            "per_issue_auc": [auc]}


def test_results_carry_revision7_development_and_the_camp_test(v7_client, v7_root):
    client, test = v7_client
    aucs = {"V7_ensemble": 0.86, "V4_ensemble": 0.84, "distance": 0.73, "R3_palisades": 0.72}
    report = {
        "fires": [FIRE, "mountain"],
        "summary": {c: {"mean_auc_over_fires": a, "mean_recall10_over_fires": 0.5,
                        "mean_destruction_weighted_auc": a - 0.01, "mean_early_auc": a - 0.02,
                        "mean_arrival_recall": 0.75} for c, a in aucs.items()},
        "per_fire": {FIRE: {"name": "Woolsey", "year": 2018, "destroyed_buildings": 1187,
                            "eligible_issues": 37, **{c: _v7_metrics(a) for c, a in aucs.items()}}},
        "bootstrap_vs_V4_ensemble": {"V7_ensemble_minus_V4_ensemble": {"ci95": [0.006, 0.03]}},
        "bootstrap_vs_distance": {"V7_ensemble_minus_distance": {"ci95": [0.09, 0.18]}}}
    path = v7_root / "reports/active_fire/v7_development_regional.json"
    path.write_text(json.dumps(report))
    try:
        r7 = client.get("/api/results").json()["revision7"]
        assert r7["supported"] is None and r7["test"] is None
        assert r7["populations"]["dins"] is None  # the inspected report is not written
        regional = r7["populations"]["regional"]
        assert regional["fires"] == 2 and regional["vs_previous"]["ci95"] == [0.006, 0.03]
        assert regional["summary"]["V7_ensemble"]["auc"] == 0.86
        assert regional["summary"]["V4_ensemble"]["early"] == pytest.approx(0.82)
        assert regional["per_fire"][0]["auc"]["distance"] == 0.73

        test.write_text(json.dumps({
            "fire": "camp", "name": "Camp",
            "primary_result": {"difference": 0.03, "ci95": [0.01, 0.05], "supported": True},
            "secondary_vs_distance": {"difference": 0.2, "ci95": [0.1, 0.3], "supported": True},
            "populations": {"regional": {
                "metrics": {"buildings": 25328, "destroyed_buildings": 14000,
                            "eligible_issues": 30, **{c: _v7_metrics(a) for c, a in aucs.items()}},
                "bootstrap_vs_V4_ensemble": {
                    "V7_ensemble_minus_V4_ensemble": {"ci95": [0.01, 0.05]}}}}}))
        r7 = client.get("/api/results").json()["revision7"]
        assert r7["supported"] is True and r7["test"]["primary"]["supported"] is True
        camp = r7["test"]["populations"]["regional"]
        assert camp["hours"] == 30 and set(camp["models"]) == set(aucs)
        assert camp["models"]["V7_ensemble"]["short"] == "New model"
    finally:
        path.unlink()
