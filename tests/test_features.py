"""Exercice c"""

from datetime import date

import pandas as pd
import pytest

from energy_pipeline.features import build_daily_features, make_target, time_split


def daily_table() -> pd.DataFrame:
    """30 invented days from 1 January 2025; consumption rises by 10 MW per day from 3000."""
    return pd.DataFrame(
        {
            "date": pd.date_range("2025-01-01", periods=30, freq="D").date,
            "mean_temperature_c": 8.0,
            "mean_mw": [3000.0 + 10 * i for i in range(30)],
        }
    )


def test_build_daily_features_lags():
    table = build_daily_features(daily_table())
    first = table.iloc[0]

    # The first 7 days have no mean_mw_lag7, so the table starts on 8 January.
    assert first["date"] == date(2025, 1, 8)
    assert first["mean_mw_lag1"] == 3060.0  # 7 January
    assert first["mean_mw_lag7"] == 3000.0  # 1 January


def test_time_split_trains_on_the_past():
    table = build_daily_features(daily_table())
    train, test = time_split(table, test_days=5)

    assert len(test) == 5
    assert train["date"].max() < test["date"].min()


def test_make_target_refuses_a_single_class_test_period():
    table = build_daily_features(daily_table())
    train, test = time_split(table, test_days=5)

    # Consumption keeps rising, so every test day is above the training threshold.
    with pytest.raises(ValueError, match="only one class"):
        make_target(train, test)
