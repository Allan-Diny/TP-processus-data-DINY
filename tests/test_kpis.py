import math
from datetime import date

import pandas as pd
import pytest

from energy_pipeline.kpis import daily_summary, thermosensitivity, weekend_ratio


def hourly_day(day: str, consumption: list[float], temperature: float = 10.0) -> pd.DataFrame:
    """24 hours of one local (Paris) day, given as 24 consumption values."""
    local = pd.date_range(day, periods=24, freq="1h", tz="Europe/Paris")
    return pd.DataFrame(
        {
            "timestamp": local.tz_convert("UTC"),
            "consumption_mw": consumption,
            "solar_mw": 100.0,
            "wind_mw": 50.0,
            "hydro_mw": 350.0,
            "thermal_mw": 0.0,
            "temperature_c": temperature,
            "wind_kmh": 10.0,
            "humidity_pct": 60.0,
        }
    )


def test_daily_summary_peak_energy_and_share():
    consumption = [2000.0] * 24
    consumption[19] = 4000.0
    daily = daily_summary(hourly_day("2025-01-15", consumption))

    assert len(daily) == 1
    row = daily.iloc[0]
    assert row["peak_mw"] == 4000.0
    assert row["peak_hour"] == 19
    assert row["energy_gwh"] == pytest.approx(50.0)
    assert row["renewable_share"] == pytest.approx(24 * 500 / 50_000)


def test_summer_day_is_one_local_day():
    daily = daily_summary(hourly_day("2025-07-01", [2000.0] * 24))

    assert len(daily) == 1
    assert daily.iloc[0]["date"] == date(2025, 7, 1)


def test_incomplete_day_is_dropped():
    five_hours = hourly_day("2025-01-15", [2000.0] * 24).head(5)
    daily = daily_summary(five_hours)

    assert daily.empty


def test_thermosensitivity_uses_cold_days_only():
    daily = pd.DataFrame(
        {
            "mean_temperature_c": [0.0, 5.0, 10.0, 25.0],
            "mean_mw": [5000.0, 4500.0, 4000.0, 9999.0],
        }
    )
    assert thermosensitivity(daily) == pytest.approx(100.0)




""" Test Exercice B"""
def test_weekend_ratio():
    daily = pd.DataFrame(
        {
            "date": pd.date_range("2025-01-13", periods=7, freq="D").date,
            "mean_mw": [5000.0] * 5 + [4000.0] * 2,
        }
    )
    assert weekend_ratio(daily) == pytest.approx(0.8)


def test_weekend_ratio_without_weekend_is_nan():
    daily = pd.DataFrame(
        {"date": pd.date_range("2025-01-13", periods=5, freq="D").date, "mean_mw": [5000.0] * 5}
    )
    assert math.isnan(weekend_ratio(daily))
