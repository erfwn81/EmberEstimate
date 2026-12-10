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
    test_client = TestClient(webapp.app)
    test_client.app_state_root = demo_root
    yield test_client
    data.replay_bundle.cache_clear()


def _matrix(bundle, name):
    raw = np.frombuffer(base64.b64decode(bundle["rankings"][name]), dtype=np.uint8)
    return raw.reshape(len(bundle["hours"]), len(bundle["buildings"]["id"]))


def test_meta_reports_what_is_built(client):
    meta = client.get("/api/meta").json()
    fires = {f["key"]: f for f in meta["fires"]}
    assert meta["demo"] is True
    assert fires["palisades"]["available"] and not fires["eaton"]["available"]
    assert set(meta["rankings"]) == {"model", "previous", "distance"}
    assert meta["photos"] is False  # the demo has no real homes to photograph
    sources = {(f["key"], p["key"]): p["source"] for f in meta["fires"] for p in f["populations"]}
    assert sources[("palisades", "dins")] == "development"
    assert sources[("eaton", "dins")] is None


def test_score_source_marks_the_eaton_second_look(tmp_path, monkeypatch):
    from emberestimate.webapp import data

    monkeypatch.setenv("EMBER_ROOT", str(tmp_path))
    folder = tmp_path / "data/active_fire"
    folder.mkdir(parents=True)
    assert data.score_source("eaton", "dins") is None
    (folder / "test_r4_eaton.parquet").touch()  # revision-4 scores only: exploratory
    assert data.score_source("eaton", "dins") == "second_look"
    (folder / "test_eaton.parquet").touch()  # the registered revision-3 test wins
    assert data.score_source("eaton", "dins") == "test"
    assert data.score_source("palisades", "regional") is None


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

    # The newest model drives the warning list; the revision-3 model stays available.
    assert bundle["ranking_models"] == {"model": "R4_lgbm", "previous": "SD_hgb",
                                        "distance": "distance_rank"}
    assert set(bundle["rankings"]) == set(bundle["ranking_labels"]) == {"model", "previous",
                                                                         "distance"}

    # Every scored (not yet reached) home gets a percentile; about 10% are in the top decile.
    scores = pd.read_parquet(demo_root / "data/active_fire/oof_palisades.parquet")
    model = _matrix(bundle, "model")
    assert (model > 0).sum() == (_matrix(bundle, "previous") > 0).sum()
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
    assert client.get("/api/replay/camp").status_code == 404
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

    r4 = results["r4"]["dins"]
    models = r4["palisades"]["models"]
    new, old = models["R4_lgbm"]["auc"], models["SD_hgb"]["auc"]
    assert r4["primary"]["difference"] == pytest.approx(new - old)
    assert r4["primary"]["supported"] == (r4["primary"]["ci95"][0] > 0)
    assert [row["family"] for row in r4["ablation"]["rows"]] == ["F1", "F2", "F3"]
    assert len(r4["tuned"]) == 5 and {"num_leaves", "inner_score"} <= set(r4["tuned"][0])
    assert r4["eaton"] is None and r4["reverse"] is None
    # Registered secondary: the new model against the distance ranking.
    far = r4["palisades"]["models"]["distance_rank"]["auc"]
    assert r4["vs_distance"]["difference"] == pytest.approx(new - far)
    assert r4["vs_distance"]["supported"] == (r4["vs_distance"]["ci95"][0] > 0)
    assert r4["eaton_vs_distance"] is None


def test_data_page_tables(client):
    summary = client.get("/api/data").json()
    palisades = summary["fires"]["palisades"]["populations"]
    assert palisades["dins"]["homes"] == 600 and palisades["regional"]["homes"] == 1000
    assert summary["fires"]["eaton"]["populations"] == {"dins": None, "regional": None}

    # The spatial folds: five rounds, every home in exactly one held-out round.
    split = summary["split"]
    assert [f["fold"] for f in split["folds"]] == [1, 2, 3, 4, 5]
    homes = pd.read_parquet(client.app_state_root / "data/active_fire/oof_palisades.parquet")
    assert sum(f["homes"] for f in split["folds"]) == homes["record_id"].nunique()
    assert sum(f["rows"] for f in split["folds"]) == len(homes)
    assert {b["fold"] for b in split["blocks"]} == {1, 2, 3, 4, 5}
    assert all(len(b["ring"]) == 5 for b in split["blocks"])

    features = {f["name"]: f for f in summary["features"]}
    assert len(features) == 36 and sum(f["new"] for f in features.values()) == 12
    assert features["ndvi_r0_30"]["new"] and not features["log_d_known"]["new"]
    assert all(f["auc"] is None or 0 <= f["auc"] <= 1 for f in features.values())

    assert any(h["eligible"] for h in summary["hours"])
    assert all(h["auc_new"] is not None for h in summary["hours"] if h["eligible"])
    assert summary["sample"]["score_model"] == "R4_lgbm" and len(summary["sample"]["rows"]) == 12
    assert len(summary["sources"]) >= 9 and summary["demo"] is True
    assert {g["destroyed"] for g in summary["gallery"]} == {0, 1}


def test_photo_endpoint(client, monkeypatch):
    from emberestimate.webapp import photos

    calls = []

    def fake_photo(lon, lat, when, cache):
        calls.append((lon, lat, when))
        if when == "after":
            raise photos.PhotoUnavailable("outside the imagery")
        return b"\xff\xd8fake-jpeg"

    monkeypatch.setattr(photos, "photo", fake_photo)
    bundle = client.get("/api/replay/palisades").json()
    ok = client.get("/api/photo/palisades/dins/3/before")
    assert ok.status_code == 200 and ok.headers["content-type"] == "image/jpeg"
    assert ok.content.startswith(b"\xff\xd8")
    assert calls[0] == (bundle["buildings"]["lon"][3], bundle["buildings"]["lat"][3], "before")
    assert client.get("/api/photo/palisades/dins/3/after").status_code == 404
    assert client.get("/api/photo/palisades/dins/3/during").status_code == 404
    assert client.get("/api/photo/palisades/dins/99999/before").status_code == 404
    assert client.get("/api/photo/eaton/dins/0/before").status_code == 404
    assert len(calls) == 2  # rejected requests never reach the network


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


def test_photo_cache_and_tile_names(tmp_path, monkeypatch):
    from emberestimate.webapp import photos

    # NOAA file names encode the north-west corner in degrees, minutes, seconds.
    match = photos.ERI_NAME.search("2025_California_Fires/20250128a_RGB/C1180000w341030n.tif")
    assert match and tuple(map(int, match.groups())) == (118, 0, 0, 34, 10, 30)

    fetched = []
    monkeypatch.setattr(photos, "before_photo",
                        lambda lon, lat: fetched.append((lon, lat)) or b"\xff\xd8jpeg")
    first = photos.photo(-118.5, 34.05, "before", tmp_path)
    second = photos.photo(-118.5, 34.05, "before", tmp_path)
    assert first == second == b"\xff\xd8jpeg" and len(fetched) == 1  # served from disk
    with pytest.raises(ValueError):
        photos.photo(-118.5, 34.05, "during", tmp_path)


def test_park_replay_uses_summer_time_and_no_photos(client):
    meta = client.get("/api/meta").json()
    fires = {f["key"]: f for f in meta["fires"]}
    assert fires["park"]["available"] and fires["park"]["role"] == "test"
    assert {p["key"]: p["source"] for p in fires["park"]["populations"]}["dins"] == "test"
    bundle = client.get("/api/replay/park?population=dins").json()
    assert bundle["photos"] is False and bundle["source"] == "test"
    assert bundle["ranking_models"] == {"model": "R5_lgbm", "previous": "SD_hgb",
                                        "distance": "distance_rank"}
    # 22:00 UTC on 24 July 2024 is 3:00 PM Pacific daylight time.
    assert bundle["hours"][0]["time"] == "3:00 PM" and bundle["hours"][0]["day"] == "Wed 24 Jul"
    palisades = client.get("/api/replay/palisades?population=dins").json()
    assert palisades["hours"][0]["time"] == "11:00 AM" and palisades["photos"] is True
    matrix = _matrix(bundle, "model")
    assert matrix.max() == 100 and matrix.shape[0] == 37


def test_park_results_section(client):
    park = client.get("/api/results").json()["park"]
    dins = park["dins"]
    assert dins["evaluable"] and dins["eligible_hours"] > 0
    assert set(dins["summary"]["models"]) == {"R4_lgbm", "SD_hgb", "S_hgb", "distance_rank"}
    new = dins["summary"]["models"]["R4_lgbm"]["auc"]
    old = dins["summary"]["models"]["SD_hgb"]["auc"]
    assert dins["primary"]["difference"] == pytest.approx(new - old)
    assert dins["footprint_free_auc"]["model"] is not None
    assert dins["imputed_footprint_share"] == pytest.approx(0.7)


def test_park_stays_hidden_until_scored(demo_root, tmp_path, monkeypatch):
    import shutil

    copy = tmp_path / "copy"
    shutil.copytree(demo_root, copy)
    (copy / "reports/active_fire/park_test.json").unlink()
    monkeypatch.setenv("EMBER_ROOT", str(copy))
    data.replay_bundle.cache_clear()
    client = TestClient(webapp.app)
    assert "park" not in {f["key"] for f in client.get("/api/meta").json()["fires"]}
    assert client.get("/api/replay/park?population=dins").status_code == 404
    assert client.get("/api/results").json()["park"] is None
    assert "park" not in client.get("/api/data").json()["fires"]
    data.replay_bundle.cache_clear()
