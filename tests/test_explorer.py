"""Tests for the plain-language Explorer helpers (synthetic data only)."""

from datetime import UTC, datetime

import pytest

for _module in ("numpy", "pandas", "PIL", "rasterio", "shapely"):
    pytest.importorskip(_module)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from emberestimate import explorer as ex  # noqa: E402


def test_plain_words():
    assert ex.plain_outcome("Destroyed (>50%)") == "Destroyed"
    assert ex.plain_outcome("Minor (10-25%)") == "Damaged"
    assert ex.plain_outcome("No Damage") == "No damage"
    assert ex.plain_outcome("Inaccessible") == "Not inspected"
    assert ex.model_words(0.97) == ("Destroyed", 0.97)
    assert ex.model_words(0.1) == ("Not destroyed", pytest.approx(0.9))
    assert ex.sureness_words(0.99) == "very sure" and ex.sureness_words(0.55) == "unsure"
    assert ex.building_words("residential_single_family") == "Single-family home"
    assert ex.building_words("new_kind") == "New kind"


def test_agreement_rules():
    assert ex.agreement(True, "Destroyed") == "right"
    assert ex.agreement(False, "No damage") == "right"
    assert ex.agreement(True, "No damage") == "wrong"
    assert ex.agreement(False, "Damaged") == "partial"
    assert ex.agreement(True, "Damaged") == "wrong"
    assert ex.agreement(True, "Not inspected") == "unknown"


def test_fair_test_rules():
    assert ex.seen_words("Eaton", "train")[1] is True
    assert ex.seen_words("Palisades", "train")[1] is False
    assert ex.seen_words("Palisades", "val")[1] is False
    assert ex.seen_words("Palisades", "buffer")[1] is False
    assert ex.seen_words("Palisades", "test")[1] is True


def test_local_time_is_los_angeles():
    assert ex.local_time(datetime(2025, 1, 7, 19, 0, tzinfo=UTC)) == "Tue 7 Jan, 11:00 AM"
    assert ex.local_time("2025-01-08T03:00:00+00:00") == "Tue 7 Jan, 7:00 PM"


def test_photo_source_and_flags():
    assert ex.photo_source("maxar_wv03_20250115_x", "2025-01-15") == \
        "Maxar WorldView-3 satellite, 15 Jan 2025"
    assert ex.photo_source("naip", "2024-05-06") == "USDA NAIP aerial photo, 6 May 2024"
    sentences = ex.flag_sentences("low_confidence, large_shift", "review")
    assert len(sentences) == 3 and "unsure" in sentences[0]


def test_report_card_counts_only_fair_good_houses():
    frame = pd.DataFrame({
        "fair_test": [True, True, True, True, False],
        "tier": ["tier_A", "tier_B", "tier_A", "review", "tier_A"],
        "outcome": ["Destroyed", "No damage", "Damaged", "Destroyed", "Destroyed"],
        "model_destroyed": [True, True, False, False, False]})
    card = ex.report_card(frame)
    assert card["houses"] == 3
    assert card["accuracy"] == pytest.approx(2 / 3)  # damaged counts as not destroyed
    assert card["destroyed_caught"] == 1.0
    assert card["said_destroyed_correct"] == 0.5
    assert card["damaged_called_destroyed"] == 0.0


def test_tile_index_window_mosaics_with_priority(tmp_path):
    import rasterio
    from rasterio.transform import from_origin

    def write(path, value, x0):
        data = np.full((3, 10, 10), value, np.uint8)
        if value == 0:
            data[:] = 0
        with rasterio.open(path, "w", driver="GTiff", width=10, height=10, count=3,
                           dtype="uint8", crs="EPSG:32611",
                           transform=from_origin(x0, 1000, 1, 1)) as dst:
            dst.write(data)

    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    write(tmp_path / "a/t1.tif", 200, 0)    # primary, covers x 0-10
    write(tmp_path / "b/t1.tif", 50, 0)     # fill, same place (must not overwrite)
    write(tmp_path / "b/t2.tif", 80, 10)    # fill, covers x 10-20
    index = ex.TileIndex(tmp_path / "a", tmp_path / "b")
    image = index.window((0, 990, 20, 1000), 1.0)
    assert image.shape == (10, 20, 3)
    assert (image[:, :10] == 200).all() and (image[:, 10:] == 80).all()


def test_prettify_marks_gaps_grey():
    image = np.zeros((4, 4, 3), np.uint8)
    image[:2] = 100
    out = ex.prettify(image, stretch=False)
    assert (out[2:] == (38, 40, 46)).all() and (out[:2] == 100).all()


def test_before_after_html_contains_both_images():
    html = ex.before_after_html("data:image/png;base64,AAA", "data:image/png;base64,BBB", 200)
    assert "AAA" in html and "BBB" in html and 'type="range"' in html


def test_fire_overlay_paints_fire_area():
    base = np.zeros((50, 50, 3), np.uint8)
    detections = pd.DataFrame([
        {"source": "goes18", "footprint": [(0, 50), (20, 50), (20, 30), (0, 30)],
         "x": 10.0, "y": 40.0, "radius_m": 10.0},
        {"source": "viirs_n20", "footprint": None, "x": 40.0, "y": 10.0, "radius_m": 3.0}])
    out = ex.fire_overlay(base, (0, 0, 50, 50), 1.0, detections)
    assert out[5, 5, 0] > 0           # inside the GOES square (top-left)
    assert out[40, 40, 0] > 0         # the VIIRS dot (bottom-right)
    assert out[25, 45].sum() == 0     # untouched elsewhere
