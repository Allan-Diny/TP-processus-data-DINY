import pandas as pd
import pandera.errors
import pytest

from energy_pipeline.validate import validate_hourly


def make_hourly_table() -> pd.DataFrame:
    """A small hourly table (3 hours) that respects every rule of HOURLY_SCHEMA."""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=3, freq="h", tz="UTC"),
            "consumption_mw": [4000.0, 4200.0, 4100.0],
            "solar_mw": [0.0, 0.0, 12.5],
            "wind_mw": [30.0, 28.0, None],
            "thermal_mw": [500.0, 520.0, 510.0],
            "hydro_mw": [-150.0, 200.0, 180.0],
            "temperature_c": [5.2, 4.8, 4.5],
            "wind_kmh": [12.0, 15.0, 9.0],
            "humidity_pct": [80.0, 82.0, 85.0],
        }
    )


def test_validate_hourly_accepts_correct_table():
    table = make_hourly_table()
    result = validate_hourly(table)
    assert len(result) == 3


def test_validate_hourly_rejects_negative_consumption():
    table = make_hourly_table()
    table.loc[1, "consumption_mw"] = -40.0
    with pytest.raises(pandera.errors.SchemaErrors):
        validate_hourly(table)
