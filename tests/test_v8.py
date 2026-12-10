import numpy as np
import pandas as pd
import pytest

from emberestimate.active_fire import v8


def test_issue_weight_follows_destroyed_homes_ahead_and_balances_classes():
    # Full frame: issue A has 30 destroyed homes ahead, B has 10, C none.
    by_issue = pd.Series({"A": 30, "B": 10, "C": 0})
    part = pd.DataFrame({
        "issue": ["A"] * 5 + ["B"] * 4 + ["C"] * 3,
        "destroyed": [1, 1, 0, 0, 0] + [1, 0, 0, 0] + [0, 0, 0],
    })
    weight = v8.issue_weight(part, by_issue, total=2.0)
    by = pd.Series(weight).groupby(part["issue"]).sum()
    assert by["A"] == pytest.approx(1.5) and by["B"] == pytest.approx(0.5)
    assert by["C"] == 0
    a = part["issue"] == "A"
    y = part["destroyed"] == 1
    assert weight[(a & y).to_numpy()].sum() == pytest.approx(weight[(a & ~y).to_numpy()].sum())
    assert np.isclose(weight.sum(), 2.0)


def test_static_free_features_keep_only_fire_and_wind_inputs():
    assert not set(v8.FEATURES["V7s"]) & set(v8.STATIC)
    assert "log_d_known" in v8.FEATURES["V7s"] and "rel_log_d_known" in v8.FEATURES["V7s"]
    assert "bld_count_r300" in v8.FEATURES["V7"] and "rel_bld_count_r100" not in v8.FEATURES["V7s"]
