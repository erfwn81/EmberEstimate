"""Protocol revision 4 features on tiny hand-built cases (no network, no real data)."""

import pytest

for _module in ("numpy", "pandas", "scipy", "rasterio"):
    pytest.importorskip(_module)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from emberestimate.active_fire import features_r4 as r4  # noqa: E402
from emberestimate.active_fire.dataset import FAR_M  # noqa: E402

T0 = pd.Timestamp("2025-01-07T19:00:00Z")
ISSUES = [T0 + pd.Timedelta(hours=h) for h in range(3)]


def test_feature_lists_match_the_registration():
    assert r4.R4_FEATURES == [
        "ndvi_r0_30", "ndvi_r30_100", "veg_r0_30", "veg_r30_100",
        "reached_r100", "reached_share_r300", "log_d_reached", "newly_reached_r500",
        "log_fire_points", "upwind_points_3km", "along_wind_m", "cross_wind_m"]
    assert r4.VEG_NDVI == 0.3 and r4.NAIP_RES_M == 2.5
    assert "_2024" in r4.NAIP_RULE["where"]  # never a post-fire NAIP frame


def test_disc_and_ring_kernels_are_normalised_and_hollow():
    disc = r4._disc(12.0)
    ring = r4._disc(40.0, 12.0)
    assert disc.sum() == pytest.approx(1.0) and ring.sum() == pytest.approx(1.0)
    centre = ring.shape[0] // 2
    assert ring[centre, centre] == 0 and disc[disc.shape[0] // 2, disc.shape[1] // 2] > 0


def test_naip_tiles_cover_the_bounds():
    tiles = r4.naip_tiles((1500.0, 2500.0, 3200.0, 3100.0))
    xs = sorted({x for x, _ in tiles})
    ys = sorted({y for _, y in tiles})
    assert xs == [1000.0, 2000.0, 3000.0] and ys == [2000.0, 3000.0]


def _buildings():
    # Five buildings on a line, 60 m apart, plus one far away.
    xy = [(0, 0), (60, 0), (120, 0), (180, 0), (240, 0), (5000, 0)]
    return pd.DataFrame({"record_id": np.arange(1, 7), "x": [p[0] for p in xy],
                         "y": [p[1] for p in xy]}, dtype=float).astype({"record_id": int})


def test_neighbour_features_count_reached_neighbours_and_recent_ones():
    buildings = _buildings()
    reached = {ISSUES[0]: {1}, ISSUES[1]: {1, 2}, ISSUES[2]: {1, 2, 3}}
    rows = pd.DataFrame([{"record_id": rid, "issue": issue, "reached": rid in reached[issue]}
                         for issue in ISSUES for rid in buildings["record_id"]])
    out = r4.neighbour_features(buildings, buildings, rows).set_index(["record_id", "issue"])

    # Building 3 (x=120) at the last issue: 2 and 4 are within 100 m; 2 is reached (3 itself
    # does not count as its own neighbour).
    last = out.loc[(3, ISSUES[2])]
    assert last["reached_r100"] == 1
    # Within 300 m of building 3: buildings 1, 2, 4, 5 (4 neighbours), of which 1 and 2 reached.
    assert last["reached_share_r300"] == pytest.approx(0.5)
    assert last["log_d_reached"] == pytest.approx(np.log1p(0.0))  # 3 itself is reached
    # Reached at t but not at t - 2 h, within 500 m of building 5 (x=240): buildings 2 and 3.
    assert out.loc[(5, ISSUES[2]), "newly_reached_r500"] == 2
    # Before the second issue there is no t - 2 h forecast: everything reached counts as new.
    assert out.loc[(5, ISSUES[1]), "newly_reached_r500"] == 2
    # The far building sees nothing nearby and the distance saturates at the registered cap.
    far = out.loc[(6, ISSUES[0])]
    assert far["reached_r100"] == 0 and far["reached_share_r300"] == 0
    assert far["log_d_reached"] == pytest.approx(np.log1p(5000.0))


def test_neighbour_features_when_nothing_is_reached():
    buildings = _buildings()
    rows = pd.DataFrame([{"record_id": rid, "issue": ISSUES[0], "reached": False}
                         for rid in buildings["record_id"]])
    out = r4.neighbour_features(buildings, buildings, rows)
    assert (out["reached_r100"] == 0).all()
    assert np.allclose(out["log_d_reached"], np.log1p(FAR_M))


class _ConstantWind:
    """Wind blowing towards +x (from the west) everywhere."""

    def sample(self, issue, x, y):
        n = len(x)
        return np.full(n, 10.0), np.zeros(n), None, None


def _detections():
    # VIIRS points at the origin and 1 km west; one GOES pixel far to the north.
    ring = [(0, 9000), (2000, 9000), (2000, 11000), (0, 11000), (0, 9000)]
    return pd.DataFrame([
        {"source": "viirs_n20", "available": T0 - pd.Timedelta(minutes=30), "x": 0.0, "y": 0.0,
         "footprint": None},
        {"source": "viirs_n20", "available": T0 - pd.Timedelta(minutes=30), "x": -1000.0,
         "y": 0.0, "footprint": None},
        {"source": "goes18", "available": T0 - pd.Timedelta(minutes=5), "x": 1000.0,
         "y": 10000.0, "footprint": ring},
        # Not yet available at T0: must be ignored.
        {"source": "viirs_n20", "available": T0 + pd.Timedelta(minutes=5), "x": 400.0,
         "y": 0.0, "footprint": None},
    ])


def test_fire_points_use_viirs_points_and_goes_pixel_centres():
    known = _detections().iloc[:3]
    points = r4.fire_points(known)
    assert points.shape == (3, 2)
    assert [1000.0, 10000.0] in points.tolist()  # the GOES pixel centre


def test_geometry_features_follow_the_wind():
    targets = pd.DataFrame({"record_id": [1, 2, 3], "x": [500.0, -2500.0, 500.0],
                            "y": [0.0, 0.0, 300.0]})
    out = r4.geometry_features(targets, _detections(), _ConstantWind(), [T0])
    out = out.set_index("record_id")
    assert out["log_fire_points"].iloc[0] == pytest.approx(np.log1p(3))  # future point excluded
    # Building 1 is 500 m downwind (east) of the origin point: both VIIRS points lie upwind
    # (west) within 3 km and within 45 degrees.
    assert out.loc[1, "upwind_points_3km"] == 2
    assert out.loc[1, "along_wind_m"] == pytest.approx(500.0)
    assert out.loc[1, "cross_wind_m"] == pytest.approx(0.0)
    # Building 2 is upwind of everything.
    assert out.loc[2, "upwind_points_3km"] == 0 and out.loc[2, "along_wind_m"] < 0
    # Building 3 is 500 m downwind and 300 m to the side of the nearest point.
    assert out.loc[3, "along_wind_m"] == pytest.approx(500.0)
    assert out.loc[3, "cross_wind_m"] == pytest.approx(300.0)


def test_geometry_features_before_any_detection():
    targets = pd.DataFrame({"record_id": [1], "x": [0.0], "y": [0.0]})
    early = T0 - pd.Timedelta(hours=2)
    out = r4.geometry_features(targets, _detections(), _ConstantWind(), [early])
    assert out.loc[0, "log_fire_points"] == 0 and out.loc[0, "upwind_points_3km"] == 0
    assert out.loc[0, "along_wind_m"] == -FAR_M and out.loc[0, "cross_wind_m"] == FAR_M


def test_tiled_vegetation_features_equal_the_full_mosaic(tmp_path):
    rasterio = pytest.importorskip("rasterio")
    from rasterio.transform import from_origin

    rng = np.random.default_rng(0)
    size = int(r4.NAIP_TILE_M / r4.NAIP_RES_M)
    tiles = {}
    # A 3 x 2 block of tiles with one hole (absent tile = no data in both versions).
    for ox in (0.0, 1000.0, 2000.0):
        for oy in (0.0, 1000.0):
            if (ox, oy) == (2000.0, 1000.0):
                continue
            path = tmp_path / f"t_{int(ox)}_{int(oy)}.tif"
            data = rng.integers(1, 255, (4, size, size), dtype=np.uint8)
            with rasterio.open(path, "w", driver="GTiff", width=size, height=size, count=4,
                               dtype="uint8", crs="EPSG:32611",
                               transform=from_origin(ox, oy + 1000.0, r4.NAIP_RES_M,
                                                     r4.NAIP_RES_M)) as dst:
                dst.write(data)
            tiles[(ox, oy)] = path
    xy = np.array([[50.0, 40.0], [990.0, 999.0], [1010.0, 1500.0], [1950.0, 960.0],
                   [2500.0, 500.0], [1500.0, 1020.0]])
    full = r4.vegetation_features(xy, list(tiles.values()))
    tiled = r4.vegetation_features_tiled(xy, tiles)
    np.testing.assert_allclose(tiled.to_numpy(float), full[r4.VEGETATION_FEATURES]
                               .to_numpy(float), rtol=1e-4, atol=1e-5)
    needed = r4.needed_tiles(xy, 150.0)
    assert (0.0, 0.0) in needed and (2000.0, 1000.0) in needed and (1000.0, 0.0) in needed
    assert all(abs(x % 1000.0) == 0 for x, _ in needed)


def test_rule_excluding_drops_listed_catalogue_items():
    assert r4.rule_excluding([]) == r4.NAIP_RULE
    rule = r4.rule_excluding([9376, 9264])
    assert rule["mosaicMethod"] == r4.NAIP_RULE["mosaicMethod"]
    assert rule["where"] == f"({r4.NAIP_RULE['where']}) AND OBJECTID NOT IN (9264,9376)"
    assert r4.NAIP_RULE["where"] == "Name LIKE '%_2024%'"  # the LA rule is untouched
