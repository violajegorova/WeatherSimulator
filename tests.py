from pathlib import Path
from typing import Any

import pandas as pd
from matplotlib.figure import Figure
import pytest

import api_client
from api_client import WeatherDataClient
from chart_strategy import (
    DefaultChartStrategy,
    HumidityChartStrategy,
    TemperatureChartStrategy,
    WindChartStrategy,
    get_chart_strategy,
    create_metric_chart,
)
from models import (
    TemperatureSeries,
    build_available_metrics,
    compute_average,
    detect_columns,
    filter_by_city_and_metric,
    find_column,
    prepare_dataframe,
)


class MockResponse:
    def __init__(self, payload: dict[str, Any], should_raise: bool = False) -> None:
        self.payload = payload
        self.should_raise = should_raise

    def raise_for_status(self) -> None:
        if self.should_raise:
            raise api_client.requests.RequestException("mocked request failure")

    def json(self) -> dict[str, Any]:
        return self.payload


@pytest.fixture
def sample_hourly_payload() -> dict[str, Any]:
    return {
        "hourly": {
            "time": ["2026-05-25T00:00", "2026-05-25T01:00", "2026-05-25T02:00"],
            "temperature_2m": [15.0, 16.0, 16.5],
            "relative_humidity_2m": [60, 62, 58],
            "wind_speed_10m": [4.2, 4.8, 5.1],
        }
    }


@pytest.fixture
def mock_requests_success(monkeypatch):
    def _install(payload: dict[str, Any]):
        monkeypatch.setattr(
            api_client.requests,
            "get",
            lambda *args, **kwargs: MockResponse(payload=payload),
        )

    return _install


@pytest.fixture
def mock_requests_failure(monkeypatch):
    def _install(message: str = "network down"):
        def _raise(*args, **kwargs):
            raise api_client.requests.RequestException(message)

        monkeypatch.setattr(api_client.requests, "get", _raise)

    return _install


def test_object_is_created_correctly() -> None:
    series = TemperatureSeries("temperature", "Temperature")

    assert series.column_name == "temperature"
    assert series.display_name == "Temperature"
    assert series.axis_label() == "Temperature (C)"


def test_csv_data_is_read(tmp_path: Path) -> None:
    temp_csv = tmp_path / "test_weather_data.csv"
    temp_csv.write_text(
        "date,city,temperature,humidity,wind_speed\n"
        "2026-05-15,Riga,16.2,58,4.8\n"
        "2026-05-16,Riga,17.1,54,5.2\n",
        encoding="utf-8",
    )

    df, error = prepare_dataframe(temp_csv)

    assert error is None
    assert df is not None
    assert len(df) == 2
    assert "city" in df.columns
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


def test_tab_separated_csv_is_read(tmp_path: Path) -> None:
    temp_csv = tmp_path / "test_weather_data_tab.csv"
    temp_csv.write_text(
        "city\ttime\ttemperature_2m (°C)\twind_speed_10m (m/s)\n"
        "Riga\t2026-05-15T00:00\t16.2\t4.8\n"
        "Riga\t2026-05-15T01:00\t17.1\t5.2\n",
        encoding="utf-8",
    )

    df, error = prepare_dataframe(temp_csv)

    assert error is None
    assert df is not None
    assert len(df) == 2
    assert "city" in df.columns
    assert pd.api.types.is_datetime64_any_dtype(df["time"])


def test_city_filter_and_average_calculation() -> None:
    df = pd.DataFrame(
        {
            "city": ["Riga", "Riga", "Liepaja"],
            "temperature": [16.0, 18.0, 10.0],
        }
    )
    series = TemperatureSeries("temperature", "Temperature")

    filtered = filter_by_city_and_metric(df, "city", "Riga", series)
    average = compute_average(filtered, series)

    assert len(filtered) == 2
    assert average == 17.0


def test_empty_data_list_returns_error(tmp_path: Path) -> None:
    temp_csv = tmp_path / "test_empty_weather_data.csv"
    temp_csv.write_text("date,city,temperature,humidity,wind_speed\n", encoding="utf-8")

    df, error = prepare_dataframe(temp_csv)

    assert df is None
    assert error is not None
    assert "empty" in error.lower()


def test_non_existing_city_returns_empty_result() -> None:
    df = pd.DataFrame(
        {
            "city": ["Riga", "Liepaja"],
            "temperature": [15.5, 12.0],
        }
    )
    series = TemperatureSeries("temperature", "Temperature")

    filtered = filter_by_city_and_metric(df, "city", "Ventspils", series)

    assert filtered.empty


def test_non_existing_data_type_returns_none() -> None:
    df = pd.DataFrame(
        {
            "city": ["Riga"],
            "temperature": [20.0],
            "humidity": [50],
        }
    )

    missing_column = find_column(df, ["pressure", "nokrisni"])
    columns = detect_columns(df)
    metrics = build_available_metrics(columns)

    assert missing_column is None
    assert metrics.get("Pressure") is None


def test_chart_strategy_selection() -> None:
    assert isinstance(get_chart_strategy("Temperature"), TemperatureChartStrategy)
    assert isinstance(get_chart_strategy("Humidity"), HumidityChartStrategy)
    assert isinstance(get_chart_strategy("Wind speed"), WindChartStrategy)
    assert isinstance(get_chart_strategy("Pressure"), DefaultChartStrategy)


def test_weather_client_fetches_data(mock_requests_success) -> None:
    mock_requests_success(
        {
            "hourly": {
                "time": ["2026-05-25T00:00", "2026-05-25T01:00"],
                "temperature_2m": [15.0, 16.0],
                "relative_humidity_2m": [60, 62],
                "wind_speed_10m": [4.2, 4.8],
            }
        }
    )

    client = WeatherDataClient()
    df, error = client.fetch_weather(56.95, 24.1)

    assert error is None
    assert df is not None
    assert list(df.columns) == ["time", "temperature_2m (°C)", "relative_humidity_2m (%)", "wind_speed_10m (m/s)"]
    assert len(df) == 2


def test_open_meteo_data_processing_uses_sample_payload(mock_requests_success, sample_hourly_payload) -> None:
    mock_requests_success(sample_hourly_payload)

    client = WeatherDataClient()
    df, error = client.fetch_weather(56.95, 24.1)

    assert error is None
    assert df is not None
    assert len(df) == 3
    assert float(df["temperature_2m (°C)"].iloc[-1]) == 16.5
    assert int(df["relative_humidity_2m (%)"].iloc[0]) == 60


def test_invalid_chart_type_uses_default_strategy_and_still_renders() -> None:
    df = pd.DataFrame(
        {
            "time": pd.to_datetime(["2026-05-25T00:00", "2026-05-25T01:00"]),
            "temperature": [15.0, 16.0],
        }
    )
    series = TemperatureSeries("temperature", "Temperature")

    fig = create_metric_chart(
        filtered=df,
        selected_series=series,
        selected_metric_name="Unknown chart type",
        selected_city="Riga",
        time_col="time",
    )

    assert isinstance(fig, Figure)
    assert isinstance(get_chart_strategy("Unknown chart type"), DefaultChartStrategy)


def test_open_meteo_missing_hourly_returns_error(mock_requests_success) -> None:
    mock_requests_success({"timezone": "auto"})

    client = WeatherDataClient()
    df, error = client.fetch_weather(56.95, 24.1)

    assert df is None
    assert error is not None
    assert "hourly" in error.lower()


def test_weather_client_returns_clear_error(mock_requests_failure) -> None:
    mock_requests_failure("network down")

    client = WeatherDataClient()
    df, error = client.fetch_weather(56.95, 24.1)

    assert df is None
    assert error is not None
    assert "open-meteo" in error.lower()
