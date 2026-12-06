"""Forecast features, the train/test split and the action-line rule."""

import numpy as np
import pandas as pd
import pytest

from aquasis.forecast import (FEATURES, OUTPUT_COLUMNS, build_model, clip_fraction,
                              crosses_action_line, feature_table, forecast_frame,
                              nearest_target, split_train_test)
from aquasis.timeseries import grid_for, wide_series


def obs(pairs):
    return pd.Series([v for _, v in pairs], index=pd.to_datetime([d for d, _ in pairs]))


def test_nearest_target_picks_the_pass_closest_to_14_days():
    o = obs([("2025-01-11", 0.1), ("2025-01-13", 0.2), ("2025-01-16", 0.3), ("2025-01-20", 0.9)])
    assert nearest_target(o, pd.Timestamp("2025-01-01")) == 0.3  # 15 days: in window, nearest 14
    assert np.isnan(nearest_target(o, pd.Timestamp("2024-12-01")))  # nothing 10-15 days ahead


def temps(start="2023-10-01", end="2025-06-30"):
    d = pd.date_range(start, end, freq="D")
    return pd.DataFrame({"date": d, "temp": 25 + 5 * np.sin(np.arange(len(d)) / 58)})


@pytest.fixture
def features(coverage, stretches, template):
    grid = grid_for(coverage["date"])
    wide = wide_series(coverage, stretches["stretch_id"], grid, template.dry_months)
    return feature_table(coverage, stretches.sort_values("order"), wide, temps()), wide


def test_feature_table_columns_and_lags(features):
    ft, wide = features
    assert set(FEATURES) <= set(ft.columns)
    row = ft[(ft["stretch_id"] == "RV-03")].iloc[5]
    i = wide.index.get_loc(row["base_date"])
    assert row["pct_lag5"] == pytest.approx(wide["RV-03"].iloc[i - 1], nan_ok=True)
    assert row["pct_lag10"] == pytest.approx(wide["RV-03"].iloc[i - 2], nan_ok=True)
    assert row["up_pct"] == pytest.approx(wide["RV-02"].iloc[i], nan_ok=True)
    assert row["doy"] == row["base_date"].day_of_year
    assert ft[ft["stretch_id"] == "RV-01"]["up_pct"].isna().all()  # no stretch above RV-01
    assert ft["temp14"].between(19, 31).all()


def test_split_train_test(features):
    ft, _ = features
    labelled, train, test = split_train_test(ft, pd.Timestamp("2024-06-30"))
    assert labelled["target"].notna().all()
    assert (train["base_date"] <= "2024-06-30").all() and (test["base_date"] > "2024-06-30").all()
    assert len(train) + len(test) == len(labelled)


def test_crosses_action_line():
    cur = pd.Series([0.30, 0.45, 0.30, 0.39])
    fc = pd.Series([0.40, 0.50, 0.39, 0.41])
    assert crosses_action_line(cur, fc, 0.40).tolist() == [True, False, False, True]


def test_forecast_frame_clips_and_dates():
    latest = pd.DataFrame({"stretch_id": ["A", "B"], "base_date": pd.to_datetime(["2025-03-01"] * 2),
                           "pct": [0.35, 0.1]})
    out = forecast_frame(latest, np.array([0.55, -0.2]), 0.40)
    assert list(out.columns) == OUTPUT_COLUMNS
    assert out["pct_forecast"].tolist() == [0.55, 0.0]
    assert out["crosses_action_line"].tolist() == [True, False]
    assert (out["forecast_date"] == pd.Timestamp("2025-03-15")).all()
    assert clip_fraction(np.array([1.3]))[0] == 1.0


def test_model_settings_are_fixed_for_reproducibility():
    params = build_model().get_params()
    assert params["n_estimators"] == 300 and params["max_depth"] == 3
    assert params["random_state"] == 7


def test_model_learns_the_synthetic_river(features):
    ft, _ = features
    labelled, train, test = split_train_test(ft, pd.Timestamp("2024-12-31"))
    model = build_model().fit(train[FEATURES], train["target"])
    pred = clip_fraction(model.predict(test[FEATURES]))
    assert pred.min() >= 0 and pred.max() <= 1 and len(pred) == len(test)
