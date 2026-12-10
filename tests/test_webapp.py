"""The FastAPI backend of the web app, on made-up demo data in the Phase 4 formats."""

import base64

import pytest

# Skipped unless the web-app and research extras are installed (lighter CI jobs lack them).
for _module in ("numpy", "pandas", "fastapi", "httpx", "rasterio", "sklearn"):
    pytest.importorskip(_module)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from emberestimate.webapp import app as webapp  # noqa: E402
from emberestimate.webapp import data  # noqa: E402
from emberestimate.webapp.demo import write_demo  # noqa: E402


@pytest.fixture(scope="module")
def demo_root(tmp_path_factory):
    return write_demo(tmp_path_factory.mktemp("demo"), n_inspected=600, n_uninspected=400)


@pytest.fixture
def client(demo_root, monkeypatch):
    monkeypatch.setenv("EMBER_ROOT", str(demo_root))
    data.replay_bundle.cache_clear()
    yield TestClient(webapp.app)
    data.replay_bundle.cache_clear()


def _matrix(bundle, name):
    raw = np.frombuffer(base64.b64decode(bundle["rankings"][name]), dtype=np.uint8)
    return raw.reshape(len(bundle["hours"]), len(bundle["buildings"]["id"]))


def test_meta_reports_what_is_built(client):
    meta = client.get("/api/meta").json()
    fires = {f["key"]: f for f in meta["fires"]}
    assert meta["demo"] is True
    assert fires["palisades"]["available"] and not fires["eaton"]["available"]
    assert set(meta["rankings"]) == {"model", "distance"}


def test_replay_matches_the_forecast_rows(client, demo_root):
    bundle = client.get("/api/replay/palisades?population=dins").json()
    n, hours = len(bundle["buildings"]["id"]), len(bundle["hours"])
    assert n == 600 and hours == 37
    assert bundle["buildings"]["id"] == sorted(bundle["buildings"]["id"])
    reached_at = np.frombuffer(base64.b64decode(bundle["reached_at"]), dtype=np.uint8)
    assert reached_at.shape == (n,)

    rows = pd.read_parquet(demo_root / "data/active_fire/forecast_rows_palisades.parquet")
    issues = sorted(pd.to_datetime(rows["issue"], utc=True).unique())
    ids = np.array(bundle["buildings"]["id"])
    for h in (0, 12, 36):
        at_hour = rows[pd.to_datetime(rows["issue"], utc=True) == issues[h]]
        expected = set(at_hour.loc[at_hour["reached"], "record_id"])
        assert set(ids[reached_at <= h]) == expected

    # Every scored (not yet reached) home gets a percentile; about 10% are in the top decile.
    scores = pd.read_parquet(demo_root / "data/active_fire/oof_palisades.parquet")
    model = _matrix(bundle, "model")
    for h in (0, 12):
        scored = (pd.to_datetime(scores["issue"], utc=True) == issues[h]).sum()
        assert (model[h] > 0).sum() == scored
        assert (model[h][reached_at <= h] == 0).all()
        assert abs((model[h] >= 91).sum() / scored - 0.10) < 0.02


def test_replay_times_are_los_angeles_local(client):
    first = client.get("/api/replay/palisades").json()["hours"][0]
    assert first["utc"].startswith("2025-01-07T19:00")
    assert (first["day"], first["time"]) == ("Tue 7 Jan", "11:00 AM")


def test_regional_population_includes_uninspected_homes(client):
    bundle = client.get("/api/replay/palisades?population=regional").json()
    inspected = np.array(bundle["buildings"]["inspected"])
    assert len(inspected) == 1000 and inspected.sum() == 600
    assert not np.array(bundle["buildings"]["destroyed"])[inspected == 0].any()
    assert bundle["detections"]["goes"] and bundle["detections"]["viirs"]["t"]
    assert bundle["detections"]["known"] == sorted(bundle["detections"]["known"])


def test_unknown_or_unbuilt_fires(client):
    assert client.get("/api/replay/atlantis").status_code == 404
    assert client.get("/api/replay/palisades?population=everyone").status_code == 404
    response = client.get("/api/replay/eaton")
    assert response.status_code == 409 and "Not built" in response.json()["detail"]


def test_results_summarise_the_reports(client):
    results = client.get("/api/results").json()
    assert results["eaton"] is None and results["replication"] is None
    dins = results["palisades"]["dins"]
    assert dins["buildings"] == 600 and dins["hours_scored"] > 0
    model = dins["models"]["SD_hgb"]
    assert 0.5 < model["auc"] <= 1 and len(model["per_hour"]) == dins["hours_scored"]
    assert model["per_hour"][0]["utc"].endswith("+00:00")


def test_only_loopback_clients_are_served(demo_root, monkeypatch):
    monkeypatch.setenv("EMBER_ROOT", str(demo_root))
    outsider = TestClient(webapp.app, client=("192.168.1.20", 50000))
    assert outsider.get("/api/meta").status_code == 403
    assert outsider.get("/").status_code == 403


def test_front_end_files_stay_inside_dist(client, tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>app</html>")
    (dist / "assets/app-1234.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("private")
    monkeypatch.setattr(webapp, "WEB_DIST", dist.resolve())

    asset = client.get("/assets/app-1234.js")
    assert asset.status_code == 200 and "immutable" in asset.headers["cache-control"]
    assert client.get("/results").text == "<html>app</html>"  # client-side routes get the app
    assert "private" not in client.get("/..%2Fsecret.txt").text
    assert client.get("/api/nothing").status_code == 404

    monkeypatch.setattr(webapp, "WEB_DIST", (tmp_path / "missing").resolve())
    assert client.get("/").status_code == 503


def test_results_with_the_eaton_test_and_replication(tmp_path, monkeypatch):
    import json

    reports = tmp_path / "reports/active_fire"
    reports.mkdir(parents=True)
    model = {"macro_roc_auc": 0.55, "macro_recall_at_10pct": 0.2,
             "per_issue": [{"issue": "2025-01-08T03:00:00", "roc_auc": 0.55}]}
    population = {"buildings": 100, "eligible_issues": ["2025-01-08T03:00:00"],
                  "models": {"SD_hgb": model, "S_hgb": model}}
    (reports / "eaton_test.json").write_text(json.dumps({
        "populations": {"dins": population},
        "primary_result": {"difference": 0.011, "ci95": [-0.033, 0.033], "supported": False}}))
    (reports / "stage1_static.json").write_text(json.dumps(
        {"stage1_gate": {"replication": {"logistic": {"ours": 0.754, "published_mean": 0.756}}}}))
    monkeypatch.setenv("EMBER_ROOT", str(tmp_path))

    results = TestClient(webapp.app).get("/api/results").json()
    assert results["palisades"] == {"dins": None, "regional": None}
    assert results["eaton"]["primary"] == {"difference": 0.011, "ci95": [-0.033, 0.033],
                                           "supported": False}
    assert results["eaton"]["regional"] is None
    assert results["eaton"]["dins"]["models"]["SD_hgb"]["per_hour"][0]["utc"] == \
        "2025-01-08T03:00:00+00:00"
    assert results["replication"] == {"ours": 0.754, "published": 0.756}
    assert results["demo"] is False
