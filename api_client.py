from pathlib import Path

import pandas as pd
import requests


FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherDataClient:
    def __init__(self, timeout: int = 30) -> None:
        self.timeout = timeout

    def fetch_weather(self, latitude: float, longitude: float) -> tuple[pd.DataFrame | None, str | None]:
        try:
            response = requests.get(
                FORECAST_URL,
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                    "timezone": "auto",
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            return None, f"Failed to fetch data from Open-Meteo: {exc}"

        payload = response.json()
        hourly = payload.get("hourly")
        if not hourly:
            return None, "Open-Meteo response did not contain hourly data."

        df = pd.DataFrame(
            {
                "time": hourly.get("time", []),
                "temperature_2m (°C)": hourly.get("temperature_2m", []),
                "relative_humidity_2m (%)": hourly.get("relative_humidity_2m", []),
                "wind_speed_10m (m/s)": hourly.get("wind_speed_10m", []),
            }
        )

        if df.empty:
            return None, "No rows were returned by Open-Meteo."

        return df, None


def save_weather_dataframe(df: pd.DataFrame, csv_path: Path) -> None:
    df.to_csv(csv_path, index=False)


def fetch_open_meteo_data(latitude: float, longitude: float) -> tuple[pd.DataFrame | None, str | None]:
    return WeatherDataClient().fetch_weather(latitude, longitude)
