import pandas as pd

from energy_pipeline.transform import clean_consumption, clean_weather


def raw_consumption(rows):
    """rows: list of (date_heure, nature, consommation)."""
    df = pd.DataFrame(rows, columns=["date_heure", "nature", "consommation"])
    for column in ["thermique", "eolien", "solaire", "hydraulique"]:
        df[column] = 10
    return df


def test_clean_consumption_averages_within_the_hour():
    raw = raw_consumption(
        [
            ("2025-01-01T00:00:00+00:00", "Données définitives", 3000),
            ("2025-01-01T00:30:00+00:00", "Données définitives", 4000),
        ]
    )
    assert clean_consumption(raw).loc[0, "consumption_mw"] == 3500.0


def test_clean_consumption_prefers_consolidated():
    raw = raw_consumption(
        [
            ("2025-01-01T00:00:00+00:00", "Données temps réel", 9999),
            ("2025-01-01T00:00:00+00:00", "Données consolidées", 3000),
        ]
    )
    result = clean_consumption(raw)
    assert len(result) == 1
    assert result.loc[0, "consumption_mw"] == 3000.0


def test_clean_consumption_converts_text_numbers():
    raw = raw_consumption(
        [
            ("2025-01-01T00:00:00+00:00", "Données définitives", "3000"),
        ]
    )
    result = clean_consumption(raw)
    assert result.loc[0, "consumption_mw"] == 3000.0


def test_clean_consumption_dst_day_has_24_hours():
    timestamps = pd.date_range("2025-03-30T00:00", "2025-03-30T23:30", freq="30min", tz="UTC")
    raw = raw_consumption([(t.isoformat(), "Données définitives", 3000) for t in timestamps])
    result = clean_consumption(raw)
    assert len(raw) == 48
    assert result["timestamp"].nunique() == 24


def test_clean_weather_drops_negative_wind_speed():
    raw = pd.DataFrame(
        {
            "time": ["2024-11-01T00:00", "2024-11-01T01:00", "2024-11-01T02:00"],
            "temperature_2m": [14.9, 14.4, 14.1],
            "wind_speed_10m": [11.0, -3.0, 0.0],
            "relative_humidity_2m": [62, 64, 65],
        }
    )

    cleaned = clean_weather(raw)

    assert len(cleaned) == 2
    assert (cleaned["wind_kmh"] >= 0).all()
    assert pd.Timestamp("2024-11-01T01:00", tz="UTC") not in set(cleaned["timestamp"])
