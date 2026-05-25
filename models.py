from dataclasses import dataclass
from pathlib import Path

import pandas as pd


CITY_CANDIDATES = ["city", "pilsēta", "pilseta"]
TIME_CANDIDATES = ["date", "datetime", "timestamp", "time", "datums", "laiks"]
TEMPERATURE_CANDIDATES = [
    "temperature",
    "temp",
    "temperatura",
    "temperatura_c",
    "temperature_2m (°c)",
    "temperature_2m",
]
HUMIDITY_CANDIDATES = ["humidity", "mitrums", "relative_humidity_2m (%)", "relative_humidity_2m"]
WIND_CANDIDATES = [
    "wind_speed",
    "wind speed",
    "windspeed",
    "veja_atrums",
    "veja atrums",
    "wind_speed_10m (m/s)",
    "wind_speed_10m",
]


class WeatherDataSeries:
    def __init__(self, column_name: str, display_name: str) -> None:
        self.column_name = column_name
        self.display_name = display_name

    def get_values(self, df: pd.DataFrame) -> pd.Series:
        return pd.to_numeric(df[self.column_name], errors="coerce")

    def axis_label(self) -> str:
        return self.display_name

    def line_style(self) -> dict[str, str | float]:
        return {"marker": "o", "linewidth": 2}

    def format_average(self, average: float) -> str:
        return f"{average:.2f}"


class TemperatureSeries(WeatherDataSeries):
    def axis_label(self) -> str:
        return "Temperature (C)"


class HumiditySeries(WeatherDataSeries):
    def axis_label(self) -> str:
        return "Humidity (%)"


class WindSpeedSeries(WeatherDataSeries):
    def axis_label(self) -> str:
        return "Wind speed (m/s)"


@dataclass
class ColumnMapping:
    city_col: str | None
    time_col: str | None
    temperature_col: str | None
    humidity_col: str | None
    wind_col: str | None


def find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    normalized = {c.lower().strip(): c for c in df.columns}
    for candidate in candidates:
        key = candidate.lower().strip()
        if key in normalized:
            return normalized[key]
    return None


def detect_columns(df: pd.DataFrame) -> ColumnMapping:
    return ColumnMapping(
        city_col=find_column(df, CITY_CANDIDATES),
        time_col=find_column(df, TIME_CANDIDATES),
        temperature_col=find_column(df, TEMPERATURE_CANDIDATES),
        humidity_col=find_column(df, HUMIDITY_CANDIDATES),
        wind_col=find_column(df, WIND_CANDIDATES),
    )


def _read_weather_csv(csv_path: Path) -> tuple[pd.DataFrame | None, str | None]:
    try:
        # Auto-detect delimiter (comma, tab, semicolon) used by the input file.
        df = pd.read_csv(csv_path, sep=None, engine="python")
    except Exception as exc:
        return None, f"Failed to read CSV: {exc}"

    if df.empty:
        return None, (
            "CSV file is empty. Add weather rows and these columns: "
            "city, temperature, humidity, wind_speed."
        )

    return df, None


def _parse_time_column(df: pd.DataFrame) -> pd.DataFrame:
    columns = detect_columns(df)
    if columns.time_col is not None:
        df[columns.time_col] = pd.to_datetime(df[columns.time_col], errors="coerce")
    return df


def prepare_dataframe(csv_path: Path) -> tuple[pd.DataFrame | None, str | None]:
    if not csv_path.exists():
        return None, f"CSV file was not found: {csv_path.name}"

    df, error = _read_weather_csv(csv_path)
    if error is not None:
        return None, error

    assert df is not None
    df = _parse_time_column(df)

    return df, None


def build_available_metrics(columns: ColumnMapping) -> dict[str, WeatherDataSeries]:
    available_metrics: dict[str, WeatherDataSeries] = {}
    if columns.temperature_col is not None:
        available_metrics["Temperature"] = TemperatureSeries(columns.temperature_col, "Temperature")
    if columns.humidity_col is not None:
        available_metrics["Humidity"] = HumiditySeries(columns.humidity_col, "Humidity")
    if columns.wind_col is not None:
        available_metrics["Wind speed"] = WindSpeedSeries(columns.wind_col, "Wind speed")
    return available_metrics


def filter_by_city_and_metric(
    df: pd.DataFrame,
    city_col: str,
    selected_city: str,
    selected_series: WeatherDataSeries,
) -> pd.DataFrame:
    metric_col = selected_series.column_name
    filtered = df[df[city_col].astype(str) == selected_city].copy()
    filtered[metric_col] = selected_series.get_values(filtered)
    return filtered.dropna(subset=[metric_col]).copy()


def compute_average(filtered: pd.DataFrame, selected_series: WeatherDataSeries) -> float | None:
    if filtered.empty:
        return None

    value = filtered[selected_series.column_name].mean()
    if pd.isna(value):
        return None

    return float(value)
